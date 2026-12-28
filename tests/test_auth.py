from contextlib import closing
import pathlib,sys,tempfile,unittest,sqlite3
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from backend.main import create_app
from backend.storage import Store
from fastapi.testclient import TestClient
class AuthTests(unittest.TestCase):
 def test_auth_and_existing_data(self):
  with tempfile.TemporaryDirectory() as td:
   p=pathlib.Path(td)/'foxfix.db';s=Store(p);d=dict(clients=[{'id':'x','name':'Existing'}],estimates=[],invoices=[],prices=[]);s.save(0,d)
   a=create_app(s);c=TestClient(a,base_url='http://127.0.0.1:8765');h={'X-FoxFix':'local'};reg=dict(email='owner@example.com',name='Owner',company='Test Company',language='es',password='A-long-password-123')
   self.assertEqual(c.get('/api/state',headers=h).status_code,401)
   self.assertEqual(c.post('/api/auth/register',headers=h,json={**reg,'password':'short'}).status_code,400)
   self.assertEqual(c.post('/api/auth/register',headers=h,json=reg).status_code,200)
   self.assertEqual(c.post('/api/auth/register',headers=h,json=reg).status_code,400)
   self.assertEqual(c.get('/api/state',headers=h).json()['data'],d)
   self.assertEqual(c.get('/api/auth/status',headers=h).json()['profile']['language'],'es')
   self.assertEqual(c.post('/api/auth/language',headers=h,json={'language':'ru'}).status_code,200)
   self.assertEqual(c.get('/api/auth/status',headers=h).json()['profile']['language'],'ru')
   with closing(sqlite3.connect(p)) as conn:
    hashed=conn.execute('SELECT password FROM fx_owner').fetchone()[0];self.assertTrue(hashed.startswith('$argon2id$'));self.assertNotIn(reg['password'],hashed)
   self.assertEqual(c.post('/api/auth/logout',headers=h).status_code,200)
   self.assertEqual(c.get('/api/state',headers=h).status_code,401)
   self.assertEqual(c.post('/api/auth/login',headers=h,json={**reg,'password':'wrong'}).status_code,401)
   self.assertEqual(c.post('/api/auth/login',headers=h,json=reg).status_code,200)
   self.assertEqual(c.get('/api/state',headers=h).json()['data'],d)
   c2=TestClient(create_app(Store(p)),base_url='http://127.0.0.1:8765');self.assertEqual(c2.get('/api/state',headers=h).status_code,401);self.assertEqual(c2.post('/api/auth/login',headers=h,json=reg).status_code,200)
   self.assertEqual(c2.get('/api/auth/status',headers=h).json()['profile']['language'],'ru')

 def test_owner_revocation_reaches_other_app_instance(self):
  with tempfile.TemporaryDirectory() as td:
   path=pathlib.Path(td)/'test.db'
   headers={'X-FoxFix':'local','X-Company-Id':'legacy'}
   base='http://127.0.0.1:8765'
   with TestClient(create_app(Store(path)),base_url=base,headers=headers) as first, TestClient(create_app(Store(path)),base_url=base,headers=headers) as second:
    credentials=dict(email='owner@example.test',password='synthetic-owner-password')
    first.post('/api/auth/register',json=dict(**credentials,name='Demo',company='Synthetic',language='en')).raise_for_status()
    second.post('/api/auth/login',json=credentials).raise_for_status()
    second.get('/api/v1/companies').raise_for_status()
    first.post('/api/v1/auth/security/revoke',json={'current':credentials['password']}).raise_for_status()
    self.assertEqual(second.get('/api/v1/companies').status_code,401)
    second.post('/api/auth/login',json=credentials).raise_for_status()
    second.get('/api/v1/companies').raise_for_status()
