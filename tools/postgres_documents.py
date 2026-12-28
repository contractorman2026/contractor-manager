"""Document projection used by the disposable PostgreSQL migration rehearsal."""
import json

from backend.history import cents


KINDS = ("estimates", "invoices", "contracts")
CHILDREN = ("items", "payments")


def create_tables(cursor):
    cursor.execute("""CREATE TABLE document (
        company_id text REFERENCES workspace, kind text NOT NULL, document_id text NOT NULL,
        position integer NOT NULL, header jsonb NOT NULL,
        customer_id text GENERATED ALWAYS AS (nullif(header->>'clientId','')) STORED,
        project_id text GENERATED ALWAYS AS (nullif(header->>'projectId','')) STORED,
        estimate_kind text GENERATED ALWAYS AS ('estimates'::text) STORED,
        estimate_id text GENERATED ALWAYS AS (nullif(header->>'estimateId','')) STORED,
        FOREIGN KEY(company_id,customer_id) REFERENCES customer,
        FOREIGN KEY(company_id,project_id) REFERENCES project,
        FOREIGN KEY(company_id,project_id,customer_id) REFERENCES project(company_id,id,customer_id),
        FOREIGN KEY(company_id,estimate_kind,estimate_id) REFERENCES document(company_id,kind,document_id),
        PRIMARY KEY(company_id,kind,document_id), UNIQUE(company_id,kind,position))""")
    cursor.execute("""CREATE TABLE document_entry (
        company_id text, kind text, document_id text, collection text, position integer,
        payload jsonb NOT NULL, payment_cents bigint,
        CHECK (collection IN ('items','payments')),
        CHECK ((collection='payments') = (payment_cents IS NOT NULL)),
        PRIMARY KEY(company_id,kind,document_id,collection,position),
        FOREIGN KEY(company_id,kind,document_id) REFERENCES document)""")


def import_documents(cursor, cid, data):
    for kind in KINDS:
        for position, document in enumerate(data.get(kind, [])):
            if document.get("id") in (None, ""):
                raise ValueError(f"Missing document ID in {kind} at position {position}")
            key = (cid, kind, str(document["id"]))
            header = document.copy()
            for collection in CHILDREN:
                if collection in header:
                    if not isinstance(header[collection], list):
                        raise ValueError(f"Invalid {collection} in {kind} at position {position}")
                    header[collection] = []
            cursor.execute("INSERT INTO document(company_id,kind,document_id,position,header) VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                           (*key, position, json.dumps(header)))
            for collection in CHILDREN:
                for index, entry in enumerate(document.get(collection, [])):
                    amount = cents(entry["amount"]) if collection == "payments" else None
                    cursor.execute("INSERT INTO document_entry VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                                   (*key, collection, index, json.dumps(entry), amount))

    grouped = read_documents(cursor, cid)
    if any(grouped[kind] != data.get(kind, []) for kind in KINDS):
        raise ValueError("Previously imported documents differ")


def read_documents(cursor, cid):
    cursor.execute("""SELECT kind,document_id,position,header FROM document
                      WHERE company_id=%s ORDER BY kind,position""", (cid,))
    grouped = {kind: [] for kind in KINDS}
    indexed = {}
    for kind, doc_id, pos, header in cursor.fetchall():
        if pos != len(grouped[kind]) or str(header["id"]) != doc_id:
            raise ValueError("Document position or identity differs")
        grouped[kind].append(header)
        indexed[kind, doc_id] = header
    cursor.execute("""SELECT kind,document_id,collection,position,payload,payment_cents FROM document_entry
                      WHERE company_id=%s ORDER BY kind,document_id,collection,position""", (cid,))
    for kind, doc_id, collection, pos, payload, amount in cursor.fetchall():
        entries = indexed[kind, doc_id][collection]
        if pos != len(entries) or (collection == "payments" and amount != cents(payload["amount"])):
            raise ValueError("Document entry position or receipt amount differs")
        entries.append(payload)
    return grouped
