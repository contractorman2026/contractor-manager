"""Local company boundaries. Only owners can use the legacy full-state API."""
import json, secrets, time, re, sqlite3
from contextlib import closing
from .materials import load_materials
from .auth import Auth, PH, LANGS
from .storage import validate, encode, Conflict
from fastapi.responses import JSONResponse
ROLES={'manager','estimator','worker'}
class TeamAuth(Auth):
    def __init__(self,path,*,local_calendar_owner_id=None):
        super().__init__(path)
        self.identities={}
        with closing(self.connect()) as c,c:
            c.executescript('''CREATE TABLE IF NOT EXISTS cm_companies (id TEXT PRIMARY KEY,name TEXT NOT NULL,revision INTEGER NOT NULL DEFAULT 0,data TEXT);
            CREATE TABLE IF NOT EXISTS cm_staff (id TEXT PRIMARY KEY,company_id TEXT NOT NULL,email TEXT UNIQUE NOT NULL,name TEXT NOT NULL,password TEXT NOT NULL,role TEXT NOT NULL,language TEXT NOT NULL,active INTEGER NOT NULL DEFAULT 1,projects TEXT NOT NULL DEFAULT '[]');
            CREATE TABLE IF NOT EXISTS cm_modules (company_id TEXT PRIMARY KEY, team_enabled INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS cm_audit (id INTEGER PRIMARY KEY, company_id TEXT NOT NULL,actor TEXT NOT NULL,action TEXT NOT NULL,created TEXT DEFAULT CURRENT_TIMESTAMP);''')
            # Before memberships existed, every local workspace belonged to the one local owner.
            c.execute("BEGIN IMMEDIATE")
            if local_calendar_owner_id is not None:
                if not c.execute("SELECT 1 FROM fx_owner WHERE id=?", (local_calendar_owner_id,)).fetchone():
                    raise ValueError("Unknown local calendar owner")
                c.execute("INSERT OR REPLACE INTO cm_local_calendar_owner VALUES(1,?)", (local_calendar_owner_id,))
            if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='cm_owner_memberships'").fetchone():
                c.execute("""CREATE TABLE cm_owner_memberships (
                    owner_id TEXT NOT NULL, company_id TEXT NOT NULL, PRIMARY KEY(owner_id,company_id))""")
                c.execute("INSERT INTO cm_owner_memberships VALUES('owner','legacy')")
                c.execute("INSERT INTO cm_owner_memberships SELECT 'owner',id FROM cm_companies")

    def owns_company(self, owner_id, cid):
        with closing(self.connect()) as c:
            return c.execute("SELECT 1 FROM cm_owner_memberships WHERE owner_id=? AND company_id=?",
                             (owner_id, cid)).fetchone() is not None

    def identity(self,r):
        token=r.cookies.get('fx_session','')
        if not super().valid(r):return None
        with self.lock: ident=self.identities.get(token)
        if not ident:return None
        if ident['role']!='owner':
            with closing(self.connect()) as c:
                row=c.execute('SELECT role,active,projects,language FROM cm_staff WHERE id=? AND company_id=?',(ident['id'],ident['company_id'])).fetchone()
            if not row or not row[1] or not self.team_enabled(ident['company_id']):return None
            return {**ident,'role':row[0],'projects':json.loads(row[2]),'language':row[3]}
        with closing(self.connect()) as c:
            valid = c.execute("""SELECT 1 FROM cm_owner_memberships m JOIN cm_session_epochs e
                ON e.account_id=m.owner_id WHERE m.owner_id=? AND m.company_id=? AND e.epoch=?""",
                (ident["id"],ident["company_id"],ident["epoch"])).fetchone()
        return ident.copy() if valid else None
    def valid(self,r):return self.identity(r) is not None
    def issue_for(self,r,ident,key=None):
        response=super().issue(r,key)
        token=response.headers['set-cookie'].split('fx_session=',1)[1].split(';',1)[0]
        with self.lock:
            self.identities={k:v for k,v in self.identities.items() if k in self.sessions};self.identities[token]=ident
        return response
    def login_identity(self,b):
        email=str(b.get("email","")).strip().lower()
        with self.lock:
            now=time.monotonic();self.fail=[x for x in self.fail if now-x<60]
            if len(self.fail)>=5:return None
            self.fail.append(now)
        with closing(self.connect()) as c:
            c.execute("BEGIN")
            owner=c.execute("SELECT id,password FROM fx_owner WHERE email=?", (email,)).fetchone()
            if owner:
                account=self.account_key(owner[0])
                epoch,=c.execute("SELECT epoch FROM cm_session_epochs WHERE account_id=?", (account,)).fetchone()
                if not self.check(owner[1],b.get("password")):
                    return None
                ids=self.company_ids(account)
                with self.lock:self.fail=[]
                return {"id":account,"role":"owner","company_id":ids[0],"epoch":epoch} if ids else None
        with closing(self.connect()) as c:r=c.execute('SELECT id,company_id,password,role,active FROM cm_staff WHERE email=?',(email,)).fetchone()
        if not r or not r[4] or not self.team_enabled(r[1]) or not self.check(r[2],b.get('password')):return None
        with self.lock:self.fail=[]
        return dict(id=r[0],company_id=r[1],role=r[3])
    def company_name(self,cid):
        if cid=='legacy':
            with closing(self.connect()) as c:r=c.execute('SELECT data FROM state WHERE id=1').fetchone()
            return ((json.loads(r[0]).get('company') or {}).get('name') if r else None) or self.owner()[4]
        with closing(self.connect()) as c:r=c.execute('SELECT name,data FROM cm_companies WHERE id=?',(cid,)).fetchone()
        if not r:raise ValueError('Unknown company')
        return ((json.loads(r[1]).get('company') or {}).get('name') if r[1] else None) or r[0]
    def profile_for(self,r):
        i=self.identity(r)
        if not i:return None
        if i['role']=='owner':p=self.profile(i['id'])
        else:
            with closing(self.connect()) as c:row=c.execute('SELECT email,name,language FROM cm_staff WHERE id=?',(i['id'],)).fetchone()
            p=dict(zip(('email','name','language'),row))
        cloud = getattr(self, "icloud_calendar_access", False)
        return {**p,'company':self.company_name(i['company_id']),'companyId':i['company_id'],'role':i['role'],'teamEnabled':self.team_enabled(i['company_id']),
                'sharedMacCalendar':getattr(r.state,"mac_calendar",False),
                'mobileTest':getattr(self,"mobile_test_mode",False),
                'localCalendarAccess':(not getattr(self,"mobile_test_mode",False) or getattr(r.state,"on_calendar_mac",False)) and not getattr(self,"secure_session_cookie",False) and self.can_manage_local_calendar(i),
                'icloudCalendarAccess':cloud and i['role']=='owner'}
    def can_manage_local_calendar(self, identity):
        if not identity or identity["role"] != "owner":
            return False
        with closing(self.connect()) as connection:
            owner = connection.execute("SELECT owner_id FROM cm_local_calendar_owner WHERE slot=1").fetchone()
        return bool(owner and identity["id"] == self.account_key(owner[0]))
    def team_enabled(self,cid):
        with closing(self.connect()) as c:
            row=c.execute('SELECT team_enabled FROM cm_modules WHERE company_id=?',(cid,)).fetchone()
            return bool(row and row[0])
    def set_team_enabled(self,i,enabled):
        if i['role']!='owner' or type(enabled) is not bool:raise ValueError('Invalid module setting')
        cid=i['company_id']
        with closing(self.connect()) as c,c:
            c.execute('INSERT INTO cm_modules(company_id,team_enabled) VALUES(?,?) ON CONFLICT(company_id) DO UPDATE SET team_enabled=excluded.team_enabled',(cid,int(enabled)))
            self.audit(c,i,'team.enable' if enabled else 'team.disable')
        if not enabled:
            with self.lock:
                for token,v in list(self.identities.items()):
                    if v['company_id']==cid and v['role']!='owner':
                        self.sessions.pop(token,None);self.identities.pop(token,None)
        return {'teamEnabled':enabled}
    def audit(self,c,i,action):c.execute('INSERT INTO cm_audit(company_id,actor,action) VALUES(?,?,?)',(i['company_id'],i['id'],action))
    def company_ids(self, owner_id):
        with closing(self.connect()) as c:
            rows = c.execute("""SELECT m.company_id FROM cm_owner_memberships m
                LEFT JOIN cm_companies w ON w.id=m.company_id
                WHERE m.owner_id=? AND (m.company_id='legacy' OR w.id IS NOT NULL)
                ORDER BY m.company_id!='legacy',w.name,m.company_id""", (owner_id,))
            return [row[0] for row in rows]

    def list_companies(self, owner_id):
        return [{"id":cid,"name":self.company_name(cid)} for cid in self.company_ids(owner_id)]

    def create_company(self,i,b):
        name=str(b.get('name','')).strip()
        if not 1<=len(name)<=180:raise ValueError('Invalid name')
        cid=secrets.token_hex(16)
        with closing(self.connect()) as c,c:
            c.execute("BEGIN IMMEDIATE")
            if not c.execute("SELECT 1 FROM cm_owner_memberships WHERE owner_id=? AND company_id=?", (i["id"],i["company_id"])).fetchone():
                raise ValueError("Owner membership required")
            c.execute('INSERT INTO cm_companies(id,name) VALUES(?,?)',(cid,name))
            c.execute('INSERT INTO cm_owner_memberships VALUES(?,?)',(i['id'],cid))
            self.audit(c,i,'company.create')
        return cid
    def read_state(self,store,cid):
        if cid=='legacy':return store.read()
        with closing(self.connect()) as c, c:
            c.execute('BEGIN')
            row = c.execute('SELECT revision,data FROM cm_companies WHERE id=?',(cid,)).fetchone()
            if not row:raise ValueError('Unknown company')
            data = json.loads(row[1]) if row[1] else None
            if data is not None:
                load_materials(c, cid, row[0], data)
            return {'revision':row[0],'data':data}
    def save_state(self,store,i,rev,data,*,payment_void=None, reopen_change_order=None, delete_approved_change_order=None):
        with closing(self.connect()) as c,c:
            c.execute('BEGIN IMMEDIATE')
            return self.save_state_transaction(c,store,i,rev,data,payment_void=payment_void,reopen_change_order=reopen_change_order,delete_approved_change_order=delete_approved_change_order)

    def save_state_transaction(self,c,store,i,rev,data,*,payment_void=None, reopen_change_order=None, delete_approved_change_order=None):
        cid=i['company_id'];validate(data)
        if not c.execute("SELECT 1 FROM cm_owner_memberships WHERE owner_id=? AND company_id=?", (i["id"],cid)).fetchone():
            raise ValueError("Owner membership required")
        if type(rev) is not int:raise ValueError('Invalid revision')
        if cid == 'legacy':
            result = store.save_legacy(c, rev, data,payment_void=payment_void,reopen_change_order=reopen_change_order,delete_approved_change_order=delete_approved_change_order)
        else:
            row = c.execute('SELECT revision,data FROM cm_companies WHERE id=?',(cid,)).fetchone()
            if not row or row[0]!=rev:raise Conflict('Stale revision')
            data, result = store.prepare_save(c, cid, rev+1, row[1], data,payment_void=payment_void,reopen_change_order=reopen_change_order,delete_approved_change_order=delete_approved_change_order)
            c.execute('UPDATE cm_companies SET revision=?,data=? WHERE id=?',(rev+1,encode(data),cid))
        valid_projects = {str(project.get("id")) for project in data.get("projects", [])}
        for mid, raw in c.execute("SELECT id,projects FROM cm_staff WHERE company_id=?", (cid,)).fetchall():
            assigned = json.loads(raw)
            retained = [pid for pid in assigned if pid in valid_projects]
            if retained != assigned:
                c.execute("UPDATE cm_staff SET projects=? WHERE id=? AND company_id=?", (encode(retained),mid,cid))
        self.audit(c,i,'workspace.save')
        return result
    def team(self,i):
        with closing(self.connect()) as c:return [dict(zip(('id','email','name','role','language','active','projects'),[*r[:6],json.loads(r[6])])) for r in c.execute('SELECT id,email,name,role,language,active,projects FROM cm_staff WHERE company_id=? ORDER BY name',(i['company_id'],))]
    def add_member(self,i,b):
        email=str(b.get('email','')).strip().lower();name=str(b.get('name','')).strip();role=b.get('role');lang=b.get('language');password=b.get('password')
        if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email) or len(email)>254 or not 1<=len(name)<=120 or role not in ROLES or lang not in LANGS or not isinstance(password,str) or not 12<=len(password)<=128:raise ValueError('Invalid member')
        with closing(self.connect()) as c,c:
            c.execute('BEGIN IMMEDIATE')
            if c.execute('SELECT 1 FROM fx_owner WHERE email=?',(email,)).fetchone():raise ValueError('Invalid member')
            c.execute('INSERT INTO cm_staff(id,company_id,email,name,password,role,language) VALUES(?,?,?,?,?,?,?)',(secrets.token_hex(16),i['company_id'],email,name,PH.hash(password),role,lang));self.audit(c,i,'member.create')
    def current_project_ids(self, connection, cid):
        if cid == "legacy":
            row = connection.execute("SELECT data FROM state WHERE id=1").fetchone()
        else:
            row = connection.execute("SELECT data FROM cm_companies WHERE id=?", (cid,)).fetchone()
        data = json.loads(row[0]) if row and row[0] else {}
        return {str(project.get("id")) for project in data.get("projects", [])}

    def update_member(self,i,mid,b):
        role=b.get('role');active=b.get('active');projects=b.get('projects',[]);password=b.get('password','')
        if role not in ROLES or type(active) is not bool or not isinstance(projects,list) or any(not isinstance(x,str) for x in projects) or len(projects)>1000 or not isinstance(password,str) or (password and not 12<=len(password)<=128):raise ValueError('Invalid member')
        with closing(self.connect()) as c,c:
            c.execute("BEGIN IMMEDIATE")
            if not set(projects) <= self.current_project_ids(c, i["company_id"]):
                raise ValueError("Unknown project")
            res=c.execute('UPDATE cm_staff SET role=?,active=?,projects=? WHERE id=? AND company_id=?',(role,int(active),encode(projects),mid,i['company_id']))
            if not res.rowcount:raise ValueError('Unknown member')
            if password:c.execute('UPDATE cm_staff SET password=? WHERE id=?',(PH.hash(password),mid))
            self.audit(c,i,'member.update')
        with self.lock:
            for token,v in list(self.identities.items()):
                if v['id']==mid:self.sessions.pop(token,None)
    def assign_project(self,store,i,b):
        pid=b.get('projectId'); members=b.get('members')
        if not isinstance(pid,str) or not isinstance(members,list) or any(not isinstance(x,str) for x in members) or len(members)>1000:raise ValueError('Invalid assignment')
        selected=set(members)
        with closing(self.connect()) as c,c:
            c.execute('BEGIN IMMEDIATE')
            if pid not in self.current_project_ids(c, i["company_id"]):raise ValueError('Unknown project')
            rows=c.execute('SELECT id,projects FROM cm_staff WHERE company_id=?',(i['company_id'],)).fetchall()
            if not selected <= {row[0] for row in rows}:raise ValueError('Unknown employee')
            for mid,raw in rows:
                old=json.loads(raw); new=[x for x in old if x!=pid]
                if mid in selected:new.append(pid)
                if set(old)!=set(new):c.execute('UPDATE cm_staff SET projects=? WHERE id=? AND company_id=?',(encode(new),mid,i['company_id']))
            self.audit(c,i,'project.assign')
    def staff_view(self,store,i):
        d=self.read_state(store,i['company_id'])['data'] or {}; role=i['role']; projects=d.get('projects',[])
        if role=='worker':projects=[p for p in projects if str(p.get('id')) in i['projects']]
        def pick(x,keys):return {k:x[k] for k in keys if k in x}
        out={'projects':[pick(p,('id','name','title','address','status','startDate','endDate','start','end')) for p in projects]}
        for item,p in zip(out['projects'],projects):
            if isinstance(p.get('tasks'),list):item['tasks']=[pick(x,('id','name','done')) for x in p['tasks'] if isinstance(x,dict)]
        if role in ('manager','estimator'):
            out['clients']=[pick(x,('id','name','email','phone','address')) for x in d.get('clients',[])];out['estimates']=[pick(x,('id','number','title','project','status','clientId')) for x in d.get('estimates',[])]
        return out
