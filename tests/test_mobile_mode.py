import os
import pathlib
import tempfile
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.main import create_app, main, mobile_data_directory, private_lan_ip, test_data_server_lock
from backend.storage import Store

class MobileModeTests(unittest.TestCase):
    def test_private_addresses_and_data_directory(self):
        for address in ('10.1.2.3','172.16.1.2','192.168.1.5'):
            self.assertTrue(private_lan_ip(address))
        for address in ('0.0.0.0','127.0.0.1','172.32.1.1','8.8.8.8','169.254.1.2','example.com','::1',''):
            self.assertFalse(private_lan_ip(address))
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            with patch('backend.main.ROOT',root), patch.dict(os.environ,FOXF_FIX_DATA=str(root/'normal')):
                self.assertEqual(mobile_data_directory(),root/'.mobile-test-data')
                (root/'normal').mkdir()
                (root/'.mobile-test-data').symlink_to(root/'normal',target_is_directory=True)
                with self.assertRaises(ValueError): mobile_data_directory()
                (root/'.mobile-test-data').unlink()
                (root/'.mobile-test-data').mkdir()
                (root/'normal'/'foxfix.db').touch()
                (root/'.mobile-test-data'/'foxfix.db').symlink_to(root/'normal'/'foxfix.db')
                with self.assertRaises(ValueError): mobile_data_directory()

    def test_launcher_uses_distinct_data_and_exact_binding(self):
        import json
        import sys
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            env={"FOXF_FIX_DATA":str(root/'normal')}
            with patch('backend.main.ROOT',root), patch.dict(os.environ,env,clear=True), patch.object(sys,'argv',['server.py','--mobile-test','192.168.1.10','--port','8767','--reload','--no-browser']), patch('uvicorn.run') as run, patch('os.umask'):
                main()
                config=json.loads(os.environ['_FOXF_FIX_RELOAD_CONFIG'])
                self.assertEqual(config['data'],str(root/'.mobile-test-data'))
                self.assertEqual(config['mobile_test_host'],'192.168.1.10')
                self.assertEqual(run.call_args.kwargs['host'],'192.168.1.10')
                self.assertFalse(run.call_args.kwargs['proxy_headers'])
                self.assertTrue(run.call_args.kwargs['reload'])
                self.assertFalse((root/'normal').exists())

    @unittest.skipUnless(os.name == "posix", "Shared development launcher is POSIX only")
    def test_shared_launch_backs_up_existing_database_and_blocks_second_server(self):
        import json
        import sys
        import sqlite3
        from contextlib import closing
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            env={"FOXF_FIX_DATA":str(root/'unrelated-production')}
            with patch('backend.main.ROOT',root), patch.dict(os.environ,env,clear=True), patch.object(sys,'argv',['server.py','--mobile-test','192.168.1.10','--share-dev-data','--port','8766','--reload','--no-browser']), patch('uvicorn.run') as run, patch('os.umask'):
                with self.assertRaises(SystemExit): main()
                run.assert_not_called()
                data=root/'.dev-data'
                store=Store(data/'foxfix.db')
                store.save(0,dict(clients=[{'id':'1','name':'Existing test client'}],estimates=[],invoices=[],prices=[]))
                with test_data_server_lock(data):
                    with self.assertRaises(SystemExit): main()
                    run.assert_not_called()
                main()
                config=json.loads(os.environ['_FOXF_FIX_RELOAD_CONFIG'])
                self.assertEqual(config['data'],str(data))
                self.assertEqual(config['mobile_test_host'],'192.168.1.10')
                self.assertEqual(run.call_args.kwargs['host'],'192.168.1.10')
                backups=list((data/'Backups').glob('contractor-backup-*/foxfix.db'))
                self.assertEqual(len(backups),1)
                with closing(sqlite3.connect(backups[0])) as db:
                    self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(),("ok",))
                    self.assertEqual(json.loads(db.execute("SELECT data FROM state WHERE id=1").fetchone()[0])["clients"][0]["name"],"Existing test client")
                self.assertEqual(store.read()['data']['clients'][0]['name'],'Existing test client')
                self.assertFalse((root/'.mobile-test-data').exists())
                self.assertFalse((root/'unrelated-production').exists())

    def test_lan_auth_and_host_origin_guards(self):
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ,{},clear=True):
            store=Store(pathlib.Path(td)/'foxfix.db')
            with self.assertRaises(ValueError):
                create_app(store,mobile_test_host='0.0.0.0')
            app=create_app(store,8767,mobile_test_host='192.168.1.10')
            url='http://192.168.1.10:8767'
            h={'X-FoxFix':'local','Origin':url}
            with TestClient(app,base_url=url,client=('192.168.1.20',50000)) as phone, TestClient(app,base_url=url,client=('192.168.1.10',50001)) as mac, TestClient(app,base_url=url,client=('8.8.8.8',50002)) as outside:
                self.assertEqual(phone.get('/').status_code,200)
                self.assertEqual(phone.get('/api/state',headers=h).status_code,401)
                self.assertEqual(phone.get('/api/auth/status').status_code,403)
                self.assertEqual(phone.get('/api/auth/status',headers={**h,'Host':'evil.test'}).status_code,403)
                self.assertEqual(phone.get('/api/auth/status',headers={**h,'Origin':'http://evil.test'}).status_code,403)
                self.assertEqual(outside.get('/',headers={'X-Forwarded-For':'192.168.1.20'}).status_code,403)
                registration=dict(email='mobile@example.test',name='Mobile Tester',company='Demo',language='en',password='test-only-password-123')
                self.assertEqual(phone.post('/api/auth/register',json=registration,headers=h).status_code,200)
                self.assertFalse(phone.get('/api/auth/status',headers=h).json()['profile']['localCalendarAccess'])
                self.assertEqual(phone.get('/api/calendar/status',headers=h).status_code,403)
                self.assertEqual(phone.get('/assets/secure-uuid.js').status_code,200)
                self.assertIn('secure-uuid.js',phone.get('/').text)
                self.assertEqual(mac.get('/api/state',headers=h).status_code,401)
                self.assertEqual(mac.post('/api/auth/login',json=registration,headers=h).status_code,200)
                state=phone.get('/api/state',headers=h).json()
                data=state['data'] or dict(clients=[],estimates=[],invoices=[],prices=[])
                data['clients'].append({'id':'fake-1','name':'Test client'})
                self.assertEqual(phone.put('/api/state',json={'revision':state['revision'],'data':data},headers=h).status_code,200)
                self.assertEqual(mac.get('/api/state',headers=h).json()['data']['clients'][0]['name'],'Test client')
                with TestClient(app,base_url=url,client=('192.168.1.30',50003)) as tablet:
                    self.assertEqual(tablet.post('/api/auth/login',json=registration,headers=h).status_code,200)
                    latest=tablet.get('/api/state',headers=h).json()
                    self.assertEqual(latest['data']['clients'][0]['name'],'Test client')
                    self.assertEqual(tablet.put('/api/state',json={'revision':state['revision'],'data':data},headers=h).status_code,409)
                    latest['data']['clients'][0]['name']='Edited on tablet'
                    self.assertEqual(tablet.put('/api/state',json=latest,headers=h).status_code,200)
                    self.assertEqual(mac.get('/api/state',headers=h).json()['data']['clients'][0]['name'],'Edited on tablet')
            normal=create_app(store,8767)
            with TestClient(normal,base_url=url,client=('192.168.1.20',50000)) as phone:
                self.assertEqual(phone.get('/').status_code,403)

if __name__ == '__main__': unittest.main()
