"""Synchronize a company workspace with its selected calendar."""
import hashlib
import json
import platform
import sqlite3
import subprocess
import tempfile
import threading
import time
import uuid
from contextlib import closing
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request

FIELDS = ("title", "address", "start", "end")
HELPER_APP = Path(__file__).resolve().parents[1] / ".calendar-build/Contractor Calendar.app"


def validate_fields(fields):
    if not isinstance(fields, dict):
        raise ValueError("Invalid appointment")
    title, address = fields.get("title"), fields.get("address")
    if not isinstance(title, str) or not title.strip() or len(title) > 300:
        raise ValueError("Invalid appointment title")
    if not isinstance(address, str) or len(address) > 1000:
        raise ValueError("Invalid appointment address")
    start, end = fields.get("start"), fields.get("end")
    if type(start) is not int or type(end) is not int or not 0 <= start < end <= 7258118400:
        raise ValueError("Invalid appointment time")


def appointments(data):
    result = {}
    for project in [data, *data.get("projects", [])]:
        events = project.get("calendarEvents", [])
        if not isinstance(events, list):
            raise ValueError("Invalid appointment list")
        for event in events:
            validate_fields(event)
            eid = event.get("id")
            if not isinstance(eid, str) or str(uuid.UUID(eid)) != eid or eid in result:
                raise ValueError("Invalid or duplicate appointment ID")
            if type(event.get("done", False)) is not bool:
                raise ValueError("Invalid completion status")
            result[eid] = event
    return result


def remove_appointment(data, eid):
    for container in [data, *data.get("projects", [])]:
        for index, event in enumerate(container.get("calendarEvents", [])):
            if event["id"] == eid:
                return container["calendarEvents"].pop(index)
    raise BridgeError("retry")


def event_fields(event):
    return {key: event[key] for key in FIELDS}


class BridgeError(Exception):
    pass


def apple_bridge(command):
    if platform.system() != "Darwin" or not HELPER_APP.is_dir():
        raise BridgeError("no_helper")
    try:
        # Launch the bundle with its own macOS privacy identity. Keep appointment
        # contents out of process arguments and files outside this private directory.
        with tempfile.TemporaryDirectory(prefix="cm-calendar-") as directory:
            request = Path(directory) / "request"
            reply = Path(directory) / "reply"
            request.write_text(json.dumps(command), encoding="utf-8")
            reply.touch(mode=0o600)
            subprocess.run(["/usr/bin/open", "-n", "-g", "-W", "--stdin", str(request),
                            "--stdout", str(reply), "-a", str(HELPER_APP)],
                           timeout=90, capture_output=True, check=False)
            # Launch Services can report failure even after the helper writes a
            # complete reply. Use that reply, without repeating EventKit writes.
            deadline = time.monotonic() + 2
            while True:
                try:
                    payload = json.loads(reply.read_text(encoding="utf-8"))
                    break
                except ValueError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(0.05)
    except (OSError, subprocess.SubprocessError, ValueError):
        raise BridgeError("failed") from None
    if isinstance(payload, dict) and "error" in payload:
        raise BridgeError(payload["error"])
    if command["action"] == "version" and payload == {"version": "1"}:
        return payload
    if not isinstance(payload, list):
        raise BridgeError("failed")
    return payload


# Only the calendar metadata tables use a provider prefix. Workspace IDs
# remain "legacy" or generated hex strings, and Apple links stay unchanged.
GOOGLE_PREFIX = "google:"


def google_bridge(command):
    return mac_calendar_bridge(command, google=True)


def mac_calendar_bridge(command, *, google=False):
    """EventKit lists writable calendars. Restrict Google to CalDAV sources."""
    action = command["action"]
    listing = command if action in ("authorize", "list") else {"action": "list"}
    choices = [row for row in apple_bridge(listing) if not google or row.get("calDAV") is True]
    if action in ("authorize", "list"):
        return choices
    # Recheck access by persistent ID, including on background sync.
    if action not in ("sync", "delete", "discover") or not any(
            row["id"] == command.get("calendar") for row in choices):
        raise BridgeError("unavailable")
    return apple_bridge({**command, "google": True} if google else command)


