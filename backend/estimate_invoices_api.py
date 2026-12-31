"""Issue invoices and record their retry receipts in one workspace transaction."""
from contextlib import closing
from datetime import date
from decimal import Decimal
import hashlib
import json
import re
import sqlite3
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import Field

from .api_common import Revision, find_record, save_workspace
from .history import has_active_receipts, protected_invoice
from .billing import billing_capacity, estimate_client
from .storage import Conflict


class IssueInvoice(Revision):
    amountCents: int = Field(gt=0, le=9007199254740991)
    issue: str
    due: str
    type: Literal["Deposit","Progress Payment","Final Payment","Full Payment","Custom Amount"] = "Custom Amount"
    status: Literal["Draft","Sent","Unpaid"] = "Draft"
    description: str = Field(default="", max_length=20000)
    instructions: str = Field(default="Due upon receipt.", max_length=20000)
    documentLanguage: Literal["en","es","ru"] | None = None


class StandaloneInvoice(IssueInvoice):
    client: str = Field(min_length=1, max_length=20000)
    project: str = Field(min_length=1, max_length=20000)
    address: str = Field(default="", max_length=20000)
    clientId: str | int = ""
    projectId: str | int = ""


def standalone_links(data, body):
    if not body.client.strip() or not body.project.strip():
        raise HTTPException(422,"Client and project names are required")
    client = {"id":""}
    if body.clientId != "":
        client = find_record(data["clients"],str(body.clientId),"Client")
    project_id = body.projectId
    if project_id != "":
        project = find_record(data.get("projects",[]),str(project_id),"Project")
        if client["id"] == "" or project.get("clientId") != client["id"]:
            raise HTTPException(422,"Project belongs to another client")
        project_id = project["id"]
    return client, dict(estimateId="",projectId=project_id,client=body.client,
                        address=body.address,project=body.project)


def invoice_sequence(data):
    sequence = max(1,int(data.get("nextInvoiceSequence") or 1))
    for invoice in [*data["invoices"], *data.get("archivedInvoices", [])]:
        match = re.fullmatch(r"INV-([0-9]+)",str(invoice.get("number","")))
        if match:
            sequence = max(sequence,int(match[1])+1)
    return sequence


