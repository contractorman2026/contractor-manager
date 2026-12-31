"""Read invoice receipts and append identified payments to protected history."""
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from pydantic import Field

from .api_common import Revision, find_record, save_workspace
from .billing import billing_capacity
from .history import HistoryConflict, cents, legacy_receipt_cents


class InvoiceNotes(Revision):
    description: str = Field(max_length=20000)
    instructions: str = Field(max_length=20000)


class InvoiceTerms(InvoiceNotes):
    amountCents: int = Field(gt=0,le=9007199254740991)
    issue: str
    due: str
    status: Literal["Draft","Sent","Unpaid"] | None = None
    type: Literal["Deposit","Progress Payment","Final Payment","Full Payment","Custom Amount"] | None = None
    documentLanguage: Literal["en","es","ru"] | None = None
    client: str | None = Field(default=None,min_length=1,max_length=20000)
    project: str | None = Field(default=None,min_length=1,max_length=20000)
    address: str | None = Field(default=None,max_length=20000)
    clientId: str | int | None = None


class Payment(Revision):
    amountCents: int = Field(gt=0, le=9007199254740991)
    date: str
    method: Literal["Cash", "Check", "Zelle", "ACH", "Credit Card", "Other"]


def payment_summary(invoice):
    if invoice.get("schema") == 2:
        total = cents(invoice["amount"])
        rows = []
        for payment in invoice.get("payments", []):
            row = {
                "id": payment.get("id"), "date": payment.get("date"),
                "method": payment.get("method"), "amountCents": cents(payment["amount"])
            }
            if payment.get("voidedAt"):
                row["voidedAt"] = payment["voidedAt"]
            rows.append(row)
    else:
        total = legacy_receipt_cents(invoice)
        rows = [{"id": None, "date": "", "method": "Legacy", "amountCents": total}] if invoice.get("status") == "Paid" else []
    paid = sum(row["amountCents"] for row in rows if not row.get("voidedAt"))
    return {"items":rows, "invoiceCents":total, "receivedCents":paid, "outstandingCents":total-paid}


