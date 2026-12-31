"""Append-only project activity for successful workspace transactions.

The log is separate from the editable workspace JSON. A failed transaction
rolls back both the workspace and its activity records.
"""
from datetime import datetime, timezone
import json

from .billing import estimate_cents
from .history import cents
from .payments_api import payment_summary
from .project_finances import project_finances


def init_activity(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS cm_project_activity (
        sequence INTEGER PRIMARY KEY AUTOINCREMENT,
        company_id TEXT NOT NULL, project_id TEXT NOT NULL,
        created TEXT NOT NULL, kind TEXT NOT NULL, details TEXT NOT NULL)""")
    conn.execute("""CREATE INDEX IF NOT EXISTS cm_project_activity_scope
        ON cm_project_activity(company_id,project_id,sequence)""")


def append_activity(conn, company, pid, kind, **details):
    init_activity(conn)
    conn.execute("INSERT INTO cm_project_activity(company_id,project_id,created,kind,details) VALUES(?,?,?,?,?)",
                 (company,str(pid),datetime.now(timezone.utc).isoformat(),kind,
                  json.dumps(details,ensure_ascii=False,allow_nan=False)))


def rows_by_id(rows):
    return {str(row.get("id")):row for row in rows if row.get("id") is not None}


def effective_project(data, row):
    if row.get("estimateId"):
        source = next((e for e in data.get("estimates",[]) if e.get("id")==row["estimateId"]),None)
        if source and source.get("projectId"):
            return str(source["projectId"])
    return str(row.get("projectId") or "")


def amount(kind, row):
    try:
        if kind=="estimate":
            return estimate_cents(row)
        if kind=="invoice":
            return payment_summary(row)["invoiceCents"]
        if kind=="change order":
            return row["amountCents"]
        if kind in ("contract","expense","payment"):
            return cents(row["amount"])
    except (KeyError,ValueError,TypeError,ArithmeticError):
        pass
    return None


def comparable(row):
    # Ignore receipt-only changes on invoices: payments are logged separately.
    return {k:v for k,v in row.items() if k!="payments"}


def records(data,p):
    pid,cid = str(p["id"]),p.get("clientId")
    collections = {}
    for key,kind in [("estimates","estimate"),("contracts","contract"),("invoices","invoice")]:
        collections[kind] = rows_by_id([r for r in data.get(key,[]) if effective_project(data,r)==pid])
    collections["expense"] = rows_by_id([r for c in data.get("clients",[]) if c.get("id")==cid
                                         for r in c.get("expenses",[]) if r.get("projectId")==p["id"]])
    for key,kind in [("changeOrders","change order"),("tasks","task"),("internalNotes","note"),("calendarEvents","appointment")]:
        collections[kind] = rows_by_id(p.get(key,[]))
    collections["payment"] = {f"{iid}:{key}":row for iid,inv in collections["invoice"].items()
                              for key,row in rows_by_id(inv.get("payments",[])).items()}
    return collections


def record_workspace_activity(conn, company, previous, current):
    init_activity(conn)
    before,after = rows_by_id(previous.get("projects",[])),rows_by_id(current.get("projects",[]))
    for pid,p in after.items():
        old=before.get(pid)
        def log(kind,**details):
            append_activity(conn,company,pid,kind,**details)
        if old is None:
            log("Project created")
            old={"id":p["id"],"clientId":p.get("clientId")}
        else:
            for key,label in (("status","Project status changed"),("start","Start date changed"),("end","End date changed"),("completedDate","Completion date changed")):
                if old.get(key,"")!=p.get(key,""):
                    log(label,before=old.get(key,""),after=p.get(key,""))
            try:
                previous_budget=project_finances(previous,old)["budgetCents"]
                current_budget=project_finances(current,p)["budgetCents"]
            except (KeyError,ValueError,TypeError,ArithmeticError):
                pass
            else:
                if previous_budget!=current_budget:
                    log("Project budget changed",beforeCents=previous_budget,afterCents=current_budget)
        a,b=records(previous,old),records(current,p)
        for kind,rows in b.items():
            for rid in sorted(a[kind].keys()|rows.keys()):
                previous_row,new_row=a[kind].get(rid),rows.get(rid)
                if previous_row is not None and new_row is not None and comparable(previous_row)==comparable(new_row):
                    continue
                action="added" if previous_row is None else "removed" if new_row is None else "changed"
                row=new_row or previous_row
                details=dict(recordType=kind,action=action,label=str(row.get("number") or row.get("name") or row.get("title") or row.get("description") or rid)[:300])
                if previous_row:
                    details.update(beforeCents=amount(kind,previous_row),beforeStatus=previous_row.get("status"))
                if new_row:
                    details.update(afterCents=amount(kind,new_row),afterStatus=new_row.get("status"))
                if kind=="payment" and new_row and new_row.get("voidedAt"):
                    details["afterStatus"]="Void"
                log("Record changed",**details)
