import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from backend.calendar_sync import CalendarSync
from contextlib import closing
from backend.main import create_app
from backend.storage import Store


class GoogleCalendarTests(unittest.TestCase):
    def test_upgrade_preserves_calendar_history_and_other_companies(self):
        with tempfile.TemporaryDirectory() as td:
            store = Store(Path(td)/'foxfix.db')
            CalendarSync(store,None)
            with closing(store.connect()) as c, c:
                for key in ['legacy','google:legacy','google:second']:
                    c.execute("INSERT INTO cm_calendar_links(company,calendar,name,marker,enabled) VALUES(?,?,?,?,1)",
                              (key,key,key,key))
            service = CalendarSync(store,None)
            self.assertTrue(service.status("legacy")["enabled"])
            self.assertFalse(service.status("google:legacy")["enabled"])
            self.assertEqual(service.status("google:legacy")["name"],"google:legacy")
            self.assertTrue(service.status("google:second")["enabled"])

    def test_shared_calendars(self):
        url = 'http://192.168.1.10:8766'
        headers = {'X-FoxFix':'local','Origin':url,'X-Company-Id':'legacy'}
        account = dict(email='owner@example.test',name='Test Owner',company='Demo',
                       language='ru',password='test-only-password-123')
        choices = [dict(id='g',title='Work',calDAV=True,source='Demo'),
                   dict(id='a',title='Home'),
                   dict(id='private',title='Personal',calDAV=True),
                   dict(id='local',title='Work',calDAV=False)]
        sent, deleted, created = [], [], []
        visit = dict(title='Demo',start=1800000000,end=1800003600,address='Demo')
        def bridge(cmd):
            if cmd['action']=='sources':
                return [dict(id='gmail' if cmd['google'] else 'icloud', title='Demo')]
            if cmd['action']=='create':
                created.append(cmd)
                return [dict(id='new',title=cmd['title'],source='Demo')]
            if cmd['action'] in ('authorize','list'):
                return choices
            cal = cmd['calendar']
            self.assertEqual(bool(cmd.get('google')),cal=='g')
            if cmd['action']=='discover':
                return [dict(nativeID='import',externalID='ext',value=dict(visit,title='Imported'))] if cal=='g' else []
            if cmd['action']=='delete':
                deleted.extend((cal,e['id']) for e in cmd['events'])
                return [dict(id=e['id'],deleted=True) for e in cmd['events']]
            sent.extend((cal,e['id']) for e in cmd['events'])
            return [dict(id=e['id'],nativeID=e.get('nativeID') or cal+e['id'],value=e['local'])
                    for e in cmd['events']]

        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ,{},clear=True), \
             patch('backend.calendar_sync.apple_bridge',side_effect=bridge):
            app = create_app(Store(Path(td)/'foxfix.db'),8766,mobile_test_host='192.168.1.10',mac_calendar=True)
            with TestClient(app,base_url=url,headers=headers,client=('192.168.1.10',50001)) as mac:
                phone = TestClient(app,base_url=url,headers=headers,client=('192.168.1.20',50002))
                self.addCleanup(phone.close)
                self.assertEqual(mac.post('/api/auth/register',json=account).status_code,200)
                self.assertEqual(phone.post('/api/auth/login',json=account).status_code,200)
                apple = '/api/calendar/'
                google = apple+'google/'
                for route,source in [(google,'gmail'),(apple,'icloud')]:
                    payload = dict(sourceID=source,title='  Work calendar  ')
                    self.assertEqual(phone.post(route+'create',json=payload).status_code,403)
                    self.assertEqual(phone.post(route+'sources',json={}).status_code,403)
                    self.assertEqual(mac.post(route+'sources',json={}).json()[0]['id'],source)
                    for bad in [dict(title=' '),dict(title='X'*81),dict(sourceID='invalid')]:
                        self.assertEqual(mac.post(route+'create',json={**payload,**bad}).status_code,409)
                    self.assertEqual(mac.post(route+'create',json=payload).json()['title'],'Work calendar')
                    self.assertFalse(mac.get(route+'status').json()['enabled'])
                self.assertEqual([x['google'] for x in created],[True,False])
                self.assertEqual(phone.get(google+'status').status_code,403)
                self.assertEqual(phone.post(google+'connection',json={'calendar':'g'}).status_code,403)
                self.assertEqual(mac.post(google+'calendars',json={}).json(),choices[::2])
                self.assertEqual(mac.post(google+'connection',json={'calendar':'local'}).status_code,409)
                eid = str(uuid4())
                def revision():
                    return mac.get('/api/state').json()['revision']
                self.assertEqual(phone.put('/api/v1/appointments/'+eid,json=dict(visit,revision=revision())).status_code,200)
                for route, cal in [(apple,'a'),(google,'g')]:
                    if route==google:
                        self.assertEqual(mac.post(google+'create',json=dict(sourceID='gmail',title='Busy')).status_code,409)
                        self.assertEqual(len(created),2)
                        for data in [{'calendar':cal},{'calendar':cal,'switch':True}]:
                            self.assertEqual(mac.post(route+'connection',json=data).status_code,409)
                            self.assertTrue(mac.get(apple+'status').json()['enabled'])
                        self.assertEqual(mac.post(apple+'connection',json={'calendar':None}).status_code,200)
                    self.assertEqual(mac.post(route+'connection',json={'calendar':cal}).status_code,200)
                    self.assertEqual(mac.post(route+'sync').status_code,200)
                    self.assertIn((cal,eid),sent)
                self.assertEqual(mac.post(google+'sync').status_code,200)
                items = phone.get('/api/v1/appointments').json()['items']
                self.assertCountEqual([e['title'] for e in items],['Demo','Imported'])
                self.assertEqual(mac.post(apple+'delete',json=dict(id=eid,revision=revision())).status_code,200)
                for route in [apple,google]:
                    self.assertEqual(mac.post(route+'sync').status_code,200)
                self.assertCountEqual(deleted,[('g',eid)])
                self.assertFalse(mac.get(apple+'status').json()['enabled'])
                self.assertEqual(mac.post(apple+'connection',json={'calendar':'a','switch':True}).status_code,409)
                self.assertTrue(mac.get(google+'status').json()['enabled'])
                choices.append(dict(choices[0],id='another'))
                self.assertEqual(mac.post(google+'connection',json={'calendar':'another'}).status_code,409)
                choices[0]['title']='Personal'
                self.assertEqual(mac.post(google+'sync').status_code,200)
                choices[0]['calDAV']=False
                self.assertEqual(mac.post(google+'sync').status_code,409)
                self.assertEqual(mac.post(google+'connection',json={'calendar':None}).status_code,200)
                self.assertFalse(mac.get(google+'status').json()['enabled'])
                self.assertFalse(mac.get(apple+'status').json()['enabled'])
                self.assertEqual([i['title'] for i in phone.get('/api/v1/appointments').json()['items']],['Imported'])
