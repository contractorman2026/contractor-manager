import os, pathlib, json, argparse, threading, webbrowser
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, FileResponse
from .storage import Store, Conflict
from .history import HistoryConflict
from .api_v1 import client_router
from .account_lifecycle import account_router
from .email_verification import verification_router
from .signed_files_api import signed_files_router
from .settings_api import settings_router
from .price_book_api import price_book_router
from .projects_api import projects_router
from .project_files_api import project_files_router
from .appointments_api import appointments_router, locations, record_version
from .expenses_api import expenses_router
from .contract_drafts_api import contract_drafts_router
from .documents_api import documents_router
from .payments_api import payments_router
from .estimate_invoices_api import estimate_invoice_router
from .team import TeamAuth
from .calendar_sync import CalendarSync, calendar_router, mac_calendar_bridge
from contextlib import asynccontextmanager, contextmanager
import sqlite3
import stat
from urllib.parse import urlsplit
from ipaddress import IPv4Address, IPv4Network
ROOT=pathlib.Path(__file__).resolve().parent.parent
PRIVATE_LAN = tuple(IPv4Network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'))

def private_lan_ip(value):
    try:
        address = IPv4Address(value)
    except (ValueError, TypeError):
        return False
    return any(address in network for network in PRIVATE_LAN)

def mobile_data_directory(*, share_dev_data=False):
    # The only permitted shared directory is the repository's test DB.
    directory = ROOT / ('.dev-data' if share_dev_data else '.mobile-test-data')
    if directory.is_symlink() or directory.resolve() != directory:
        raise ValueError("Mobile test data directory must not be a symlink")
    for name in ('foxfix.db','foxfix.db-wal','foxfix.db-shm','foxfix.db-journal','Backups','PrivateFiles','TestMailbox'):
        path = directory / name
        if path.is_symlink() or (path.is_file() and path.stat().st_nlink > 1):
            raise ValueError("Mobile test data must not link to another installation")
    if share_dev_data and not (directory / 'foxfix.db').is_file():
        raise ValueError("Existing .dev-data/foxfix.db not found; use the repository containing your test database")
    return directory

@contextmanager
def test_data_server_lock(data):
    """Hold a process-level lock across Uvicorn worker reloads on macOS/Linux."""
    try:
        import fcntl
    except ImportError:
        # Windows does not use this macOS LAN sharing workflow.
        yield
        return
    data.mkdir(mode=0o700, exist_ok=True)
    fd = os.open(data / '.server.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise OSError("Invalid test server lock file")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("Another test server is using this database. Stop it with Ctrl+C first.") from None
        yield
    finally:
        os.close(fd)

def create_app(store,port=8765, *, read_finances=None, deliver_verification=None, local_calendar_owner_id=None, mobile_test_host=None, mac_calendar=False):
    public_origin = os.environ.get("FOXF_FIX_PUBLIC_ORIGIN")
    icloud_key = os.environ.get("FOXF_FIX_ICLOUD_KEY")
    if mac_calendar and not mobile_test_host:
        raise ValueError("Shared Mac calendar requires LAN test mode")
    if mobile_test_host is not None:
        if not private_lan_ip(mobile_test_host):
            raise ValueError("Mobile testing requires a private IPv4 address")
        if public_origin or icloud_key or local_calendar_owner_id is not None:
            raise ValueError("Mobile testing cannot connect an external calendar or public origin")
    if public_origin:
        public = urlsplit(public_origin)
        if (public.scheme != "https" or not public.hostname or public.username is not None
                or public_origin != "https://" + public.netloc):
            raise ValueError("FOXF_FIX_PUBLIC_ORIGIN must be an HTTPS origin")
    if icloud_key is not None and not public_origin:
        raise ValueError("FOXF_FIX_ICLOUD_KEY requires FOXF_FIX_PUBLIC_ORIGIN")
    auth=TeamAuth(store.path,local_calendar_owner_id=local_calendar_owner_id)
    auth.secure_session_cookie = bool(public_origin)
    auth.mobile_test_mode = mobile_test_host is not None
    auth.icloud_calendar_access = icloud_key is not None
    if mac_calendar:
        calendar=CalendarSync(store,auth,bridge=mac_calendar_bridge)
    elif public_origin:
        calendar=CalendarSync(store,auth,icloud_key=icloud_key,local_enabled=False)
    elif mobile_test_host:
        calendar=CalendarSync(store,auth,local_enabled=False)
    else:
        calendar=CalendarSync(store,auth)
    @asynccontextmanager
    async def lifespan(app):
        calendar.start()
        try:yield
        finally:calendar.close()
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None,lifespan=lifespan)
    app.include_router(account_router(auth,store,calendar))
    app.include_router(verification_router(auth, deliver_verification))
    app.include_router(signed_files_router(store))
    app.include_router(calendar_router(calendar))
    if calendar.local_enabled:
        app.include_router(calendar_router(calendar,google=True))
    app.include_router(settings_router(store,auth))
    app.include_router(client_router(store,auth))
    app.include_router(price_book_router(store,auth))
    app.include_router(projects_router(store,auth,read_finances=read_finances))
    app.include_router(project_files_router(store))
    app.include_router(appointments_router(store,auth,calendar))
    app.include_router(expenses_router(store,auth))
    app.include_router(contract_drafts_router(store,auth))
    app.include_router(documents_router(store,auth))
    app.include_router(payments_router(store,auth))
    app.include_router(estimate_invoice_router(store,auth))
    host=f"{mobile_test_host or '127.0.0.1'}:{port}"; origin='http://'+host
    if public_origin:
        host, origin = public.netloc, public_origin
    session_routes = {'/api/auth/'+action for action in ('status','register','login','reset')}
    public_routes = session_routes | {path.replace('/api/', '/api/v1/') for path in session_routes}
    logout_routes = {'/api/auth/logout', '/api/v1/auth/logout'}
    @app.middleware('http')
    async def guard(request,call_next):
        path = request.url.path
        if mobile_test_host is not None and (request.client is None or not private_lan_ip(request.client.host)):
            return JSONResponse({},403)
        if request.headers.get('host')!=host:return JSONResponse({},403)
        if path.startswith('/api/') and (request.headers.get('x-foxfix')!='local' or request.headers.get('origin') not in (None,origin)):return JSONResponse({},403)
        # Uvicorn proxy headers are disabled on the LAN listener. Only an
        # actual connection from this Mac to its own bound IP may manage EventKit.
        request.state.mac_calendar = mac_calendar
        request.state.on_calendar_mac = bool(mac_calendar and request.client.host == mobile_test_host)
        if mac_calendar and path.startswith('/api/calendar/') and not request.state.on_calendar_mac:
            return JSONResponse({"error":"Calendar access denied"},403)
        identity=auth.identity(request)
        if path.startswith('/api/') and path not in public_routes and not identity:return JSONResponse({'error':'Authentication required'},401)
        request.state.identity=identity
        if path.startswith('/api/') and identity and path not in public_routes | logout_routes:
            if identity['role']!='owner' and path not in ('/api/staff/view','/api/v1/staff/view'):return JSONResponse({'error':'Forbidden'},403)
            if path.startswith('/api/v1/') and request.headers.get('x-company-id')!=identity['company_id']:return JSONResponse({'error':'Workspace changed; reload'},409)
            if (path=='/api/state' or path.startswith(('/api/team/','/api/calendar/')) or path=='/api/modules') and request.headers.get('x-company-id','legacy')!=identity['company_id']:return JSONResponse({'error':'Workspace changed; reload'},409)
        if path.startswith("/api/calendar/") and path != "/api/calendar/delete" and not calendar.allows(identity):
            return JSONResponse({"error":"Calendar access denied"},403)
        team_path = path.replace('/api/v1/', '/api/', 1)
        team_operation = team_path in ('/api/team/members','/api/team/project-assignments','/api/team/audit') or team_path.startswith('/api/team/members/')
        if team_operation and identity and not auth.team_enabled(identity['company_id']):
            return JSONResponse({'error':'Team module disabled'},403)
        response=await call_next(request); response.headers['Cache-Control']='no-store'; response.headers['X-Content-Type-Options']='nosniff'; response.headers['X-Frame-Options']='DENY'; return response
    @app.get('/')
    def index(request:Request):return FileResponse(ROOT/'frontend'/(('index.html' if auth.identity(request)['role']=='owner' else 'staff.html') if auth.valid(request) else 'login.html'))
    @app.get('/assets/{name}')
    def asset(name:str):
        if name not in ('app.js','business-expenses.js','style.css','login.js','settings.js','account.js','es.js','team.js','staff.js','workspace.js','workspace.css','change-orders.js','calendar.js','apple-calendar.jpg','google-calendar.png','secure-uuid.js'):return JSONResponse({},404)
        return FileResponse(ROOT/'frontend'/name)
    @app.get('/api/v1/auth/status')
    @app.get('/api/auth/status')
    def status(request:Request):return {'registered':bool(auth.has_accounts()),'authenticated':auth.valid(request),'profile':auth.profile_for(request)}
    @app.post('/api/v1/auth/register')
    @app.post('/api/auth/register')
    async def register(request:Request):
        try: identity,key=auth.register(await request.json());return auth.issue_for(request,identity,key)
        except (ValueError,TypeError,AttributeError):return JSONResponse({'error':'Registration unavailable or invalid fields'},400)
    @app.post('/api/v1/auth/login')
    @app.post('/api/auth/login')
    async def login(request:Request):
        try:
            ident=auth.login_identity(await request.json())
            if ident:return auth.issue_for(request,ident)
        except (ValueError,TypeError,AttributeError):pass
        return JSONResponse({'error':'Invalid credentials or too many attempts'},401)
    @app.post('/api/v1/auth/logout')
    @app.post('/api/auth/logout')
    def logout(request:Request):return auth.logout(request)
    @app.post('/api/v1/auth/language')
    @app.post('/api/auth/language')
    async def language(request:Request):
        try:auth.update_lang((await request.json()).get('language'),request.state.identity['id']);return {'ok':True}
        except (ValueError,TypeError,AttributeError):return JSONResponse({},400)
    @app.post('/api/v1/auth/security/{action}')
    @app.post('/api/auth/security/{action}')
    async def security(action:str,request:Request):
        if action not in ('key','change','revoke'):return JSONResponse({},404)
        try:return auth.security(await request.json(),action,request.state.identity["id"])
        except (ValueError,TypeError,AttributeError):return JSONResponse({'error':'Invalid credentials or too many attempts'},400)
    @app.post('/api/v1/auth/reset')
    @app.post('/api/auth/reset')
    async def reset(request:Request):
        try:return auth.security(await request.json(),'reset')
        except (ValueError,TypeError,AttributeError):return JSONResponse({'error':'Invalid credentials or too many attempts'},400)
    @app.get('/api/state')
    def read(request:Request, includeAppointmentVersions:bool=False, includeProjectFinancials:bool=False):
        company_id = request.state.identity["company_id"]
        state = auth.read_state(store,company_id)
        if includeAppointmentVersions:
            state["appointmentVersions"] = {
                event["id"]:record_version(company_id,event,project_id)
                for project_id,container in locations(state["data"] or {})
                for event in container.get("calendarEvents",[])
            }
        if includeProjectFinancials:
            from .project_finances import project_finances
            data=state["data"] or {}
            financials={}
            for project in data.get("projects",[]):
                try:
                    financials[str(project["id"])]=project_finances(data,project)
                except (KeyError,ValueError,TypeError,ArithmeticError):
                    financials[str(project.get("id"))]=None
            state["projectFinancials"]=financials
        return state
    @app.put('/api/state')
    async def save(request:Request):
        try:
            raw=bytearray()
            async for chunk in request.stream():
                raw.extend(chunk)
                if len(raw)>50_000_000:return JSONResponse({'error':'Too large'},413)
            body=json.loads(raw); return auth.save_state(store,request.state.identity,body['revision'],body['data'])
        except HistoryConflict as e:return JSONResponse({'error':str(e)},422)
        except Conflict as e:return JSONResponse({'error':str(e)},409)
        except (OSError, sqlite3.DatabaseError):return JSONResponse({'error':'Workspace could not be saved'},503)
        except (ValueError,KeyError,TypeError) as e:return JSONResponse({'error':'Invalid data'},400)
    @app.get('/api/v1/settings/modules')
    @app.get('/api/modules')
    def modules(request:Request):return {'teamEnabled':auth.team_enabled(request.state.identity['company_id'])}
    @app.post('/api/v1/settings/modules')
    @app.post('/api/modules')
    async def update_modules(request:Request):
        try:return auth.set_team_enabled(request.state.identity,(await request.json()).get('teamEnabled'))
        except (ValueError,TypeError,AttributeError):return JSONResponse({'error':'Invalid module setting'},400)
    @app.get('/api/v1/companies')
    @app.get('/api/team/companies')
    def companies(request:Request):return auth.list_companies(request.state.identity["id"])
    @app.post('/api/v1/companies')
    @app.post('/api/team/companies')
    async def create_company(request:Request):
        try:return {'id':auth.create_company(request.state.identity,await request.json())}
        except (ValueError,TypeError,AttributeError):return JSONResponse({},400)
    @app.post('/api/v1/companies/switch')
    @app.post('/api/team/switch')
    async def switch(request:Request):
        cid=(await request.json()).get('id')
        owner_id=request.state.identity['id']
        if not isinstance(cid,str) or not auth.owns_company(owner_id,cid):return JSONResponse({},400)
        return auth.issue_for(request,{**request.state.identity,'company_id':cid})
    @app.get('/api/v1/team/members')
    @app.get('/api/team/members')
    def members(request:Request):return auth.team(request.state.identity)
    @app.post('/api/v1/team/members')
    @app.post('/api/team/members')
    async def add_member(request:Request):
        try:auth.add_member(request.state.identity,await request.json());return {'ok':True}
        except (ValueError,TypeError,AttributeError,sqlite3.IntegrityError):return JSONResponse({},400)
    @app.post('/api/v1/team/members/{mid}')
    @app.post('/api/team/members/{mid}')
    async def update_member(mid:str,request:Request):
        try:auth.update_member(request.state.identity,mid,await request.json());return {'ok':True}
        except (ValueError,TypeError,AttributeError):return JSONResponse({},400)
    @app.post('/api/v1/team/project-assignments')
    @app.post('/api/team/project-assignments')
    async def assignments(request:Request):
        try:auth.assign_project(store,request.state.identity,await request.json());return {'ok':True}
        except (ValueError,TypeError,AttributeError):return JSONResponse({},400)
    @app.get('/api/v1/team/audit')
    @app.get('/api/team/audit')
    def audit(request:Request):
        from contextlib import closing
        with closing(auth.connect()) as c:return [dict(zip(('actor','action','date'),r)) for r in c.execute('SELECT actor,action,created FROM cm_audit WHERE company_id=? ORDER BY id DESC LIMIT 100',(request.state.identity['company_id'],))]
    @app.get('/api/v1/staff/view')
    @app.get('/api/staff/view')
    def staff_view(request:Request):return auth.staff_view(store,request.state.identity)
    return app

def runtime_app(data, port, *, test_mailbox=False, local_calendar_owner_id=None, mobile_test_host=None, mac_calendar=False):
    data = pathlib.Path(data)
    delivery = None
    if test_mailbox:
        import tempfile
        def delivery(email, token):
            mailbox = data / "TestMailbox"
            mailbox.mkdir(mode=0o700, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode="w",dir=mailbox,delete=False,suffix=".json") as message:
                json.dump({"email":email,"token":token},message)
    return create_app(Store(data/'foxfix.db'),port,deliver_verification=delivery,
                      local_calendar_owner_id=local_calendar_owner_id, mobile_test_host=mobile_test_host, mac_calendar=mac_calendar)


def reload_app():
    # Uvicorn imports the factory in a new worker on every reload.
    return runtime_app(**json.loads(os.environ["_FOXF_FIX_RELOAD_CONFIG"]))


def main():
    import uvicorn
    p=argparse.ArgumentParser(); p.add_argument('--test-mailbox', action='store_true', help='Write verification codes to private files in the explicit development data directory'); p.add_argument('--port',type=int,default=8765); p.add_argument('--no-browser',action='store_true')
    p.add_argument('--reload',action='store_true',help='Automatically restart development server after backend Python changes (requires isolated FOXF_FIX_DATA)')
    p.add_argument('--mobile-test', metavar='PRIVATE_IP', help='LAN test mode: bind to this private IPv4 address and use .mobile-test-data only (HTTP, fake records)')
    p.add_argument('--share-dev-data',action='store_true',help='With --mobile-test only: use the existing repository .dev-data test database after a verified backup')
    p.add_argument('--mac-calendar',action='store_true',help='Enable writable calendars on the host Mac in shared testing mode')
    p.add_argument('--local-calendar-owner-id', type=int,
                   help='Assign Mac calendar access to an existing owner on this installation')
    a=p.parse_args()
    if a.mac_calendar and not a.share_dev_data:
        p.error("--mac-calendar requires --share-dev-data and --mobile-test")
    if a.share_dev_data and a.mobile_test is None:
        p.error("--share-dev-data requires --mobile-test")
    if a.share_dev_data and os.name != "posix":
        p.error("Shared development mode currently requires macOS or Linux")
    if a.local_calendar_owner_id is not None and a.local_calendar_owner_id < 1:
        p.error("--local-calendar-owner-id must be positive")
    os.umask(0o077)
    production = pathlib.Path.home()/'Library'/'Application Support'/'Fox-Fix'
    data=pathlib.Path(os.environ.get('FOXF_FIX_DATA',str(production))).resolve()
    if a.mobile_test is not None:
        if not private_lan_ip(a.mobile_test):
            p.error("--mobile-test requires a private IPv4 address (e.g. 192.168.1.105)")
        if os.environ.get("FOXF_FIX_PUBLIC_ORIGIN") or os.environ.get("FOXF_FIX_ICLOUD_KEY") or a.local_calendar_owner_id is not None:
            p.error("--mobile-test cannot use cloud or Mac calendar configuration")
        try:
            data = mobile_data_directory(share_dev_data=a.share_dev_data)
            data.mkdir(mode=0o700, exist_ok=True)
        except (ValueError, OSError) as exc:
            p.error(str(exc))
    elif a.test_mailbox or a.reload:
        if not os.environ.get("FOXF_FIX_DATA") or data == production.resolve():
            p.error(("--reload" if a.reload else "--test-mailbox")+" requires an isolated FOXF_FIX_DATA directory")
    if a.reload and (os.environ.get("FOXF_FIX_PUBLIC_ORIGIN") or os.environ.get("FOXF_FIX_ICLOUD_KEY")):
        p.error("--reload is for local development only")
    config=dict(data=str(data),port=a.port,test_mailbox=a.test_mailbox,
                local_calendar_owner_id=a.local_calendar_owner_id,mobile_test_host=a.mobile_test,mac_calendar=a.mac_calendar)
    bind_host = a.mobile_test or '127.0.0.1'
    url=f'http://{bind_host}:{a.port}/'
    if a.mobile_test is not None:
        print("MOBILE TEST ONLY: unencrypted HTTP; trusted private Wi-Fi, synthetic records and a unique test password only. Do not forward this port.", flush=True)
    # Explicit shared mode must never silently launch against a fresh DB or
    # another configured data directory. Backup before the first worker starts.
    from contextlib import nullcontext
    lock = test_data_server_lock(data) if data == ROOT / '.dev-data' or a.mobile_test is not None else nullcontext()
    try:
        with lock:
            if a.share_dev_data:
                from tools.backup_private_data import copy_data
                backup_parent = data / 'Backups'
                backup_parent.mkdir(mode=0o700, exist_ok=True)
                backup = copy_data(data / 'foxfix.db', backup_parent)
                print("Shared TEST database backup:", backup, flush=True)
            launch_server(config, a, bind_host, url)
    except (ValueError, OSError, sqlite3.DatabaseError) as exc:
        p.error(str(exc))

def launch_server(config, a, bind_host, url):
    import uvicorn
    data = pathlib.Path(config['data'])
    print('Fox-Fix:',url,'\nDatabase:',data/'foxfix.db',flush=True)
    if a.reload:
        os.environ["_FOXF_FIX_RELOAD_CONFIG"]=json.dumps(config)
        # Do not watch the virtual environment or SQLite files. Frontend assets
        # are served directly from disk and need only a browser refresh.
        if not a.no_browser: threading.Timer(1,lambda:webbrowser.open(url)).start()
        uvicorn.run("backend.main:reload_app",factory=True,reload=True,
                    reload_dirs=[str(ROOT/'backend')],host=bind_host,port=a.port,access_log=False,proxy_headers=a.mobile_test is None)
    else:
        app=runtime_app(**config)
        if not a.no_browser: threading.Timer(1,lambda:webbrowser.open(url)).start()
        uvicorn.run(app,host=bind_host,port=a.port,access_log=False,proxy_headers=a.mobile_test is None)
if __name__=='__main__':main()
