"""Read saved commercial documents and prices in the active owner's workspace."""
from fractions import Fraction
from decimal import InvalidOperation
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request

from .api_common import Revision, find_record, save_workspace
from .billing import billing_capacity, estimate_client, estimate_cents, quantity

DOCUMENT_COLLECTIONS = {"estimates":"estimates", "invoices":"invoices", "contracts":"contracts", "price-book":"prices"}


class EstimateWrite(Revision):
    item: dict


def documents_router(store, auth):
    router = APIRouter(prefix="/api/v1")

    def collection_reader(collection):
        def list_records(request:Request):
            state = auth.read_state(store,request.state.identity["company_id"])
            return {"revision":state["revision"],"items":(state["data"] or {}).get(collection,[])}
        return list_records

    def record_reader(collection):
        def get_record(record_id:str,request:Request):
            state = auth.read_state(store,request.state.identity["company_id"])
            rows = (state["data"] or {}).get(collection,[])
            return {"revision":state["revision"],"item":find_record(rows,record_id,collection)}
        return get_record

    @router.post("/estimates/preview-totals")
    def preview_totals(item:dict):
        try:
            total = estimate_cents(item)
            percent = 0 if "deposit" in item.get("hiddenFields",[]) else quantity(item.get("deposit"))
            if not 0 <= percent <= 100:
                raise ValueError
            rounded = Fraction(total)*percent/100 + Fraction(1,2)
            return {"totalCents":total,"depositCents":rounded.numerator//rounded.denominator}
        except (KeyError,TypeError,ValueError,InvalidOperation):
            raise HTTPException(422,"Invalid estimate amounts") from None

    @router.put("/estimates/{estimate_id}")
    def write_estimate(estimate_id:str, body:EstimateWrite, request:Request):
        state = auth.read_state(store,request.state.identity["company_id"])
        if state["revision"]!=body.revision:
            raise HTTPException(409,"Workspace changed; reload")
        data = state["data"] or dict(clients=[],estimates=[],invoices=[],prices=[])
        rows = data["estimates"]
        matches = [row for row in rows if str(row.get("id"))==estimate_id]
        if len(matches)>1:
            raise HTTPException(409,"Ambiguous estimate ID")
        old = matches[0] if matches else {}
        record = {**old,**body.item}
        if not old:
            try:
                if str(UUID(estimate_id))!=estimate_id:
                    raise ValueError
            except ValueError:
                raise HTTPException(422,"New estimates require a UUID") from None
        if (record.get("id")!=old.get("id",estimate_id) or
            not all(isinstance(record.get(k),str) and record[k].strip() for k in ("client","project")) or
            not isinstance(record.get("items"),list)):
            raise HTTPException(422,"Invalid estimate identity or fields")
        if record.get("status") not in ("Draft","Sent","Accepted","Declined"):
            raise HTTPException(422,"Choose an estimate status")
        if record.get("clientId") not in (None,""):
            find_record(data["clients"],str(record["clientId"]),"Client")
        if record.get("projectId") not in (None,""):
            project = find_record(data.get("projects",[]),str(record["projectId"]),"Project")
            if project.get("clientId")!=record.get("clientId"):
                raise HTTPException(422,"Project belongs to another client")
        linked = [row for row in data["invoices"]+data.get("contracts",[])
                  if row.get("estimateId") not in (None,"") and str(row["estimateId"])==estimate_id]
        if linked and old:
            if (estimate_client(data["clients"],record)["id"]!=estimate_client(data["clients"],old)["id"]
                or (record.get("projectId") or "")!=(old.get("projectId") or "")):
                raise HTTPException(409,"Linked estimate cannot be reassigned")
        if not all(isinstance(record.get(k,[]),list) for k in ("terms","charges","hiddenFields")):
            raise HTTPException(422,"Invalid estimate sections")
        if any(not isinstance(term,dict) or not isinstance(term.get("text"),str) for term in record.get("terms",[])):
            raise HTTPException(422,"Invalid estimate term")
        if old.get("companySnapshot"):
            record["companySnapshot"] = old["companySnapshot"]
        try:
            capacity = billing_capacity(record,data["invoices"])
        except (TypeError,ValueError,KeyError):
            raise HTTPException(422,"Invalid estimate pricing") from None
        if capacity["billedCents"]>capacity["estimateCents"]:
            raise HTTPException(422,"Estimate below amount already invoiced")
        if old:
            old.update(record)
        else:
            rows.append(record)
        revision = save_workspace(store,auth,request.state.identity,body.revision,data)
        return {"revision":revision,"item":record,"totalCents":capacity["estimateCents"]}

    @router.delete("/estimates/{estimate_id}")
    def delete_estimate(estimate_id:str,request:Request,revision:int=Query(ge=0)):
        identity = request.state.identity
        state = auth.read_state(store,identity["company_id"])
        if state["revision"]!=revision:
            raise HTTPException(409,"Workspace changed; review the estimate again")
        data = state["data"] or {}
        estimate = find_record(data.get("estimates",[]),estimate_id,"Estimate")
        for collection in ("invoices","contracts"):
            if any(row.get("estimateId") not in (None,"") and str(row["estimateId"])==estimate_id
                   for row in data.get(collection,[])):
                raise HTTPException(409,"Estimate has linked documents")
        data["estimates"].remove(estimate)
        return {"revision":save_workspace(store,auth,identity,revision,data)}

    @router.get("/estimates/{estimate_id}/billing-capacity")
    def estimate_capacity(estimate_id:str, request:Request):
        state = auth.read_state(store,request.state.identity["company_id"])
        data = state["data"] or {}
        estimate = find_record(data.get("estimates",[]),estimate_id,"Estimate")
        try:
            capacity = billing_capacity(estimate,data.get("invoices",[]))
        except ValueError:
            raise HTTPException(422,"Invalid historical pricing") from None
        return {"revision":state["revision"], **capacity}

    for resource,collection in DOCUMENT_COLLECTIONS.items():
        router.add_api_route("/"+resource,collection_reader(collection),methods=["GET"],name="list_"+collection)
        router.add_api_route("/"+resource+"/{record_id}",record_reader(collection),methods=["GET"],name="get_"+collection)
    return router
