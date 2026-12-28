"""First PostgreSQL migration rehearsal, using only disposable SQLite and PostgreSQL databases.

Run python -m tools.rehearse_postgres /path/to/postgresql/bin with pg8000 installed.
The cluster accepts Unix socket connections in a private temporary directory.
"""
import argparse
from contextlib import closing
import json
from pathlib import Path
import secrets
import sqlite3
from copy import deepcopy
from fastapi.testclient import TestClient
from backend.main import create_app
from tools import postgres_projects as projects
import subprocess
import tempfile

from backend.materials import material_rows
from backend.storage import Store
from backend.team import TeamAuth
from tools.postgres_documents import create_tables, import_documents


def fixture(store, auth):
    owner = {"company_id": "legacy", "id": "owner", "role": "owner"}
    other = auth.create_company(owner, {"name": "Synthetic second company"})
    for cid, amount in [("legacy", "0.10"), (other, "100.01")]:
        data = dict(clients=[dict(id="shared", name="Synthetic", expenses=[dict(id="receipt", amount=amount, projectId="site"), dict(id="loose", amount="0.02")])],
                    projects=[dict(id="site", clientId="shared", tasks=[dict(id="task",name="Visit",done=False)],
                                   changeOrders=[dict(id="extra",status="Approved",description="Paint",amountCents=501)],
                                   calendarEvents=[dict(id="119f6d85-29a8-4aa2-a38a-db03a955ba19",title="Visit",
                                                        address="",start=1793514600,end=1793518200)]),
                              dict(id="empty",clientId="shared")], prices=[],
                    calendarEvents=[dict(id="97920155-a85c-480d-9702-9401488d51a9",title="Estimate",address="",
                                         start=1793614600,end=1793618200)],
                    estimates=[dict(id="est", clientId="shared", projectId="site", items=[dict(name="Labor", qty=1, rate=120)])],
                    contracts=[dict(id="contract", clientId="shared", estimateId="est", status="Signed", amount=120,
                                    companySnapshot=dict(name=cid))],
                    invoices=[dict(id="old",estimateId="est",status="Paid",items=[dict(qty=1,rate="1.00")]),
                              dict(id="invoice", estimateId="est", schema=2, status="Sent",
                                   amount=120, payments=[dict(date="2026-12-01", amount=amount, method="Cash"),
                                                        dict(date="2026-12-02", amount="0.01", method="Cash")])])
        auth.save_state(store, owner | {"company_id": cid}, 0, data)
    return ["legacy", other]