class CalendarSync:
    POLL_SECONDS = 60

    def __init__(self, store, auth, bridge=apple_bridge, *, icloud_key=None, local_enabled=True):
        self.store, self.auth, self.bridge = store, auth, bridge
        self.local_enabled = local_enabled
        self.icloud = None
        if icloud_key is not None:
            from cryptography.fernet import Fernet
            self.icloud = Fernet(icloud_key)
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.thread = None
        with closing(store.connect()) as c, c:
            c.executescript("""
                CREATE TABLE IF NOT EXISTS cm_calendar_links(
                    company TEXT PRIMARY KEY, calendar TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
                    marker TEXT NOT NULL, enabled INTEGER NOT NULL, synced INTEGER, error TEXT);
                CREATE TABLE IF NOT EXISTS cm_calendar_deletions(
                    company TEXT NOT NULL, calendar TEXT NOT NULL, event TEXT NOT NULL, payload TEXT NOT NULL,
                    PRIMARY KEY(company,calendar,event));
                CREATE TABLE IF NOT EXISTS cm_calendar_matches(
                    company TEXT NOT NULL, event TEXT NOT NULL, native TEXT, base TEXT,
                    issue TEXT, remote TEXT, PRIMARY KEY(company,event));
            """)

            columns = {row[1] for row in c.execute("PRAGMA table_info(cm_calendar_matches)")}
            if "external" not in columns:
                c.execute("ALTER TABLE cm_calendar_matches ADD COLUMN external TEXT")
            c.execute("""CREATE UNIQUE INDEX IF NOT EXISTS cm_calendar_external
                         ON cm_calendar_matches(company,external) WHERE external IS NOT NULL""")
            links = {row[1] for row in c.execute("PRAGMA table_info(cm_calendar_links)")}
            if "icloud_owner" not in links:
                c.execute("ALTER TABLE cm_calendar_links ADD COLUMN icloud_owner TEXT")
            if "icloud_secret" not in links:
                c.execute("ALTER TABLE cm_calendar_links ADD COLUMN icloud_secret BLOB")

            # Earlier local installs could have both links. Keep the original
            # Apple connection and retain Google's mappings for reconnection.
            c.execute("""UPDATE cm_calendar_links SET enabled=0
                         WHERE enabled=1 AND company IN (
                             SELECT ? || company FROM cm_calendar_links WHERE enabled=1
                         )""", (GOOGLE_PREFIX,))

    def allows(self, identity):
        if not self.icloud:
            return self.local_enabled and self.auth.can_manage_local_calendar(identity)
        if not identity or identity["role"] != "owner":
            return False
        with closing(self.store.connect()) as c:
            row = c.execute("SELECT icloud_owner FROM cm_calendar_links WHERE company=?",
                            (identity["company_id"],)).fetchone()
        return not row or row[0] in (None, identity["id"])

    def bridge_for(self, cid):
        if cid.startswith(GOOGLE_PREFIX):
            if not self.local_enabled or self.icloud:
                raise BridgeError("unavailable")
            return google_bridge
        return self.bridge

    def status(self, cid, *, verify=False):
        with closing(self.store.connect()) as c:
            row = c.execute("""SELECT name,enabled,synced,error,calendar FROM cm_calendar_links
                WHERE company=? AND (icloud_owner IS NOT NULL)=?""", (cid, bool(self.icloud))).fetchone()
            issues = {}
            tokens = {}
            alternatives = {}
            for eid, code, remote in c.execute(
                    "SELECT event,issue,remote FROM cm_calendar_matches WHERE company=? AND issue IS NOT NULL", (cid,)):
                issues[eid] = code
                tokens[eid] = self.issue_token(code, remote)
                if remote:
                    alternatives[eid] = json.loads(remote)
        enabled = bool(row and row[1])
        status = {"name": row[0] if row else "", "enabled": enabled,
                  "synced": row[2] if row else None, "error": row[3] if row else None,
                  "issues": issues, "tokens": tokens, "alternatives": alternatives}
        if not verify:
            return status
        if not enabled:
            return {**status, "connection": "disconnected"}
        if self.icloud:
            return {**status, "connection": "reconnect" if status["error"] in
                    ("icloud_credentials", "icloud_calendar") else "connected"}
        try:
            calendars = self.bridge_for(cid)({"action":"list"})
        except BridgeError as error:
            code = str(error)
            state = "reconnect" if code == "permission" else "unavailable"
            return {**status, "connection": state, "error": code}
        selected = next((calendar for calendar in calendars if calendar["id"] == row[4]), None)
        if selected is None:
            return {**status, "connection": "reconnect", "error": "unavailable"}
        return {**status, "connection": "connected", "name": selected["title"],
                "error": None if status["error"] in ("permission","unavailable") else status["error"]}

    @staticmethod
    def issue_token(code, remote):
        return hashlib.sha256((code + (remote or "")).encode()).hexdigest()

    def verify_revision(self, c, cid, expected):
        if cid == "legacy":
            row = c.execute("SELECT revision FROM state WHERE id=1").fetchone()
        else:
            row = c.execute("SELECT revision FROM cm_companies WHERE id=?", (cid,)).fetchone()
        if (row[0] if row else 0) != expected:
            raise BridgeError("retry")

    def persist(self, c, cid, state):
        rev, data = state["revision"], state["data"]
        if cid == "legacy":
            self.store.save_legacy(c, rev, data)
        else:
            old = c.execute("SELECT data FROM cm_companies WHERE id=?", (cid,)).fetchone()[0]
            data, _ = self.store.prepare_save(c, cid, rev+1, old, data)
            c.execute("UPDATE cm_companies SET revision=?, data=? WHERE id=?", (rev+1, json.dumps(data), cid))
        self.auth.audit(c, {"id":"owner", "company_id":cid}, "calendar.sync")

    def resolve(self, cid, body):
        workspace = cid.removeprefix(GOOGLE_PREFIX)
        with self.lock, closing(self.store.connect()) as c, c:
            state = self.auth.read_state(self.store, workspace)
            c.execute("BEGIN IMMEDIATE")
            self.verify_revision(c, workspace, body.get("revision"))
            eid, choice = body.get("id"), body.get("choice")
            if not isinstance(eid, str):
                raise BridgeError("invalid")
            row = c.execute("""SELECT issue,remote FROM cm_calendar_matches m
                JOIN cm_calendar_links l ON m.company=l.company
                WHERE m.company=? AND event=? AND enabled=1 AND (icloud_owner IS NOT NULL)=?""",
                            (cid, eid, bool(self.icloud))).fetchone()
            event = appointments(state["data"] or {}).get(eid)
            if not event or not row or not row[0] or self.issue_token(*row) != body.get("token"):
                raise BridgeError("retry")
            issue, remote = row
            if issue == "missing" and choice == "recreate":
                c.execute("DELETE FROM cm_calendar_matches WHERE company=? AND event=?", (cid,eid))
            elif issue == "conflict" and choice in ("apple","local"):
                if choice == "apple":
                    value = json.loads(remote)
                    validate_fields(value)
                    event.update(event_fields(value))
                    self.persist(c, workspace, state)
                c.execute("UPDATE cm_calendar_matches SET base=?,issue=NULL,remote=NULL WHERE company=? AND event=?",
                          (remote,cid,eid))
            else:
                raise BridgeError("invalid")

    def delete(self, cid, body):
        eid = body.get("id")
        if not isinstance(eid, str) or type(body.get("revision")) is not int:
            raise BridgeError("invalid")
        with self.lock, closing(self.store.connect()) as c, c:
            state = self.auth.read_state(self.store, cid)
            c.execute("BEGIN IMMEDIATE")
            self.verify_revision(c, cid, body["revision"])
            if state["revision"] != body["revision"]:
                raise BridgeError("retry")
            event = remove_appointment(state["data"] or {}, eid)
            self.queue_deletion(c, cid, event)
            self.persist(c,cid,state)

    def queue_deletion(self, c, workspace, event, *, exclude=None):
        if not (self.local_enabled or self.icloud):
            return
        eid = event["id"]
        for key in (workspace, GOOGLE_PREFIX + workspace):
            if key == exclude:
                continue
            link = c.execute("""SELECT calendar,marker FROM cm_calendar_links
                WHERE company=? AND enabled=1 AND (icloud_owner IS NOT NULL)=?""", (key, bool(self.icloud))).fetchone()
            if not link:
                continue
            match = c.execute("SELECT native,external,base FROM cm_calendar_matches WHERE company=? AND event=?",
                              (key,eid)).fetchone()
            native, external, base = match or (None,None,None)
            entry = dict(id=eid, marker=link[1], nativeID=native, externalID=external,
                         base=json.loads(base) if base else None, local=event_fields(event))
            c.execute("INSERT OR REPLACE INTO cm_calendar_deletions VALUES(?,?,?,?)",
                      (key,link[0],eid,json.dumps(entry)))

    @staticmethod
    def check_active_calendar(c, cid, calendar):
        # Run inside the write transaction so concurrent tabs cannot replace a link.
        workspace = cid.removeprefix(GOOGLE_PREFIX)
        if c.execute("""SELECT 1 FROM cm_calendar_links WHERE enabled=1
                        AND company IN (?,?) AND (? IS NULL OR company<>? OR calendar<>?)""",
                     (workspace, GOOGLE_PREFIX + workspace, calendar, cid, calendar)).fetchone():
            raise BridgeError("already_connected")

    def create_calendar(self, cid, body):
        source, title = body.get("sourceID"), body.get("title")
        if not isinstance(source, str) or not source or len(source)>512 or not isinstance(title, str):
            raise BridgeError("invalid")
        title = title.strip()
        if not title or len(title)>80 or not title.isprintable():
            raise BridgeError("invalid")
        with self.lock, closing(self.store.connect()) as c:
            self.check_active_calendar(c, cid, None)
            command = {"google":cid.startswith(GOOGLE_PREFIX)}
            sources = apple_bridge(dict(command, action="sources"))
            if not any(row["id"] == source for row in sources):
                raise BridgeError("unavailable")
            created = apple_bridge(dict(command, action="create", sourceID=source, title=title))
            if len(created)!=1 or not created[0].get("id"):
                raise BridgeError("create_failed")
            return created[0]

    def configure(self, cid, calendar):
        if self.icloud or not self.local_enabled:
            raise BridgeError("invalid")
        with self.lock, closing(self.store.connect()) as c, c:
            if c.execute("SELECT 1 FROM cm_calendar_links WHERE company=? AND icloud_owner IS NOT NULL", (cid,)).fetchone():
                raise BridgeError("in_use")
            if calendar is None:
                c.execute("UPDATE cm_calendar_links SET enabled=0,error=NULL WHERE company=?", (cid,))
                return
            choices = self.bridge_for(cid)({"action":"list"})
            choice = next((x for x in choices if x["id"] == calendar), None)
            if choice is None:
                raise BridgeError("unavailable")
            c.execute("BEGIN IMMEDIATE")
            self.check_active_calendar(c, cid, calendar)
            row = c.execute("SELECT calendar,marker FROM cm_calendar_links WHERE company=?", (cid,)).fetchone()
            if row and row[0] != calendar:
                c.execute("DELETE FROM cm_calendar_matches WHERE company=?", (cid,))
            marker = row[1] if row else str(uuid.uuid4())
            try:
                c.execute("""INSERT INTO cm_calendar_links(company,calendar,name,marker,enabled) VALUES(?,?,?,?,1)
                    ON CONFLICT(company) DO UPDATE SET calendar=excluded.calendar,name=excluded.name,
                    enabled=1,error=NULL,synced=CASE WHEN cm_calendar_links.calendar=excluded.calendar
                        THEN cm_calendar_links.synced END""", (cid, calendar, choice["title"], marker))
            except sqlite3.IntegrityError:
                raise BridgeError("in_use") from None

    def icloud_calendars(self, body):
        from .icloud_calendar import ICloudCalendar
        return ICloudCalendar(body.get("email"), body.get("password")).calendars()

    def configure_icloud(self, identity, calendar, body):
        cid, owner = identity["company_id"], identity["id"]
        choice = None
        if calendar is not None:
            choice = next((entry for entry in self.icloud_calendars(body) if entry["id"] == calendar), None)
            if choice is None:
                raise BridgeError("icloud_calendar")
        with self.lock, closing(self.store.connect()) as c, c:
            c.execute("BEGIN IMMEDIATE")
            if not self.auth.owns_company(owner, cid) or not self.allows(identity):
                raise BridgeError("invalid")
            if choice is None:
                c.execute("""UPDATE cm_calendar_links SET enabled=0,error=NULL,icloud_secret=NULL
                    WHERE company=? AND icloud_owner=?""", (cid, owner))
                return
            self.check_active_calendar(c, cid, calendar)
            secret = self.icloud.encrypt(json.dumps([cid, owner, calendar, body["email"], body["password"]]).encode())
            row = c.execute("SELECT calendar,marker,icloud_owner FROM cm_calendar_links WHERE company=?", (cid,)).fetchone()
            same_calendar = row and row[0] == calendar and row[2] == owner
            if not same_calendar:
                c.execute("DELETE FROM cm_calendar_matches WHERE company=?", (cid,))
                c.execute("DELETE FROM cm_calendar_deletions WHERE company=?", (cid,))
            try:
                c.execute("""INSERT INTO cm_calendar_links(company,calendar,name,marker,enabled,icloud_owner,icloud_secret)
                    VALUES(?,?,?,?,1,?,?) ON CONFLICT(company) DO UPDATE SET calendar=excluded.calendar,
                    name=excluded.name,marker=excluded.marker,enabled=1,error=NULL,icloud_owner=excluded.icloud_owner,
                    icloud_secret=excluded.icloud_secret,synced=CASE WHEN cm_calendar_links.marker=excluded.marker
                        THEN cm_calendar_links.synced END""",
                    (cid, calendar, choice["title"], row[1] if same_calendar else str(uuid.uuid4()), owner, secret))
            except sqlite3.IntegrityError:
                raise BridgeError("in_use") from None

    def icloud_bridge(self, cid, calendar, owner, secret):
        from cryptography.fernet import InvalidToken
        from .icloud_calendar import ICloudCalendar
        if not secret or not self.auth.owns_company(owner, cid):
            raise BridgeError("icloud_credentials")
        try:
            company, account, selected, email, password = json.loads(self.icloud.decrypt(secret))
        except (ValueError, InvalidToken):
            raise BridgeError("icloud_credentials") from None
        if (company, account, selected) != (cid, owner, calendar):
            raise BridgeError("icloud_credentials")
        return ICloudCalendar(email, password).apply

    def run(self, cid):
        from .storage import COLLECTIONS, Conflict
        if not self.icloud and not self.local_enabled:
            return
        workspace = cid.removeprefix(GOOGLE_PREFIX)
        with self.lock, closing(self.store.connect()) as c:
            link = c.execute("""SELECT calendar,marker,icloud_owner,icloud_secret FROM cm_calendar_links
                WHERE company=? AND enabled=1 AND (icloud_owner IS NOT NULL)=?""",
                (cid, bool(self.icloud))).fetchone()
            if not link:
                return
            state = self.auth.read_state(self.store, workspace)
            events = appointments(state["data"] or {})
            matches = {eid:(native,json.loads(base) if base else None,external) for eid,native,base,external in c.execute(
                "SELECT event,native,base,external FROM cm_calendar_matches WHERE company=?", (cid,))}
            rows = []
            for eid, event in events.items():
                native, base, external = matches.get(eid, (None,None,None))
                rows.append({"id":eid,"marker":link[1],"local":event_fields(event),"base":base,"nativeID":native,"externalID":external})
            try:
                bridge = self.icloud_bridge(cid, link[0], link[2], link[3]) if self.icloud else self.bridge_for(cid)
                queued = {eid:json.loads(payload) for eid,payload in c.execute(
                    "SELECT event,payload FROM cm_calendar_deletions WHERE company=? AND calendar=?", (cid,link[0]))}
                # A deliberate workspace restore can bring an appointment back before delivery.
                pending = [entry for eid,entry in queued.items() if eid not in events]
                acknowledged = set(queued).intersection(events)
                if pending:
                    deleted = bridge({"action":"delete", "calendar":link[0], "events":pending})
                    acknowledged.update(r["id"] for r in deleted if r.get("deleted") is True and r.get("id") in queued)
                results = bridge({"action":"sync","calendar":link[0],"events":rows}) if rows else []
                if len(results) != len(rows) or {r["id"] for r in results} != set(events):
                    raise BridgeError("failed")
                discovered = bridge({"action":"discover", "calendar":link[0]}) if state["data"] is not None or self.icloud or cid.startswith(GOOGLE_PREFIX) else []
                if state["data"] is None and discovered:
                    state["data"] = {key: [] for key in COLLECTIONS}
                with c:
                    c.execute("BEGIN IMMEDIATE")
                    self.verify_revision(c, workspace, state["revision"])
                    for eid in acknowledged:
                        c.execute("DELETE FROM cm_calendar_deletions WHERE company=? AND calendar=? AND event=?",
                                  (cid,link[0],eid))
                    changed = False
                    for result in results:
                        eid = result["id"]
                        native, base, external = matches.get(eid, (None,None,None))
                        issue, value = result.get("issue"), result.get("value")
                        if issue == "missing" and base is not None and native and not self.icloud:
                            # Discovery can see an imported event while EventKit is refreshing its identifiers.
                            visible = any(item.get("nativeID")==native or
                                          (external and item.get("externalID")==external) for item in discovered)
                            if not visible:
                                removed = remove_appointment(state["data"], eid)
                                self.queue_deletion(c, workspace, removed, exclude=cid)
                                changed = True
                                c.execute("UPDATE cm_calendar_matches SET issue=NULL,remote=NULL WHERE company=? AND event=?",
                                          (cid,eid))
                                continue
                            issue = "ambiguous"
                        if not issue or issue == "conflict":
                            try:
                                validate_fields(value)
                                value = event_fields(value)
                                native = result["nativeID"]
                            except ValueError:
                                # A single incompatible Apple event must not block other visits.
                                issue, value = "unsupported", None
                        if not issue:
                            base = value
                            if value != event_fields(events[eid]):
                                events[eid].update(value)
                                changed = True
                        c.execute("INSERT OR REPLACE INTO cm_calendar_matches(company,event,native,base,issue,remote,external) VALUES(?,?,?,?,?,?,?)",
                                  (cid,eid,native,json.dumps(base) if base else None,issue,
                                   json.dumps(value) if issue=="conflict" else None,external))
                    for item in discovered:
                        external = item.get("externalID")
                        native = item.get("nativeID")
                        if not external or not native:
                            continue
                        known = c.execute("""SELECT 1 FROM cm_calendar_matches
                            WHERE company=? AND (native=? OR external=?)""", (cid,native,external)).fetchone()
                        if known:
                            continue
                        try:
                            validate_fields(item.get("value"))
                        except ValueError:
                            continue
                        fields = event_fields(item["value"])
                        eid = str(uuid.uuid5(uuid.UUID(link[1]), external))
                        if eid in events:
                            continue
                        event = dict(fields, id=eid, done=False)
                        state["data"].setdefault("calendarEvents", []).append(event)
                        events[eid] = event
                        c.execute("""INSERT INTO cm_calendar_matches(company,event,native,base,external)
                                     VALUES(?,?,?,?,?)""", (cid,eid,native,json.dumps(fields),external))
                        changed = True
                    if changed:
                        self.persist(c, workspace, state)
                    c.execute("UPDATE cm_calendar_links SET synced=?,error=? WHERE company=?",
                              (int(time.time()),"delete_pending" if queued.keys()-acknowledged else None,cid))
            except Conflict:
                # Retry using the new workspace on the next pass. Native writes are marker-idempotent.
                raise BridgeError("retry") from None
            except (BridgeError,ValueError) as exc:
                error = str(exc) if isinstance(exc,BridgeError) else "invalid"
                with c:
                    c.execute("UPDATE cm_calendar_links SET error=? WHERE company=?", (error,cid))
                raise BridgeError(error) from None

    def start(self):
        if not self.icloud and not self.local_enabled:
            return
        def worker():
            while not self.stop.wait(self.POLL_SECONDS):
                with closing(self.store.connect()) as c:
                    companies = c.execute("""SELECT company FROM cm_calendar_links
                        WHERE enabled=1 AND (icloud_owner IS NOT NULL)=?""", (bool(self.icloud),)).fetchall()
                for (cid,) in companies:
                    if self.stop.is_set():
                        return
                    try:
                        self.run(cid)
                    except (BridgeError,sqlite3.Error,ValueError):
                        continue
        self.stop.clear()
        self.thread = threading.Thread(target=worker, daemon=True, name="calendar-sync")
        self.thread.start()

    def close(self):
        self.stop.set()
        if self.thread:
            self.thread.join(timeout=2)


