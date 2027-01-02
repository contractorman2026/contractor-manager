"""Versioned storage; legacy snapshot kept for rollback and interchange."""
import sqlite3, json, pathlib, os, datetime
from contextlib import closing
from copy import deepcopy
from .materials import load_materials, material_rows, migrated_revision, write_materials
from .calendar_sync import appointments
from .business_expenses import validate_overhead
from .history import validate_history
from .change_orders import validate_changes
COLLECTIONS=('clients','estimates','invoices','prices','contracts','projects')
REQUIRED=COLLECTIONS[:4]
def encode(data): return json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':'))
def validate(data):
    if not isinstance(data,dict) or any(not isinstance(data.get(k),list) for k in REQUIRED): raise ValueError('Invalid collections')
    for k in COLLECTIONS:
        if k in data and (not isinstance(data[k],list) or any(not isinstance(x,dict) for x in data[k])): raise ValueError('Invalid '+k)
    validate_overhead(data)
    appointments(data)
    validate_changes(data)
    encode(data)
class Conflict(Exception): pass
class Store:
    def __init__(self,path):
        self.path=pathlib.Path(path); self.path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.back=self.path.parent/'Backups'; self.back.mkdir(exist_ok=True,mode=0o700)
        with closing(self.connect()) as c:
            existing=c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='state'").fetchone()
            if existing and not c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='fx_meta'").fetchone(): self.snapshot(c,'before-v016-')
            with c:
                c.execute('CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL, data TEXT NOT NULL)')
                c.execute('CREATE TABLE IF NOT EXISTS fx_meta (id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL, extra TEXT NOT NULL, collections TEXT NOT NULL)')
                for k in COLLECTIONS:
                    c.execute(f'CREATE TABLE IF NOT EXISTS fx_{k} (position INTEGER PRIMARY KEY, record_id TEXT, client_id TEXT, project_id TEXT, payload TEXT NOT NULL)')
                    c.execute(f'CREATE INDEX IF NOT EXISTS fx_{k}_client ON fx_{k}(client_id)')
                    c.execute(f'CREATE INDEX IF NOT EXISTS fx_{k}_project ON fx_{k}(project_id)')
                self.sync_legacy(c)
    def connect(self): return sqlite3.connect(self.path,timeout=10)
    def snapshot(self,c,prefix=''):
        name=prefix+datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S_%f')+'.db'
        pending = self.back / (name + ".partial")
        try:
            with closing(sqlite3.connect(pending)) as dest:
                c.backup(dest)
            pending.replace(self.back / name)
        finally:
            pending.unlink(missing_ok=True)
        for f in sorted(self.back.glob('2*.db'))[:-30]: f.unlink()
    def prepare_save(self, connection, company_id, revision, previous_json, data, *, payment_void=None, reopen_change_order=None, delete_approved_change_order=None):
        previous = json.loads(previous_json) if previous_json else {}
        validate_history(previous, data, payment_void=payment_void,reopen_change_order=reopen_change_order,delete_approved_change_order=delete_approved_change_order)
        has_materials = any(c.get("expenses") for c in previous.get("clients", []))
        active = migrated_revision(connection, company_id) is not None
        rows = list(material_rows(company_id, data))
        migrate = bool(rows) or has_materials or active
        if previous_json or migrate:
            prefix = "before-materials-" if migrate and not active else ""
            with closing(self.connect()) as reader:
                self.snapshot(reader, prefix)
        result = {"revision": revision}
        if migrate:
            if any(not data["clients"][i]["expenses"][pos].get("id") for i, pos, _ in rows):
                data = deepcopy(data)
            assigned = write_materials(connection, company_id, revision, data, rows)
            if assigned:
                result["materialIds"] = assigned
        if connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='cm_expense_receipts'").fetchone():
            retained = {row[1] for _,_,row in rows} | {x["id"] for x in data.get("businessExpenses", [])}
            for (eid,) in connection.execute("SELECT expense_id FROM cm_expense_receipts WHERE company_id=?",(company_id,)).fetchall():
                if eid not in retained:
                    connection.execute("DELETE FROM cm_expense_receipts WHERE company_id=? AND expense_id=?",(company_id,eid))
        if connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='cm_project_files'").fetchone():
            remaining_projects={str(p.get("id")) for p in data.get("projects",[])}
            if any(pid not in remaining_projects for pid, in connection.execute(
                    "SELECT DISTINCT project_id FROM cm_project_files WHERE company_id=?",(company_id,))):
                raise ValueError("Project has linked files")
        from .project_activity import record_workspace_activity
        record_workspace_activity(connection,company_id,previous,data)
        return data, result

    def write_rows(self,c,rev,data):
        validate(data)
        for k in COLLECTIONS:
            c.execute(f'DELETE FROM fx_{k}')
            c.executemany(f'INSERT INTO fx_{k} VALUES (?,?,?,?,?)',[(i,str(x['id']) if x.get('id') is not None else None,str(x['clientId']) if x.get('clientId') is not None else None,str(x['projectId']) if x.get('projectId') is not None else None,encode(x)) for i,x in enumerate(data.get(k,[]))])
        c.execute('INSERT OR REPLACE INTO fx_meta VALUES(1,?,?,?)',(rev,encode({k:v for k,v in data.items() if k not in COLLECTIONS}),encode([k for k in COLLECTIONS if k in data])))
    def sync_legacy(self,c):
        row=c.execute('SELECT revision,data FROM state WHERE id=1').fetchone(); meta=c.execute('SELECT revision FROM fx_meta WHERE id=1').fetchone()
        if row and (not meta or meta[0]!=row[0]): self.write_rows(c,row[0],json.loads(row[1]))
        elif not row and meta: raise RuntimeError('Missing compatibility snapshot; restore a backup')
    def read(self):
        with closing(self.connect()) as c, c:
            c.execute('BEGIN IMMEDIATE'); self.sync_legacy(c)
            m=c.execute('SELECT revision,extra,collections FROM fx_meta WHERE id=1').fetchone()
            if not m:return {'revision':0,'data':None}
            data=json.loads(m[1]);
            for k in json.loads(m[2]):
                if k not in COLLECTIONS: raise ValueError('Invalid collection')
                data[k]=[json.loads(r[0]) for r in c.execute(f'SELECT payload FROM fx_{k} ORDER BY position')]
            load_materials(c, 'legacy', m[0], data)
            return {'revision':m[0],'data':data}
    def save_legacy(self, connection, revision, data, *, payment_void=None, reopen_change_order=None, delete_approved_change_order=None):
        self.sync_legacy(connection)
        row = connection.execute('SELECT revision,data FROM state WHERE id=1').fetchone()
        current = row[0] if row else 0
        if revision != current:
            raise Conflict('Another tab saved changes. Export backup and reload.')
        data, result = self.prepare_save(connection, 'legacy', current+1, row[1] if row else None, data, payment_void=payment_void,reopen_change_order=reopen_change_order,delete_approved_change_order=delete_approved_change_order)
        self.write_rows(connection, current+1, data)
        connection.execute('INSERT OR REPLACE INTO state VALUES(1,?,?)', (current+1, encode(data)))
        return result

    def save(self,revision,data):
        validate(data)
        if type(revision) is not int: raise ValueError('Invalid revision')
        with closing(self.connect()) as c, c:
            c.execute('BEGIN IMMEDIATE')
            return self.save_legacy(c, revision, data)
