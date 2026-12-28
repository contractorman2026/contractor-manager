"""Material rows for the revisioned workspace API."""
from collections import Counter
import json
import uuid
from decimal import Decimal, InvalidOperation
from datetime import date

EXPENSE_CATEGORIES = {"materials", "labor", "subcontractors", "rental", "disposal",
                      "delivery", "permits", "transport", "other"}


def amount_cents(value):
    try:
        amount = Decimal(str(value))
        if amount.is_finite() and 0 < amount <= Decimal("90071992547409.91"):
            if amount == amount.quantize(Decimal("0.01")):
                return int(amount * 100)
    except InvalidOperation:
        pass
    raise ValueError("Expected a positive amount in whole cents")


def legacy_id(company_id, client_id, position):
    origin = json.dumps([company_id, client_id, position], ensure_ascii=False)
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "foxfix/legacy-material/" + origin))


def material_rows(company_id, snapshot):
    """Yield rows in UI order. Keep all legacy receipt fields for round trips."""
    owners = {}
    for project in snapshot.get("projects", []):
        owners.setdefault(project.get("id"), []).append(project.get("clientId"))
    seen = set()
    clients = Counter(c.get("id") for c in snapshot["clients"])
    for index, client in enumerate(snapshot["clients"]):
        expenses = client.get("expenses", [])
        if not isinstance(expenses, list):
            raise ValueError("Invalid material collection")
        client_id = client.get("id")
        if not expenses:
            continue
        if not isinstance(client_id, str) or not client_id or clients[client_id] != 1:
            raise ValueError("Missing or ambiguous client ID")
        for position, expense in enumerate(expenses):
            if not isinstance(expense, dict):
                raise ValueError("Invalid material expense")
            category = expense.get("category", "materials")
            if not isinstance(category, str) or category not in EXPENSE_CATEGORIES:
                raise ValueError("Invalid expense category")
            if "category" in expense:
                day = expense.get("date")
                if not isinstance(day, str) or date.fromisoformat(day).isoformat() != day:
                    raise ValueError("Invalid expense date")
                if expense.get("description") is not None and not isinstance(expense["description"], str):
                    raise ValueError("Invalid expense description")
            project_id = expense.get("projectId") or None
            if project_id is not None and owners.get(project_id) != [client_id]:
                raise ValueError("Unknown or ambiguous project for this client")
            expense_id = expense.get("id")
            if expense_id is None or expense_id == "":
                expense_id = legacy_id(company_id, client_id, position)
            if not isinstance(expense_id, str) or expense_id in seen:
                raise ValueError("Invalid or duplicate expense ID")
            seen.add(expense_id)
            source = json.dumps(expense, ensure_ascii=False, sort_keys=True, allow_nan=False)
            yield index, position, (company_id, expense_id, client_id, project_id, category,
                                    amount_cents(expense.get("amount")), source)


def migrated_revision(connection, company_id):
    exists = connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='cm_material_versions'").fetchone()
    if exists:
        row = connection.execute("SELECT revision FROM cm_material_versions WHERE company_id=?", (company_id,)).fetchone()
        if row:
            return row[0]


def write_materials(connection, company_id, revision, data, rows):
    """The caller holds BEGIN IMMEDIATE and owns rollback, backup and commit."""
    connection.execute("""CREATE TABLE IF NOT EXISTS cm_material_versions (
        company_id TEXT PRIMARY KEY, revision INTEGER NOT NULL)""")
    connection.execute("""CREATE TABLE IF NOT EXISTS cm_materials (
        company_id TEXT NOT NULL, expense_id TEXT NOT NULL, client_id TEXT NOT NULL,
        project_id TEXT, category TEXT NOT NULL, amount_cents INTEGER NOT NULL CHECK(amount_cents>0),
        source_json TEXT NOT NULL, position INTEGER NOT NULL, PRIMARY KEY(company_id,expense_id),
        UNIQUE(company_id,client_id,position))""")
    connection.execute("DELETE FROM cm_materials WHERE company_id=?", (company_id,))
    assigned = []
    for index, position, row in rows:
        connection.execute("INSERT INTO cm_materials VALUES (?,?,?,?,?,?,?,?)", (*row, position))
        expense = data["clients"][index]["expenses"][position]
        if not expense.get("id"):
            expense["id"] = row[1]
            assigned.append([index, position, row[1]])
    connection.execute("INSERT OR REPLACE INTO cm_material_versions VALUES (?,?)", (company_id, revision))
    return assigned


def load_materials(connection, company_id, revision, data):
    if migrated_revision(connection, company_id) != revision:
        # Old releases may have saved a newer compatibility snapshot after rollback.
        for client in data["clients"]:
            for pos, expense in enumerate(client["expenses"] if isinstance(client.get("expenses"), list) else []):
                if isinstance(expense, dict) and not expense.get("id"):
                    expense["id"] = legacy_id(company_id, client.get("id"), pos)
        return
    by_client = {}
    for cid, eid, category, source in connection.execute(
        """SELECT client_id,expense_id,category,source_json FROM cm_materials
           WHERE company_id=? ORDER BY client_id,position""", (company_id,)
    ):
        expense = json.loads(source)
        expense["id"] = eid
        if category != "materials" or "category" in expense:
            expense["category"] = category
        by_client.setdefault(cid, []).append(expense)
    for client in data["clients"]:
        if "expenses" in client or client.get("id") in by_client:
            client["expenses"] = by_client.get(client.get("id"), [])