def estimate_invoice_router(store, auth):
    router = APIRouter(prefix="/api/v1")
    with closing(store.connect()) as c, c:
        c.execute("""CREATE TABLE IF NOT EXISTS cm_estimate_invoice_requests (
            company_id TEXT NOT NULL, invoice_id TEXT NOT NULL, fingerprint TEXT NOT NULL,
            number TEXT NOT NULL, revision INTEGER NOT NULL, PRIMARY KEY(company_id,invoice_id))""")

    @router.delete("/invoices/{invoice_id}")
    def delete_invoice(invoice_id:str,request:Request,revision:int=Query(ge=0)):
        identity = request.state.identity
        state = auth.read_state(store,identity["company_id"])
        if state["revision"]!=revision:
            raise HTTPException(409,"Workspace changed; review the invoice again")
        data = state["data"] or {}
        invoice = find_record(data.get("invoices",[]),invoice_id,"Invoice")
        if has_active_receipts(invoice):
            raise HTTPException(409,"Invoice has recorded payments")
        if protected_invoice(invoice):
            data.setdefault("archivedInvoices", []).append(invoice)
        data["nextInvoiceSequence"] = invoice_sequence(data)
        data["invoices"].remove(invoice)
        saved = save_workspace(store,auth,identity,revision,data)
        return {"revision":saved,"nextInvoiceSequence":data["nextInvoiceSequence"]}

    @router.put("/invoices/{invoice_id}",status_code=201)
    def issue_standalone(invoice_id:UUID,body:StandaloneInvoice,request:Request):
        return issue_invoice(None,invoice_id,body,request)

    @router.put("/estimates/{estimate_id}/invoices/{invoice_id}",status_code=201)
    def issue_estimate(estimate_id:str,invoice_id:UUID,body:IssueInvoice,request:Request):
        return issue_invoice(estimate_id,invoice_id,body,request)

    @router.put("/projects/{project_id}/estimates/{estimate_id}/invoices/{invoice_id}",status_code=201)
    def issue_project_estimate(project_id:str,estimate_id:str,invoice_id:UUID,body:IssueInvoice,request:Request):
        return issue_invoice(estimate_id,invoice_id,body,request,estimate_project=project_id)

    @router.put("/projects/{project_id}/change-orders/{order_id}/invoices/{invoice_id}",status_code=201)
    def issue_change_order(project_id:str,order_id:str,invoice_id:UUID,body:IssueInvoice,request:Request):
        return issue_invoice(order_id,invoice_id,body,request,project_id)

    def issue_invoice(source_id,invoice_id,body,request,order_project=None,estimate_project=None):
        identity = request.state.identity
        cid, iid = identity["company_id"], str(invoice_id)
        source_key = source_id if order_project is None else ["change-order",order_project,source_id]
        if estimate_project is not None:
            source_key = ["project-estimate",estimate_project,source_id]
        fingerprint = hashlib.sha256(json.dumps([source_key,body.model_dump()],sort_keys=True).encode()).hexdigest()
        try:
            state = auth.read_state(store,cid)
            with closing(store.connect()) as c, c:
                c.execute("BEGIN IMMEDIATE")
                prior = c.execute("""SELECT fingerprint,number,revision FROM cm_estimate_invoice_requests
                    WHERE company_id=? AND invoice_id=?""",(cid,iid)).fetchone()
                if prior:
                    if prior[0]!=fingerprint:
                        raise HTTPException(409,"Invoice ID already used for another command")
                    return {"id":iid,"number":prior[1],"revision":prior[2]}
                if state["revision"]!=body.revision:
                    raise Conflict("Stale revision")
                data = state["data"] or dict(clients=[],estimates=[],prices=[],invoices=[])
                if source_id is None:
                    client, links = standalone_links(data,body)
                elif order_project is None:
                    estimate = find_record(data.get("estimates",[]),source_id,"Estimate")
                    client = estimate_client(data.get("clients",[]),estimate)
                    project_id = estimate.get("projectId")
                    if estimate_project is not None:
                        if project_id not in (None,"") and str(project_id)!=estimate_project:
                            raise HTTPException(422,"Estimate belongs to another project")
                        if not project_id and any(
                            str(row.get("estimateId")) == str(estimate["id"])
                            and row.get("projectId") not in (None, "")
                            and str(row["projectId"]) != estimate_project
                            for row in data["invoices"]
                        ):
                            raise HTTPException(422,"Estimate was already invoiced under another project")
                        project_id = estimate_project
                    address = estimate.get("address","")
                    project_name = estimate.get("project","")
                    if project_id not in (None,""):
                        project = find_record(data.get("projects",[]),str(project_id),"Estimate project")
                        project_id = project["id"]
                        if client["id"] == "" or project.get("clientId")!=client["id"]:
                            raise HTTPException(422,"Estimate project belongs to another client")
                        if estimate_project is not None:
                            address = project.get("address") or address
                            project_name = project.get("name") or project_name
                    if body.amountCents>billing_capacity(estimate,data["invoices"])["availableCents"]:
                        raise HTTPException(422,"Amount exceeds available estimate balance")
                    links = dict(estimateId=estimate["id"],projectId=project_id or "",
                                 client=estimate.get("client") or client.get("name",""),
                                 address=address,project=project_name)
                else:
                    project = find_record(data.get("projects",[]),order_project,"Project")
                    order = find_record(project.get("changeOrders",[]),source_id,"Change order")
                    if order.get("status")!="Approved":
                        raise HTTPException(422,"Change order requires approval")
                    client = find_record(data.get("clients",[]),str(project.get("clientId","")),"Project client")
                    # Workspace validation checks cumulative change order billing inside this transaction.
                    links = dict(changeOrderId=order["id"],estimateId="",projectId=project["id"],
                                 client=order.get("client") or client.get("name",""),
                                 address=order.get("address",project.get("address","")),project=project.get("name",""))
                if body.status!="Draft":
                    from .project_finances import project_invoice_capacity
                    capacity=project_invoice_capacity(data,links)
                    if capacity is not None and body.amountCents>capacity:
                        raise HTTPException(422,"Amount exceeds available project balance")
                if any(str(row.get("id"))==iid for row in data["invoices"]):
                    raise HTTPException(409,"Invoice ID already exists")
                if any(date.fromisoformat(day).isoformat()!=day for day in (body.issue,body.due)) or body.due<body.issue:
                    raise HTTPException(422,"Invalid invoice dates")
                seq = invoice_sequence(data)
                number = f"INV-{seq:04d}"
                company = data.get("company") or {}
                invoice = body.model_dump(exclude={"revision","amountCents"})
                invoice.update(id=iid,number=number,schema=2,**links,clientId=client["id"],companySnapshot=company,
                               documentLanguage=body.documentLanguage or client.get("language") or company.get("documentLanguage","en"),
                               amount=str(Decimal(body.amountCents).scaleb(-2)),payments=[])
                data["invoices"].append(invoice)
                data["nextInvoiceSequence"]=seq+1
                saved = auth.save_state_transaction(c,store,identity,body.revision,data)
                c.execute("INSERT INTO cm_estimate_invoice_requests VALUES(?,?,?,?,?)",
                          (cid,iid,fingerprint,number,saved["revision"]))
                return {"id":iid,"number":number,"revision":saved["revision"]}
        except Conflict:
            raise HTTPException(409,"Workspace changed; reload") from None
        except (ValueError,TypeError,OverflowError):
            raise HTTPException(422,"Invalid invoice or historical pricing") from None
        except (sqlite3.DatabaseError,OSError):
            raise HTTPException(503,"Invoice could not be saved") from None

    return router
