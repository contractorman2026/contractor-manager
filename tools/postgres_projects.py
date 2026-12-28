"""Relational project data for the local cutover rehearsal."""
import json

from backend.materials import material_rows
from tools.postgres_documents import read_documents


def create_tables(cur):
    cur.execute("""CREATE TABLE customer(company_id text REFERENCES workspace, id text, pos int NOT NULL,
        header jsonb NOT NULL, PRIMARY KEY(company_id,id), UNIQUE(company_id,pos))""")
    cur.execute("""CREATE TABLE project(company_id text, id text, customer_id text NOT NULL, pos int NOT NULL,
        header jsonb NOT NULL, PRIMARY KEY(company_id,id), UNIQUE(company_id,pos), UNIQUE(company_id,id,customer_id),
        FOREIGN KEY(company_id,customer_id) REFERENCES customer)""")
    cur.execute("""CREATE TABLE project_entry(company_id text REFERENCES workspace, project_id text, kind text NOT NULL,
        id text NOT NULL, pos int NOT NULL, payload jsonb NOT NULL, FOREIGN KEY(company_id,project_id) REFERENCES project,
        UNIQUE NULLS NOT DISTINCT(company_id,project_id,kind,id),
        UNIQUE NULLS NOT DISTINCT(company_id,project_id,kind,pos))""")
    cur.execute("""CREATE TABLE expense(company_id text, expense_id text, customer text NOT NULL, project text,
        category text NOT NULL, amount_cents bigint NOT NULL CHECK(amount_cents>0), payload jsonb NOT NULL, pos int NOT NULL,
        PRIMARY KEY(company_id,expense_id), UNIQUE(company_id,customer,pos),
        FOREIGN KEY(company_id,customer) REFERENCES customer,
        FOREIGN KEY(company_id,project,customer) REFERENCES project(company_id,id,customer_id))""")


def header(record, children):
    return {k: [] if k in children else v for k, v in record.items()}


def import_projects(cur, cid, data):
    for pos, row in enumerate(data["clients"]):
        cur.execute("INSERT INTO customer VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                    (cid, str(row["id"]), pos, json.dumps(header(row, ["expenses"]))))
    children = ("calendarEvents", "changeOrders", "tasks")
    for pos, row in enumerate(data.get("projects", [])):
        cur.execute("INSERT INTO project VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                    (cid, str(row["id"]), str(row["clientId"]), pos, json.dumps(header(row, children))))
    for parent, record in [(None, data)] + [(str(p["id"]), p) for p in data.get("projects", [])]:
        for kind in children if parent is not None else ("calendarEvents",):
            for pos, item in enumerate(record.get(kind, [])):
                cur.execute("INSERT INTO project_entry VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                            (cid, parent, kind, str(item["id"]), pos, json.dumps(item)))
    for _, pos, row in material_rows(cid, data):
        cur.execute("INSERT INTO expense VALUES (%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING", (*row, pos))


def read_state(cur, cid):
    cur.execute("SELECT revision,header FROM workspace WHERE company_id=%s", (cid,))
    revision, data = cur.fetchone()
    cur.execute("SELECT header FROM customer WHERE company_id=%s ORDER BY pos", (cid,))
    clients = {}
    for (row,) in cur.fetchall():
        data["clients"].append(row)
        clients[str(row["id"])] = row
    cur.execute("SELECT customer,payload FROM expense WHERE company_id=%s ORDER BY customer,pos", (cid,))
    for customer, row in cur.fetchall():
        clients[customer]["expenses"].append(row)
    cur.execute("SELECT header FROM project WHERE company_id=%s ORDER BY pos", (cid,))
    projects = {}
    for (row,) in cur.fetchall():
        data["projects"].append(row)
        projects[str(row["id"])] = row
    cur.execute("SELECT project_id,kind,payload FROM project_entry WHERE company_id=%s ORDER BY pos", (cid,))
    for parent, kind, row in cur.fetchall():
        (data if parent is None else projects[parent])[kind].append(row)
    for kind, rows in read_documents(cur, cid).items():
        if rows or kind in data:
            data[kind] = rows
    return {"revision": revision, "data": data}