def payments_router(store, auth):
    router = APIRouter(prefix="/api/v1/invoices")

    def read(request, invoice_id):
        state = auth.read_state(store,request.state.identity["company_id"])
        invoice = find_record((state["data"] or {}).get("invoices",[]),invoice_id,"Invoice")
        try:
            summary = payment_summary(invoice)
        except (HistoryConflict, KeyError, TypeError):
            raise HTTPException(422,"Invalid historical invoice or payment") from None
        return state, invoice, summary

    @router.patch("/{invoice_id}/notes")
    def edit_notes(invoice_id:str, body:InvoiceNotes, request:Request):
        state, invoice, _ = read(request,invoice_id)
        if invoice.get("schema")!=2:
            raise HTTPException(409,"Convert the legacy invoice before editing")
        if state["revision"]!=body.revision:
            raise HTTPException(409,"Workspace changed; reload")
        invoice.update(description=body.description,instructions=body.instructions)
        revision = save_workspace(store,auth,request.state.identity,body.revision,state["data"])
        return {"id":invoice["id"],"revision":revision}

    @router.patch("/{invoice_id}/terms")
    def edit_terms(invoice_id:str, body:InvoiceTerms, request:Request):
        state, invoice, summary = read(request,invoice_id)
        if invoice.get("schema")!=2 or state["revision"]!=body.revision:
            raise HTTPException(409,"Workspace changed or invoice requires conversion")
        try:
            if any(date.fromisoformat(day).isoformat()!=day for day in (body.issue,body.due)) or body.due<body.issue:
                raise ValueError
        except ValueError:
            raise HTTPException(422,"Invalid invoice dates") from None
        if body.amountCents<summary["receivedCents"]:
            raise HTTPException(422,"Amount below recorded payments")
        data = state["data"]
        if invoice.get("estimateId") not in (None,"") and body.amountCents!=summary["invoiceCents"]:
            estimate = find_record(data["estimates"],str(invoice["estimateId"]),"Estimate")
            try:
                available = billing_capacity(estimate,[row for row in data["invoices"] if row is not invoice])
            except (ValueError,TypeError,KeyError):
                raise HTTPException(422,"Invalid historical estimate balance") from None
            if body.amountCents>available["availableCents"]:
                raise HTTPException(422,"Amount exceeds available estimate balance")
        details = body.model_dump(exclude_unset=True,exclude={"revision","amountCents","issue","due","description","instructions"})
        if any(value is None for value in details.values()):
            raise HTTPException(422,"Invalid invoice details")
        if details.get("status")=="Draft" and summary["receivedCents"]:
            raise HTTPException(422,"An invoice with payments cannot be a draft")
        if details.keys() & {"client","project","address","clientId"}:
            if invoice.get("changeOrderId") or invoice.get("estimateId") not in (None,""):
                raise HTTPException(422,"Linked invoice details come from its source")
            if any(not details[key].strip() for key in ("client","project") if key in details):
                raise HTTPException(422,"Client and project names are required")
            if "clientId" in details and details["clientId"]!=invoice.get("clientId"):
                if details["clientId"]!="":
                    details["clientId"] = find_record(data["clients"],str(details["clientId"]),"Client")["id"]
                if details["clientId"]!=invoice.get("clientId"):
                    details["projectId"] = ""
        new_status=details.get("status",invoice.get("status"))
        if new_status not in ("Draft","Cancelled","Void") and (invoice.get("status")=="Draft" or body.amountCents>summary["invoiceCents"]):
            from .project_finances import project_invoice_capacity
            try:
                capacity=project_invoice_capacity(data,{**invoice,**details},exclude_id=invoice["id"])
            except (KeyError,TypeError,ValueError):
                raise HTTPException(422,"Invalid historical project balance") from None
            if capacity is not None and body.amountCents>capacity:
                raise HTTPException(422,"Amount exceeds available project balance")
        invoice.update(details)
        invoice.update(amount=str(Decimal(body.amountCents).scaleb(-2)),issue=body.issue,due=body.due,
                       description=body.description,instructions=body.instructions)
        revision = save_workspace(store,auth,request.state.identity,body.revision,data)
        return {"id":invoice["id"],"revision":revision}

    @router.get("/{invoice_id}/payments")
    def list_payments(invoice_id:str, request:Request):
        state, _, summary = read(request,invoice_id)
        return {"revision":state["revision"], **summary}

    @router.put("/{invoice_id}/payments/{payment_id}")
    def record_payment(invoice_id:str, payment_id:UUID, body:Payment, request:Request):
        try:
            if date.fromisoformat(body.date).isoformat() != body.date:
                raise ValueError
        except ValueError:
            raise HTTPException(422,"Invalid payment date") from None
        entry = {"id":str(payment_id), **body.model_dump(exclude={"revision"})}

        def replay(summary):
            matches = [row for row in summary["items"] if row["id"]==entry["id"]]
            if matches and [{key:value for key,value in row.items() if key!="voidedAt"} for row in matches] != [entry]:
                raise HTTPException(409,"Payment ID already used for different details")
            return bool(matches)

        state, invoice, summary = read(request,invoice_id)
        if invoice.get("schema") != 2:
            raise HTTPException(409,"Convert the legacy invoice before recording a payment")
        if replay(summary):
            return {"revision":state["revision"], **summary}
        if state["revision"] != body.revision:
            raise HTTPException(409,"Workspace changed; reload")
        if body.amountCents > summary["outstandingCents"]:
            raise HTTPException(422,"Payment exceeds outstanding amount")
        invoice.setdefault("payments",[]).append({"id":entry["id"], "date":body.date, "method":body.method,
                                                 "amount":str(Decimal(body.amountCents).scaleb(-2))})
        if invoice.get("status")=="Draft":
            invoice["status"]="Sent"
        try:
            revision = save_workspace(store,auth,request.state.identity,body.revision,state["data"])
        except HTTPException as error:
            if error.status_code!=409:
                raise
            latest, _, summary = read(request,invoice_id)
            if not replay(summary):
                raise
            return {"revision":latest["revision"], **summary}
        return {"revision":revision, **payment_summary(invoice)}

    @router.post("/{invoice_id}/payments/{payment_index}/void")
    def void_payment(invoice_id:str, payment_index:int, body:Revision, request:Request):
        state, invoice, summary = read(request,invoice_id)
        payments = invoice.get("payments", [])
        if invoice.get("schema") != 2 or not 0 <= payment_index < len(payments):
            raise HTTPException(404,"Payment not found")
        payment = payments[payment_index]
        if payment.get("voidedAt"):
            return {"revision":state["revision"], **summary}
        if state["revision"] != body.revision:
            raise HTTPException(409,"Workspace changed; reload")
        payment["voidedAt"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        revision = save_workspace(store,auth,request.state.identity,body.revision,state["data"],
                                  payment_void=(str(invoice["id"]),payment_index))
        return {"revision":revision, **payment_summary(invoice)}

    return router
