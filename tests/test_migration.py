from contextlib import closing
import json, sqlite3, tempfile, pathlib, sys, unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from backend.storage import Store, Conflict
from backend.main import create_app
from fastapi.testclient import TestClient
class Migration(unittest.TestCase):
 def test_upgrade_and_rollback(self):
  with tempfile.TemporaryDirectory() as folder:
   p=pathlib.Path(folder)/'foxfix.db'; d={'clients':[{'id':'c','name':'Тест'}],'estimates':[{'id':'e','clientId':'c'}],'invoices':[{'id':'i','clientId':'c','payments':[{'amount':300}]}],'prices':[{'name':'LVP'}],'contracts':[{'id':'k'}],'projects':[{'id':'p'}],'custom':{'keep':True}}
   with closing(sqlite3.connect(p)) as c, c:
    c.execute('CREATE TABLE state(id INTEGER PRIMARY KEY,revision INTEGER,data TEXT)'); c.execute('INSERT INTO state VALUES(1,7,?)',(json.dumps(d),))
   s=Store(p); self.assertEqual(s.read(),{'revision':7,'data':d}); self.assertTrue(list(s.back.glob('before-v016-*.db')))
   d['clients'][0]['name']='Updated'; self.assertEqual(s.save(7,d),{'revision':8}); self.assertEqual(Store(p).read()['data'],d)
   with self.assertRaises(Conflict):s.save(7,d)
   with closing(sqlite3.connect(p)) as c, c:
    self.assertEqual(c.execute('SELECT COUNT(*) FROM fx_clients').fetchone()[0],1); self.assertEqual(json.loads(c.execute('SELECT data FROM state').fetchone()[0]),d)
    d['clients'].append({'id':'new'});c.execute('UPDATE state SET revision=9,data=?',(json.dumps(d),))
   self.assertEqual(s.read(),{'revision':9,'data':d})
   for b in s.back.glob('*.db'):
    with closing(sqlite3.connect(b)) as c:self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0],'ok')
 def test_http(self):
  with tempfile.TemporaryDirectory() as folder:
   s=Store(pathlib.Path(folder)/'foxfix.db'); client=TestClient(create_app(s),base_url='http://127.0.0.1:8765'); h={'X-FoxFix':'local'}
   self.assertEqual(client.get('/').status_code,200); self.assertEqual(client.get('/assets/app.js').status_code,200); self.assertEqual(client.get('/assets/style.css').status_code,200)
   self.assertEqual(client.get('/api/state').status_code,403); self.assertEqual(client.get('/api/state',headers={**h,'Origin':'https://example.com'}).status_code,403)
   self.assertEqual(client.get('/api/state',headers=h).status_code,401); self.assertEqual(client.post('/api/auth/register',headers=h,json={'email':'test@example.com','name':'Test','company':'Test LLC','password':'Test-password-123','language':'es'}).status_code,200); self.assertEqual(client.get('/api/state',headers=h).json(),{'revision':0,'data':None}); d={k:[] for k in ['clients','estimates','invoices','prices']}
   self.assertEqual(client.put('/api/state',headers=h,json={'revision':0,'data':d}).json(),{'revision':1}); self.assertEqual(client.get('/api/state',headers=h).json()['data'],d)
   self.assertEqual(client.put('/api/state',headers=h,json={'revision':0,'data':d}).status_code,409);self.assertEqual(client.put('/api/state',headers=h,json={'revision':1,'data':{}}).status_code,400)
if __name__=='__main__':unittest.main()
