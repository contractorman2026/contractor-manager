import pathlib,tempfile,unittest
from fastapi.testclient import TestClient
from backend.main import create_app
from backend.storage import Store
class TeamTests(unittest.TestCase):
 def test_boundaries(self):
  with tempfile.TemporaryDirectory() as td:
   store=Store(pathlib.Path(td)/'foxfix.db'); app=create_app(store); base='http://127.0.0.1:8765'; owner=TestClient(app,base_url=base); staff=TestClient(app,base_url=base); h={'X-FoxFix':'local'}
   def post(c,p,b,cid='legacy'):return c.post('/api/'+p,headers={**h,'X-Company-Id':cid},json=b)
   def get(c,p,cid='legacy'):return c.get('/api/'+p,headers={**h,'X-Company-Id':cid})
   def save(c,cid,data,rev=0):return c.put('/api/state',headers={**h,'X-Company-Id':cid},json={'revision':rev,'data':data})
   self.assertEqual(post(owner,'auth/register',dict(email='owner@example.com',name='Owner',company='First',language='en',password='owner-password123')).status_code,200)
   data=dict(clients=[{'id':'a','name':'Secret A'}],estimates=[],invoices=[{'id':'secret-invoice','amount':999}],prices=[],projects=[{'id':'one','name':'Assigned','cost':900},{'id':'two','name':'Hidden'}]);self.assertEqual(save(owner,'legacy',data).status_code,200)
   self.assertEqual(get(owner,'team/members').status_code,403)
   self.assertEqual(get(owner,'v1/team/members').status_code,403)
   self.assertEqual(post(owner,'modules',{'teamEnabled':True}).status_code,200)
   member=dict(email='worker@example.com',name='Worker',role='worker',language='es',password='worker-password123');self.assertEqual(post(owner,'team/members',member).status_code,200); mid=get(owner,'team/members').json()[0]['id']
   self.assertEqual(post(owner,'team/members/'+mid,dict(role='worker',active=True,projects=['one'])).status_code,200)
   cid=post(owner,'team/companies',{'name':'Second'}).json()['id'];self.assertEqual(post(owner,'team/switch',{'id':cid}).status_code,200)
   self.assertEqual(get(owner,'calendar/status').status_code,409);self.assertEqual(get(owner,'state').status_code,409);self.assertIsNone(get(owner,'state',cid).json()['data']);self.assertEqual(get(owner,'team/members',cid).status_code,403);self.assertEqual(post(owner,'modules',{'teamEnabled':True},cid).status_code,200);self.assertEqual(get(owner,'team/members',cid).json(),[])
   self.assertEqual(post(owner,'team/members/'+mid,dict(role='manager',active=True),cid).status_code,400)
   second=dict(clients=[{'id':'b','name':'Secret B'}],estimates=[],invoices=[],prices=[]);self.assertEqual(save(owner,cid,second).status_code,200)
   self.assertEqual(post(staff,'auth/login',member).status_code,200);self.assertEqual(post(staff,'calendar/calendars',{}).status_code,403);self.assertEqual(get(staff,'state').status_code,403);self.assertEqual(get(staff,'state',cid).status_code,403);self.assertEqual(get(staff,'team/companies').status_code,403);self.assertEqual(post(staff,'team/switch',{'id':cid}).status_code,403);self.assertEqual(save(staff,'legacy',second).status_code,403)
   self.assertEqual(get(staff,'v1/staff/view',cid).status_code,409)
   self.assertEqual(get(staff,'v1/staff/view').json(),get(staff,'staff/view').json())
   self.assertEqual(get(staff,'v1/settings/company').status_code,403)
   self.assertEqual(get(staff,'v1/team/audit').status_code,403)
   self.assertEqual(get(staff,'v1/clients').status_code,403)
   self.assertEqual(staff.patch('/api/v1/clients/a', headers={**h,'X-Company-Id':'legacy'},
                               json={'revision':1,'name':'Denied'}).status_code,403)
   self.assertEqual(post(staff,'team/project-assignments',dict(projectId='one',members=[])).status_code,403)
   self.assertEqual(post(owner,'team/project-assignments',dict(projectId='one',members=[mid]),cid).status_code,400)
   view=get(staff,'staff/view',cid).json();self.assertEqual(view,{'projects':[{'id':'one','name':'Assigned'}]});self.assertNotIn('Secret B',str(view))
   self.assertEqual(post(owner,'team/switch',{'id':'legacy'},cid).status_code,200);self.assertEqual(get(owner,'state').json()['data'],data)
   self.assertEqual(post(owner,'team/project-assignments',dict(projectId='two',members=[mid])).status_code,200)
   self.assertEqual({p['id'] for p in get(staff,'staff/view').json()['projects']},{'one','two'})
   self.assertEqual(post(staff,'modules',{'teamEnabled':False}).status_code,403)
   self.assertEqual(post(owner,'modules',{'teamEnabled':False}).status_code,200)
   self.assertEqual(get(staff,'staff/view').status_code,401)
   self.assertEqual(post(staff,'auth/login',member).status_code,401)
   self.assertEqual(get(owner,'team/members').status_code,403)
   self.assertEqual(get(owner,'state').json()['data'],data)
   self.assertEqual(post(owner,'modules',{'teamEnabled':True}).status_code,200)
   self.assertEqual(get(staff,'staff/view').status_code,401)
   self.assertEqual(post(staff,'auth/login',member).status_code,200)
   self.assertEqual({p['id'] for p in get(staff,'staff/view').json()['projects']},{'one','two'})
   self.assertEqual(post(owner,'team/project-assignments',dict(projectId='one',members=[])).status_code,200)
   self.assertEqual([p['id'] for p in get(staff,'staff/view').json()['projects']],['two'])
   self.assertEqual(post(owner,'team/project-assignments',dict(projectId='two',members=['foreign'])).status_code,400)
   self.assertEqual(post(owner,'team/members/'+mid,dict(role='estimator',active=True)).status_code,200);self.assertEqual(get(staff,'staff/view').status_code,401)
   self.assertEqual(post(staff,'auth/login',member).status_code,200);view=get(staff,'staff/view').json();self.assertEqual(view['clients'][0]['name'],'Secret A');self.assertNotIn('invoices',view)
   self.assertEqual(post(owner,'team/members/'+mid,dict(role='estimator',active=False)).status_code,200);self.assertEqual(get(staff,'staff/view').status_code,401)
   self.assertEqual(post(staff,'auth/login',member).status_code,401)
   self.assertTrue(get(owner,'team/audit').json())
   restarted=TestClient(create_app(Store(store.path)),base_url=base);self.assertEqual(post(restarted,'auth/login',dict(email='owner@example.com',password='owner-password123')).status_code,200);self.assertEqual(post(restarted,'team/switch',{'id':cid}).status_code,200);self.assertEqual(get(restarted,'state',cid).json()['data'],second)

