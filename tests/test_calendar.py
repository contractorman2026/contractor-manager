import pathlib
import tempfile
import unittest
from unittest.mock import patch
import uuid

from backend.calendar_sync import BridgeError, CalendarSync, apple_bridge, appointments, event_fields
from backend.storage import Store
from backend.team import TeamAuth


class CalendarTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = Store(pathlib.Path(directory.name) / "test.db")
        self.auth = TeamAuth(self.store.path)
        self.owner = {"company_id": "legacy", "id": "owner"}
        self.event = dict(id=str(uuid.uuid4()), title="Visit", address="Demo", start=100, end=200, done=False)
        self.data = dict(clients=[], prices=[], invoices=[], estimates=[], projects=[
            dict(id="p", budget=999, calendarEvents=[self.event])])
        self.store.save(0, self.data)
        self.commands = []
        self.reply = {}
        self.discovered = []
        def bridge(command):
            self.commands.append(command)
            if command["action"] == "list":
                return [dict(id="demo", title="Demo", source="Synthetic")]
            if command["action"] == "delete":
                return [dict(id=row["id"], deleted=True) for row in command["events"]]
            if command["action"] == "discover":
                return self.discovered
            row, = command["events"]
            return [dict(id=row["id"], nativeID="native", value=row["local"]) | self.reply]
        self.service = CalendarSync(self.store, self.auth, bridge)

    def test_complete_helper_reply_survives_launcher_error(self):
        def launch(argv, **options):
            import subprocess
            pathlib.Path(argv[argv.index("--stdout")+1]).write_text("[]")
            if options.get("check"):
                raise subprocess.CalledProcessError(1, argv)
            return subprocess.CompletedProcess(argv, 1)
        with patch("backend.calendar_sync.platform.system", return_value="Darwin"), \
             patch("backend.calendar_sync.HELPER_APP", pathlib.Path(self.store.path).parent), \
             patch("backend.calendar_sync.subprocess.run", side_effect=launch) as launched:
            self.assertEqual(apple_bridge({"action":"list"}), [])
            launched.assert_called_once()

    def test_scope_and_round_trip(self):
        self.service.run("legacy")
        self.assertFalse(self.commands)
        self.service.configure("legacy", "demo")
        other = self.auth.create_company(self.owner, {"name":"Other"})
        with self.assertRaisesRegex(BridgeError, "in_use"):
            self.service.configure(other, "demo")
        self.assertFalse(self.service.status(other)["enabled"])
        self.service.run("legacy")
        outgoing = next(cmd for cmd in reversed(self.commands) if cmd["action"]=="sync")["events"][0]
        self.assertEqual(outgoing["local"], event_fields(self.event))
        self.assertNotIn("budget", str(outgoing))
        self.assertEqual(self.store.read()["revision"], 1)
        moved = dict(outgoing["local"], start=110)
        self.reply = dict(value=moved)
        self.service.run("legacy")
        state = self.store.read()
        self.assertEqual(state["revision"], 2)
        self.assertEqual(appointments(state["data"])[self.event["id"]]["start"], 110)
        self.service.configure("legacy", None)
        self.commands.clear()
        self.service.run("legacy")
        self.assertFalse(self.commands)

    def test_connection_status_after_login_restart_and_lost_access(self):
        from fastapi.testclient import TestClient
        from backend.main import create_app

        creds = dict(email="owner@example.test",password="synthetic-password")
        self.auth.register(dict(**creds,name="Demo",company="Test",language="en"))
        available = True
        permission = True

        def bridge(command):
            if command["action"] in ("authorize","list"):
                if not permission:
                    raise BridgeError("permission")
                return [{"id":"demo","title":"Synthetic","source":"Test"}] if available else []
            return self.service.bridge(command)

        def new_client():
            with patch("backend.main.CalendarSync",side_effect=lambda store,auth:CalendarSync(store,auth,bridge)):
                app=create_app(self.store)
            client=TestClient(app,base_url="http://127.0.0.1:8765",headers={"X-FoxFix":"local"})
            self.addCleanup(client.close)
            client.post("/api/auth/login",json=creds).raise_for_status()
            return client

        client = new_client()
        root = "/api/calendar/"
        self.assertEqual(client.get(root+"status").json()["connection"],"disconnected")
        client.post(root+"calendars",json={}).raise_for_status()
        client.post(root+"connection",json={"calendar":"demo"}).raise_for_status()
        synced = client.post(root+"sync",json={}).json()["synced"]
        self.assertIsInstance(synced,int)
        client.post("/api/auth/logout").raise_for_status()
        client = new_client()
        self.assertEqual(client.get(root+"status").json()["connection"],"connected")
        self.assertEqual(client.get(root+"status").json()["synced"],synced)
        permission = False
        self.assertEqual(client.get(root+"status").json()["connection"],"reconnect")
        permission = True
        available = False
        self.assertEqual(client.get(root+"status").json()["connection"],"reconnect")
        available = True
        client.post(root+"connection",json={"calendar":"demo"}).raise_for_status()
        self.assertEqual(client.get(root+"status").json()["synced"],synced)
        client.post(root+"connection",json={"calendar":None}).raise_for_status()
        self.assertEqual(new_client().get(root+"status").json()["connection"],"disconnected")
        self.assertIn(self.event["id"],appointments(self.store.read()["data"]))

    def test_conflict_and_missing(self):
        self.service.configure("legacy","demo")
        self.service.run("legacy")
        eid = self.event["id"]
        self.reply = dict(issue="conflict", value=dict(event_fields(self.event), start=120))
        self.service.run("legacy")
        status = self.service.status("legacy")
        self.assertEqual(status["issues"][eid], "conflict")
        choice = dict(id=eid, choice="apple", revision=1, token=status["tokens"][eid])
        with self.assertRaisesRegex(BridgeError, "retry"):
            self.service.resolve("legacy", dict(choice, token="stale"))
        self.service.resolve("legacy", choice)
        self.assertEqual(appointments(self.store.read()["data"])[eid]["start"],120)
        self.reply = dict(issue="missing", value=None)
        self.service.run("legacy")
        self.assertNotIn(eid, appointments(self.store.read()["data"]))
        self.assertFalse(self.service.status("legacy")["issues"])
        self.service.run("legacy")
        self.assertNotIn(eid, appointments(self.store.read()["data"]))

    def test_confirmed_deletion_retries_after_restart(self):
        self.service.configure("legacy", "demo")
        self.service.run("legacy")
        eid = self.event["id"]
        with self.assertRaisesRegex(BridgeError,"retry"):
            self.service.delete("legacy",dict(id=eid,revision=0))
        self.service.delete("legacy",dict(id=eid,revision=1))
        self.assertNotIn(eid, appointments(self.store.read()["data"]))
        bridge = self.service.bridge
        self.service.bridge = lambda command: []
        self.service.run("legacy")
        self.assertEqual(self.service.status("legacy")["error"],"delete_pending")
        self.service = CalendarSync(self.store,self.auth,bridge)
        self.service.run("legacy")
        self.service.run("legacy")
        removed = [cmd for cmd in self.commands if cmd["action"]=="delete"]
        self.assertEqual(len(removed),1)
        self.assertEqual(removed[0]["calendar"],"demo")
        self.assertEqual(removed[0]["events"][0]["nativeID"],"native")

    def test_imported_event_deleted_on_device(self):
        self.data["projects"]=[]
        self.store.save(1,self.data)
        self.service.configure("legacy","demo")
        self.discovered=[dict(nativeID="native",externalID="uid",value=event_fields(self.event))]
        self.service.run("legacy")
        self.reply=dict(issue="missing",value=None)
        self.service.run("legacy")
        self.assertEqual(len(self.store.read()["data"]["calendarEvents"]),1)
        self.discovered=[]
        self.service.run("legacy")
        self.assertFalse(self.store.read()["data"]["calendarEvents"])
        self.assertFalse(any(cmd["action"]=="delete" for cmd in self.commands))

    def test_concurrent_edit_and_second_workspace(self):
        cid = self.auth.create_company(self.owner, {"name":"Second"})
        identity = dict(self.owner, company_id=cid)
        self.auth.save_state(self.store, identity, 0, self.data)
        self.service.configure(cid,"demo")
        original = self.service.bridge
        moved = dict(event_fields(self.event), start=125)
        self.reply = dict(value=moved)
        def concurrent(command):
            if command["action"] != "sync":
                return original(command)
            data = self.auth.read_state(self.store, cid)["data"]
            data["projects"][0]["name"] = "Concurrent edit"
            self.auth.save_state(self.store, identity, 1, data)
            return original(command)
        self.service.bridge = concurrent
        with self.assertRaisesRegex(BridgeError, "retry"):
            self.service.run(cid)
        self.service.bridge = original
        self.service.run(cid)
        updated = self.auth.read_state(self.store, cid)
        self.assertEqual(updated["revision"], 3)
        self.assertEqual(updated["data"]["projects"][0]["name"], "Concurrent edit")
        self.assertEqual(appointments(updated["data"])[self.event["id"]]["start"],125)
        self.assertEqual(self.store.read()["data"], self.data)

    def test_discover_without_project_and_assign_later(self):
        self.data["projects"] = []
        self.store.save(1, self.data)
        self.service.configure("legacy", "demo")
        fields = event_fields(self.event)
        self.discovered = [dict(nativeID="native", externalID="ical-uid", value=fields)] * 2
        self.service.run("legacy")
        state = self.store.read()
        event, = state["data"]["calendarEvents"]
        eid = event["id"]
        self.assertEqual(event_fields(event), fields)
        self.service.run("legacy")
        self.assertEqual(self.store.read(), state)
        state["data"]["projects"] = [{"id":"new","calendarEvents":[state["data"]["calendarEvents"].pop()]}]
        self.store.save(state["revision"],state["data"])
        self.reply = dict(value=dict(fields, start=110))
        self.service.run("legacy")
        result = self.store.read()["data"]
        self.assertEqual(result["calendarEvents"], [])
        self.assertEqual(appointments(result)[eid]["start"], 110)
        self.assertEqual(len(appointments(result)), 1)
        self.assertEqual(self.commands[-2]["events"][0]["externalID"], "ical-uid")

    def test_invalid_and_duplicate_rows(self):
        for changes in ({"end":50},{"done":1},{"title":" "},{"id":"bad"}):
            with self.assertRaises(ValueError):
                appointments({"projects":[{"calendarEvents":[self.event | changes]}]})
        with self.assertRaises(ValueError):
            appointments({"projects":[{"calendarEvents":[self.event,self.event]}]})