def import_company(cursor, cid, state):
    revision, data = state["revision"], state["data"]
    cursor.execute("INSERT INTO workspace VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                   (cid, revision, json.dumps(data), json.dumps(projects.header(data, ("clients","projects","calendarEvents","estimates","contracts","invoices")))))
    cursor.execute("SELECT revision,payload FROM workspace WHERE company_id=%s", (cid,))
    if tuple(cursor.fetchone()) != (revision, data):
        raise ValueError("Previously imported workspace differs")
    projects.import_projects(cursor, cid, data)
    import_documents(cursor, cid, data)
    if projects.read_state(cursor, cid) != state:
        raise ValueError("Reconstructed PostgreSQL workspace differs")
    rows = []
    for _, _, row in material_rows(cid, data):
        _, eid, customer, project, category, cents, raw = row
        rows.append((eid, customer, project, category, cents, json.loads(raw)))

    cursor.execute("""SELECT expense_id,customer,project,category,amount_cents,payload
                      FROM expense WHERE company_id=%s ORDER BY expense_id""", (cid,))
    if [tuple(row) for row in cursor.fetchall()] != sorted(rows):
        raise ValueError("Previously imported expenses differ")
    cursor.execute("SELECT COALESCE(SUM(amount_cents),0) FROM expense WHERE company_id=%s", (cid,))
    return int(cursor.fetchone()[0])


def check_api(store, companies, credentials, reader=None):
    app = create_app(store, read_finances=reader)
    reports = {}
    with TestClient(app, base_url="http://127.0.0.1:8765", headers={"X-FoxFix":"local"}) as client:
        client.post("/api/v1/auth/login",json=credentials).raise_for_status()
        previous = "legacy"
        for cid, cost in zip(companies, (10,10001)):
            if cid != previous:
                client.post("/api/v1/companies/switch",headers={"X-Company-Id":previous},json={"id":cid}).raise_for_status()
            previous = cid
            for pid in ("empty","site"):
                result = client.get(f"/api/v1/projects/{pid}/financial-summary", headers={"X-Company-Id":cid})
                result.raise_for_status()
                report = result.json()
                expected = dict(revision=1,budgetCents=12501,receivedCents=cost+101,billedCents=12100,
                                outstandingContractCents=12400-cost,unpaidInvoiceCents=11999-cost,
                                unbilledCents=401,actualCostCents=cost,cashResultCents=101,contractConflict=False)
                if pid == "empty":
                    expected.update({key:0 for key in expected if key.endswith("Cents")})
                if report != expected:
                    raise RuntimeError(f"Unexpected {pid} report: {report}")
                reports[cid,pid] = report
    return reports


def rehearse(bindir, root):
    import pg8000.dbapi as pg

    store = Store(root / "sqlite" / "synthetic.db")
    auth = TeamAuth(store.path)
    credentials = dict(email="rehearsal@example.test",password=secrets.token_urlsafe(24))
    auth.register(dict(**credentials,name="Owner",company="Synthetic",language="en"))
    companies = fixture(store, auth)
    source = {cid:auth.read_state(store, cid) for cid in companies}
    reports = check_api(store, companies, credentials)
    backup = root / "rollback.db"
    with closing(store.connect()) as src, closing(sqlite3.connect(backup)) as dst:
        src.backup(dst)
    cluster = root / "pgdata"
    subprocess.run([bindir/"initdb", "-D", cluster, "-U", "rehearsal", "-A", "trust",
                    "--no-locale", "-E", "UTF8"], check=True, stdout=subprocess.DEVNULL)
    control = [bindir/"pg_ctl", "-D", cluster, "-w"]
    subprocess.run([*control, "-l", root/"pg.log", "-o",
                    f"-c listen_addresses='' -k {root} -p 5432", "start"], check=True)
    try:
        with closing(pg.connect(user="rehearsal", database="postgres",
                                unix_sock=str(root/".s.PGSQL.5432"))) as conn:
            cur = conn.cursor()
            cur.execute("""CREATE TABLE workspace(company_id text PRIMARY KEY,
                        revision bigint NOT NULL, payload jsonb NOT NULL, header jsonb NOT NULL)""")
            projects.create_tables(cur)
            create_tables(cur)
            cur.execute("CREATE TABLE migration_version(version integer PRIMARY KEY)")
            cur.execute("INSERT INTO migration_version VALUES (1)")
            conn.commit()
            import_company(cur, companies[0], source[companies[0]])
            conn.rollback()
            cur.execute("SELECT count(*) FROM workspace")
            if cur.fetchone()[0] != 0:
                raise RuntimeError("Interrupted import left committed rows")
            for _ in range(2):
                totals = [import_company(cur, cid, source[cid]) for cid in companies]
                if totals != [12, 10003]:
                    raise RuntimeError(f"Unexpected cent totals {totals}")
                conn.commit()
            cur.execute("""UPDATE document_entry SET payment_cents=payment_cents+1
                           WHERE company_id=%s AND collection='payments' AND position=0""", (companies[0],))
            try:
                import_documents(cur, companies[0], source[companies[0]]["data"])
            except ValueError as error:
                if str(error) != "Document entry position or receipt amount differs":
                    raise
            else:
                raise RuntimeError("Changed receipt passed reconciliation")
            conn.rollback()
            for cid in companies:
                import_documents(cur, cid, source[cid]["data"])
            def pg_read(cid):
                with closing(pg.connect(user="rehearsal", database="postgres",
                                        unix_sock=str(root/".s.PGSQL.5432"))) as reader:
                    return projects.read_state(reader.cursor(), cid)
            conn.commit()
            if check_api(store, companies, credentials, pg_read) != reports:
                raise RuntimeError("PostgreSQL and SQLite reports differ")
            print("Document order, signed snapshots, line items and receipt cents verified after rollback.")
            print("PostgreSQL preserved both workspace revisions, snapshots, IDs and expense totals (12 and 10003 cents).")
    finally:
        subprocess.run([*control, "-m", "fast", "stop"], check=True)
    if {cid:auth.read_state(store, cid) for cid in companies} != source:
        raise RuntimeError("SQLite source changed during rehearsal")
    restored = Store(backup)
    restored_auth = TeamAuth(backup)
    if check_api(restored, companies, credentials) != reports:
        raise RuntimeError("Restored SQLite API differs")
    for cid in companies:
        if restored_auth.read_state(restored, cid) != source[cid]:
            raise RuntimeError("Restored SQLite workspace differs")
    updated = deepcopy(source["legacy"]["data"])
    updated["projects"][0]["tasks"][0]["done"] = True
    restored_auth.save_state(restored, {"company_id":"legacy","id":"owner","role":"owner"}, 1, updated)
    if restored_auth.read_state(restored,"legacy") != {"revision":2,"data":updated}:
        raise RuntimeError("Post-rollback SQLite write failed")
    print("Both company reports and both empty projects matched on SQLite, PostgreSQL and restored SQLite.")
    print("Interrupted transaction rolled back, repeat import verified, SQLite source reopened.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bindir", type=Path)
    with tempfile.TemporaryDirectory(prefix="cm-pg-", dir="/tmp") as tmp:
        rehearse(parser.parse_args().bindir.resolve(), Path(tmp))
