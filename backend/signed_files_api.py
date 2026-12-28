"""One immutable, owner-supplied PDF copy per signed contract."""
from contextlib import closing
from hashlib import sha256
import json

from fastapi import APIRouter, HTTPException, Query, Request, Response

from .api_common import find_record
from .private_files import PrivateFiles


def signed_files_router(store):
    files = PrivateFiles(store.path.parent / "PrivateFiles")
    router = APIRouter(prefix="/api/v1/contracts")
    with closing(store.connect()) as conn, conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS cm_signed_files (
            company_id TEXT, contract_id TEXT, version TEXT NOT NULL, document_hash TEXT NOT NULL,
            PRIMARY KEY(company_id,contract_id))""")

    def contract(conn, company, contract_id):
        if company == "legacy":
            row = conn.execute("SELECT revision,data FROM state WHERE id=1").fetchone()
        else:
            row = conn.execute("SELECT revision,data FROM cm_companies WHERE id=?", (company,)).fetchone()
        data = json.loads(row[1]) if row and row[1] else {}
        doc = find_record(data.get("contracts", []), contract_id, "Contract")
        if doc.get("status") != "Signed":
            raise HTTPException(409, "Signed contract required")
        fingerprint = sha256(json.dumps(doc, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        return row[0], fingerprint

    @router.put("/{contract_id}/signed-file")
    async def attach(contract_id: str, request: Request, revision: int = Query(ge=0)):
        if request.headers.get("content-type") != "application/pdf":
            raise HTTPException(415, "PDF required")
        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > 20 * 1024 * 1024:
                raise HTTPException(413, "File exceeds 20 MiB")
            body.extend(chunk)
        if not body.startswith(b"%PDF-"):
            raise HTTPException(422, "PDF header required")
        company = request.state.identity["company_id"]
        with closing(store.connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            current, fingerprint = contract(conn, company, contract_id)
            existing = conn.execute("SELECT version,document_hash FROM cm_signed_files WHERE company_id=? AND contract_id=?",
                                    (company, contract_id)).fetchone()
            key = sha256(body).hexdigest()
            if existing and existing != (key, fingerprint):
                raise HTTPException(409, "A different signed copy is already recorded")
            if not existing and current != revision:
                raise HTTPException(409, "Workspace changed; reload")
            files.put(company, body)
            if not existing:
                conn.execute("INSERT INTO cm_signed_files VALUES(?,?,?,?)", (company, contract_id, key, fingerprint))
        return {"version": key}

    @router.head("/{contract_id}/signed-file")
    @router.get("/{contract_id}/signed-file")
    def download(contract_id: str, request: Request):
        company = request.state.identity["company_id"]
        with closing(store.connect()) as conn, conn:
            conn.execute("BEGIN")
            _, fingerprint = contract(conn, company, contract_id)
            row = conn.execute("SELECT version FROM cm_signed_files WHERE company_id=? AND contract_id=? AND document_hash=?",
                               (company, contract_id, fingerprint)).fetchone()
        if not row:
            raise HTTPException(404, "Signed copy not found")
        if request.method == "HEAD":
            return Response(status_code=200)
        try:
            content = files.get(company, row[0])
        except OSError:
            raise HTTPException(503, "Stored copy unavailable") from None
        return Response(content, media_type="application/pdf",
                        headers={"Content-Disposition": 'attachment; filename="signed-contract.pdf"'})

    return router
