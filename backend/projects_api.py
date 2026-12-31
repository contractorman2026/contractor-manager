"""Project and task resources scoped to the owner's active workspace."""
import re
import uuid
from datetime import date, datetime, timezone
from contextlib import closing
import json
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import Field

from .api_common import Name, Text, Revision, find_record, save_workspace
from .api_v1 import contact_record
from .billing import estimate_client
from .project_finances import project_finances

PROJECT_FIELDS = ("id", "clientId", "name", "address", "status", "start", "end", "notes", "number", "completedDate")
TASK_FIELDS = ("id", "name", "done", "description", "status", "priority", "start", "end", "completedDate", "assigneeId")


class ProjectDetails(Revision):
    clientId: str
    name: Name
    address: Text = ""
    status: Literal["Planned","In Progress","On Hold","Completed","Cancelled"] = "Planned"
    start: str = ""
    end: str = ""
    notes: str = Field(default="", max_length=20000)
    completedDate: str | None = None


class ProjectAssignment(Revision):
    projectId: str | None = None


class TaskDetails(Revision):
    name: Name
    done: bool = False
    description: str = Field(default="", max_length=20000)
    status: Literal["To Do","In Progress","Completed","On Hold","Cancelled"] | None = None
    priority: Literal["Low","Medium","High"] = "Medium"
    start: str = ""
    end: str = ""


class NoteDetails(Revision):
    title: Name
    text: str = Field(min_length=1,max_length=20000)
    pinned: bool = False


class TaskMove(Revision):
    direction: Literal["up","down"]


class ChangeOrderDetails(Revision):
    date: str
    description: str = Field(min_length=1,max_length=20000)
    amountCents: int = Field(gt=0,le=9007199254740991)
    documentLanguage: Literal["en","es","ru"]
    status: Literal["Draft","Sent"] = "Draft"


class ChangeOrderStatus(Revision):
    status: Literal["Sent","Approved","Declined"]
    approvedDate: str | None = None


def check_day(day):
    try:
        if date.fromisoformat(day).isoformat()!=day:
            raise ValueError
    except (TypeError,ValueError):
        raise HTTPException(422,"Invalid change order date") from None


def next_change_number(project):
    numbers = (int(match[1]) for row in project.get("changeOrders",[])
               if (match:=re.fullmatch(r"CO-([0-9]+)",str(row.get("number","")))))
    return max(int(project.get("nextChangeOrder") or 1),max(numbers,default=0)+1)


def summary(row, fields):
    return {key:row[key] for key in fields if key in row}


def upsert(rows, record_id, details, label):
    try:
        record = find_record(rows,record_id,label)
    except HTTPException as exc:
        if exc.status_code != 404:
            raise
        try:
            canonical = str(uuid.UUID(record_id))
        except ValueError:
            canonical = None
        if canonical != record_id:
            raise HTTPException(422,"New records require a canonical UUID") from None
        record = {"id":record_id}
        rows.append(record)
    record.update(details)
    return record


