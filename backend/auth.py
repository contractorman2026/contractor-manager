import sqlite3, secrets, time, threading, re
from contextlib import closing
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError
from fastapi.responses import JSONResponse
PH=PasswordHasher(time_cost=3,memory_cost=65536,parallelism=2)
LANGS={'en','es','ru'}
class Auth:
    def __init__(self,path):
        self.path=path; self.sessions={}; self.lock=threading.Lock(); self.fail=[]
        with closing(self.connect()) as c,c:
            c.execute("BEGIN IMMEDIATE")
            for table, definition in [
                ("fx_owner", "id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT NOT NULL UNIQUE, name TEXT NOT NULL, password TEXT NOT NULL, language TEXT NOT NULL, company TEXT NOT NULL"),
                ("fx_recovery", "id INTEGER PRIMARY KEY, hash TEXT NOT NULL")
            ]:
                old = c.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone()
                if old and "CHECK(ID=1)" in "".join(old[0].upper().split()):
                    c.execute(f"ALTER TABLE {table} RENAME TO {table}_single")
                    c.execute(f"CREATE TABLE {table} ({definition})")
                    c.execute(f"INSERT INTO {table} SELECT * FROM {table}_single")
                    c.execute(f"DROP TABLE {table}_single")
                else:
                    c.execute(f"CREATE TABLE IF NOT EXISTS {table} ({definition})")
            c.execute("CREATE TABLE IF NOT EXISTS cm_session_epochs(account_id TEXT PRIMARY KEY, epoch INTEGER NOT NULL)")
            c.execute("INSERT OR IGNORE INTO cm_session_epochs VALUES('owner',0)")
            if not c.execute("SELECT 1 FROM sqlite_master WHERE name='cm_local_calendar_owner' AND type='table'").fetchone():
                c.execute("CREATE TABLE cm_local_calendar_owner (slot INTEGER PRIMARY KEY CHECK(slot=1), owner_id INTEGER NOT NULL)")
                c.execute("INSERT INTO cm_local_calendar_owner SELECT 1,id FROM fx_owner WHERE id=1")
        self.recovery_fail=[]
    def throttle(self):
        with self.lock:
            now=time.monotonic(); self.recovery_fail=[x for x in self.recovery_fail if now-x<60]
            if len(self.recovery_fail)>=5:raise ValueError('Try again later')
            self.recovery_fail.append(now)
    def check(self,hashed,value):
        if not isinstance(value,str) or len(value)>128:return False
        try:return PH.verify(hashed,value)
        except (VerifyMismatchError,InvalidHashError):return False
    @staticmethod
    def account_key(number):
        return "owner" if number == 1 else f"owner:{number}"

    @staticmethod
    def account_number(key):
        return 1 if key == "owner" else int(key.removeprefix("owner:"))

    def new_key(self,c,number):
        key=secrets.token_urlsafe(32)
        c.execute('INSERT OR REPLACE INTO fx_recovery VALUES(?,?)',(number,PH.hash(key)))
        return key

    def security(self,b,action,account="owner"):
        self.throttle()
        with closing(self.connect()) as c,c:
            c.execute('BEGIN IMMEDIATE')
            if action == "reset":
                owner=c.execute("SELECT id,password FROM fx_owner WHERE email=?", (str(b.get("email","")).strip().lower(),)).fetchone()
            else:
                owner=c.execute("SELECT id,password FROM fx_owner WHERE id=?", (self.account_number(account),)).fetchone()
            if not owner:raise ValueError('Invalid credentials')
            number,hashed = owner
            if action=='reset':
                rec=c.execute('SELECT hash FROM fx_recovery WHERE id=?',(number,)).fetchone()
                if not rec or not self.check(rec[0],b.get('key')):raise ValueError('Invalid credentials')
            elif not self.check(hashed,b.get('current')):raise ValueError('Invalid credentials')
            if action in ('reset','change'):
                password=b.get('password')
                if not isinstance(password,str) or not 12<=len(password)<=128:raise ValueError('Invalid password')
                c.execute('UPDATE fx_owner SET password=? WHERE id=?',(PH.hash(password),number))
            key=self.new_key(c,number) if action in ('reset','key') else None
            if action in ('reset','change','revoke'):
                c.execute("UPDATE cm_session_epochs SET epoch=epoch+1 WHERE account_id=?", (self.account_key(number),))
        with self.lock:self.recovery_fail=[]
        return {'ok':True,'recoveryKey':key}
    def connect(self):return sqlite3.connect(self.path,timeout=10)
    def has_accounts(self):
        with closing(self.connect()) as c:return c.execute("SELECT 1 FROM fx_owner LIMIT 1").fetchone() is not None
    def owner(self, account="owner"):
        with closing(self.connect()) as c:return c.execute('SELECT email,name,password,language,company FROM fx_owner WHERE id=?',(self.account_number(account),)).fetchone()
    def profile(self, account="owner"):
        r=self.owner(account);return dict(email=r[0],name=r[1],language=r[3],company=r[4]) if r else None
    def valid(self,request):
        token=request.cookies.get('fx_session','')
        with self.lock:return bool(self.sessions.get(token,0)>time.monotonic())
    def issue(self,request,recovery_key=None):
        token=secrets.token_urlsafe(32)
        with self.lock:
            now=time.monotonic(); self.sessions={k:v for k,v in self.sessions.items() if v>now};self.sessions.pop(request.cookies.get('fx_session',''),None);self.sessions[token]=now+43200
        response=JSONResponse({'ok':True,**({'recoveryKey':recovery_key} if recovery_key else {})});response.set_cookie('fx_session',token,httponly=True,samesite='strict',secure=getattr(self,"secure_session_cookie",False),max_age=43200,path='/');return response
    def register(self,b):
        email=str(b.get('email','')).strip().lower();name=str(b.get('name','')).strip();company=str(b.get('company','')).strip();password=b.get('password');lang=b.get('language')
        if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email) or len(email)>254 or not 1<=len(name)<=120 or not 1<=len(company)<=180 or not isinstance(password,str) or not 12<=len(password)<=128 or lang not in LANGS:raise ValueError('invalid')
        with closing(self.connect()) as c,c:
            c.execute('BEGIN IMMEDIATE')
            if c.execute("SELECT 1 FROM fx_owner WHERE email=? UNION ALL SELECT 1 FROM cm_staff WHERE email=?", (email,email)).fetchone():
                raise ValueError("Address unavailable")
            first_owner = not c.execute("SELECT 1 FROM fx_owner LIMIT 1").fetchone()
            number=c.execute("INSERT INTO fx_owner(email,name,password,language,company) VALUES(?,?,?,?,?)",
                             (email,name,PH.hash(password),lang,company)).lastrowid
            if first_owner:
                c.execute("INSERT OR REPLACE INTO cm_local_calendar_owner VALUES(1,?)", (number,))
            account=self.account_key(number)
            cid="legacy"
            if number != 1:
                cid=secrets.token_hex(16)
                c.execute("INSERT INTO cm_companies(id,name) VALUES(?,?)",(cid,company))
                c.execute("INSERT INTO cm_owner_memberships VALUES(?,?)",(account,cid))
                c.execute("INSERT INTO cm_session_epochs VALUES(?,0)",(account,))
            return {"id":account,"role":"owner","company_id":cid,"epoch":0},self.new_key(c,number)

    def update_lang(self,lang,account):
        if lang not in LANGS:raise ValueError('invalid')
        with closing(self.connect()) as c,c:c.execute('UPDATE fx_owner SET language=? WHERE id=?',(lang,self.account_number(account)))
    def logout(self,request):
        with self.lock:self.sessions.pop(request.cookies.get('fx_session',''),None)
        r=JSONResponse({'ok':True});r.delete_cookie('fx_session');return r
