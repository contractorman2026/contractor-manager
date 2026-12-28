from contextlib import closing
from datetime import datetime, timezone
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import uuid
from xml.sax.saxutils import escape

from fastapi.testclient import TestClient

from backend.main import create_app
from backend.storage import Store

try:
    from cryptography.fernet import Fernet
    from icalendar import Calendar, Event
    from backend.icloud_calendar import BridgeError, ICloudCalendar, apple_url, authorization
except ModuleNotFoundError as error:
    if error.name not in ("cryptography", "icalendar"):
        raise
    Fernet = None


@unittest.skipUnless(Fernet is not None, "Install requirements-cloud.txt for iCloud tests")
class ICloudCalendarTests(unittest.TestCase):
    origin = "https://contractor.example.test"
    host = "https://p1-caldav.icloud.com"
    secret = "abcd-efgh-ijkl-mnop"

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.store = Store(Path(self.directory.name) / "test.db")
        self.key = Fernet.generate_key().decode()
        self.config = patch.dict(os.environ, FOXF_FIX_PUBLIC_ORIGIN=self.origin, FOXF_FIX_ICLOUD_KEY=self.key)
        self.config.start()
        self.addCleanup(self.config.stop)
        self.resources = {"1": {}, "2": {}}
        self.requests = []
        self.revoked = set()
        mock_dav = patch.object(ICloudCalendar, "request", autospec=True, side_effect=self.request)
        mock_dav.start()
        self.addCleanup(mock_dav.stop)

    def request(self, client, method, url, body=None, **headers):
        owner = next((i for i in self.resources if client.auth == authorization(f"{i}@example.test", self.secret)), None)
        if owner is None or owner in self.revoked:
            raise BridgeError("icloud_credentials")
        collection = f"/{owner}/calendars/work/"
        full_url = self.host + collection
        self.requests.append((owner, method, url))
        if method == "PROPFIND":
            if url == "https://caldav.icloud.com/":
                data = [(f"{self.host}/{owner}/principal/", f"<d:current-user-principal><d:href>/{owner}/principal/</d:href></d:current-user-principal>")]
            elif url == f"{self.host}/{owner}/principal/":
                data = [(url, f"<c:calendar-home-set><d:href>/{owner}/calendars/</d:href></c:calendar-home-set>")]
            else:
                self.assertEqual(url, f"{self.host}/{owner}/calendars/")
                data = [(full_url, f"<d:displayname>Company {owner}</d:displayname><d:resourcetype><c:calendar/></d:resourcetype>"
                        "<d:current-user-privilege-set><d:privilege><d:write/></d:privilege></d:current-user-privilege-set>"),
                        (full_url + "readonly/", "<d:resourcetype><c:calendar/></d:resourcetype>")]
        else:
            self.assertTrue(url.startswith(full_url))
            resources = self.resources[owner]
            if method == "PUT":
                actual = resources.get(url)
                if actual:
                    self.assertEqual(headers["If-Match"], actual[0])
                else:
                    self.assertEqual(headers["If-None-Match"], "*")
                resources[url] = ('"v2"', body)
                return 204, url, b""
            if method == "DELETE":
                self.assertEqual(headers["If-Match"], resources[url][0])
                del resources[url]
                return 204, url, b""
            self.assertEqual(method, "REPORT")
            data = [(href.replace(self.host, "https://caldav.icloud.com"),
                     f"<d:getetag>{etag}</d:getetag><c:calendar-data>{escape(ics.decode())}</c:calendar-data>")
                    for href, (etag, ics) in resources.items()]
        xml = '<d:multistatus xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">' + "".join(
            f"<d:response><d:href>{href}</d:href><d:propstat><d:prop>{props}</d:prop>"
            "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>" for href, props in data) + "</d:multistatus>"
        return 207, url, xml.encode()

    def owner(self, number, *, action="register"):
        if not hasattr(self, "app"):
            self.app = create_app(self.store)
        client = TestClient(self.app, base_url=self.origin, headers={"X-FoxFix": "local"})
        self.addCleanup(client.close)
        auth = dict(name="Owner", company=f"Company {number}", language="en",
                    email=f"owner{number}@example.test", password="synthetic-password")
        result = client.post("/api/auth/" + action, json=auth)
        result.raise_for_status()
        self.assertIn("Secure", result.headers["set-cookie"])
        profile = client.get("/api/auth/status").json()["profile"]
        self.assertTrue(profile["icloudCalendarAccess"])
        self.assertFalse(profile["localCalendarAccess"])
        client.headers["X-Company-Id"] = profile["companyId"]
        return client

    def seed(self, owner, title):
        event = Event()
        event.add("uid", f"{owner}-native")
        event.add("summary", title)
        event.add("dtstart", datetime(2026, 12, 16, 9, tzinfo=timezone.utc))
        event.add("dtend", datetime(2026, 12, 16, 10, tzinfo=timezone.utc))
        doc = Calendar()
        doc.add("version", "2.0")
        doc.add("prodid", "-//Calendar test//EN")
        doc.add_component(event)
        self.resources[owner][f"{self.host}/{owner}/calendars/work/native.ics"] = ('"v1"', doc.to_ical())

    def connect(self, client, owner):
        credentials = {"email": f"{owner}@example.test", "password": self.secret}
        choices = client.post("/api/calendar/calendars", json=credentials)
        choices.raise_for_status()
        self.assertEqual([row["title"] for row in choices.json()], [f"Company {owner}"])
        connected = client.post("/api/calendar/connection", json={**credentials, "calendar": choices.json()[0]["id"]})
        connected.raise_for_status()
        self.assertNotIn(self.secret, connected.text)
        client.post("/api/calendar/sync", json={}).raise_for_status()

    def test_independent_accounts_round_trip_disconnect_and_revocation(self):
        first, second = self.owner(1), self.owner(2)
        self.seed("1", "First appointment")
        self.seed("2", "Second appointment")
        self.connect(first, 1)
        self.connect(second, 2)
        wrong = second.get("/api/calendar/status", headers={"X-Company-Id": first.headers["X-Company-Id"]})
        self.assertEqual(wrong.status_code, 409)
        for client, title in [(first, "First appointment"), (second, "Second appointment")]:
            state = client.get("/api/state").json()
            event, = state["data"]["calendarEvents"]
            self.assertEqual(event["title"], title)
        state = first.get("/api/state").json()
        state["data"]["calendarEvents"][0]["title"] = "Updated visit"
        first.put("/api/state", json=state).raise_for_status()
        first.post("/api/calendar/sync", json={}).raise_for_status()
        self.assertIn(b"Updated visit", next(iter(self.resources["1"].values()))[1])
        self.assertIn(b"Second appointment", next(iter(self.resources["2"].values()))[1])
        with closing(self.store.connect()) as c:
            owner, encrypted = c.execute("SELECT icloud_owner,icloud_secret FROM cm_calendar_links WHERE company='legacy'").fetchone()
            self.assertNotIn(self.secret.encode(), encrypted)
            self.assertEqual(owner, "owner")
        self.revoked.add("2")
        self.assertEqual(second.post("/api/calendar/sync", json={}).status_code, 409)
        self.assertEqual(second.get("/api/calendar/status").json()["connection"], "reconnect")
        state = first.get("/api/state").json()
        event = state["data"]["calendarEvents"][0]
        first.delete("/api/v1/appointments/" + event["id"], params={"revision": state["revision"]}).raise_for_status()
        first.post("/api/calendar/sync", json={}).raise_for_status()
        self.assertEqual(self.resources["1"], {})
        first.post("/api/calendar/connection", json={"calendar": None}).raise_for_status()
        self.requests.clear()
        first.post("/api/calendar/sync", json={}).raise_for_status()
        self.assertEqual(self.requests, [])
        with closing(self.store.connect()) as c:
            self.assertEqual(c.execute("SELECT icloud_secret FROM cm_calendar_links WHERE company='legacy'").fetchone(), (None,))

    def test_cloud_rejects_foreign_hosts_and_cross_company_selection(self):
        for url in ("http://caldav.icloud.com/", "https://icloud.com.example.test/", "https://p1-caldav.icloud.com:8443/foo"):
            with self.assertRaises(BridgeError):
                apple_url(self.host, url)
        client = self.owner(1)
        result = client.post("/api/calendar/connection", json={"email": "1@example.test", "password": self.secret,
                                                              "calendar": f"{self.host}/2/calendars/work/"})
        self.assertEqual(result.status_code, 409)
        self.assertEqual(client.get("/api/calendar/status").json()["connection"], "disconnected")

    def test_local_create_then_remote_edit_survives_restart(self):
        client = self.owner(1)
        eid = str(uuid.uuid4())
        start = int(datetime(2026, 12, 16, 9, tzinfo=timezone.utc).timestamp())
        state = dict(clients=[], estimates=[], invoices=[], prices=[], calendarEvents=[
            dict(id=eid, title="Visit from app", address="Demo", start=start, end=start+3600, done=False)])
        client.put("/api/state", json={"revision":0, "data":state}).raise_for_status()
        self.connect(client, 1)
        client.post("/api/calendar/sync", json={}).raise_for_status()
        (href, (_, ics)), = self.resources["1"].items()
        event_file = Calendar.from_ical(ics)
        event = event_file.walk("VEVENT")[0]
        event.pop("SUMMARY")
        event.add("summary", "Renamed on Apple")
        self.resources["1"][href] = ('"changed"', event_file.to_ical())
        self.app = create_app(self.store)
        restarted = self.owner(1, action="login")
        self.assertEqual(restarted.get("/api/calendar/status").json()["connection"], "connected")
        restarted.post("/api/calendar/sync", json={}).raise_for_status()
        result, = restarted.get("/api/state").json()["data"]["calendarEvents"]
        self.assertEqual((result["id"], result["title"]), (eid, "Renamed on Apple"))


if __name__ == "__main__":
    unittest.main()
