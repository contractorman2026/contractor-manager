from contextlib import closing
import pathlib, tempfile, unittest, sqlite3
from fastapi.testclient import TestClient
from backend.main import create_app
from backend.storage import Store
class SecurityTests(unittest.TestCase):
 def test_recovery_and_sessions(self):
  with tempfile.TemporaryDirectory() as td:
   p=pathlib.Path(td)/'foxfix.db'; s=Store(p); data=dict(clients=[{'id':'1','name':'Existing'}],estimates=[],invoices=[],prices=[]);s.save(0,data)
   app=create_app(s); c=TestClient(app,base_url='http://127.0.0.1:8765'); other=TestClient(app,base_url='http://127.0.0.1:8765'); h={'X-FoxFix':'local'}
   reg=dict(email='owner@example.com',name='Owner',company='Company',language='es',password='original-password-123')
   def post(client,path,body):return client.post('/api/auth/'+path,headers=h,json=body)
   self.assertEqual(post(c,'security/key',{'current':reg['password']}).status_code,401)
   registration=post(c,'register',reg);self.assertEqual(registration.status_code,200);self.assertTrue(registration.json()['recoveryKey'])
   self.assertEqual(post(c,'security/key',{'current':'wrong'}).status_code,400)
   key=post(c,'security/key',{'current':reg['password']}).json()['recoveryKey']
   with closing(sqlite3.connect(p)) as db:self.assertTrue(db.execute('select hash from fx_recovery').fetchone()[0].startswith('$argon2id$'))
   self.assertEqual(post(other,'login',reg).status_code,200)
   self.assertEqual(post(c,'logout',{}).status_code,200)
   self.assertEqual(post(c,'reset',{'email':reg['email'],'key':'wrong','password':'replacement-password-123'}).status_code,400)
   result=post(c,'reset',{'email':reg['email'],'key':key,'password':'replacement-password-123'});self.assertEqual(result.status_code,200);self.assertNotEqual(result.json()['recoveryKey'],key)
   self.assertEqual(other.get('/api/state',headers=h).status_code,401)
   self.assertEqual(post(c,'reset',{'email':reg['email'],'key':key,'password':'another-password-123'}).status_code,400)
   self.assertEqual(post(c,'login',reg).status_code,401)
   self.assertEqual(post(c,'login',{**reg,'password':'replacement-password-123'}).status_code,200)
   self.assertEqual(c.get('/api/state',headers=h).json()['data'],data)
   self.assertEqual(post(c,'security/change',{'current':'replacement-password-123','password':'third-password-123'}).status_code,200)
   self.assertEqual(c.get('/api/state',headers=h).status_code,401)
   self.assertEqual(post(c,'login',{**reg,'password':'third-password-123'}).status_code,200)
   self.assertEqual(post(c,'security/revoke',{'current':'third-password-123'}).status_code,200)
   self.assertEqual(c.get('/api/state',headers=h).status_code,401)

 def test_existing_owner_upgrade(self):
  from argon2 import PasswordHasher
  with tempfile.TemporaryDirectory() as td:
   p=pathlib.Path(td)/'foxfix.db'; s=Store(p)
   data=dict(clients=[{'id':'existing','name':'Existing customer'}],estimates=[],invoices=[],prices=[]);s.save(0,data)
   with closing(sqlite3.connect(p)) as db, db:
    db.execute('CREATE TABLE fx_owner (id INTEGER PRIMARY KEY CHECK(id=1), email TEXT NOT NULL, name TEXT NOT NULL, password TEXT NOT NULL, language TEXT NOT NULL, company TEXT NOT NULL)')
    db.execute('INSERT INTO fx_owner VALUES(1,?,?,?,?,?)',('owner@example.com','Owner',PasswordHasher().hash('existing-password-123'),'ru','Company'))
   c=TestClient(create_app(Store(p)),base_url='http://127.0.0.1:8765');h={'X-FoxFix':'local'}
   self.assertTrue(c.get('/api/auth/status',headers=h).json()['registered'])
   self.assertEqual(c.post('/api/auth/login',headers=h,json={'email':'owner@example.com','password':'existing-password-123'}).status_code,200)
   key=c.post('/api/auth/security/key',headers=h,json={'current':'existing-password-123'}).json()['recoveryKey']
   self.assertTrue(key)
   self.assertEqual(c.get('/api/state',headers=h).json()['data'],data)
