import copy
import json
import sqlite3
import unittest
from contextlib import closing

from tools.rehearse_materials import rehearse_materials


def sample_workspace():
    purchase = dict(date="2026-12-08", description="Paint", amount="18.35", projectId="kitchen")
    return dict(
        clients=[
            dict(id="client", expenses=[
                dict(purchase, id="receipt", vendor="Demo Supply"),
                dict(purchase),
                dict(date="2026-12-08", description="Tape", amount=0.30),
            ]),
            dict(id="other", expenses=[
                dict(id="other-receipt", date="2026-12-01", description="Brush", amount=2, projectId=""),
            ]),
        ],
        projects=[dict(id="kitchen", clientId="client"), dict(id="bath", clientId="other")],
        prices=[], estimates=[], invoices=[],
    )


class MaterialMigrationTests(unittest.TestCase):
    def test_preserves_receipts_links_totals_and_company_boundaries(self):
        snapshot = sample_workspace()
        original = copy.deepcopy(snapshot)
        with closing(sqlite3.connect(":memory:")) as db:
            rehearse_materials(db, "legacy", snapshot)
            all_rows = "SELECT * FROM material_rehearsal WHERE company_id=? ORDER BY expense_id"
            first = db.execute(all_rows, ("legacy",)).fetchall()
            rehearse_materials(db, "legacy", snapshot)
            self.assertEqual(db.execute(all_rows, ("legacy",)).fetchall(), first)
            self.assertEqual(snapshot, original)
            self.assertEqual(len(first), 4)
            self.assertEqual({row[4] for row in first}, {"materials"})
            self.assertEqual(sum(row[5] for row in first), 3900)
            self.assertEqual(sum(row[5] for row in first if row[2] == "client"), 3700)
            self.assertEqual(sum(row[5] for row in first if row[3] == "kitchen"), 3670)
            self.assertEqual(sum(row[5] for row in first if row[3] is None), 230)
            originals = [expense for client in snapshot["clients"] for expense in client["expenses"]]
            self.assertCountEqual([json.loads(row[6]) for row in first], originals)
            self.assertIn("receipt", [row[1] for row in first])
            other = sample_workspace()
            other["clients"][0]["expenses"][0]["amount"] = 100
            rehearse_materials(db, "second", other)
            self.assertEqual(db.execute(all_rows, ("legacy",)).fetchall(), first)
            self.assertEqual(sum(row[5] for row in db.execute(all_rows, ("second",))), 12065)

    def test_rejects_ambiguous_input_atomically(self):
        for change in ({"id": "receipt"}, {"amount": "0.005"}, {"projectId": "bath"},
                       {"projectId": "unknown"}):
            with self.subTest(change=change), closing(sqlite3.connect(":memory:")) as db:
                source = sample_workspace()
                source["clients"][0]["expenses"][1].update(change)
                with self.assertRaises(ValueError):
                    rehearse_materials(db, "legacy", source)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM material_rehearsal").fetchone()[0], 0)

    def test_changed_snapshot_cannot_overwrite_a_receipt(self):
        with closing(sqlite3.connect(":memory:")) as db:
            source = sample_workspace()
            rehearse_materials(db, "legacy", source)
            source["clients"][0]["expenses"][0]["amount"] = 500
            with self.assertRaises(ValueError):
                rehearse_materials(db, "legacy", source)
            self.assertEqual(db.execute("SELECT SUM(amount_cents) FROM material_rehearsal").fetchone()[0], 3900)
