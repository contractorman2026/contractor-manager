import copy
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import create_app
from backend.storage import Store


class HistoryTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.client = TestClient(create_app(Store(Path(folder.name) / "test.db")),
                                 base_url="http://127.0.0.1:8765")
        self.addCleanup(self.client.close)
        self.headers = {"X-FoxFix": "local"}
        self.post("auth/register", dict(email="owner@example.test", name="Test", company="Test",
                                        language="en", password="local-test-password"))

    def post(self, route, data):
        response = self.client.post("/api/" + route, headers=self.headers, json=data)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def state(self):
        return self.client.get("/api/state", headers=self.headers).json()

    def put(self, revision, data, status=200):
        response = self.client.put("/api/state", headers=self.headers, json=dict(revision=revision, data=data))
        self.assertEqual(response.status_code, status, response.text)

    def test_replacement_and_stale_writes_in_both_companies(self):
        second = self.post("team/companies", {"name": "Second"})["id"]
        for cid in ("legacy", second):
            self.post("team/switch", {"id": cid})
            self.headers["X-Company-Id"] = cid
            contract = dict(id="contract", status="Draft", amount=125, scope=cid,
                            documentLanguage="es", companySnapshot={"name": cid})
            invoice = dict(id="invoice", schema=2, amount=125, payments=[])
            data = dict(clients=[], estimates=[], prices=[], invoices=[invoice], contracts=[contract])
            self.put(0, data)
            contract["status"] = "Signed"
            invoice["payments"].append(dict(amount=50, date="2026-12-01", method="Check"))
            self.put(1, data)
            saved = self.state()
            for mutation in (
                lambda x: x["contracts"].clear(), lambda x: x["contracts"][0].update(status="Draft"),
                lambda x: x["contracts"][0]["companySnapshot"].update(name="Changed"),
                lambda x: x["contracts"][0].update(documentLanguage="ru"),
                lambda x: x["invoices"].clear(), lambda x: x["invoices"][0].update(schema=1),
                lambda x: x["invoices"][0]["payments"].clear(),
                lambda x: x["invoices"][0]["payments"][0].update(date="2026-12-02"),
                lambda x: x["invoices"][0]["payments"].append(dict(amount=-50, date="2026-12-02")),
                lambda x: x["invoices"][0]["payments"].append(dict(amount=100, date="2026-12-02")),
                lambda x: x["invoices"][0].update(amount=1),
                lambda x: x["contracts"].append(dict(contract, status="Draft")),
            ):
                candidate = copy.deepcopy(data)
                mutation(candidate)
                self.put(2, candidate, 422)
                self.assertEqual(self.state(), saved)
            data["contracts"].append(dict(contract, id="copy", status="Draft"))
            invoice["payments"].append(dict(amount=75, date="2026-12-02", method="Cash"))
            self.put(2, data)
            self.put(2, saved["data"], 409)
            self.assertEqual(self.state(), dict(revision=3, data=data))
        self.post("team/switch", {"id": "legacy"})
        self.headers["X-Company-Id"] = "legacy"
        self.assertEqual(self.state()["data"]["contracts"][0]["scope"], "legacy")

    def test_legacy_paid_conversion_preserves_implicit_receipt(self):
        old = dict(id="old", status="Paid", items=[dict(qty=2, rate=25)],
                   materials=10, markup=10, discount=2.25, charges=[dict(amount=3)])
        data = dict(clients=[], estimates=[], prices=[], invoices=[old])
        self.put(0, data)
        self.put(1, dict(data, invoices=[]), 422)
        old["items"][0]["qty"] = 1
        self.put(1, data, 422)
        payment = dict(date="", method="Legacy", amount=60)
        new = dict(id="old", schema=2, status="Sent", amount=61.75, payments=[payment])
        data["invoices"] = [new]
        self.put(1, data, 422)
        payment["amount"] = 61.75
        self.put(1, data)
        self.assertEqual(self.state(), dict(revision=2, data=data))

    def test_approved_change_survives_snapshot_replacement_until_and_after_billing(self):
        second = self.post("team/companies", {"name":"Second"})["id"]
        for company in ("legacy", second):
            self.post("team/switch", {"id":company})
            self.headers["X-Company-Id"] = company
            original = dict(clients=[{"id":"client"}], estimates=[], invoices=[], prices=[],
                            contracts=[dict(id="contract", status="Signed", amount=10000,
                                            clientId="client", projectId="p")],
                            projects=[dict(id="p", clientId="client"),dict(id="other", clientId="client")])
            self.put(0, original)
            data = copy.deepcopy(original)
            order = dict(id="co",status="Draft",description=company,amountCents=200000)
            data["projects"][0]["changeOrders"] = [order]
            self.put(1, data)
            order.update(status="Approved",approvedDate="2026-12-08")
            self.put(2, data)
            self.put(2, original, 409)
            self.put(3, original, 422)
            for update in (dict(status="Draft"),dict(id="new"),dict(amountCents=100000),
                           dict(description="Revised"),dict(approvedDate="2026-12-09")):
                candidate = copy.deepcopy(data)
                candidate["projects"][0]["changeOrders"][0].update(update)
                self.put(3, candidate, 422)
            moved = copy.deepcopy(data)
            moved["projects"][1]["changeOrders"] = moved["projects"][0].pop("changeOrders")
            self.put(3, moved, 422)
            changed_client = copy.deepcopy(data)
            changed_client["projects"][0]["clientId"] = "other-client"
            self.put(3, changed_client, 422)
            self.assertEqual(self.state(),dict(revision=3,data=data))
            data["invoices"].append(dict(id="bill",schema=2,status="Sent",projectId="p",clientId="client",
                                         changeOrderId="co",amount=2000,payments=[]))
            self.put(3, data)
            self.put(4, original, 422)
            self.assertEqual(self.state(),dict(revision=4,data=data))
