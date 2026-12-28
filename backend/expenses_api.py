"""Owner expense commands and a cent-exact actual cost report."""
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import Field

from .api_common import Revision, Text, find_record, save_workspace
from .materials import EXPENSE_CATEGORIES, material_rows


class ExpenseDetails(Revision):
    clientId: str
    projectId: str | None = None
    amountCents: int = Field(gt=0,le=9007199254740991)
    category: str
    date: str
    description: Text = ""


def expenses_router(store, auth):
    router = APIRouter(prefix="/api/v1")

    def workspace(request, expected=None):
        state = auth.read_state(store,request.state.identity["company_id"])
        if expected is not None and state["revision"] != expected:
            raise HTTPException(409,"Workspace changed; reload")
        return state

    def items(request,state,project_id):
        data = state["data"] or {"clients":[]}
        if project_id is not None:
            project_id = find_record(data.get("projects",[]),project_id,"Project")["id"]
        for index,pos,row in material_rows(request.state.identity["company_id"],data):
            _,eid,cid,pid,category,cents,_ = row
            if project_id is None or pid==project_id:
                expense = data["clients"][index]["expenses"][pos]
                yield dict(id=eid,clientId=cid,projectId=pid,category=category,amountCents=cents,
                           date=expense.get("date"),description=expense.get("description") or "")

    @router.get("/expenses")
    def list_expenses(request:Request, projectId:str | None = None):
        state = workspace(request)
        return {"revision":state["revision"],"items":list(items(request,state,projectId))}

    @router.get("/reports/actual-costs")
    def actual_costs(request:Request, projectId:str | None = None):
        state = workspace(request)
        categories = {key:0 for key in sorted(EXPENSE_CATEGORIES)}
        for expense in items(request,state,projectId):
            categories[expense["category"]] += expense["amountCents"]
        return {"revision":state["revision"],"totalCents":sum(categories.values()),"categoryCents":categories}

    @router.put("/expenses/{eid}")
    def put_expense(eid:str, body:ExpenseDetails, request:Request):
        state = workspace(request,body.revision)
        data = state["data"] or {"clients":[]}
        client = find_record(data["clients"],body.clientId,"Client")
        if body.category not in EXPENSE_CATEGORIES:
            raise HTTPException(422,"Invalid expense category")
        if body.projectId is not None:
            project = find_record(data.get("projects",[]),body.projectId,"Project")
            if project.get("clientId")!=client["id"]:
                raise HTTPException(422,"Project belongs to a different client")
        existing = next(((c,row) for c in data["clients"] for row in c.get("expenses",[])
                         if row.get("id")==eid),None)
        if existing:
            owner,expense = existing
            if owner is not client:
                raise HTTPException(409,"Expense belongs to a different client")
        else:
            try:
                if str(UUID(eid))!=eid:
                    raise ValueError
            except ValueError:
                raise HTTPException(422,"New expenses require a canonical UUID") from None
            expense = {"id":eid}
            client.setdefault("expenses",[]).append(expense)
        expense.update(amount=str(Decimal(body.amountCents).scaleb(-2)),category=body.category,
                       date=body.date,description=body.description,projectId=project["id"] if body.projectId is not None else None)
        revision = save_workspace(store,auth,request.state.identity,body.revision,data)
        return {"revision":revision,"id":eid}

    @router.delete("/expenses/{eid}")
    def delete_expense(eid:str, revision:Annotated[int,Query(ge=0)], request:Request):
        state = workspace(request,revision)
        for client in (state["data"] or {}).get("clients",[]):
            for pos,expense in enumerate(client.get("expenses",[])):
                if expense.get("id")==eid:
                    del client["expenses"][pos]
                    return {"revision":save_workspace(store,auth,request.state.identity,revision,state["data"])}
        raise HTTPException(404,"Expense not found")

    return router
