from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient
from backend.main import create_app
from backend.storage import Store


class EmailVerificationTests(unittest.TestCase):
    def test_local_delivery_expiration_replacement_and_consumption(self):
        mailbox = []
        with TemporaryDirectory() as folder:
            store = Store(Path(folder) / "synthetic.db")
            app = create_app(store, deliver_verification=lambda email,token: mailbox.append((email,token)))
            headers = {"X-Company-Id":"legacy","X-FoxFix":"local"}
            with TestClient(app, base_url="http://127.0.0.1:8765", headers=headers) as client:
                url = "/api/v1/account/email-verification"
                self.assertEqual(client.post(url+"/request").status_code,401)
                client.post("/api/auth/register",json=dict(name="Demo",company="Synthetic",email="demo@example.test",
                            password="synthetic-password",language="ru")).raise_for_status()
                self.assertFalse(client.get(url).json()["verified"])
                self.assertEqual(client.post(url+"/request",headers={"X-Company-Id":"other"}).status_code,409)
                self.assertEqual(client.post(url+"/request").json(),{"verified":False})
                email, expired = mailbox.pop()
                self.assertEqual(email,"demo@example.test")
                self.assertEqual(client.post(url+"/request").status_code,429)
                with closing(store.connect()) as conn,conn:
                    conn.execute("UPDATE cm_email_verifications SET issued=0")
                self.assertEqual(client.post(url+"/confirm",json={"token":expired}).status_code,400)
                client.post(url+"/request").raise_for_status()
                _, token = mailbox.pop()
                self.assertEqual(client.post(url+"/confirm",json={"token":expired}).status_code,400)
                self.assertTrue(client.post(url+"/confirm",json={"token":token}).json()["verified"])
                self.assertEqual(client.post(url+"/confirm",json={"token":token}).status_code,400)
                self.assertTrue(client.get(url).json()["verified"])

    def test_address_changes_only_after_confirmation(self):
        mailbox = []
        with TemporaryDirectory() as folder:
            store = Store(Path(folder) / "synthetic.db")
            app = create_app(store, deliver_verification=lambda email,token: mailbox.append((email,token)))
            headers = {"X-Company-Id":"legacy","X-FoxFix":"local"}
            with TestClient(app, base_url="http://127.0.0.1:8765", headers=headers) as client:
                prefix = "/api/v1/account/email-verification"
                creds = dict(email="old@example.test",password="synthetic-password")
                client.post("/api/auth/register",json=dict(**creds,name="Demo",company="Test",language="en")).raise_for_status()
                new = dict(email="new@example.test",password=creds["password"])
                self.assertEqual(client.post(prefix+"/change",json=new|{"password":"incorrect"}).status_code,403)
                client.post(prefix+"/change",json=new).raise_for_status()
                email, token = mailbox.pop()
                self.assertEqual(email,new["email"])
                self.assertEqual(client.get(prefix).json()["email"],creds["email"])
                self.assertEqual(client.post(prefix+"/confirm",json={"token":token}).status_code,400)
                result = client.post(prefix+"/change/confirm",json={"token":token})
                self.assertEqual(result.json(),{"email":email,"verified":True})
                self.assertEqual(client.post(prefix+"/change/confirm",json={"token":token}).status_code,400)
                client.post("/api/auth/logout").raise_for_status()
                self.assertEqual(client.post("/api/auth/login",json=creds).status_code,401)
                client.post("/api/auth/login",json=new).raise_for_status()
