"""Owner expense commands and a cent-exact actual cost report."""
from contextlib import closing
from hashlib import sha256
import json
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import Field

from .api_common import Revision, Text, find_record, save_workspace
from .business_expenses import expense_sheet
from .materials import EXPENSE_CATEGORIES, material_rows, load_materials


class ExpenseDetails(Revision):
    clientId: str
    projectId: str | None = None
    amountCents: int = Field(gt=0,le=9007199254740991)
    category: str
    date: str
    description: Text = ""


def expenses_router(store, auth):
    router = APIRouter(prefix="/api/v1")
    with closing(store.connect()) as conn, conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS cm_expense_receipts (
            company_id TEXT NOT NULL, expense_id TEXT NOT NULL,
            content_type TEXT NOT NULL, version TEXT NOT NULL, content BLOB NOT NULL,
            PRIMARY KEY(company_id,expense_id))""")

    def receipt_expense(conn, company, eid, revision=None):
        row = (conn.execute("SELECT revision,data FROM state WHERE id=1").fetchone()
               if company=="legacy" else
               conn.execute("SELECT revision,data FROM cm_companies WHERE id=?", (company,)).fetchone())
        if not row or not row[1]:
            raise HTTPException(404,"Expense not found")
        if revision is not None and row[0]!=revision:
            raise HTTPException(409,"Workspace changed; reload")
        data = json.loads(row[1])
        load_materials(conn,company,row[0],data)
        records = [x for c in data.get("clients",[]) for x in c.get("expenses",[])]
        return find_record(records + data.get("businessExpenses",[]),eid,"Expense")

    receipt_extensions = {"application/pdf":"pdf","image/jpeg":"jpg","image/png":"png"}

    @router.put("/expenses/{eid}/receipt")
    async def attach_receipt(eid: str, request: Request, revision: int=Query(ge=0)):
        mime = request.headers.get("content-type")
        if mime not in receipt_extensions:
            raise HTTPException(415,"PDF, JPEG or PNG required")
        body = bytearray()
        async for chunk in request.stream():
            if len(body)+len(chunk)>5*1024*1024:
                raise HTTPException(413,"Receipt exceeds 5 MiB")
            body.extend(chunk)
        signatures = {"application/pdf":b"%PDF-","image/jpeg":b"\xff\xd8\xff","image/png":b"\x89PNG\r\n\x1a\n"}
        if not body.startswith(signatures[mime]):
            raise HTTPException(422,"Invalid receipt file")
        company = request.state.identity["company_id"]
        key = sha256(body).hexdigest()
        with closing(store.connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            receipt_expense(conn,company,eid,revision)
            old = conn.execute("SELECT version FROM cm_expense_receipts WHERE company_id=? AND expense_id=?",(company,eid)).fetchone()
            if old and old[0]!=key:
                raise HTTPException(409,"Remove the existing receipt before attaching another")
            conn.execute("INSERT OR IGNORE INTO cm_expense_receipts VALUES(?,?,?,?,?)",(company,eid,mime,key,bytes(body)))
        return {"version":key}

    @router.head("/expenses/{eid}/receipt")
    @router.get("/expenses/{eid}/receipt")
    def get_receipt(eid: str, request: Request):
        company = request.state.identity["company_id"]
        with closing(store.connect()) as conn, conn:
            conn.execute("BEGIN")
            receipt_expense(conn,company,eid)
            row = conn.execute("SELECT content_type,version,content FROM cm_expense_receipts WHERE company_id=? AND expense_id=?",(company,eid)).fetchone()
        if not row:
            raise HTTPException(404,"Receipt not found")
        mime,key,body = row
        if sha256(body).hexdigest()!=key:
            raise HTTPException(503,"Receipt integrity check failed")
        return Response(b"" if request.method=="HEAD" else body,media_type=mime,headers={
            "Content-Disposition":f'attachment; filename="receipt.{receipt_extensions[mime]}"'})

    @router.delete("/expenses/{eid}/receipt")
    def remove_receipt(eid: str, request: Request, revision: int=Query(ge=0)):
        company = request.state.identity["company_id"]
        with closing(store.connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            receipt_expense(conn,company,eid,revision)
            conn.execute("DELETE FROM cm_expense_receipts WHERE company_id=? AND expense_id=?",(company,eid))
        return {"ok":True}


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

    @router.post("/expenses/export")
    def export_expenses(request: Request, body: dict):
        state = workspace(request, body.get("revision"))
        data = state["data"] or {}
        header, selected = body.get("header"), body.get("selected")
        if (not isinstance(header,list) or len(header)!=9 or not isinstance(selected,list)
                or any(not isinstance(v,str) or len(v)>100 for v in header)):
            raise HTTPException(422,"Invalid export")
        clients = {str(c["id"]):c.get("name","") for c in data.get("clients",[])}
        projects = {str(p["id"]):p.get("name","") for p in data.get("projects",[])}
        expenses = {x["id"]:x for x in items(request,state,None)}
        expenses.update({x["id"]:x for x in data.get("businessExpenses",[])})
        rows = [header]
        for entry in selected:
            if not isinstance(entry,list) or len(entry)!=4 or any(not isinstance(v,str) or len(v)>300 for v in entry):
                raise HTTPException(422,"Invalid row")
            eid,kind,category,method = entry
            x = expenses.pop(eid,None)
            if x is None:
                raise HTTPException(409,"Reload expenses")
            rows.append([x.get("date") or "",kind,category,clients.get(str(x.get("clientId")),"") or "",
                         projects.get(str(x.get("projectId")),"") or "",x.get("description") or "",
                         x.get("vendor",""),method,x["amountCents"]])
        return Response(expense_sheet(rows),media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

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
        client_total = sum(categories.values())
        if projectId is None:
            for expense in (state["data"] or {}).get("businessExpenses", []):
                key = "business:" + expense["category"]
                categories[key] = categories.get(key, 0) + expense["amountCents"]
        total = sum(categories.values())
        return {"revision":state["revision"],"totalCents":total,"categoryCents":categories,
                "clientCents":client_total,"businessCents":total-client_total}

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
