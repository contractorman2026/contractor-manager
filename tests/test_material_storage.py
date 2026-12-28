import copy
import json
import shutil
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.main import create_app
from backend.storage import Store
from backend.team import TeamAuth
from test_material_migration import sample_workspace


class MaterialStorageTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = Store(Path(folder.name) / 'source' / 'foxfix.db')
        self.http = TestClient(create_app(self.store), base_url='http://127.0.0.1:8765')
        self.addCleanup(self.http.close)
        self.headers = {'X-FoxFix': 'local', 'X-Company-Id': 'legacy'}
        self.post('auth/register', dict(name='Test', company='Test', email='test@example.test',
                                        password='long-test-password', language='en'))
        self.second = self.post('team/companies', {'name': 'Second'})['id']
        self.source = sample_workspace()
        # A v0.20 database that has never seen the material tables.
        with closing(self.store.connect()) as db, db:
            db.execute('INSERT INTO state VALUES(1,7,?)', (json.dumps(self.source),))
            db.execute('UPDATE cm_companies SET revision=4,data=? WHERE id=?',
                       (json.dumps(self.source), self.second))

    def post(self, endpoint, body):
        response = self.http.post('/api/'+endpoint, headers=self.headers, json=body)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def put(self, rev, data, status=200):
        response = self.http.put('/api/state', headers=self.headers, json={'revision':rev,'data':data})
        self.assertEqual(response.status_code, status, response.text)
        return response.json()

    def get(self):
        response = self.http.get('/api/state', headers=self.headers)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def switch(self, cid):
        self.post('team/switch', {'id':cid})
        self.headers['X-Company-Id'] = cid

    def test_normal_saves_isolation_and_restore(self):
        for company, revision in [('legacy', 7), (self.second, 4)]:
            self.switch(company)
            prior = self.get()
            self.assertEqual(prior['revision'], revision)
            self.assertTrue(prior['data']['clients'][0]['expenses'][1]['id'])
            backups = set(self.store.back.glob('*.db'))
            self.put(revision-1, prior['data'], 409)
            self.assertEqual(set(self.store.back.glob('*.db')), backups)
            saved = self.put(revision, self.source)
            self.assertEqual(len(saved['materialIds']), 2)
            self.assertEqual(self.get()['data'], prior['data'])
            new_backups = set(self.store.back.glob('before-materials-*.db')) - backups
            self.assertEqual(len(new_backups), 1)
            restored = self.store.path.parent.parent / ('restore-'+company) / 'foxfix.db'
            restored.parent.mkdir()
            shutil.copyfile(new_backups.pop(), restored)
            with closing(sqlite3.connect(restored)) as db:
                self.assertEqual(db.execute('PRAGMA integrity_check').fetchone(), ('ok',))
                if company == 'legacy':
                    old = db.execute('SELECT revision,data FROM state').fetchone()
                else:
                    old = db.execute('SELECT revision,data FROM cm_companies WHERE id=?',(company,)).fetchone()
                self.assertEqual((old[0], json.loads(old[1])), (revision, self.source))
            restored_store = Store(restored)
            self.assertEqual(TeamAuth(restored).read_state(restored_store, company), prior)

            data = prior['data']
            expenses = data['clients'][0]['expenses']
            survivor = expenses[1]['id']
            expenses.pop(0)
            expenses[0].update(amount='20.10', projectId='')
            self.put(revision+1, data)
            self.assertEqual(self.get()['data'], data)
            with closing(self.store.connect()) as db:
                row = db.execute('SELECT amount_cents,project_id FROM cm_materials WHERE company_id=? AND expense_id=?',
                                 (company,survivor)).fetchone()
                self.assertEqual(row, (2010, None))
                self.assertEqual(db.execute('SELECT COUNT(*) FROM cm_materials WHERE company_id=?',(company,)).fetchone(), (3,))
            data['clients'][0]['expenses'].clear()
            data['clients'][1]['expenses'].clear()
            self.put(revision+2, data)
            self.assertEqual(self.get()['data'], data)
        self.switch('legacy')
        self.assertEqual(self.get()['revision'], 10)
        with closing(self.store.connect()) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM cm_materials').fetchone(), (0,))

    def test_rollback_after_material_write_and_backup_failure(self):
        for company, revision in [('legacy', 7), (self.second, 4)]:
            self.switch(company)
            self.put(revision, self.source)
            before = self.get()
            changed = copy.deepcopy(before['data'])
            changed['clients'][0]['expenses'][0]['amount'] = 100
            with closing(self.store.connect()) as db, db:
                table = 'fx_meta' if company == 'legacy' else 'cm_companies'
                event = 'INSERT' if company == 'legacy' else 'UPDATE'
                db.execute(f"""CREATE TRIGGER fail_save BEFORE {event} ON {table}
                               BEGIN SELECT RAISE(ABORT,'test interruption'); END""")
            self.put(revision+1, changed, 503)
            with closing(self.store.connect()) as db, db:
                db.execute('DROP TRIGGER fail_save')
                self.assertEqual(db.execute('SELECT revision FROM cm_material_versions WHERE company_id=?',
                                            (company,)).fetchone(), (revision+1,))
            self.assertEqual(self.get(), before)
            with patch.object(self.store, 'snapshot', side_effect=OSError('backup unavailable')):
                self.put(revision+1, changed, 503)
            self.assertEqual(self.get(), before)
            self.put(revision+1, changed)
            self.assertEqual(self.get()['data'], changed)

    def test_old_writer_and_first_migration_retry(self):
        # Abort at the last step, including transactional table creation.
        with closing(self.store.connect()) as db, db:
            db.execute("""CREATE TRIGGER fail_audit BEFORE INSERT ON cm_audit
                          BEGIN SELECT RAISE(ABORT,'interrupted'); END""")
        self.put(7, self.source, 503)
        self.assertEqual(self.get()['revision'], 7)
        with closing(self.store.connect()) as db, db:
            self.assertFalse(db.execute("SELECT 1 FROM sqlite_master WHERE name='cm_materials'").fetchone())
            db.execute('DROP TRIGGER fail_audit')
        self.put(7, self.source)
        for company, revision in [('legacy',8), (self.second,4)]:
            self.switch(company)
            self.put(revision, self.get()['data'])
            # A v0.20 writer increments only its own snapshot revision.
            older = self.get()['data']
            older['clients'][0]['expenses'][0]['amount'] = 80
            with closing(self.store.connect()) as db, db:
                if company == 'legacy':
                    db.execute('UPDATE state SET revision=?,data=?',(revision+2,json.dumps(older)))
                else:
                    db.execute('UPDATE cm_companies SET revision=?,data=? WHERE id=?',
                               (revision+2,json.dumps(older),company))
            self.assertEqual(self.get(), {'revision':revision+2, 'data':older})
            self.put(revision+2, older)
            with closing(self.store.connect()) as db:
                self.assertEqual(db.execute('SELECT amount_cents FROM cm_materials WHERE company_id=? AND expense_id=?',
                                            (company,'receipt')).fetchone(), (8000,))

    def test_expense_categories_roundtrip_and_validation(self):
        categories = ['materials','labor','subcontractors','rental','disposal','delivery','permits','transport','other']
        data = self.get()['data']
        for category in categories:
            data['clients'][0]['expenses'].append(dict(
                id='new-'+category, projectId='kitchen', category=category,
                date='2026-12-08', description='Synthetic receipt', amount='12.34'))
        for row, description in zip(data['clients'][0]['expenses'][-3:], ['', ' ', None]):
            row['description'] = description
        del data['clients'][0]['expenses'][-4]['description']
        self.put(7, data)
        self.assertEqual(self.get()['data'], data)
        with closing(self.store.connect()) as db:
            totals = dict(db.execute("""SELECT category,SUM(amount_cents) FROM cm_materials
                WHERE company_id='legacy' AND project_id='kitchen' GROUP BY category"""))
        self.assertEqual(totals, {key:1234+(3670 if key=='materials' else 0) for key in categories})
        for fields in (dict(category='unknown'),dict(category=None),dict(date='2026-02-30'),
                       dict(description=123),dict(amount='12.345'),dict(projectId='bath')):
            bad = copy.deepcopy(data)
            bad['clients'][0]['expenses'][-1].update(fields)
            self.put(8,bad,400)
            self.assertEqual(self.get(),dict(revision=8,data=data))
        self.switch(self.second)
        self.assertEqual(self.get()['revision'],4)
        self.assertFalse(any('category' in x for x in self.get()['data']['clients'][0]['expenses']))
