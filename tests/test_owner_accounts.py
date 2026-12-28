from contextlib import ExitStack
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from fastapi.testclient import TestClient
from backend.main import create_app
from backend.storage import Store


class OwnerIsolation(unittest.TestCase):
    def test_local_calendar_access_requires_the_designated_owner(self):
        with TemporaryDirectory() as folder, ExitStack() as stack:
            store = Store(Path(folder)/"test.db")
            def browser(app):
                return stack.enter_context(TestClient(
                    app, base_url="http://127.0.0.1:8765", headers={"X-FoxFix":"local"}))
            initial = create_app(store)
            for number in (1, 2):
                client = browser(initial)
                client.post("/api/auth/register", json=dict(
                    email=f"owner{number}@example.test", password="synthetic-password",
                    name=f"Owner {number}",company=f"Company {number}",language="en")).raise_for_status()
                self.assertEqual(client.get("/api/auth/status").json()["profile"]["localCalendarAccess"], number == 1)
            create_app(store, local_calendar_owner_id=2)
            restarted = create_app(store)
            for number in (1, 2):
                client = browser(restarted)
                client.post("/api/auth/login", json=dict(email=f"owner{number}@example.test",
                            password="synthetic-password")).raise_for_status()
                profile = client.get("/api/auth/status").json()["profile"]
                client.headers["X-Company-Id"] = profile["companyId"]
                self.assertEqual(profile["localCalendarAccess"], number == 2)
                self.assertEqual(client.get("/api/calendar/status").status_code, 200 if number == 2 else 403)

    def test_two_owners_across_account_lifecycle(self):
        with TemporaryDirectory() as folder, ExitStack() as stack:
            mailbox = {}
            store = Store(Path(folder)/"test.db")
            app = create_app(store, deliver_verification=mailbox.__setitem__)
            def browser():
                return stack.enter_context(TestClient(app,base_url="http://127.0.0.1:8765",headers={"X-FoxFix":"local"}))
            a,b = browser(),browser()
            company_ids = []
            accounts = []
            for browser_client, name in [(a,"First"),(b,"Second")]:
                credentials = dict(email=name.lower()+"@example.test",password="synthetic-password-"+name)
                result = browser_client.post("/api/auth/register",json=credentials|dict(name=name,company=name,language="es"))
                result.raise_for_status()
                accounts.append((credentials,result.json()["recoveryKey"]))
                profile = browser_client.get("/api/auth/status").json()["profile"]
                self.assertEqual((profile["name"],profile["email"]),(name,credentials["email"]))
                cid = profile["companyId"]
                company_ids.append(cid)
                browser_client.headers["X-Company-Id"] = cid
                state = dict(clients=[dict(id="same",name=name)],prices=[],estimates=[],invoices=[],
                             contracts=[dict(id="same",status="Signed")])
                browser_client.put("/api/state",json=dict(revision=0,data=state)).raise_for_status()
                browser_client.put("/api/v1/contracts/same/signed-file?revision=1",headers={"Content-Type":"application/pdf"},
                                   content=b"%PDF-"+name.encode()).raise_for_status()
            self.assertNotEqual(*company_ids)
            for client, own, foreign in [(a,*company_ids),(b,*reversed(company_ids))]:
                companies = client.get("/api/v1/companies").json()
                self.assertEqual([r["id"] for r in companies],[own])
                self.assertEqual(client.post("/api/v1/companies/switch",json={"id":foreign}).status_code,400)
                for route in ["/api/state","/api/v1/clients","/api/v1/contracts/same/signed-file","/api/v1/account/export"]:
                    self.assertEqual(client.get(route,headers={"X-Company-Id":foreign}).status_code,409)
            self.assertEqual(b.post("/api/calendar/calendars",json={}).status_code,403)
            creds, key = accounts[1]
            url = "/api/v1/account/email-verification"
            b.post(url+"/request").raise_for_status()
            self.assertEqual(a.post(url+"/confirm",json={"token":mailbox[creds["email"]]}).status_code,400)
            b.post(url+"/confirm",json={"token":mailbox[creds["email"]]}).raise_for_status()
            self.assertFalse(a.get(url).json()["verified"])
            b.post("/api/auth/language",json={"language":"ru"}).raise_for_status()
            self.assertEqual(a.get("/api/auth/status").json()["profile"]["language"],"es")
            recovery=dict(email=creds["email"],password="new-synthetic-password",key=accounts[0][1])
            self.assertEqual(b.post("/api/auth/reset",json=recovery).status_code,400)
            b.post("/api/auth/reset",json=recovery|{"key":key}).raise_for_status()
            a.get("/api/v1/companies").raise_for_status()
            self.assertEqual(b.get("/api/v1/companies").status_code,401)
            b.post("/api/auth/login",json=recovery).raise_for_status()
            extra=b.post("/api/v1/companies",json={"name":"Second company"}).json()["id"]
            self.assertEqual(a.post("/api/v1/companies/switch",json={"id":extra}).status_code,400)
            export=b.get("/api/v1/account/export")
            export.raise_for_status()
            with ZipFile(BytesIO(export.content)) as archive:
                self.assertEqual({n.split("/")[0] for n in archive.namelist()},{"account.json",extra,company_ids[1]})
                doc=json.loads(archive.read(company_ids[1]+"/workspace.json"))
                self.assertEqual(doc["data"]["clients"][0]["name"],"Second")
                self.assertEqual(archive.read(company_ids[1]+"/files/"+doc["signedFiles"]["same"]+".pdf"),b"%PDF-Second")
            self.assertEqual(b.post("/api/v1/account/delete",json=dict(confirmEmail=creds["email"],password="wrong")).status_code,403)
            b.post("/api/v1/account/delete",json=dict(confirmEmail=creds["email"],password=recovery["password"])).raise_for_status()
            self.assertEqual(b.post("/api/auth/login",json=recovery).status_code,401)
            self.assertEqual(a.get("/api/v1/contracts/same/signed-file").content,b"%PDF-First")
            a.post("/api/v1/account/delete",json=dict(confirmEmail=accounts[0][0]["email"],password=accounts[0][0]["password"])).raise_for_status()
            b.post("/api/auth/register",json=creds|dict(name="New",company="New",language="en")).raise_for_status()
            fresh=b.get("/api/auth/status").json()["profile"]["companyId"]
            self.assertNotIn(fresh,company_ids)
            self.assertIsNone(b.get("/api/state",headers={"X-Company-Id":fresh}).json()["data"])
            self.assertTrue(b.get("/api/auth/status").json()["profile"]["localCalendarAccess"])
            restarted = stack.enter_context(TestClient(create_app(store),base_url="http://127.0.0.1:8765",
                                         headers={"X-FoxFix":"local","X-Company-Id":fresh}))
            restarted.post("/api/auth/login",json=creds).raise_for_status()
            self.assertTrue(restarted.get("/api/auth/status").json()["profile"]["localCalendarAccess"])
            self.assertEqual(restarted.get("/api/calendar/status").status_code,200)
