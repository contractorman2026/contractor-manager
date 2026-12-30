"""Versioned contact operations over the existing workspace transaction."""
import hashlib
import json
import sqlite3
import uuid
from contextlib import closing
from typing import Annotated, Literal

from fastapi import APIRouter, Header, HTTPException, Query, Request
from pydantic import model_validator

from .billing import estimate_client
from .api_common import Name, Text, Revision, find_record, save_workspace
from .history import HistoryConflict
from .storage import Conflict, REQUIRED

CONTACT_FIELDS = ("id", "name", "email", "phone", "address", "language")
class ContactCreate(Revision):
    name: Name
    email: Text = ""
    phone: Text = ""
    address: Text = ""
    language: Literal["en", "es", "ru"] | None = None


class ContactPatch(Revision):
    name: Name | None = None
    email: Text | None = None
    phone: Text | None = None
    address: Text | None = None
    language: Literal["en", "es", "ru"] | None = None

    @model_validator(mode="after")
    def require_changes(self):
        fields = self.model_fields_set - {"revision"}
        if not fields or any(getattr(self, key) is None for key in fields):
            raise ValueError("Supply at least one contact field with a non-null value")
        return self


def link_historical_documents(data):
    clients = data["clients"]
    estimates = data.get("estimates", [])
    for doc in [*estimates, *data.get("invoices", [])]:
        if doc.get("clientId"):
            continue
        source = doc
        if doc.get("estimateId"):
            matches = [row for row in estimates if row.get("id") == doc["estimateId"]]
            if len(matches) > 1:
                continue
            if matches:
                source = matches[0]
        if source.get("clientId"):
            ids = [c["id"] for c in clients if c.get("id") == source["clientId"]]
            if len(ids) == 1:
                doc["clientId"] = ids[0]
        else:
            client_id = estimate_client(clients, source)["id"]
            if client_id and sum(c.get("id") == client_id for c in clients) == 1:
                doc["clientId"] = client_id


def contact_record(data, client_id):
    return find_record((data or {}).get("clients", []), client_id, "Client")


def client_has_links(data, client):
    """Do not orphan even legacy documents or previously archived payments."""
    cid = str(client["id"])
    name = str(client.get("name") or "").strip().casefold()

    def direct(record):
        if record.get("clientId") not in (None, ""):
            return str(record["clientId"]) == cid
        # An ambiguous historical name is a reason to retain, not delete, a client.
        return bool(name and str(record.get("client") or "").strip().casefold() == name)

    if client.get("expenses") or any(direct(p) for p in data.get("projects", [])):
        return True
    if any(direct(row) for row in data.get("changeOrderHistory", []) + data.get("calendarEvents", [])):
        return True
    return any(direct(row) or (isinstance(row.get("estimate"), dict) and direct(row["estimate"]))
               for collection in ("estimates", "invoices", "contracts", "archivedInvoices")
               for row in data.get(collection, []))


def contact_view(row):
    return {key: row[key] for key in CONTACT_FIELDS if key in row}


def client_router(store, auth):
    router = APIRouter(prefix="/api/v1/clients")

    with closing(store.connect()) as connection, connection:
        connection.execute("""CREATE TABLE IF NOT EXISTS cm_client_create_requests (
            company_id TEXT NOT NULL, request_key TEXT NOT NULL, fingerprint TEXT NOT NULL,
            client_id TEXT NOT NULL, revision INTEGER NOT NULL, PRIMARY KEY(company_id,request_key))""")

    def workspace(request):
        return auth.read_state(store, request.state.identity["company_id"])

    @router.get("")
    def list_clients(request: Request, offset: Annotated[int, Query(ge=0)] = 0,
                     limit: Annotated[int | None, Query(ge=1, le=200)] = None):
        state = workspace(request)
        clients = (state["data"] or {}).get("clients", [])
        stop = len(clients) if limit is None else offset + limit
        return {"revision": state["revision"], "items": [contact_view(row) for row in clients[offset:stop]],
                "nextOffset": stop if stop < len(clients) else None}

    @router.post("", status_code=201)
    def create_client(contact: ContactCreate, request: Request,
                      idempotency_key: Annotated[str, Header(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9._-]+$")]):
        identity = request.state.identity
        company_id = identity["company_id"]
        fields = contact.model_dump(exclude_none=True, exclude={"revision"})
        fingerprint = hashlib.sha256(json.dumps([contact.revision, fields],sort_keys=True).encode()).hexdigest()
        try:
            state = workspace(request)
            with closing(store.connect()) as connection, connection:
                connection.execute("BEGIN IMMEDIATE")
                receipt = connection.execute("""SELECT fingerprint,client_id,revision FROM cm_client_create_requests
                    WHERE company_id=? AND request_key=?""", (company_id,idempotency_key)).fetchone()
                if receipt:
                    if receipt[0] != fingerprint:
                        raise HTTPException(409, "Idempotency key already used for another request")
                    return {"revision":receipt[2], "item":{"id":receipt[1], **fields}}
                if state["revision"] != contact.revision:
                    raise Conflict("Stale revision")
                data = state["data"] if state["data"] is not None else {key:[] for key in REQUIRED}
                item = {"id":str(uuid.uuid4()), **fields}
                link_historical_documents(data)
                data["clients"].append(item)
                result = auth.save_state_transaction(connection,store,identity,contact.revision,data)
                connection.execute("INSERT INTO cm_client_create_requests VALUES(?,?,?,?,?)",
                                   (company_id,idempotency_key,fingerprint,item["id"],result["revision"]))
                return {"revision":result["revision"], "item":item}
        except Conflict:
            raise HTTPException(409, "Workspace changed; reload") from None
        except (HistoryConflict, ValueError):
            raise HTTPException(422, "Workspace validation failed") from None
        except (OSError, sqlite3.DatabaseError):
            raise HTTPException(503, "Workspace could not be saved") from None

    @router.get("/{client_id}")
    def get_client(client_id: str, request: Request):
        state = workspace(request)
        return {"revision": state["revision"], "item": contact_view(contact_record(state["data"], client_id))}

    @router.patch("/{client_id}")
    def update_client(client_id: str, patch: ContactPatch, request: Request):
        state = workspace(request)
        if state["revision"] != patch.revision:
            raise HTTPException(409, "Workspace changed; reload")
        row = contact_record(state["data"], client_id)
        link_historical_documents(state["data"])
        row.update(patch.model_dump(exclude_unset=True, exclude={"revision"}))
        revision = save_workspace(store,auth,request.state.identity,patch.revision,state["data"])
        return {"revision":revision,"item":contact_view(row)}

    @router.delete("/{client_id}")
    def delete_client(client_id: str, request: Request, revision: Annotated[int, Query(ge=0)]):
        state = workspace(request)
        if state["revision"] != revision:
            raise HTTPException(409, "Workspace changed; reload")
        data = state["data"]
        row = contact_record(data, client_id)
        if client_has_links(data, row):
            raise HTTPException(409, "Client has linked records")
        data["clients"].remove(row)
        return {"revision": save_workspace(store, auth, request.state.identity, revision, data)}

    return router