class OwnerMembershipTests(unittest.TestCase):
 def test_migrate_once_and_recheck_active_session(self):
  from contextlib import closing
  from backend.team import TeamAuth
  with tempfile.TemporaryDirectory() as td:
   store=Store(pathlib.Path(td)/'synthetic.db')
   app=create_app(store)
   auth=TeamAuth(store.path)
   auth.register(dict(name='Owner',company='Demo',email='owner@example.test',password='synthetic-password',language='en'))
   other=auth.create_company({'id':'owner','company_id':'legacy'},{'name':'Second'})
   with closing(store.connect()) as conn,conn:
    conn.execute('DROP TABLE cm_owner_memberships')
   migrated=TeamAuth(store.path)
   self.assertEqual(migrated.company_ids('owner'),['legacy',other])
   with TestClient(app,base_url='http://127.0.0.1:8765',headers={'X-FoxFix':'local','X-Company-Id':'legacy'}) as browser:
    login=dict(email='owner@example.test',password='synthetic-password')
    browser.post('/api/v1/auth/login',json=login).raise_for_status()
    browser.post('/api/v1/companies/switch',json={'id':other}).raise_for_status()
    with closing(store.connect()) as conn,conn:
     conn.execute('DELETE FROM cm_owner_memberships WHERE company_id=?',(other,))
    self.assertEqual(browser.get('/api/state',headers={'X-Company-Id':other}).status_code,401)
    self.assertEqual(TeamAuth(store.path).company_ids('owner'),['legacy'])
    browser.post('/api/v1/auth/login',json=login).raise_for_status()
    self.assertEqual([c['id'] for c in browser.get('/api/v1/companies').json()],['legacy'])
    self.assertEqual(browser.post('/api/v1/companies/switch',json={'id':other}).status_code,400)
