from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import pathlib
import tempfile
import unittest

from fastapi.testclient import TestClient
from backend.main import create_app
from backend.storage import Store


class ContactApiTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = pathlib.Path(temp.name) / "test.db"
        app = create_app(Store(self.path))
        self.owner = TestClient(app, base_url="http://127.0.0.1:8765", headers={"X-FoxFix":"local"})
        self.addCleanup(self.owner.close)
        self.legacy = {"X-Company-Id":"legacy"}
        self.url = "/api/v1/clients"
        self.assertEqual(self.owner.get(self.url, headers=self.legacy).status_code, 401)
        response = self.owner.post("/api/auth/register", json=dict(name="Tester", company="Demo",
            email="owner@example.test", password="synthetic-password", language="en"))
        self.assertEqual(response.status_code, 200)
        self.data = dict(clients=[dict(id="same", name="First", privateNote="preserve")],
                         estimates=[], invoices=[], prices=[])
        self.assertEqual(self.owner.put("/api/state", headers=self.legacy,
            json=dict(revision=0,data=self.data)).status_code, 200)

    def test_client_delete_is_revision_and_company_scoped(self):
        url = self.url+"/same"
        self.assertEqual(self.owner.delete(url+"?revision=0",headers=self.legacy).status_code,409)
        other = self.owner.post("/api/v1/companies",headers=self.legacy,json={"name":"Other"}).json()["id"]
        self.owner.post("/api/v1/companies/switch",headers=self.legacy,json={"id":other}).raise_for_status()
        headers = {"X-Company-Id":other}
        self.owner.put("/api/state",headers=headers,json=dict(revision=0,data=self.data)).raise_for_status()
        self.assertEqual(self.owner.delete(url+"?revision=1",headers=self.legacy).status_code,409)
        self.owner.delete(url+"?revision=1",headers=headers).raise_for_status()
        self.assertEqual(self.owner.get(self.url,headers=headers).json()["items"],[])
        self.owner.post("/api/v1/companies/switch",headers=headers,json={"id":"legacy"}).raise_for_status()
        self.assertEqual(len(self.owner.get(self.url,headers=self.legacy).json()["items"]),1)
        self.owner.delete(url+"?revision=1",headers=self.legacy).raise_for_status()
        self.assertEqual(self.owner.delete(url+"?revision=2",headers=self.legacy).status_code,404)

    def test_client_delete_preserves_linked_documents(self):
        self.data["estimates"]=[dict(id="e",client=" FIRST ")]
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        result=self.owner.delete(self.url+"/same?revision=2",headers=self.legacy)
        self.assertEqual(result.status_code,409)
        self.assertEqual(result.json()["detail"],"Client has linked records")
        state=self.owner.get("/api/state",headers=self.legacy).json()
        self.assertEqual(state["revision"],2)
        self.assertEqual(state["data"]["estimates"],self.data["estimates"])
        from backend.api_v1 import client_has_links
        for key in ("projects","invoices","contracts","archivedInvoices","calendarEvents","changeOrderHistory"):
            with self.subTest(key=key):
                self.assertTrue(client_has_links({key:[{"clientId":"same"}]},self.data["clients"][0]))
        self.assertTrue(client_has_links({},dict(id="same",expenses=[{"id":"expense"}])))

    def test_settings_history_revision_and_company_guard(self):
        self.data["contracts"] = [{"id":"signed","status":"Signed","companySnapshot":{"name":"Historical"}}]
        self.owner.put("/api/state", headers=self.legacy, json=dict(revision=1,data=self.data)).raise_for_status()
        url = "/api/v1/settings/company"
        brand = dict(revision=2,name="New brand",documentLanguage="es")
        self.assertEqual(self.owner.put(url,headers={"X-Company-Id":"other"},json=brand).status_code,409)
        self.assertEqual(self.owner.put(url,headers=self.legacy,json=brand|{"logo":"invalid"}).status_code,422)
        self.owner.put(url,headers=self.legacy,json=brand).raise_for_status()
        self.assertEqual(self.owner.put(url,headers=self.legacy,json=brand).status_code,409)
        self.assertEqual(self.owner.get(url,headers=self.legacy).json()["item"]["documentLanguage"],"es")
        template = dict.fromkeys(("contractorAddress","contractorPhone","insurance","warranty","permits","subcontractors","conditions"),"")
        url = "/api/v1/settings/contract-template"
        self.owner.put(url,headers=self.legacy,json=template|{"revision":3}).raise_for_status()
        self.assertEqual(self.owner.get(url,headers=self.legacy).json()["item"],template)
        self.assertEqual(self.owner.get("/api/state",headers=self.legacy).json()["data"]["contracts"],self.data["contracts"])

    def test_contact_rename_preserves_unambiguous_links(self):
        self.data.update(estimates=[dict(id="e",client=" FIRST ")],invoices=[dict(id="i",estimateId="e")])
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        self.owner.patch(self.url+"/same",headers=self.legacy,json=dict(revision=2,name="Changed")).raise_for_status()
        data = self.owner.get("/api/state",headers=self.legacy).json()["data"]
        for key in ("invoices","estimates"):
            self.assertEqual(data[key][0]["clientId"],"same")

    def test_project_removal_and_document_assignment(self):
        self.data.update(projects=[dict(id=k,clientId="same") for k in ("home","other")],
                         estimates=[dict(id="work",clientId="same",projectId="home")])
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        url = "/api/v1/projects/home"
        self.assertEqual(self.owner.delete(url+"?revision=2",headers=self.legacy).status_code,409)
        self.owner.put(url+"/assignments/estimate/work",headers=self.legacy,json=dict(revision=2,projectId="other")).raise_for_status()
        self.assertEqual(self.owner.delete(url+"?revision=2",headers=self.legacy).status_code,409)
        self.owner.delete(url+"?revision=3",headers=self.legacy).raise_for_status()
        data = self.owner.get("/api/state",headers=self.legacy).json()["data"]
        self.assertEqual([p["id"] for p in data["projects"]],["other"])
        self.assertEqual(data["estimates"][0]["projectId"],"other")

    def test_attach_saved_documents_to_later_project_preserves_history(self):
        payment = dict(date="2026-12-10",method="Cash",amount="25.00")
        self.data.update(
            estimates=[dict(id="e",clientId="same",status="Accepted",project="Original label",
                            items=[dict(qty=1,rate=100)]),
                       dict(id="draft",clientId="same",status="Draft",items=[dict(qty=1,rate=300)])],
            invoices=[dict(id="linked",estimateId="e",schema=2,status="Sent",amount="40.00",payments=[payment]),
                      dict(id="sibling",estimateId="e",status="Paid",items=[dict(qty=1,rate=10)]),
                      dict(id="standalone",clientId="same",schema=2,status="Sent",amount="20.00",
                           payments=[dict(date="2026-12-10",method="Cash",amount="5.00")])],
            contracts=[dict(id="signed",clientId="same",estimateId="e",status="Signed",amount="100.00")])
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        from uuid import uuid4
        pid=str(uuid4())
        url=f"/api/v1/projects/{pid}"
        self.owner.put(url,headers=self.legacy,json=dict(revision=2,clientId="same",name="Later project",
                                                        status="In Progress")).raise_for_status()
        self.assertEqual(self.owner.get(url+"/financial-summary",headers=self.legacy).json()["receivedCents"],0)
        def attach(kind,rid,revision):
            return self.owner.put(f"{url}/assignments/{kind}/{rid}",headers=self.legacy,
                                  json=dict(revision=revision,projectId=pid))
        self.assertEqual(attach("invoice","linked",2).status_code,409)
        attach("invoice","linked",3).raise_for_status()
        self.assertEqual(attach("invoice","linked",4).status_code,409)
        attach("invoice","standalone",4).raise_for_status()
        attach("estimate","draft",5).raise_for_status()
        result=self.owner.get(url+"/financial-summary",headers=self.legacy).json()
        self.assertEqual({k:result[k] for k in ("budgetCents","receivedCents","billedCents","unpaidInvoiceCents")},
                         dict(budgetCents=10000,receivedCents=4000,billedCents=7000,unpaidInvoiceCents=3000))
        data=self.owner.get("/api/state",headers=self.legacy).json()["data"]
        self.assertEqual(data["estimates"],[e|{"projectId":pid} for e in self.data["estimates"]])
        self.assertEqual(data["invoices"],self.data["invoices"][:2]+[self.data["invoices"][2]|{"projectId":pid}])
        self.assertEqual(data["contracts"],self.data["contracts"])

    def test_attach_rejects_conflicting_projects_and_clients(self):
        self.data["clients"].append(dict(id="other-client",name="Other"))
        self.data.update(projects=[dict(id="p",clientId="same"),dict(id="q",clientId="same"),
                                   dict(id="r",clientId="other-client")],
            estimates=[dict(id="e",clientId="same",status="Accepted",items=[dict(qty=1,rate=100)]),
                       dict(id="foreign",clientId="other-client",status="Accepted",items=[])],
            invoices=[dict(id="linked",estimateId="e",clientId="same",projectId="q",schema=2,status="Sent",amount=10),
                      dict(id="unassigned",estimateId="e",schema=2,status="Sent",amount=10)])
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        def attempt(project,kind,rid):
            return self.owner.put(f"/api/v1/projects/{project}/assignments/{kind}/{rid}",headers=self.legacy,
                                  json=dict(revision=2,projectId=project))
        self.assertEqual(attempt("p","invoice","unassigned").status_code,409)
        self.assertEqual(attempt("p","estimate","e").status_code,409)
        self.assertEqual(attempt("p","estimate","foreign").status_code,422)
        self.assertEqual(attempt("r","invoice","unassigned").status_code,422)
        self.assertEqual(self.owner.get("/api/state",headers=self.legacy).json()["revision"],2)
        attempt("q","estimate","e").raise_for_status()
        self.assertEqual(self.owner.get("/api/v1/projects/q/financial-summary",headers=self.legacy).json()["billedCents"],2000)

    def test_immutable_signed_pdf(self):
        self.data["contracts"] = [dict(id="c",status="Signed")]
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        url = "/api/v1/contracts/c/signed-file"
        headers = self.legacy | {"Content-Type":"application/pdf"}
        payload = b"%PDF-1.4\nSynthetic signed copy"
        self.assertEqual(self.owner.put(url+"?revision=1",headers=headers,content=payload).status_code,409)
        first = self.owner.put(url+"?revision=2",headers=headers,content=payload)
        first.raise_for_status()
        self.assertEqual(self.owner.put(url+"?revision=1",headers=headers,content=payload).json(),first.json())
        self.assertEqual(self.owner.put(url+"?revision=2",headers=headers,content=payload+b"!").status_code,409)
        self.assertEqual(self.owner.get(url,headers=self.legacy).content,payload)
        cid = self.owner.post("/api/v1/companies",headers=self.legacy,json={"name":"Other"}).json()["id"]
        self.owner.post("/api/v1/companies/switch",headers=self.legacy,json={"id":cid}).raise_for_status()
        other = {"X-Company-Id":cid}
        self.owner.put("/api/state",headers=other,json=dict(revision=0,data=self.data)).raise_for_status()
        self.assertEqual(self.owner.get(url,headers=other).status_code,404)
        self.assertEqual(self.owner.get(url,headers=self.legacy).status_code,409)

    def test_private_backup_restores_both_companies_and_rejects_missing_file(self):
        from backend.private_files import PrivateFiles
        from tools.backup_private_data import copy_data

        folder = self.path.parent / "copies"
        folder.mkdir()
        cid = self.owner.post("/api/v1/companies",headers=self.legacy,json={"name":"Other"}).json()["id"]
        self.data["contracts"] = [dict(id="same",status="Signed")]
        url = "/api/v1/contracts/same/signed-file"
        for company, revision in [("legacy",1), (cid,0)]:
            if company != "legacy":
                self.owner.post("/api/v1/companies/switch",headers=self.legacy,json={"id":cid}).raise_for_status()
            headers = {"X-Company-Id":company}
            self.owner.put("/api/state",headers=headers,json=dict(revision=revision,data=self.data)).raise_for_status()
            uploaded = self.owner.put(url+f"?revision={revision+1}",headers=headers|{"Content-Type":"application/pdf"},
                                      content=b"%PDF-1.4 "+company.encode())
            uploaded.raise_for_status()
        backup = copy_data(self.path, folder)
        blobs = PrivateFiles(self.path.parent / "PrivateFiles")
        (blobs.company_dir(cid) / uploaded.json()["version"]).unlink()
        with self.assertRaises(FileNotFoundError):
            copy_data(self.path, folder)
        self.assertEqual(list(folder.resolve().iterdir()),[backup])
        restored = copy_data(backup / "foxfix.db", folder)
        with TestClient(create_app(Store(restored / "foxfix.db")),base_url="http://127.0.0.1:8765",
                        headers={"X-FoxFix":"local"}) as client:
            client.post("/api/auth/login",json=dict(email="owner@example.test",password="synthetic-password")).raise_for_status()
            self.assertEqual(client.get(url,headers=self.legacy).content,b"%PDF-1.4 legacy")
            client.post("/api/v1/companies/switch",headers=self.legacy,json={"id":cid}).raise_for_status()
            self.assertEqual(client.get(url,headers={"X-Company-Id":cid}).content,b"%PDF-1.4 "+cid.encode())

    def test_create_replay_after_restart_and_company_isolation(self):
        headers = {**self.legacy,"Idempotency-Key":"creation-1"}
        body = {"revision":1,"name":"New contact"}
        original = self.owner.post(self.url,headers=headers,json=body)
        self.assertEqual(original.status_code,201)
        with TestClient(create_app(Store(self.path)),base_url="http://127.0.0.1:8765",
                        headers={"X-FoxFix":"local"}) as device:
            device.post("/api/auth/login",json=dict(email="owner@example.test",password="synthetic-password")).raise_for_status()
            repeat = device.post(self.url,headers=headers,json=body)
            self.assertEqual(repeat.status_code,201)
            self.assertEqual(repeat.json(),original.json())
            self.assertEqual(device.post(self.url,headers=headers,json=body|{"name":"Other"}).status_code,409)
            self.assertEqual(device.post(self.url,headers=self.legacy,json=body).status_code,422)
            self.assertEqual(device.post(self.url,headers=headers|{"Idempotency-Key":"another"},json=body).status_code,409)
            state = device.get(self.url,headers=self.legacy).json()
            self.assertEqual((state["revision"],len(state["items"])),(2,2))
            cid = device.post("/api/team/companies",headers=self.legacy,json={"name":"Another"}).json()["id"]
            device.post("/api/team/switch",headers=self.legacy,json={"id":cid}).raise_for_status()
            other = device.post(self.url,headers=headers|{"X-Company-Id":cid},json=body|{"revision":0})
            self.assertEqual(other.status_code,201)
            self.assertNotEqual(other.json()["item"]["id"],original.json()["item"]["id"])

    def test_simultaneous_create_with_one_key(self):
        ready = Barrier(2)
        def send(client):
            ready.wait(timeout=5)
            return client.post(self.url,headers={**self.legacy,"Idempotency-Key":"same-command"},
                               json={"revision":1,"name":"Only once"})
        with TestClient(self.owner.app,base_url="http://127.0.0.1:8765",headers={"X-FoxFix":"local"}) as other:
            other.post("/api/auth/login",json=dict(email="owner@example.test",password="synthetic-password")).raise_for_status()
            with ThreadPoolExecutor(max_workers=2) as pool:
                calls = [pool.submit(send,client) for client in (self.owner,other)]
                results = [call.result() for call in calls]
        self.assertEqual([r.status_code for r in results],[201,201])
        self.assertEqual(results[0].json(),results[1].json())
        state = self.owner.get("/api/state",headers=self.legacy).json()
        self.assertEqual(state["revision"],2)
        self.assertEqual([r["name"] for r in state["data"]["clients"]],["First","Only once"])

    def test_patch_and_concurrent_legacy_writer(self):
        url = self.url + "/same"
        self.assertEqual(self.owner.get(self.url, headers=self.legacy).json()["items"],
                         [{"id":"same","name":"First"}])
        updated = self.owner.patch(url, headers=self.legacy, json=dict(revision=1, name=" Updated "))
        self.assertEqual(updated.json(), dict(revision=2,item=dict(id="same",name="Updated")))
        self.assertEqual(self.owner.put("/api/state", headers=self.legacy,
            json=dict(revision=1,data=self.data)).status_code, 409)
        self.assertEqual(self.owner.patch(url, headers=self.legacy, json=dict(revision=1,phone="123")).status_code,409)
        for fields in ({"id":"other"}, {"name":" "}, {"name":None}, {}, {"expenses":[]}):
            self.assertEqual(self.owner.patch(url, headers=self.legacy, json=dict(revision=2,**fields)).status_code,422)
        state = self.owner.get("/api/state", headers=self.legacy).json()
        self.assertEqual(state["revision"],2)
        self.assertEqual(state["data"]["clients"][0]["privateNote"],"preserve")

    def test_two_sessions_edit_the_same_revision(self):
        other = TestClient(self.owner.app, base_url="http://127.0.0.1:8765", headers={"X-FoxFix":"local"})
        self.addCleanup(other.close)
        other.post("/api/auth/login",json=dict(email="owner@example.test",password="synthetic-password")).raise_for_status()
        ready = Barrier(2)
        def edit(client, name):
            url = self.url + "/same"
            revision = client.get(url,headers=self.legacy).json()["revision"]
            ready.wait(timeout=5)
            return client.patch(url,headers=self.legacy,json=dict(revision=revision,name=name))
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = [pool.submit(edit,self.owner,"First device"), pool.submit(edit,other,"Second device")]
            responses = [result.result() for result in results]
        self.assertEqual(sorted(response.status_code for response in responses), [200,409])
        winner = next(response.json() for response in responses if response.status_code==200)
        self.assertEqual(other.get(self.url+"/same",headers=self.legacy).json(),winner)
        self.assertEqual(winner["revision"],2)

    def test_company_boundaries(self):
        cid = self.owner.post("/api/team/companies",headers=self.legacy,json={"name":"Second"}).json()["id"]
        self.owner.post("/api/team/switch",headers=self.legacy,json={"id":cid}).raise_for_status()
        other = {"X-Company-Id":cid}
        url = self.url + "/same"
        self.assertEqual(self.owner.get(url,headers=other).status_code,404)
        self.assertEqual(self.owner.get(url).status_code,409)
        self.assertEqual(self.owner.get(url,headers=self.legacy).status_code,409)
        self.assertEqual(self.owner.patch(url,headers=self.legacy,json=dict(revision=1,name="Wrong")).status_code,409)
        self.data["clients"][0]["name"]="Second"
        self.owner.put("/api/state",headers=other,json=dict(revision=0,data=self.data)).raise_for_status()
        self.assertEqual(self.owner.get(url,headers=other).json()["item"]["name"],"Second")
        self.owner.post("/api/team/switch",headers=other,json={"id":"legacy"}).raise_for_status()
        self.assertEqual(self.owner.get(url,headers=self.legacy).json()["item"]["name"],"First")

    def test_contact_pages_and_ambiguous_legacy_ids(self):
        self.data["clients"] = [dict(id=1,name="Numeric"),dict(id="1",name="String"),dict(id="last",name="Last")]
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        first = self.owner.get(self.url+"?limit=2",headers=self.legacy).json()
        self.assertEqual(first["nextOffset"],2)
        last = self.owner.get(self.url+"?limit=2&offset=2",headers=self.legacy).json()
        self.assertEqual(last["items"],[dict(id="last",name="Last")])
        self.assertIsNone(last["nextOffset"])
        self.assertEqual(self.owner.get(self.url+"/1",headers=self.legacy).status_code,409)
        self.assertEqual(self.owner.get(self.url+"?limit=0",headers=self.legacy).status_code,422)

    def test_project_and_task_lifecycle(self):
        from uuid import uuid4
        project = "/api/v1/projects/"+str(uuid4())
        task = project+"/tasks/"+str(uuid4())
        details = dict(clientId="same",name="Remodel",start="2026-01-20",end="2026-01-25",revision=1)
        self.assertEqual(self.owner.put(project,headers=self.legacy,json=details|{"end":"2026-01-01"}).status_code,422)
        self.assertEqual(self.owner.put(project,headers=self.legacy,json=details|{"clientId":"absent"}).status_code,404)
        self.owner.put(project,headers=self.legacy,json=details).raise_for_status()
        self.assertEqual(self.owner.put(project,headers=self.legacy,json=details).status_code,409)
        self.owner.put(task,headers=self.legacy,json=dict(name="Visit",revision=2)).raise_for_status()
        self.owner.put(task,headers=self.legacy,json=dict(name="Visit",done=True,revision=3)).raise_for_status()
        self.owner.put(project,headers=self.legacy,json=details|{"revision":4,"name":"Kitchen"}).raise_for_status()
        self.assertEqual(self.owner.get(project+"/tasks",headers=self.legacy).json()["items"][0]["done"],True)
        self.assertEqual(self.owner.get("/api/v1/projects",headers=self.legacy).json()["items"][0]["name"],"Kitchen")
        self.assertEqual(self.owner.delete(task+"?revision=4",headers=self.legacy).status_code,409)
        self.assertEqual(self.owner.delete(task+"?revision=5",headers=self.legacy).json(),dict(revision=6))
        self.assertEqual(self.owner.get("/api/state",headers=self.legacy).json()["data"]["projects"][0]["tasks"],[])
        cid = self.owner.post("/api/team/companies",headers=self.legacy,json={"name":"Other"}).json()["id"]
        self.owner.post("/api/team/switch",headers=self.legacy,json={"id":cid}).raise_for_status()
        self.assertEqual(self.owner.get(project,headers={"X-Company-Id":cid}).status_code,404)
        self.assertEqual(self.owner.get(project+"/tasks",headers=self.legacy).status_code,409)

    def test_project_invoice_overall_capacity(self):
        from uuid import uuid4
        self.data.update(projects=[dict(id="p",clientId="same")],
            estimates=[dict(id="e",clientId="same",projectId="p",status="Accepted",items=[dict(qty=1,rate=100)])])
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        def body(revision,amount,status="Sent"):
            return dict(revision=revision,client="First",clientId="same",project="Project",projectId="p",
                        issue="2026-12-30",due="2026-12-31",amountCents=amount,status=status)
        first="/api/v1/invoices/"+str(uuid4())
        self.owner.put(first,headers=self.legacy,json=body(2,6000)).raise_for_status()
        second="/api/v1/invoices/"+str(uuid4())
        self.assertEqual(self.owner.put(second,headers=self.legacy,json=body(3,4001)).status_code,422)
        self.owner.put(second,headers=self.legacy,json=body(3,4001,"Draft")).raise_for_status()
        self.assertEqual(self.owner.patch(second+"/terms",headers=self.legacy,json=dict(revision=4,
            amountCents=4001,description="",instructions="",issue="2026-12-30",due="2026-12-31",status="Sent")).status_code,422)
        self.owner.patch(second+"/terms",headers=self.legacy,json=dict(revision=4,
            amountCents=4000,description="",instructions="",issue="2026-12-30",due="2026-12-31",status="Sent")).raise_for_status()
        totals=self.owner.get("/api/v1/projects/p/financial-summary",headers=self.legacy).json()
        self.assertEqual(totals["unbilledCents"],0)

    def test_private_project_files(self):
        from uuid import uuid4
        from io import BytesIO
        from PIL import Image
        url="/api/v1/projects/"+str(uuid4())
        self.owner.put(url,headers=self.legacy,json=dict(revision=1,clientId="same",name="Project")).raise_for_status()
        fid=str(uuid4())
        file=url+"/files/"+fid
        params=dict(revision=2,kind="photo",name="before.png",category="Before")
        self.assertEqual(self.owner.put(file,headers=self.legacy,params=params,content=b"bad").status_code,422)
        out=BytesIO()
        Image.new("RGB",(800,600),"red").save(out,format="PNG")
        original=out.getvalue()
        response=self.owner.put(file,headers=self.legacy,params=params,content=original)
        response.raise_for_status()
        self.assertEqual(self.owner.put(file,headers=self.legacy,params=params,content=original).status_code,200)
        self.assertEqual(self.owner.get(file,headers=self.legacy).content,original)
        thumb=self.owner.get(file+"?thumbnail=true",headers=self.legacy)
        self.assertEqual(thumb.status_code,200)
        self.assertEqual(Image.open(BytesIO(thumb.content)).size,(480,360))
        with TestClient(create_app(Store(self.path)),base_url="http://127.0.0.1:8765",headers={"X-FoxFix":"local"}) as restarted:
            restarted.post("/api/auth/login",json={"email":"owner@example.test","password":"synthetic-password"}).raise_for_status()
            self.assertEqual(restarted.get(file,headers=self.legacy).content,original)

        self.assertEqual(self.owner.delete(url+"?revision=2",headers=self.legacy).status_code,409)
        self.owner.patch(file,headers=self.legacy,json=dict(revision=2,name="after.png",category="After",description="Wall")).raise_for_status()
        self.assertEqual(self.owner.get(url+"/files",headers=self.legacy).json()["items"][0]["category"],"After")
        company=self.owner.post("/api/team/companies",headers=self.legacy,json={"name":"Other"}).json()["id"]
        self.owner.post("/api/team/switch",headers=self.legacy,json={"id":company}).raise_for_status()
        self.assertEqual(self.owner.get(file,headers={"X-Company-Id":company}).status_code,404)
        self.owner.post("/api/team/switch",headers={"X-Company-Id":company},json={"id":"legacy"}).raise_for_status()
        self.owner.delete(file+"?revision=2",headers=self.legacy).raise_for_status()
        self.assertEqual(self.owner.get(file,headers=self.legacy).status_code,404)
        items=self.owner.get(url+"/activity",headers=self.legacy).json()["items"]
        self.assertEqual([i.get("action") for i in items[:3]],["removed","changed","added"])

    def test_project_notes_and_activity_scope(self):
        from uuid import uuid4
        url="/api/v1/projects/"+str(uuid4())
        self.owner.put(url,headers=self.legacy,json=dict(revision=1,clientId="same",name="Project")).raise_for_status()
        note=url+"/notes/"+str(uuid4())
        body=dict(revision=2,title="Internal",text="Private note",pinned=True)
        saved=self.owner.put(note,headers=self.legacy,json=body).json()
        self.assertTrue(saved["item"]["created"])
        self.assertEqual(self.owner.put(note,headers=self.legacy,json=body).status_code,409)
        self.owner.put(note,headers=self.legacy,json=body|dict(revision=3,text="Edited")).raise_for_status()
        self.owner.delete(note+"?revision=4",headers=self.legacy).raise_for_status()
        items=self.owner.get(url+"/activity",headers=self.legacy).json()["items"]
        self.assertEqual([r.get("action") for r in items[:3]],["removed","changed","added"])
        self.assertEqual(items[-1]["kind"],"Project created")
        self.assertEqual(self.owner.delete(url+"/activity",headers=self.legacy).status_code,405)
        cid=self.owner.post("/api/team/companies",headers=self.legacy,json={"name":"Other"}).json()["id"]
        self.owner.post("/api/team/switch",headers=self.legacy,json={"id":cid}).raise_for_status()
        self.assertEqual(self.owner.get(url+"/activity",headers={"X-Company-Id":cid}).status_code,404)

    def test_extended_project_tasks(self):
        from uuid import uuid4
        project="/api/v1/projects/"+str(uuid4())
        first=project+"/tasks/"+str(uuid4())
        second=project+"/tasks/"+str(uuid4())
        self.owner.put(project,headers=self.legacy,json=dict(revision=1,clientId="same",name="Project")).raise_for_status()
        details=dict(name="Paint",description="Walls",priority="High",status="In Progress",start="2026-12-30",end="2027-01-03")
        self.assertEqual(self.owner.put(first,headers=self.legacy,json=dict(details,revision=2)|{"end":"2026-12-01"}).status_code,422)
        self.owner.put(first,headers=self.legacy,json=dict(details,revision=2)).raise_for_status()
        self.owner.put(second,headers=self.legacy,json=dict(name="Second",revision=3)).raise_for_status()
        self.owner.post(second+"/move",headers=self.legacy,json=dict(revision=4,direction="up")).raise_for_status()
        updated=self.owner.put(first,headers=self.legacy,json=dict(name="Paint",done=True,revision=5)).json()["item"]
        self.assertEqual(updated["priority"],"High")
        self.assertEqual(updated["description"],"Walls")
        self.assertEqual(updated["status"],"Completed")
        self.assertTrue(updated["completedDate"])
        rows=self.owner.get(project+"/tasks",headers=self.legacy).json()["items"]
        self.assertEqual([r["name"] for r in rows],["Second","Paint"])

    def test_v1_auth_company_and_module_routes_share_session(self):
        url = "/api/v1"
        self.assertEqual(self.owner.get(url+"/auth/status").json()["profile"]["companyId"],"legacy")
        self.assertEqual(self.owner.get(url+"/settings/modules",headers=self.legacy).json(),{"teamEnabled":False})
        self.assertEqual(self.owner.get(url+"/companies").status_code,409)
        cid = self.owner.post(url+"/companies",headers=self.legacy,json={"name":"Office"}).json()["id"]
        self.owner.post(url+"/companies/switch",headers=self.legacy,json={"id":cid}).raise_for_status()
        self.assertEqual(self.owner.get("/api/auth/status").json()["profile"]["companyId"],cid)
        self.assertEqual(self.owner.get(url+"/settings/modules",headers=self.legacy).status_code,409)
        self.owner.post(url+"/auth/logout").raise_for_status()
        self.assertEqual(self.owner.get(self.url,headers=self.legacy).status_code,401)
        self.owner.post(url+"/auth/login",json=dict(email="owner@example.test",password="synthetic-password")).raise_for_status()
        self.assertEqual(self.owner.get("/api/state",headers=self.legacy).json()["revision"],1)

    def test_internal_calendar_without_apple(self):
        from uuid import uuid4
        url = "/api/v1/appointments"
        eid = str(uuid4())
        project_id = str(uuid4())
        payload = dict(revision=1,title="Estimate",start=1793511000,end=1793514600,timeZone="America/New_York")
        self.assertEqual(self.owner.put(url+"/"+eid,headers=self.legacy,json=payload|{"timeZone":"Invalid/Zone"}).status_code,422)
        created = self.owner.put(url+"/"+eid,headers=self.legacy,json=payload)
        self.assertEqual(created.json()["item"]["projectId"],None)
        self.assertEqual(self.owner.get(url+"?start=1793514600",headers=self.legacy).json()["items"],[])
        self.owner.put("/api/v1/projects/"+project_id,headers=self.legacy,
                       json=dict(revision=2,name="New project",clientId="same")).raise_for_status()
        self.owner.put(url+"/"+eid,headers=self.legacy,json=payload|{"revision":3,"projectId":project_id}).raise_for_status()
        items = self.owner.get(url,headers=self.legacy).json()["items"]
        self.assertEqual(len(items),1)
        self.assertEqual((items[0]["id"],items[0]["projectId"],items[0]["timeZone"]),(eid,project_id,"America/New_York"))
        self.assertEqual(self.owner.delete(url+"/"+eid+"?revision=1",headers=self.legacy).status_code,409)
        self.owner.delete(url+"/"+eid+"?revision=4",headers=self.legacy).raise_for_status()
        self.assertEqual(self.owner.get(url,headers=self.legacy).json()["items"],[])

    def test_appointment_versions_with_independent_clients(self):
        from uuid import uuid4

        endpoint = "/api/v1/appointments/"
        first, second = (endpoint + str(uuid4()) for _ in range(2))
        fields = dict(title="Visit",start=100,end=200)
        self.owner.put(first,headers=self.legacy,json=fields|{"revision":1}).raise_for_status()
        self.owner.put(second,headers=self.legacy,json=fields|{"revision":2}).raise_for_status()
        version = self.owner.get(second,headers=self.legacy).headers["etag"]
        snapshot = self.owner.get("/api/state?includeAppointmentVersions=true",headers=self.legacy).json()
        event_id = second.rsplit("/",1)[1]
        self.assertEqual(snapshot["appointmentVersions"][event_id],version)
        self.assertNotIn("version",snapshot["data"]["calendarEvents"][1])
        with TestClient(create_app(Store(self.path)),base_url="http://127.0.0.1:8765",
                        headers=self.legacy|{"X-FoxFix":"local"}) as device:
            device.post("/api/auth/login",json=dict(email="owner@example.test",password="synthetic-password")).raise_for_status()
            first_version = device.get(first).headers["etag"]
            device.put(first,headers={"If-Match":first_version},json=fields|{"done":True}).raise_for_status()
            conditional = self.legacy | {"If-Match":version}
            updated = self.owner.put(second,headers=conditional,json=fields|{"title":"Revised"})
            updated.raise_for_status()
            self.assertEqual(device.put(second,headers={"If-Match":version},json=fields).status_code,412)
            self.assertEqual(device.delete(second,headers={"If-Match":version}).status_code,412)
            self.assertEqual(device.get(second).json()["item"]["title"],"Revised")
            device.delete(second,headers={"If-Match":updated.json()["item"]["version"]}).raise_for_status()
            self.assertEqual(self.owner.get(second,headers=self.legacy).status_code,404)
            self.assertEqual(self.owner.put(second,headers=conditional,json=fields).status_code,412)

    def test_appointment_retry_after_restart_does_not_reapply(self):
        from uuid import uuid4

        base = "/api/v1/appointments"
        endpoint = base + "/" + str(uuid4())
        key = {"Idempotency-Key":str(uuid4())}
        data = dict(title="Estimate visit",start=100,end=200,revision=1)
        saved = self.owner.put(endpoint,headers=self.legacy|key,json=data)
        saved.raise_for_status()
        old_version = saved.json()["item"]["version"]
        fresh = self.owner.put(endpoint,headers=self.legacy|{"If-Match":old_version},json=data|{"title":"Updated visit"})
        fresh.raise_for_status()
        with TestClient(create_app(Store(self.path)),base_url="http://127.0.0.1:8765",
                        headers=self.legacy|{"X-FoxFix":"local"}) as device:
            device.post("/api/auth/login",json=dict(email="owner@example.test",password="synthetic-password")).raise_for_status()
            replay = device.put(endpoint,headers=key,json=data)
            self.assertEqual(replay.json(),saved.json())
            self.assertEqual(device.put(endpoint,headers=key,json=data|{"title":"Different"}).status_code,409)
            actual = device.get(base).json()
            self.assertEqual(actual["revision"],fresh.json()["revision"])
            self.assertEqual(actual["items"],[fresh.json()["item"]])
            device.delete(endpoint,headers={"If-Match":fresh.json()["item"]["version"]}).raise_for_status()
            self.assertEqual(device.put(endpoint,headers=key,json=data).json(),saved.json())
            self.assertEqual(device.get(base).json()["items"],[])

    def test_business_expense_isolation_receipts_and_export(self):
        from io import BytesIO
        from uuid import uuid4
        from zipfile import ZipFile
        eid="biz-"+str(uuid4())
        record=dict(id=eid,date="2026-12-20",amountCents=12055,category="custom:Shop",
                    method="credit",vendor="=SUM(A1)",description="Synthetic",repeat="monthly")
        self.data.update(projects=[{"id":"p","clientId":"same"}],businessCategories=["Shop"])
        self.data["clients"][0]["expenses"]=[dict(id="supply",amount="10.11",projectId="p")]
        def save(rows,revision=1):
            return self.owner.put("/api/state",headers=self.legacy,
                json=dict(revision=revision,data=self.data|{"businessExpenses":rows}))
        for invalid in [dict(date="2026-02-30"),dict(amountCents=0),dict(amountCents=1.5),
                        dict(category="unknown"),dict(projectId="p"),dict(repeat="daily")]:
            self.assertEqual(save([record|invalid]).status_code,400)
        self.assertEqual(save([record,record]).status_code,400)
        save([record]).raise_for_status()
        self.assertEqual(save([]).status_code,409)
        self.assertEqual(Store(self.path).read()["data"]["businessExpenses"],[record])
        report="/api/v1/reports/actual-costs"
        self.assertEqual(self.owner.get(report,headers=self.legacy).json()["totalCents"],13066)
        self.assertEqual(self.owner.get(report+"?projectId=p",headers=self.legacy).json()["totalCents"],1011)
        url="/api/v1/expenses/"+eid+"/receipt"
        self.owner.put(url+"?revision=2",headers=self.legacy|{"Content-Type":"application/pdf"},
                       content=b"%PDF-1.4 synthetic").raise_for_status()
        save([record|dict(amountCents=5900)],2).raise_for_status()
        self.owner.get(url,headers=self.legacy).raise_for_status()
        response=self.owner.post("/api/v1/expenses/export",headers=self.legacy,
            json=dict(revision=3,header=["Column"]*9,selected=[[eid,"Business","Shop","Card"]]))
        response.raise_for_status()
        with ZipFile(BytesIO(response.content)) as archive:
            sheet=archive.read("xl/worksheets/expenses.xml")
            self.assertIn(b"<v>59.00</v>",sheet)
            self.assertIn(b"<t>=SUM(A1)</t>",sheet)
            self.assertNotIn(b"10.11",sheet)
        other=self.owner.post("/api/v1/companies",headers=self.legacy,json={"name":"Other"}).json()["id"]
        self.owner.post("/api/v1/companies/switch",headers=self.legacy,json={"id":other}).raise_for_status()
        headers={"X-Company-Id":other}
        self.assertEqual(self.owner.get(report,headers=headers).json()["totalCents"],0)
        self.assertEqual(self.owner.get(url,headers=headers).status_code,404)
        self.owner.post("/api/v1/companies/switch",headers=headers,json={"id":"legacy"}).raise_for_status()
        save([],3).raise_for_status()
        self.assertEqual(self.owner.get(url,headers=self.legacy).status_code,404)

    def test_expenses_legacy_and_exact_report(self):
        from uuid import uuid4
        self.data["clients"][0]["expenses"]=[{"id":"old","amount":0.10}]
        self.data["clients"].append({"id":"second","name":"Second"})
        self.data["projects"]=[{"id":"project","clientId":"same"},{"id":"foreign","clientId":"second"}]
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        url="/api/v1/expenses/"+str(uuid4())
        body=dict(revision=2,clientId="same",amountCents=20,category="labor",date="2026-12-09")
        self.assertEqual(self.owner.put(url,headers=self.legacy,json=body|{"projectId":"foreign"}).status_code,422)
        self.assertEqual(self.owner.put(url,headers=self.legacy,json=body|{"date":"bad"}).status_code,422)
        self.owner.put(url,headers=self.legacy,json=body|{"projectId":"project"}).raise_for_status()
        report=self.owner.get("/api/v1/reports/actual-costs",headers=self.legacy).json()
        self.assertEqual((report["totalCents"],report["categoryCents"]["materials"],report["categoryCents"]["labor"]),(30,10,20))
        self.assertEqual(self.owner.get("/api/v1/reports/actual-costs?projectId=project",headers=self.legacy).json()["totalCents"],20)
        self.owner.delete(url+"?revision=3",headers=self.legacy).raise_for_status()
        self.assertEqual(len(self.owner.get("/api/v1/expenses",headers=self.legacy).json()["items"]),1)

    def test_dashboard_expenses_from_saved_workspace(self):
        # Exercise expense persistence and the actual browser chart code together.
        import json
        import shutil
        import subprocess
        from uuid import uuid4
        self.data.update(projects=[dict(id="p",clientId="same")],
                         invoices=[dict(id="i",schema=2,status="Sent",amount="5550.00",
                           payments=[dict(date="2026-12-29",method="Cash",amount="5550.00")])])
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        for rev,project,amount,category in [(2,"p",25000,"materials"),(3,None,20000,"labor")]:
            self.owner.put("/api/v1/expenses/"+str(uuid4()),headers=self.legacy,
                           json=dict(revision=rev,clientId="same",projectId=project,amountCents=amount,
                                     category=category,date="2026-12-30")).raise_for_status()
        # Restart, so a stale UI snapshot cannot make this test pass.
        with TestClient(create_app(Store(self.path)),base_url="http://127.0.0.1:8765",
                        headers={"X-FoxFix":"local"}) as restarted:
            restarted.post("/api/auth/login",json=dict(email="owner@example.test",password="synthetic-password")).raise_for_status()
            state=restarted.get("/api/state?includeAppointmentVersions=true",headers=self.legacy).json()
            self.assertEqual([e["amount"] for e in state["data"]["clients"][0]["expenses"]],["250.00","200.00"])
            self.assertEqual(restarted.get("/api/v1/reports/actual-costs",headers=self.legacy).json()["totalCents"],45000)
        node=shutil.which("node")
        if node:
            result=subprocess.run([node,str(pathlib.Path(__file__).with_name("test_dashboard_expenses_js.cjs")),"--api-state"],
                                  input=json.dumps(state),text=True,capture_output=True,timeout=20)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_document_reads_keep_saved_versions_company_scoped(self):
        self.data.update(estimates=[dict(id="e",number="EST-1")],contracts=[dict(id="signed",status="Signed",terms="Original")],
                         invoices=[dict(id="bill",number="INV-1")],prices=[dict(id="pr",name="Visit")])
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        for route,key in (("estimates","estimates"),("contracts","contracts"),("invoices","invoices"),("price-book","prices")):
            url = "/api/v1/"+route
            record = self.data[key][0]
            self.assertEqual(self.owner.get(url,headers=self.legacy).json()["items"],[record])
            self.assertEqual(self.owner.get(url+"/"+record["id"],headers=self.legacy).json()["item"],record)
        cid = self.owner.post("/api/team/companies",headers=self.legacy,json={"name":"Other"}).json()["id"]
        self.owner.post("/api/team/switch",headers=self.legacy,json={"id":cid}).raise_for_status()
        self.assertEqual(self.owner.get("/api/v1/contracts/signed",headers={"X-Company-Id":cid}).status_code,404)

    def test_payment_retry_after_commit_and_overpayment(self):
        from uuid import uuid4
        self.data["invoices"]=[dict(id="bill",schema=2,status="Draft",amount="10.25",payments=[])]
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        url="/api/v1/invoices/bill/payments"
        key=url+"/"+str(uuid4())
        body=dict(revision=2,amountCents=1001,date="2026-12-09",method="Check")
        with TestClient(self.owner.app,base_url="http://127.0.0.1:8765",headers={"X-FoxFix":"local"}) as other:
            other.post("/api/auth/login",json=dict(email="owner@example.test",password="synthetic-password")).raise_for_status()
            ready=Barrier(2)
            def submit(client):
                ready.wait(timeout=5)
                return client.put(key,headers=self.legacy,json=body)
            with ThreadPoolExecutor(max_workers=2) as pool:
                calls=[pool.submit(submit,c) for c in (self.owner,other)]
                replies=[call.result() for call in calls]
            for reply in replies:
                self.assertEqual(reply.status_code,200)
                self.assertEqual((reply.json()["revision"],reply.json()["receivedCents"],reply.json()["outstandingCents"]),(3,1001,24))
        with TestClient(create_app(Store(self.path)),base_url="http://127.0.0.1:8765",headers={"X-FoxFix":"local"}) as restarted:
            restarted.post("/api/auth/login",json=dict(email="owner@example.test",password="synthetic-password")).raise_for_status()
            self.assertEqual(restarted.put(key,headers=self.legacy,json=body).json(),replies[0].json())
        self.assertEqual(self.owner.put(key,headers=self.legacy,json=body|{"amountCents":50}).status_code,409)
        final=url+"/"+str(uuid4())
        self.assertEqual(self.owner.put(final,headers=self.legacy,json=body|{"revision":3,"amountCents":25}).status_code,422)
        paid=self.owner.put(final,headers=self.legacy,json=body|{"revision":3,"amountCents":24}).json()
        self.assertEqual((paid["outstandingCents"],len(paid["items"])),(0,2))
        self.assertEqual(self.owner.get("/api/state",headers=self.legacy).json()["data"]["invoices"][0]["status"],"Sent")

    def test_void_payment_reopens_balance_and_archives_invoice_on_delete(self):
        from uuid import uuid4

        self.data["invoices"] = [dict(id="bill", number="INV-0010", schema=2,
                                      status="Sent", amount="10.25", payments=[])]
        self.owner.put("/api/state", headers=self.legacy, json=dict(revision=1, data=self.data)).raise_for_status()
        url = "/api/v1/invoices/bill"
        payment_url = url + "/payments/" + str(uuid4())
        body = dict(revision=2, amountCents=1025, date="2026-12-09", method="Check")
        self.owner.put(payment_url, headers=self.legacy, json=body).raise_for_status()
        self.assertEqual(self.owner.delete(url + "?revision=3", headers=self.legacy).status_code, 409)
        state = self.owner.get("/api/state", headers=self.legacy).json()
        state["data"]["invoices"][0]["payments"][0]["voidedAt"] = "forged"
        self.assertEqual(self.owner.put("/api/state", headers=self.legacy, json=state).status_code, 422)
        void_url = url + "/payments/0/void"
        self.assertEqual(self.owner.post(void_url, headers=self.legacy, json={"revision":2}).status_code, 409)
        result = self.owner.post(void_url, headers=self.legacy, json={"revision":3}).json()
        self.assertEqual((result["revision"], result["receivedCents"], result["outstandingCents"]), (4, 0, 1025))
        self.assertTrue(result["items"][0]["voidedAt"])
        self.assertEqual(self.owner.post(void_url, headers=self.legacy, json={"revision":3}).json(), result)
        self.assertEqual(self.owner.put(payment_url, headers=self.legacy, json=body).json(), result)
        self.assertEqual(self.owner.delete(url + "?revision=4", headers=self.legacy).status_code, 200)
        snapshot = self.owner.get("/api/state", headers=self.legacy).json()
        self.assertEqual(snapshot["data"]["invoices"], [])
        self.assertEqual(snapshot["data"]["archivedInvoices"][0]["payments"][0]["voidedAt"],
                         result["items"][0]["voidedAt"])
        snapshot["data"]["archivedInvoices"].clear()
        self.assertEqual(self.owner.put("/api/state", headers=self.legacy, json=snapshot).status_code, 422)

    def test_legacy_receipts_and_payment_company_isolation(self):
        from uuid import uuid4
        self.data["invoices"]=[dict(id="old",status="Paid",items=[dict(qty=2,rate="10.25")])]
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        url="/api/v1/invoices/old/payments"
        old=self.owner.get(url,headers=self.legacy).json()
        self.assertEqual((old["receivedCents"],old["outstandingCents"],old["items"][0]["method"]),(2050,0,"Legacy"))
        body=dict(revision=2,amountCents=100,date="2026-12-09",method="Cash")
        command=url+"/"+str(uuid4())
        self.assertEqual(self.owner.put(command,headers=self.legacy,json=body).status_code,409)
        cid = self.owner.post("/api/team/companies",headers=self.legacy,json={"name":"Other"}).json()["id"]
        self.owner.post("/api/team/switch",headers=self.legacy,json={"id":cid}).raise_for_status()
        self.assertEqual(self.owner.put(command,headers={"X-Company-Id":cid},json=body).status_code,404)

    def test_remaining_estimate_capacity(self):
        self.data["estimates"]=[dict(id="estimate",items=[{"qty":"1.5","rate":"10.01"}],
                                     materials="2.20",markup=10,discount="1.00",charges=[{"amount":"0.02"}])]
        self.data["invoices"]=[dict(id="old",estimateId="estimate",items=[dict(qty=1,rate=2)],status="Paid"),
                               dict(id="draft",estimateId="estimate",schema=2,status="Draft",amount="3.01"),
                               dict(id="other",estimateId="another",schema=2,amount="999")]
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        url="/api/v1/estimates/estimate/billing-capacity"
        result=self.owner.get(url,headers=self.legacy)
        self.assertEqual(result.json(),dict(revision=2,estimateCents=1646,billedCents=501,availableCents=1145))
        self.data["estimates"][0]["hiddenFields"]=["materials","discount"]
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=2,data=self.data)).raise_for_status()
        self.assertEqual(self.owner.get(url,headers=self.legacy).json()["estimateCents"],1504)

    def test_issue_invoice_once_and_limit_competing_commands(self):
        from uuid import uuid4
        self.data.update(estimates=[dict(id="est",clientId="same",client="First",project="Roof",items=[dict(qty=1,rate=10)])],
                         nextInvoiceSequence=27)
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        prefix="/api/v1/estimates/est/invoices/"
        body=dict(revision=2,amountCents=750,issue="2026-12-09",due="2026-12-10")
        with TestClient(self.owner.app,base_url="http://127.0.0.1:8765",headers={"X-FoxFix":"local"}) as other:
            other.post("/api/auth/login",json=dict(email="owner@example.test",password="synthetic-password")).raise_for_status()
            barrier=Barrier(2)
            def send(client,url):
                barrier.wait(timeout=5)
                return client.put(url,headers=self.legacy,json=body)
            urls=[prefix+str(uuid4()),prefix+str(uuid4())]
            with ThreadPoolExecutor(max_workers=2) as pool:
                jobs=[pool.submit(send,c,url) for c,url in zip((self.owner,other),urls)]
                responses=[job.result() for job in jobs]
        self.assertEqual(sorted(r.status_code for r in responses),[201,409])
        idx=next(i for i,r in enumerate(responses) if r.status_code==201)
        created=responses[idx].json()
        self.assertEqual((created["number"],created["revision"]),("INV-0027",3))
        self.assertEqual(self.owner.put(urls[1-idx],headers=self.legacy,json=body|{"revision":3}).status_code,422)
        with TestClient(create_app(Store(self.path)),base_url="http://127.0.0.1:8765",headers={"X-FoxFix":"local"}) as restarted:
            restarted.post("/api/auth/login",json=dict(email="owner@example.test",password="synthetic-password")).raise_for_status()
            self.assertEqual(restarted.put(urls[idx],headers=self.legacy,json=body).json(),created)
            self.assertEqual(restarted.put(urls[idx],headers=self.legacy,json=body|{"amountCents":1}).status_code,409)
        actual=self.owner.get("/api/state",headers=self.legacy).json()
        self.assertEqual(actual["revision"],3)
        invoice,=actual["data"]["invoices"]
        self.assertEqual((invoice["amount"],invoice["clientId"],invoice["estimateId"]),("7.50","same","est"))

    def test_change_order_invoice_replay_and_remaining_cent(self):
        from uuid import uuid4
        order = dict(id="co",amountCents=101,status="Approved",description="Extra work")
        self.data["projects"] = [dict(id="p",clientId="same",name="Roof",changeOrders=[
            order, dict(order,id="pending",status="Draft")])]
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        prefix = "/api/v1/projects/p/change-orders/co/invoices/"
        body = dict(revision=2,amountCents=100,issue="2026-12-10",due="2026-12-11")
        url = prefix+str(uuid4())
        def issue(path, **changes):
            return self.owner.put(path,headers=self.legacy,json=body|changes)
        self.assertEqual(issue(url.replace("/co/","/pending/")).status_code,422)
        result = issue(url)
        self.assertEqual(result.status_code,201,result.text)
        self.assertEqual(issue(url).json(),result.json())
        second = prefix+str(uuid4())
        self.assertEqual(issue(second).status_code,409)
        self.assertEqual(issue(second,revision=3,amountCents=2).status_code,422)
        self.assertEqual(issue(second,revision=3,amountCents=1).status_code,201)
        state = self.owner.get("/api/state",headers=self.legacy).json()
        self.assertEqual([(i["changeOrderId"],i["amount"]) for i in state["data"]["invoices"]],
                         [("co","1.00"),("co","0.01")])

    def test_change_order_invoice_company_and_owner_scope(self):
        from uuid import uuid4
        order = dict(id="co",amountCents=500,status="Approved",description="Trim")
        self.data["projects"] = [dict(id="p",clientId="same",name="Trim",changeOrders=[order])]
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        path = "/api/v1/projects/p/change-orders/co/invoices/"+str(uuid4())
        body = dict(revision=2,amountCents=200,issue="2026-12-10",due="2026-12-11")
        self.owner.post("/api/modules",headers=self.legacy,json={"teamEnabled":True}).raise_for_status()
        member = dict(email="worker@example.test",name="Worker",role="worker",
                      language="en",password="worker-password123")
        self.owner.post("/api/team/members",headers=self.legacy,json=member).raise_for_status()
        with TestClient(self.owner.app,base_url="http://127.0.0.1:8765",headers={"X-FoxFix":"local"}) as worker:
            self.assertEqual(worker.put(path,headers=self.legacy,json=body).status_code,401)
            worker.post("/api/auth/login",json=member).raise_for_status()
            self.assertEqual(worker.put(path,headers=self.legacy,json=body).status_code,403)
        first = self.owner.put(path,headers=self.legacy,json=body)
        self.assertEqual(first.status_code,201,first.text)
        cid = self.owner.post("/api/team/companies",headers=self.legacy,json={"name":"Second"}).json()["id"]
        self.owner.post("/api/team/switch",headers=self.legacy,json={"id":cid}).raise_for_status()
        other = {"X-Company-Id":cid}
        self.assertEqual(self.owner.put(path,headers=self.legacy,json=body).status_code,409)
        self.assertEqual(self.owner.put(path,headers=other,json=body|{"revision":0}).status_code,404)
        self.owner.put("/api/state",headers=other,json=dict(revision=0,data=self.data)).raise_for_status()
        second = self.owner.put(path,headers=other,json=body|{"revision":1,"amountCents":100})
        self.assertEqual(second.status_code,201,second.text)
        def amounts(headers):
            state = self.owner.get("/api/state",headers=headers).json()
            return [invoice["amount"] for invoice in state["data"]["invoices"]]
        self.assertEqual(amounts(other),["1.00"])
        self.owner.post("/api/team/switch",headers=other,json={"id":"legacy"}).raise_for_status()
        self.assertEqual(amounts(self.legacy),["2.00"])
        self.assertEqual(self.owner.put(path,headers=self.legacy,json=body).json(),first.json())

    def test_standalone_invoice_retry_and_identical_independent_invoices(self):
        from uuid import uuid4
        cmd = "/api/v1/invoices/"+str(uuid4())
        body = dict(revision=1,client="Walk-in customer",project="Roof",amountCents=101,
                    address="Demo",due="2026-12-11",issue="2026-12-10",documentLanguage="es")
        def put(path,**changes):
            return self.owner.put(path,headers=self.legacy,json=body|changes)
        self.assertEqual(put(cmd,clientId="missing").status_code,404)
        self.assertEqual(put(cmd,project=" ").status_code,422)
        first = put(cmd)
        self.assertEqual(first.status_code,201,first.text)
        self.assertEqual(put(cmd).json(),first.json())
        self.assertEqual(put(cmd,address="Changed").status_code,409)
        second = put("/api/v1/invoices/"+str(uuid4()),revision=2)
        self.assertEqual(second.status_code,201,second.text)
        self.assertNotEqual(first.json()["number"],second.json()["number"])
        rows = self.owner.get("/api/state",headers=self.legacy).json()["data"]["invoices"]
        self.assertEqual(len(rows),2)
        for row in rows:
            self.assertEqual((row["client"],row["project"],row["amount"],row["documentLanguage"]),
                             ("Walk-in customer","Roof","1.01","es"))

    def test_simultaneous_standalone_invoice_in_empty_company(self):
        from uuid import uuid4
        cid = self.owner.post("/api/team/companies",headers=self.legacy,json={"name":"New"}).json()["id"]
        headers = {"X-Company-Id":cid}
        self.owner.post("/api/team/switch",headers=self.legacy,json={"id":cid}).raise_for_status()
        path = "/api/v1/invoices/"+str(uuid4())
        body = dict(revision=0,client="Customer",project="Roof",amountCents=1501,
                    issue="2026-12-10",due="2026-12-10")
        with TestClient(self.owner.app,base_url="http://127.0.0.1:8765",headers={"X-FoxFix":"local"}) as other:
            other.post("/api/auth/login",json=dict(email="owner@example.test",password="synthetic-password")).raise_for_status()
            other.post("/api/team/switch",headers=self.legacy,json={"id":cid}).raise_for_status()
            barrier = Barrier(2)
            def send(session):
                barrier.wait(timeout=5)
                return session.put(path,headers=headers,json=body)
            with ThreadPoolExecutor(max_workers=2) as pool:
                responses = list(pool.map(send,(self.owner,other)))
        for response in responses:
            self.assertEqual(response.status_code,201,response.text)
        self.assertEqual(responses[0].json(),responses[1].json())
        state = self.owner.get("/api/state",headers=headers).json()
        self.assertEqual((state["revision"],len(state["data"]["invoices"])),(1,1))

    def test_historical_estimate_client_links_preserve_original_records(self):
        from uuid import uuid4
        clients = [dict(id="a",name="Smith",address="One"),dict(id="b",name="Smith",address="Two")]
        estimates = [dict(id=i,client=" SMITH ",address=addr,project="Roof",items=[dict(qty=1,rate=10)])
                     for i,addr in [(13," two "),(14,"unknown")]]
        self.data.update(clients=clients,estimates=estimates)
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        for index, estimate in enumerate(estimates):
            path = f"/api/v1/estimates/{estimate['id']}/invoices/{uuid4()}"
            body = dict(revision=2+index,amountCents=501,issue="2026-12-10",due="2026-12-10")
            first = self.owner.put(path,headers=self.legacy,json=body)
            self.assertEqual(first.status_code,201,first.text)
            self.assertEqual(self.owner.put(path,headers=self.legacy,json=body).json(),first.json())
        data = self.owner.get("/api/state",headers=self.legacy).json()["data"]
        self.assertEqual(data["estimates"],estimates)
        self.assertEqual([(i["estimateId"],i["clientId"],i["client"]) for i in data["invoices"]],
                         [(13,"b"," SMITH "),(14,""," SMITH ")])

    def test_invoice_links_project_without_reassigning_estimate(self):
        from uuid import uuid4
        self.data["clients"].append(dict(id="other",name="Other"))
        self.data.update(projects=[dict(id=p,clientId=c,name=p) for p,c in
                                   [("roof","same"),("shed","same"),("other","other")]],
                         estimates=[dict(id="est",clientId="same",project="Roof",items=[dict(qty=1,rate=5)]),
                                    dict(id="assigned",clientId="same",projectId="shed",items=[dict(qty=1,rate=5)])])
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        iid = uuid4()
        body = dict(revision=2,amountCents=301,issue="2026-12-10",due="2026-12-11")
        def put(project,estimate):
            path = f"/api/v1/projects/{project}/estimates/{estimate}/invoices/{iid}"
            return self.owner.put(path,headers=self.legacy,json=body)
        self.assertEqual(put("other","est").status_code,422)
        self.assertEqual(put("roof","assigned").status_code,422)
        first = put("roof","est")
        self.assertEqual(first.status_code,201,first.text)
        self.assertEqual(put("roof","est").json(),first.json())
        self.assertEqual(put("shed","est").status_code,409)
        second = self.owner.put(f"/api/v1/projects/shed/estimates/est/invoices/{uuid4()}",
                                headers=self.legacy,json={**body,"revision":3,"amountCents":100})
        self.assertEqual(second.status_code,422)
        data = self.owner.get("/api/state",headers=self.legacy).json()["data"]
        self.assertEqual(data["estimates"],self.data["estimates"])
        invoice, = data["invoices"]
        self.assertEqual((invoice["projectId"],invoice["estimateId"],invoice["amount"]),("roof","est","3.01"))

    def test_project_finances_combines_invoice_schemas_and_scopes_costs(self):
        self.data.update(projects=[dict(id="p",clientId="same",changeOrders=[
            dict(id="co",status="Approved",amountCents=255,description="Extra")])],
            estimates=[dict(id="est",clientId="same",projectId="p",status="Accepted",
                            items=[dict(qty=1,rate="80.50")])],
            invoices=[dict(id="old",estimateId="est",status="Paid",items=[dict(qty=1,rate="10.20")]),
                      dict(id="new",clientId="same",projectId="p",schema=2,status="Sent",amount="21.02",
                           payments=[dict(date="2026-12-10",method="Cash",amount="2.11")]),
                      dict(id="draft",clientId="same",projectId="p",schema=2,status="Draft",amount="8.50"),
                      dict(id="outside",clientId="same",schema=2,status="Sent",amount=200)])
        self.data["clients"][0]["expenses"] = [dict(projectId="p",amount="1.23"),dict(amount="9.99")]
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        url = "/api/v1/projects/p/financial-summary"
        result = self.owner.get(url,headers=self.legacy)
        self.assertEqual(result.json(),dict(revision=2,initialBudgetCents=8050,approvedChangesCents=255,
            projectedProfitCents=8182,marginPercent=98.52,overpaymentCents=0,overbilledCents=0,
            budgetCents=8305,receivedCents=1231,billedCents=3122,
            outstandingContractCents=7074,unpaidInvoiceCents=1891,unbilledCents=5183,
            actualCostCents=123,cashResultCents=1108,contractConflict=False))
        snapshot = self.owner.get("/api/state?includeProjectFinancials=true",headers=self.legacy).json()
        self.assertEqual(snapshot["projectFinancials"]["p"],{k:v for k,v in result.json().items() if k!="revision"})
        self.data["contracts"] = [dict(id="signed",clientId="same",estimateId="est",status="Signed",amount="72.01")]
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=2,data=self.data)).raise_for_status()
        self.assertEqual(self.owner.get(url,headers=self.legacy).json()["budgetCents"],7456)
        cid = self.owner.post("/api/team/companies",headers=self.legacy,json={"name":"Other"}).json()["id"]
        self.owner.post("/api/team/switch",headers=self.legacy,json={"id":cid}).raise_for_status()
        self.assertEqual(self.owner.get(url,headers=self.legacy).status_code,409)
        self.assertEqual(self.owner.get(url,headers={"X-Company-Id":cid}).status_code,404)

    def test_project_list_financials_match_cards_at_one_revision(self):
        self.data.update(projects=[dict(id=p,clientId="same",name=p) for p in ("roof","floor")],
                         estimates=[dict(id="est",clientId="same",projectId="roof",status="Accepted",
                                         items=[dict(qty=1,rate="24.30")])])
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        url = "/api/v1/projects"
        plain = self.owner.get(url,headers=self.legacy).json()
        self.assertNotIn("financials",plain["items"][0])
        report = self.owner.get(url+"?includeFinancials=true",headers=self.legacy).json()
        self.assertEqual([row["financials"]["budgetCents"] for row in report["items"]],[2430,0])
        for row in report["items"]:
            card = self.owner.get(f"{url}/{row['id']}/financial-summary",headers=self.legacy).json()
            self.assertEqual(card["revision"],report["revision"])
            self.assertEqual(row["financials"],{key:card[key] for key in ("budgetCents","outstandingContractCents")})

    def test_edit_invoice_notes_preserves_payments_and_rejects_stale_revision(self):
        payment = dict(amount="2.25",date="2026-12-10",method="Cash")
        self.data["invoices"] = [dict(id="i",schema=2,amount="10.00",status="Sent",payments=[payment])]
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        url = "/api/v1/invoices/i/notes"
        body = dict(revision=2,description="Kitchen",instructions="At completion")
        saved = self.owner.patch(url,headers=self.legacy,json=body)
        self.assertEqual(saved.json(),dict(id="i",revision=3))
        self.assertEqual(self.owner.patch(url,headers=self.legacy,json=body|{"description":"stale"}).status_code,409)
        self.assertEqual(self.owner.patch(url,headers=self.legacy,json=body|{"revision":3,"payments":[]}).status_code,422)
        invoice, = self.owner.get("/api/state",headers=self.legacy).json()["data"]["invoices"]
        self.assertEqual(invoice,self.data["invoices"][0]|dict(description="Kitchen",instructions="At completion"))

    def test_edit_invoice_terms_respects_receipts_dates_and_other_invoices(self):
        payment=dict(amount="2.25",date="2026-12-10",method="Cash")
        self.data.update(estimates=[dict(id="e",items=[dict(qty=1,rate=12)])],
                         invoices=[dict(id="i",estimateId="e",schema=2,status="Sent",amount=6,payments=[payment]),
                                   dict(id="j",estimateId="e",schema=2,status="Draft",amount=3)])
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        url="/api/v1/invoices/i/terms"
        body=dict(revision=2,amountCents=900,issue="2026-12-10",due="2026-12-11",description="Work",instructions="")
        for changes in (dict(amountCents=224),dict(amountCents=901),dict(due="2026-12-09"),dict(issue="2026-15-10")):
            self.assertEqual(self.owner.patch(url,headers=self.legacy,json=body|changes).status_code,422)
        self.owner.patch(url,headers=self.legacy,json=body).raise_for_status()
        self.assertEqual(self.owner.patch(url,headers=self.legacy,json=body).status_code,409)
        saved=self.owner.get("/api/state",headers=self.legacy).json()["data"]["invoices"][0]
        self.assertEqual((saved["amount"],saved["due"],saved["payments"]),("9.00","2026-12-11",[payment]))

    def test_mixed_invoice_edit_is_atomic(self):
        old=dict(id="test",schema=2,status="Sent",clientId="same",projectId="p",amount="10.00",
                 payments=[dict(amount="2.00",method="Cash",date="2026-12-10")])
        self.data.update(invoices=[old],projects=[dict(id="p",clientId="same",name="Room")])
        self.data["clients"].append(dict(id="other",name="Second"))
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        url="/api/v1/invoices/test/terms"
        body=dict(revision=2,amountCents=1050,issue="2026-12-10",due="2026-12-12",
                  description="Work",instructions="",documentLanguage="es",type="Progress Payment",
                  clientId="other",client="Second",project="Room",address="Test address",status="Sent")
        for changes in (dict(status="Draft"),dict(clientId="missing"),dict(project="  ")):
            self.assertIn(self.owner.patch(url,headers=self.legacy,json=body|changes).status_code,(404,422))
        self.owner.patch(url,headers=self.legacy,json=body).raise_for_status()
        state=self.owner.get("/api/state",headers=self.legacy).json()
        invoice,=state["data"]["invoices"]
        self.assertEqual((state["revision"],invoice["amount"],invoice["type"],invoice["documentLanguage"],
                          invoice["clientId"],invoice["projectId"],invoice["payments"]),
                         (3,"10.50","Progress Payment","es","other","",old["payments"]))

    def test_price_book_crud_preserves_historical_estimate_and_checks_position_revision(self):
        price=dict(name="Prep",unit="job",rate=12.25)
        self.data.update(prices=[price,dict(price)],estimates=[dict(id="e",items=[price|{"qty":2}])])
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        url="/api/v1/price-book"
        created=self.owner.post(url,headers=self.legacy,json=dict(revision=2,name="Visit",unit="job",rateCents=0))
        self.assertEqual(created.status_code,201)
        self.assertEqual(self.owner.patch(url+"/rows/1",headers=self.legacy,json=dict(revision=3,rateCents=-1)).status_code,422)
        self.owner.patch(url+"/rows/1",headers=self.legacy,json=dict(revision=3,rateCents=9999)).raise_for_status()
        self.owner.delete(url+"/rows/0?revision=4",headers=self.legacy).raise_for_status()
        self.assertEqual(self.owner.delete(url+"/rows/0?revision=4",headers=self.legacy).status_code,409)
        state=self.owner.get("/api/state",headers=self.legacy).json()["data"]
        self.assertEqual(state["estimates"],self.data["estimates"])
        self.assertEqual(state["prices"],[price|{"rate":"99.99"},created.json()["item"]])

    def test_estimate_editor_capacity_revision_and_historical_rows(self):
        from uuid import uuid4
        key=str(uuid4())
        url="/api/v1/estimates/"+key
        item=dict(id=key,clientId="same",client="First",project="Floor",status="Draft",items=[dict(qty="1.5",rate="10.01",unit="ft")])
        saved=self.owner.put(url,headers=self.legacy,json=dict(revision=1,item=item))
        self.assertEqual(saved.json()["totalCents"],1502)
        self.assertEqual(self.owner.put(url,headers=self.legacy,json=dict(revision=1,item=item)).status_code,409)
        self.data.update(estimates=[dict(item,id=17,oldField="keep",companySnapshot={"name":"Historic"})],
                         invoices=[dict(id="old",schema=2,estimateId="17",amount="10.00")])
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=2,data=self.data)).raise_for_status()
        def edit(**changes):
            return self.owner.put("/api/v1/estimates/17",headers=self.legacy,json=dict(revision=3,item=changes))
        self.assertEqual(edit(items=[dict(qty=1,rate=9)]).status_code,422)
        self.assertEqual(edit(items=[dict(qty=1,rate="bad")]).status_code,422)
        updated=edit(notes="Verified",companySnapshot={"name":"Changed"}).json()
        self.assertEqual((updated["totalCents"],updated["item"]["id"],updated["item"]["oldField"],
                          updated["item"]["companySnapshot"],updated["item"]["items"]),
                         (1502,17,"keep",{"name":"Historic"},item["items"]))

    def test_estimate_requires_explicit_valid_status(self):
        from uuid import uuid4
        key=str(uuid4())
        url="/api/v1/estimates/"+key
        item=dict(id=key,clientId="same",client="First",project="Floor",
                  items=[dict(qty=1,rate=100)])
        for fields in ({}, {"status":""}, {"status":"Unknown"}):
            self.assertEqual(self.owner.put(url,headers=self.legacy,
                json=dict(revision=1,item=item|fields)).status_code,422)
        saved=self.owner.put(url,headers=self.legacy,json=dict(revision=1,item=item|{"status":"Draft"}))
        saved.raise_for_status()
        self.assertEqual(self.owner.put(url,headers=self.legacy,
            json=dict(revision=2,item={"status":""})).status_code,422)
        for rev,status in enumerate(("Sent","Accepted","Declined"),start=2):
            self.owner.put(url,headers=self.legacy,json=dict(revision=rev,item={"status":status})).raise_for_status()

    def test_estimate_preview_totals_round_at_half_cent_without_saving(self):
        url="/api/v1/estimates/preview-totals"
        item=dict(items=[dict(qty="0.5",rate="2.01")],discount="0.10",deposit="50")
        result=self.owner.post(url,headers=self.legacy,json=item)
        self.assertEqual(result.json(),dict(totalCents=91,depositCents=46))
        self.assertEqual(self.owner.post(url,headers=self.legacy,json=item|{"deposit":"bad"}).status_code,422)
        self.assertEqual(self.owner.get("/api/state",headers=self.legacy).json()["revision"],1)

    def test_estimate_material_modes_agree_with_billing_capacity(self):
        from uuid import uuid4

        key = str(uuid4())
        item = dict(id=key, client="Synthetic owner", project="Synthetic job", status="Draft",
                    items=[dict(qty=1, rate=100)], materials="50", markup=20,
                    discount=10, deposit=25)
        preview = "/api/v1/estimates/preview-totals"
        url = f"/api/v1/estimates/{key}"
        revision = 1
        for mode, total, deposit in ((None, 15000, 3750), ("included", 9000, 2250),
                                     ("excluded", 9000, 2250), ("priced", 15000, 3750)):
            pricing = item if mode is None else {**item, "materialsMode": mode}
            result = self.owner.post(preview, headers=self.legacy, json=pricing)
            self.assertEqual(result.json(), dict(totalCents=total, depositCents=deposit))
            saved = self.owner.put(url, headers=self.legacy, json=dict(revision=revision, item=pricing))
            saved.raise_for_status()
            revision = saved.json()["revision"]
            capacity = self.owner.get(url + "/billing-capacity", headers=self.legacy)
            self.assertEqual(capacity.json()["availableCents"], total)
        self.assertEqual(self.owner.post(preview, headers=self.legacy,
                                        json={**item, "materialsMode": "invalid"}).status_code, 422)

    def test_contract_draft_write_and_signed_lock(self):
        from uuid import uuid4
        key=str(uuid4())
        record=dict(id=key,status="Draft",project="Kitchen",client="First",clientId="same",
                    amount="12.99",depositAmount="3.01",scope="Original")
        base="/api/v1/contracts"
        created=self.owner.post(base,headers=self.legacy,json=dict(revision=1,item=record))
        self.assertEqual(created.status_code,201,created.text)
        self.assertEqual(created.json()["item"]["number"],"CTR-0001")
        url=base+"/"+key
        def edit(revision,**fields):
            return self.owner.put(url,headers=self.legacy,json=dict(revision=revision,item=fields))
        self.assertEqual(edit(2,amount="3.00").status_code,422)
        self.assertEqual(edit(2,status="Signed").status_code,422)
        self.assertEqual(edit(2,scope="Approved scope").status_code,200)
        state=self.owner.get("/api/state",headers=self.legacy).json()
        contract=state["data"]["contracts"][0]
        contract.update(status="Signed",signedRecordedAt="2026-12-10")
        self.owner.put("/api/state",headers=self.legacy,json=state).raise_for_status()
        self.assertEqual(edit(3,scope="Stale draft").status_code,409)
        self.assertEqual(edit(4,status="Draft",scope="Replacement").status_code,409)
        self.assertEqual(self.owner.post(base,headers=self.legacy,json=dict(revision=4,item=record)).status_code,409)
        final=self.owner.get("/api/state",headers=self.legacy).json()
        self.assertEqual((final["revision"],final["data"]["contracts"]),(4,[contract]))
        cid=self.owner.post("/api/team/companies",headers=self.legacy,json={"name":"Second"}).json()["id"]
        self.owner.post("/api/team/switch",headers=self.legacy,json={"id":cid}).raise_for_status()
        self.assertEqual(self.owner.put(url,headers={"X-Company-Id":cid},
                                        json=dict(revision=0,item={"scope":"Other"})).status_code,404)

    def test_record_signed_copy_validates_then_locks_current_version(self):
        doc=dict(id="c",status="Draft",project="Kitchen",client="First",clientId="same",address="Demo",
                 scope="Scope",contractorAddress="Demo",contractorPhone="Phone",insurance="Policy",
                 date="2026-12-10",start="2026-12-11",end="2026-12-12",payment="Schedule",
                 amount=6000,depositAmount="2000.01",specialMaterials=0,subcontractors="None")
        self.data["contracts"]=[doc]
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        url="/api/v1/contracts/c"
        def sign(revision):
            return self.owner.post(url+"/signed-copy",headers=self.legacy,json=dict(revision=revision,date="2026-12-10"))
        self.assertEqual(sign(2).status_code,422)
        self.owner.put(url,headers=self.legacy,json=dict(revision=2,item={"depositAmount":"2000.00"})).raise_for_status()
        self.assertEqual(sign(2).status_code,409)
        self.assertEqual(sign(3).json()["item"]["status"],"Signed")
        self.assertEqual(sign(4).status_code,409)
        self.assertEqual(self.owner.put(url,headers=self.legacy,json=dict(revision=4,item={"status":"Draft"})).status_code,409)

    def test_delete_contract_preserves_signed_source_and_estimate_after_duplication(self):
        signed=dict(id="signed",number="CTR-0017",status="Signed",estimateId=71,clientId="same",
                    client="First",project="Kitchen",amount=10,depositAmount=3,
                    signedRecordedAt="2026-12-10",estimate={"id":71,"items":[]})
        self.data.update(contracts=[signed],estimates=[dict(id=71,clientId="same",items=[])])
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        url="/api/v1/contracts"
        copy=self.owner.post(url,headers=self.legacy,json=dict(revision=2,item=signed|{"id":"copy","status":"Draft"})).json()["item"]
        self.assertEqual((copy["number"],copy["estimateId"],copy["estimate"]),("CTR-0018",71,signed["estimate"]))
        self.assertNotIn("signedRecordedAt",copy)
        self.assertEqual(self.owner.delete(url+"/signed?revision=3",headers=self.legacy).status_code,409)
        self.assertEqual(self.owner.delete(url+"/copy?revision=2",headers=self.legacy).status_code,409)
        self.owner.delete(url+"/copy?revision=3",headers=self.legacy).raise_for_status()
        state=self.owner.get("/api/state",headers=self.legacy).json()
        self.assertEqual(state["data"]["contracts"],[signed])
        self.assertEqual(state["data"]["estimates"],self.data["estimates"])
        self.assertEqual(state["data"]["nextContractSequence"],19)

    def test_estimate_delete_requires_current_revision_and_no_document_links(self):
        self.data.update(estimates=[dict(id=7),dict(id="bound"),dict(id="free")],
                         invoices=[dict(id="inv",estimateId="7")],
                         contracts=[dict(id="draft",estimateId="bound",status="Draft")])
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        def delete(key,revision):
            return self.owner.delete(f"/api/v1/estimates/{key}?revision={revision}",headers=self.legacy)
        for key in ("7","bound"):
            self.assertEqual(delete(key,2).status_code,409)
        bypass=self.data|{"estimates":[]}
        self.assertEqual(self.owner.put("/api/state",headers=self.legacy,json=dict(revision=2,data=bypass)).status_code,422)
        self.assertEqual(delete("free",1).status_code,409)
        self.assertEqual(delete("free",2).json(),{"revision":3})
        state=self.owner.get("/api/state",headers=self.legacy).json()["data"]
        self.assertEqual(state["estimates"],self.data["estimates"][:2])
        self.assertEqual(state["invoices"],self.data["invoices"])
        self.assertEqual(state["contracts"],self.data["contracts"])

    def test_delete_invoice_guards_receipts_and_releases_billing_capacity(self):
        self.data.update(estimates=[dict(id="est",items=[dict(qty=1,rate=8)])],
            invoices=[dict(id=71,number="INV-0099",schema=2,status="Draft",estimateId="est",amount=5),
                      dict(id="legacy",status="Paid",items=[dict(qty=1,rate=2)]),
                      dict(id="partial",schema=2,status="Sent",amount=8,payments=[dict(amount=2,date="2026-12-10",method="Cash")])])
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        def remove(key,revision):
            return self.owner.delete(f"/api/v1/invoices/{key}?revision={revision}",headers=self.legacy)
        self.assertEqual(remove("legacy",2).status_code,409)
        self.assertEqual(remove("partial",2).status_code,409)
        self.assertEqual(remove(71,1).status_code,409)
        self.assertEqual(remove(71,2).json(),{"revision":3,"nextInvoiceSequence":100})
        self.assertEqual(self.owner.get("/api/v1/estimates/est/billing-capacity",headers=self.legacy).json()["availableCents"],800)
        self.assertEqual(self.owner.get("/api/state",headers=self.legacy).json()["data"]["invoices"],self.data["invoices"][1:])

    def test_change_order_complete_lifecycle_and_installments(self):
        from uuid import uuid4
        self.data["projects"]=[dict(id="p",clientId="same",name="Room")]
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        root="/api/v1/projects/p/change-orders/"
        url=root+str(uuid4())
        details=dict(date="2026-12-10",description="Trim",amountCents=101,documentLanguage="es")
        def change(method,path,rev,**fields):
            return self.owner.request(method,path,headers=self.legacy,json=dict(revision=rev,**fields))
        first=change("POST",url,2,**details)
        self.assertEqual(first.json()["items"][0]["number"],"CO-0001")
        invoice=dict(issue="2026-12-10",due="2026-12-11",amountCents=100)
        bill=url+"/invoices/"+str(uuid4())
        self.assertEqual(change("PUT",bill,3,**invoice).status_code,422)
        change("PATCH",url+"/status",3,status="Sent").raise_for_status()
        updated=change("PUT",url,4,**(details|{"description":"Extra trim"}))
        self.assertEqual(updated.json()["items"][0]["status"],"Draft")
        self.assertEqual(change("PATCH",url+"/status",4,status="Approved",approvedDate=details["date"]).status_code,409)
        approved=change("PATCH",url+"/status",5,status="Approved",approvedDate=details["date"]).json()["items"][0]
        self.assertEqual(change("PUT",url,6,**details).status_code,409)
        self.assertEqual(self.owner.delete(url+"?revision=6",headers=self.legacy).status_code,409)
        issued=change("PUT",bill,6,**invoice)
        self.assertEqual(issued.status_code,201)
        self.assertEqual(change("PUT",bill,6,**invoice).json(),issued.json())
        final=url+"/invoices/"+str(uuid4())
        self.assertEqual(change("PUT",final,7,**invoice).status_code,422)
        change("PUT",final,7,**(invoice|{"amountCents":1})).raise_for_status()
        declined=root+str(uuid4())
        change("POST",declined,8,**details).raise_for_status()
        change("PATCH",declined+"/status",9,status="Declined").raise_for_status()
        self.assertEqual(change("PUT",declined+"/invoices/"+str(uuid4()),10,**invoice).status_code,422)
        removable=root+str(uuid4())
        self.assertEqual(change("POST",removable,10,**details).json()["items"][-1]["number"],"CO-0003")
        self.owner.delete(removable+"?revision=11",headers=self.legacy).raise_for_status()
        data=self.owner.get("/api/state",headers=self.legacy).json()["data"]
        self.assertEqual(data["projects"][0]["changeOrders"][0],approved)
        self.assertEqual([row["amount"] for row in data["invoices"]],["1.00","0.01"])
        self.assertEqual(data["projects"][0]["nextChangeOrder"],4)

    def test_expense_receipt_upload_download_and_company_scope(self):
        from uuid import uuid4
        from io import BytesIO
        from zipfile import ZipFile
        import json
        eid=str(uuid4())
        base="/api/v1/expenses/"+eid
        self.owner.put(base,headers=self.legacy,json=dict(revision=1,clientId="same",amountCents=2500,
                 category="materials",date="2026-12-30",description="Synthetic")).raise_for_status()
        url=base+"/receipt"
        h=self.legacy|{"Content-Type":"application/pdf"}
        payload=b"%PDF-1.4\nFake receipt"
        self.assertEqual(self.owner.put(url+"?revision=1",headers=h,content=payload).status_code,409)
        self.assertEqual(self.owner.put(url+"?revision=2",headers=h,content=b"bad").status_code,422)
        self.owner.put(url+"?revision=2",headers=h,content=payload).raise_for_status()
        self.assertEqual(self.owner.get(url,headers=self.legacy).content,payload)
        self.assertEqual(self.owner.put(url+"?revision=2",headers=h,content=payload+b"!").status_code,409)
        export=self.owner.get("/api/v1/account/export",headers=self.legacy)
        with ZipFile(BytesIO(export.content)) as archive:
            metadata=json.loads(archive.read("legacy/workspace.json"))
            self.assertEqual(archive.read("legacy/"+metadata["expenseReceipts"][eid]),payload)
        other=self.owner.post("/api/v1/companies",headers=self.legacy,json={"name":"Other"}).json()["id"]
        self.owner.post("/api/v1/companies/switch",headers=self.legacy,json={"id":other}).raise_for_status()
        self.assertEqual(self.owner.get(url,headers={"X-Company-Id":other}).status_code,404)
        self.owner.post("/api/v1/companies/switch",headers={"X-Company-Id":other},json={"id":"legacy"}).raise_for_status()
        self.owner.delete(url+"?revision=2",headers=self.legacy).raise_for_status()
        self.assertEqual(self.owner.get(url,headers=self.legacy).status_code,404)

    def test_approved_unbilled_change_order_reopens_preserving_history(self):
        from uuid import uuid4
        self.data["projects"]=[dict(id="p",clientId="same",name="Room")]
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        oid=str(uuid4())
        url="/api/v1/projects/p/change-orders/"+oid
        fields=dict(date="2026-12-30",description="Synthetic trim",amountCents=10000,documentLanguage="en",status="Sent")
        self.owner.post(url,headers=self.legacy,json=dict(revision=2,**fields)).raise_for_status()
        approved=self.owner.patch(url+"/status",headers=self.legacy,json=dict(revision=3,status="Approved",approvedDate=fields["date"])).json()["items"][0]
        self.assertEqual(self.owner.post(url+"/reopen",headers=self.legacy,json={"revision":3}).status_code,409)
        reopened=self.owner.post(url+"/reopen",headers=self.legacy,json={"revision":4})
        self.assertEqual(reopened.status_code,200,reopened.text)
        self.assertEqual(reopened.json()["items"][0]["status"],"Draft")
        state=self.owner.get("/api/state",headers=self.legacy).json()
        self.assertEqual(state["data"]["changeOrderHistory"][0]["order"],approved)
        self.assertEqual(self.owner.get("/api/v1/projects/p/financial-summary",headers=self.legacy).json()["budgetCents"],0)
        state["data"]["changeOrderHistory"]=[]
        self.assertNotEqual(self.owner.put("/api/state",headers=self.legacy,json=state).status_code,200)
        edited=self.owner.put(url,headers=self.legacy,json=dict(revision=5,**(fields|{"amountCents":20000})))
        edited.raise_for_status()
        self.owner.patch(url+"/status",headers=self.legacy,json=dict(revision=6,status="Approved",approvedDate=fields["date"])).raise_for_status()
        invoice=url+"/invoices/"+str(uuid4())
        self.owner.put(invoice,headers=self.legacy,json=dict(revision=7,issue=fields["date"],due=fields["date"],amountCents=100)).raise_for_status()
        self.assertEqual(self.owner.post(url+"/reopen",headers=self.legacy,json={"revision":8}).status_code,409)

    def test_change_order_delete_confirmed_approval_and_declined(self):
        from uuid import uuid4
        self.data["projects"]=[dict(id="p",clientId="same",name="Room")]
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        root="/api/v1/projects/p/change-orders/"
        fields=dict(date="2026-12-30",description="Synthetic",amountCents=10000,documentLanguage="en")
        url=root+str(uuid4())
        self.owner.post(url,headers=self.legacy,json=dict(revision=2,**fields)).raise_for_status()
        approved=self.owner.patch(url+"/status",headers=self.legacy,json=dict(revision=3,status="Approved",approvedDate=fields["date"])).json()["items"][0]
        self.assertEqual(self.owner.get("/api/v1/projects/p/financial-summary",headers=self.legacy).json()["budgetCents"],10000)
        self.assertEqual(self.owner.delete(url+"?revision=4",headers=self.legacy).status_code,409)
        self.assertEqual(self.owner.delete(url+"?revision=3&confirmApproved=true",headers=self.legacy).status_code,409)
        state=self.owner.get("/api/state",headers=self.legacy).json()
        state["data"]["projects"][0]["changeOrders"]=[]
        self.assertNotEqual(self.owner.put("/api/state",headers=self.legacy,json=state).status_code,200)
        self.owner.delete(url+"?revision=4&confirmApproved=true",headers=self.legacy).raise_for_status()
        state=self.owner.get("/api/state",headers=self.legacy).json()
        self.assertEqual(state["data"]["changeOrderHistory"][0]["order"],approved)
        self.assertEqual(self.owner.get("/api/v1/projects/p/financial-summary",headers=self.legacy).json()["budgetCents"],0)
        next_url=root+str(uuid4())
        self.owner.post(next_url,headers=self.legacy,json=dict(revision=5,**fields)).raise_for_status()
        self.owner.patch(next_url+"/status",headers=self.legacy,json=dict(revision=6,status="Declined")).raise_for_status()
        self.owner.delete(next_url+"?revision=7",headers=self.legacy).raise_for_status()
        bill_url=root+str(uuid4())
        self.owner.post(bill_url,headers=self.legacy,json=dict(revision=8,**fields)).raise_for_status()
        self.owner.patch(bill_url+"/status",headers=self.legacy,json=dict(revision=9,status="Approved",approvedDate=fields["date"])).raise_for_status()
        self.owner.put(bill_url+"/invoices/"+str(uuid4()),headers=self.legacy,json=dict(revision=10,issue=fields["date"],due=fields["date"],amountCents=100)).raise_for_status()
        self.assertEqual(self.owner.delete(bill_url+"?revision=11&confirmApproved=true",headers=self.legacy).status_code,409)

    def test_change_order_writes_are_company_scoped_and_reject_invalid_amounts(self):
        from uuid import uuid4
        self.data["projects"]=[dict(id="same-project",clientId="same",name="Room")]
        self.owner.put("/api/state",headers=self.legacy,json=dict(revision=1,data=self.data)).raise_for_status()
        path="/api/v1/projects/same-project/change-orders/"+str(uuid4())
        body=dict(revision=2,amountCents=125,date="2026-12-10",description="Extra",documentLanguage="ru")
        for fields in ({"amountCents":0},{"amountCents":1.1},{"description":" "},{"date":"2026-02-30"}):
            self.assertEqual(self.owner.post(path,headers=self.legacy,json=body|fields).status_code,422)
        self.owner.post(path,headers=self.legacy,json=body).raise_for_status()
        cid=self.owner.post("/api/team/companies",headers=self.legacy,json={"name":"Second"}).json()["id"]
        self.owner.post("/api/team/switch",headers=self.legacy,json={"id":cid}).raise_for_status()
        headers={"X-Company-Id":cid}
        self.owner.put("/api/state",headers=headers,json=dict(revision=0,data=self.data)).raise_for_status()
        self.assertEqual(self.owner.put(path,headers=headers,json=body|{"revision":1}).status_code,404)
        self.assertEqual(self.owner.post(path,headers=self.legacy,json=body).status_code,409)
        self.owner.post(path,headers=headers,json=body|{"revision":1,"amountCents":50}).raise_for_status()
        self.owner.post("/api/team/switch",headers=headers,json={"id":"legacy"}).raise_for_status()
        order,=self.owner.get("/api/state",headers=self.legacy).json()["data"]["projects"][0]["changeOrders"]
        self.assertEqual(order["amountCents"],125)