def projects_router(store, auth, *, read_finances=None):
    router = APIRouter(prefix="/api/v1/projects")

    def workspace(request, expected=None):
        state = auth.read_state(store,request.state.identity["company_id"])
        if expected is not None and state["revision"] != expected:
            raise HTTPException(409,"Workspace changed; reload")
        return state

    def project(state, pid):
        return find_record((state["data"] or {}).get("projects", []),pid,"Project")

    def save(request, state):
        return save_workspace(store,auth,request.state.identity,state["revision"],state["data"])

    def editable_order(project_row,order_id):
        order = find_record(project_row.get("changeOrders",[]),order_id,"Change order")
        if order.get("status") not in ("Draft","Sent"):
            raise HTTPException(409,"Change order is locked")
        return order

    def save_order(request,state,project_row):
        return {"revision":save(request,state),"items":project_row["changeOrders"],
                "nextChangeOrder":project_row.get("nextChangeOrder",1)}

    def order_fields(body):
        check_day(body.date)
        fields = body.model_dump(exclude={"revision"})
        fields["description"] = fields["description"].strip()
        if not fields["description"]:
            raise HTTPException(422,"Description required")
        return fields

    @router.post("/{pid}/change-orders/{order_id}",status_code=201)
    def create_order(pid:str,order_id:uuid.UUID,body:ChangeOrderDetails,request:Request):
        state = workspace(request,body.revision)
        p = project(state,pid)
        client = find_record(state["data"]["clients"],str(p.get("clientId")),"Client")
        if any(row.get("id")==str(order_id) for proj in state["data"]["projects"] for row in proj.get("changeOrders",[])):
            raise HTTPException(409,"Change order ID already exists")
        n = next_change_number(p)
        order = dict(id=str(order_id),number=f"CO-{n:04d}",client=client.get("name",""),
                     address=p.get("address",""),project=p.get("name",""),
                     companySnapshot=state["data"].get("company") or {},**order_fields(body))
        p.setdefault("changeOrders",[]).append(order)
        p["nextChangeOrder"]=n+1
        return save_order(request,state,p)

    @router.put("/{pid}/change-orders/{order_id}")
    def edit_order(pid:str,order_id:str,body:ChangeOrderDetails,request:Request):
        state = workspace(request,body.revision)
        p = project(state,pid)
        order = editable_order(p,order_id)
        order.update(order_fields(body))
        return save_order(request,state,p)

    @router.patch("/{pid}/change-orders/{order_id}/status")
    def set_order_status(pid:str,order_id:str,body:ChangeOrderStatus,request:Request):
        state = workspace(request,body.revision)
        p = project(state,pid)
        order = editable_order(p,order_id)
        if body.status=="Approved":
            check_day(body.approvedDate)
            order["approvedDate"]=body.approvedDate
        elif body.approvedDate is not None:
            raise HTTPException(422,"Unexpected approval date")
        order["status"]=body.status
        return save_order(request,state,p)

    @router.post("/{pid}/change-orders/{order_id}/reopen")
    def reopen_order(pid:str,order_id:str,body:Revision,request:Request):
        state = workspace(request,body.revision)
        p = project(state,pid)
        order = find_record(p.get("changeOrders",[]),order_id,"Change order")
        if order.get("status")!="Approved":
            raise HTTPException(409,"Approved change order required")
        data = state["data"]
        if any(x.get("changeOrderId")==order_id for x in data.get("invoices",[])+data.get("archivedInvoices",[])):
            raise HTTPException(409,"Change order has invoice history")
        data.setdefault("changeOrderHistory",[]).append(dict(projectId=p["id"],clientId=p["clientId"],order=order.copy()))
        order["status"]="Draft"
        order.pop("approvedDate",None)
        revision = save_workspace(store,auth,request.state.identity,body.revision,data,reopen_change_order=order_id)
        return {"revision":revision,"items":p["changeOrders"],"nextChangeOrder":p.get("nextChangeOrder",1)}

    @router.delete("/{pid}/change-orders/{order_id}")
    def delete_order(pid:str,order_id:str,request:Request,revision:int=Query(ge=0),confirmApproved:bool=False):
        state = workspace(request,revision)
        p = project(state,pid)
        order = find_record(p.get("changeOrders",[]),order_id,"Change order")
        data = state["data"]
        if any(str(x.get("changeOrderId"))==order_id for x in data.get("invoices",[])+data.get("archivedInvoices",[])):
            raise HTTPException(409,"Change order has invoice history")
        status = order.get("status")
        if status=="Approved" and not confirmApproved:
            raise HTTPException(409,"Approved deletion requires confirmation")
        if status not in ("Approved","Draft","Sent","Declined"):
            raise HTTPException(409,"Change order is locked")
        p["nextChangeOrder"]=next_change_number(p)
        p["changeOrders"].remove(order)
        if status=="Approved":
            data.setdefault("changeOrderHistory",[]).append(dict(projectId=p["id"],clientId=p["clientId"],order=order.copy()))
            saved = save_workspace(store,auth,request.state.identity,revision,data,delete_approved_change_order=order_id)
            return {"revision":saved,"items":p["changeOrders"],"nextChangeOrder":p.get("nextChangeOrder",1)}
        return save_order(request,state,p)

    @router.get("")
    def list_projects(request: Request, includeFinancials:bool=False):
        state = workspace(request)
        data = state["data"] or {}
        items = []
        for project_row in data.get("projects",[]):
            item = summary(project_row,PROJECT_FIELDS)
            if includeFinancials:
                try:
                    totals = project_finances(data,project_row)
                    item["financials"] = {key:totals[key] for key in ("budgetCents","outstandingContractCents")}
                except (KeyError,TypeError,ValueError):
                    item["financials"] = None
            items.append(item)
        return {"revision":state["revision"],"items":items}

    @router.get("/{pid}")
    def get_project(pid:str, request:Request):
        state = workspace(request)
        return {"revision":state["revision"],"item":summary(project(state,pid),PROJECT_FIELDS)}

    @router.get("/{pid}/financial-summary")
    def financial_summary(pid:str, request:Request):
        state = (read_finances(request.state.identity["company_id"]) if read_finances else workspace(request))
        record = project(state,pid)
        try:
            return {"revision":state["revision"], **project_finances(state["data"],record)}
        except (KeyError,TypeError,ValueError):
            raise HTTPException(422,"Invalid historical project finances") from None

    @router.put("/{pid}")
    def put_project(pid:str, body:ProjectDetails, request:Request):
        state = workspace(request,body.revision)
        client = contact_record(state["data"],body.clientId)
        try:
            if any(date.fromisoformat(day).isoformat()!=day for day in (body.start,body.end,body.completedDate) if day):
                raise ValueError
            if body.start and body.end and body.start>body.end:
                raise ValueError
        except ValueError:
            raise HTTPException(422,"Invalid project dates") from None
        rows = state["data"].setdefault("projects",[])
        fields = body.model_dump(exclude={"revision"})
        fields["clientId"] = client["id"]
        if body.completedDate is None:
            fields.pop("completedDate",None)
        elif body.completedDate and body.status != "Completed":
            raise HTTPException(422,"Completion date requires completed status")
        existing = [p for p in rows if str(p.get("id"))==pid]
        if existing and existing[0].get("clientId")!=client["id"]:
            raise HTTPException(409,"Project belongs to another client")
        if not existing:
            numbers = [int(m[1]) for row in rows if (m:=re.fullmatch(r"PR-([0-9]+)",str(row.get("number",""))))]
            n = max(max(numbers,default=0)+1,int(state["data"].get("nextProjectNumber",1)))
            fields["number"] = f"PR-{n:04d}"
            state["data"]["nextProjectNumber"] = n+1
        item = upsert(rows,pid,fields,"Project")
        return {"revision":save(request,state),"item":summary(item,PROJECT_FIELDS)}

    @router.delete("/{pid}")
    def delete_project(pid: str, revision: int, request: Request):
        state = workspace(request, revision)
        row = project(state, pid)
        data = state["data"]
        documents = [d for key in ("estimates", "invoices", "contracts") for d in data.get(key, [])]
        expenses = [e for client in data["clients"] for e in client.get("expenses", [])]
        if (row.get("changeOrders") or row.get("calendarEvents") or row.get("internalNotes")
                or any(str(d.get("projectId")) == pid for d in documents + expenses)):
            raise HTTPException(409, "Project has linked records")
        with closing(store.connect()) as conn:
            if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='cm_project_files'").fetchone() and conn.execute(
                "SELECT 1 FROM cm_project_files WHERE company_id=? AND project_id=? LIMIT 1",(request.state.identity["company_id"],pid)).fetchone():
                raise HTTPException(409,"Project has linked files")
        data["projects"].remove(row)
        return {"revision": save(request, state)}

    @router.put("/{pid}/assignments/{kind}/{rid}")
    def move_record(pid: str, kind: Literal["expense","estimate","invoice","contract"],
                    rid: str, body: ProjectAssignment, request: Request):
        state = workspace(request, body.revision)
        data = state["data"]
        owner = project(state, pid)["clientId"]
        target = project(state, body.projectId) if body.projectId else None
        if target and target["clientId"] != owner:
            raise HTTPException(422, "Project belongs to a different client")
        if kind == "expense":
            customer = contact_record(data, str(owner))
            row = find_record(customer.get("expenses", []), rid, "Expense")
        else:
            row = find_record(data.get(kind+"s", []), rid, kind)
            source = None
            if row.get("estimateId"):
                matches = [e for e in data["estimates"] if str(e.get("id")) == str(row["estimateId"])]
                if matches:
                    source = find_record(matches, str(row["estimateId"]), "Estimate")
            if estimate_client(data["clients"], row if row.get("clientId") or not source else source)["id"] != owner:
                raise HTTPException(422, "Document belongs to a different client")
            if row.get("status") == "Signed" or row.get("changeOrderId"):
                raise HTTPException(409, "Project is fixed by the source document")
            if source:
                # An unassigned invoice can attach its entire estimate group. Never
                # override a source already assigned to a project via an invoice.
                if kind != "invoice" or not target or source.get("projectId"):
                    raise HTTPException(409, "Project is fixed by the source document")
                if estimate_client(data["clients"], source)["id"] != owner:
                    raise HTTPException(422, "Estimate belongs to a different client")
                row = source
            if kind == "estimate" or source:
                # A source assignment changes the effective project of its dependent
                # documents. Do not silently pull them out of another project.
                for key in ("invoices", "contracts", "archivedInvoices"):
                    for linked in data.get(key, []):
                        if str(linked.get("estimateId") or "") != str(row["id"]):
                            continue
                        if linked.get("clientId") and linked["clientId"] != owner:
                            raise HTTPException(422, "Linked document belongs to a different client")
                        if linked.get("projectId") and (not target or linked["projectId"] != target["id"]):
                            raise HTTPException(409, "Linked document belongs to another project")
        row["projectId"] = target["id"] if target else ""
        return {"revision": save(request, state)}

    @router.put("/{pid}/notes/{nid}")
    def put_note(pid:str,nid:str,body:NoteDetails,request:Request):
        state = workspace(request,body.revision)
        rows = project(state,pid).setdefault("internalNotes",[])
        if not body.text.strip():
            raise HTTPException(422,"Note text required")
        now=datetime.now(timezone.utc).isoformat()
        item=upsert(rows,nid,body.model_dump(exclude={"revision"}),"Note")
        item.setdefault("created",now)
        item["updated"]=now
        return {"revision":save(request,state),"item":item}

    @router.delete("/{pid}/notes/{nid}")
    def delete_note(pid:str,nid:str,revision:int,request:Request):
        state=workspace(request,revision)
        rows=project(state,pid).get("internalNotes",[])
        rows.remove(find_record(rows,nid,"Note"))
        return {"revision":save(request,state)}

    @router.get("/{pid}/activity")
    def list_activity(pid:str,request:Request,limit:int=Query(default=100,ge=1,le=200),before:int|None=None):
        state=workspace(request)
        project(state,pid)
        from .project_activity import init_activity
        with closing(store.connect()) as conn,conn:
            init_activity(conn)
            rows=conn.execute("""SELECT sequence,created,kind,details FROM cm_project_activity
                               WHERE company_id=? AND project_id=? AND (? IS NULL OR sequence<?)
                               ORDER BY sequence DESC LIMIT ?""",
                              (request.state.identity["company_id"],pid,before,before,limit)).fetchall()
        return {"items":[dict(id=r[0],created=r[1],kind=r[2],**json.loads(r[3])) for r in rows]}

    @router.get("/{pid}/tasks")
    def list_tasks(pid:str, request:Request):
        state = workspace(request)
        rows = project(state,pid).get("tasks",[])
        return {"revision":state["revision"],"items":[summary(row,TASK_FIELDS) for row in rows]}

    @router.put("/{pid}/tasks/{tid}")
    def put_task(pid:str, tid:str, body:TaskDetails, request:Request):
        state = workspace(request,body.revision)
        rows = project(state,pid).setdefault("tasks",[])
        fields = body.model_dump(exclude_unset=True,exclude={"revision","status","done"})
        old = next((row for row in rows if str(row.get("id"))==tid),{})
        status = body.status
        if status is None:
            status = ("Completed" if body.done else "To Do") if "done" in body.model_fields_set else (old.get("status") or ("Completed" if old.get("done") else "To Do"))
        start,end = fields.get("start",old.get("start","")),fields.get("end",old.get("end",""))
        for day in (start,end):
            if day:
                check_day(day)
        if start and end and end<start:
            raise HTTPException(422,"Invalid task dates")
        fields.update(status=status,done=status=="Completed",
                      completedDate=(old.get("completedDate") or date.today().isoformat()) if status=="Completed" else "")
        item = upsert(rows,tid,fields,"Task")
        return {"revision":save(request,state),"item":summary(item,TASK_FIELDS)}

    @router.post("/{pid}/tasks/{tid}/move")
    def move_task(pid:str,tid:str,body:TaskMove,request:Request):
        state = workspace(request,body.revision)
        rows = project(state,pid).get("tasks",[])
        index = rows.index(find_record(rows,tid,"Task"))
        target = index + (-1 if body.direction=="up" else 1)
        if 0<=target<len(rows):
            rows[index],rows[target] = rows[target],rows[index]
        return {"revision":save(request,state)}

    @router.delete("/{pid}/tasks/{tid}")
    def delete_task(pid:str, tid:str, revision:int, request:Request):
        state = workspace(request,revision)
        rows = project(state,pid).get("tasks",[])
        rows.remove(find_record(rows,tid,"Task"))
        return {"revision":save(request,state)}

    return router
