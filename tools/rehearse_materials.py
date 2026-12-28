"""Rehearse the v0.20 material backfill against a scratch SQLite connection."""
import sqlite3

from backend.materials import material_rows


def rehearse_materials(connection: sqlite3.Connection, company_id: str, snapshot: dict):
    """Import one frozen workspace. Repeating it verifies each existing row."""
    with connection:
        connection.execute("""CREATE TABLE IF NOT EXISTS material_rehearsal (
            company_id TEXT NOT NULL, expense_id TEXT NOT NULL, client_id TEXT NOT NULL,
            project_id TEXT, category TEXT NOT NULL, amount_cents INTEGER NOT NULL,
            source_json TEXT NOT NULL, PRIMARY KEY (company_id, expense_id)
        )""")
        imported = 0
        for _, _, row in material_rows(company_id, snapshot):
            _, expense_id, *values = row
            imported += 1
            existing = connection.execute(
                """SELECT client_id, project_id, category, amount_cents, source_json
                   FROM material_rehearsal WHERE company_id=? AND expense_id=?""",
                (company_id, expense_id),
            ).fetchone()
            if existing is None:
                connection.execute("INSERT INTO material_rehearsal VALUES (?,?,?,?,?,?,?)",
                                   (company_id, expense_id, *values))
            elif tuple(existing) != tuple(values):
                raise ValueError("Previously imported expense differs from its source")
        count = connection.execute("SELECT COUNT(*) FROM material_rehearsal WHERE company_id=?",
                                   (company_id,)).fetchone()[0]
        if count != imported:
            raise ValueError("Previously imported expense is missing from the source")