def calendar_router(service, *, google=False):
    router = APIRouter(prefix="/api/calendar/google" if google else "/api/calendar")
    def cid(r):
        workspace = r.state.identity["company_id"]
        return GOOGLE_PREFIX + workspace if google else workspace

    @router.get("/status")
    def status(request: Request):
        return {**service.status(cid(request), verify=True),
                "nativeMac": service.local_enabled and platform.system() == "Darwin"}

    @router.post("/calendars")
    def calendars(request: Request, body: dict | None = None):
        try:
            if service.icloud:
                return service.icloud_calendars(body or {})
            return service.bridge_for(cid(request))({"action":"authorize"})
        except BridgeError as e:
            raise HTTPException(503, str(e)) from None

    if service.local_enabled and not service.icloud:
        @router.post("/sources")
        def sources(request: Request):
            try:
                return apple_bridge({"action":"sources", "google":google})
            except BridgeError as e:
                raise HTTPException(409, str(e)) from None

        @router.post("/create")
        def create(request: Request, body: dict):
            try:
                return service.create_calendar(cid(request), body)
            except BridgeError as e:
                raise HTTPException(409, str(e)) from None

    @router.post("/connection")
    def connection(request: Request, body: dict):
        if "calendar" not in body or not (body["calendar"] is None or isinstance(body["calendar"],str)):
            raise HTTPException(400, "invalid")
        try:
            if service.icloud:
                service.configure_icloud(request.state.identity, body["calendar"], body)
            else:
                service.configure(cid(request),body["calendar"])
            return service.status(cid(request))
        except BridgeError as e:
            raise HTTPException(409, str(e)) from None

    def delete(request: Request, body: dict):
        try:
            service.delete(cid(request),body)
            return {"ok":True}
        except BridgeError as e:
            raise HTTPException(409, str(e)) from None

    if not google:
        router.add_api_route("/delete", delete, methods=["POST"])

    @router.post("/resolve")
    def resolve(request: Request, body: dict):
        try:
            service.resolve(cid(request),body)
            return service.status(cid(request))
        except BridgeError as e:
            raise HTTPException(409, str(e)) from None

    @router.post("/sync")
    def sync(request: Request):
        try:
            service.run(cid(request))
            return service.status(cid(request))
        except BridgeError as e:
            raise HTTPException(409, str(e)) from None
    return router
