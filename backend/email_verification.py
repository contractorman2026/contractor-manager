"""Local owner email verification using an injected delivery adapter."""
from contextlib import closing
from hashlib import sha256
import re
import secrets
import time
from typing import Annotated

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field


class Confirmation(BaseModel):
    token: Annotated[str, Field(min_length=40, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")]


class AddressChange(BaseModel):
    email: Annotated[str, Field(min_length=3, max_length=254)]
    password: Annotated[str, Field(min_length=1, max_length=128)]


def verification_router(auth, deliver):
    router = APIRouter(prefix="/api/v1/account/email-verification")
    with closing(auth.connect()) as conn, conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS cm_email_verifications (
            account_id TEXT PRIMARY KEY, email TEXT NOT NULL, digest TEXT,
            issued INTEGER NOT NULL, confirmed INTEGER)""")

        conn.execute("""CREATE TABLE IF NOT EXISTS cm_pending_email (
            account_id TEXT PRIMARY KEY, old_email TEXT NOT NULL, new_email TEXT NOT NULL,
            credential_stamp TEXT NOT NULL, digest TEXT NOT NULL, issued INTEGER NOT NULL)""")

    def owner(request, conn):
        identity = request.state.identity
        if identity["role"] != "owner":
            raise HTTPException(403, "Owner required")
        email, = conn.execute("SELECT email FROM fx_owner WHERE id=?", (auth.account_number(identity["id"]),)).fetchone()
        return identity["id"], email

    @router.get("")
    def status(request: Request):
        with closing(auth.connect()) as conn:
            account, email = owner(request, conn)
            confirmed = conn.execute("""SELECT confirmed FROM cm_email_verifications
                WHERE account_id=? AND email=?""", (account, email)).fetchone()
        return {"email": email, "deliveryAvailable": deliver is not None, "verified": bool(confirmed and confirmed[0] is not None)}

    @router.post("/request", status_code=202)
    def issue(request: Request):
        if deliver is None:
            raise HTTPException(503, "Email delivery unavailable")
        now = int(time.time())
        token = secrets.token_urlsafe(32)
        digest = sha256(token.encode()).hexdigest()
        with closing(auth.connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            account, email = owner(request, conn)
            row = conn.execute("""SELECT confirmed,issued FROM cm_email_verifications
                WHERE account_id=? AND email=?""", (account,email)).fetchone()
            if row and row[0] is not None:
                return {"verified": True}
            if row and row[1] > now-60:
                raise HTTPException(429, "Retry later")
            conn.execute("INSERT OR REPLACE INTO cm_email_verifications VALUES(?,?,?,?,NULL)",
                         (account,email,digest,now))
        try:
            deliver(email, token)
        except Exception:
            with closing(auth.connect()) as conn, conn:
                conn.execute("DELETE FROM cm_email_verifications WHERE account_id=? AND digest=?", (account,digest))
            raise HTTPException(503, "Email delivery unavailable") from None
        return {"verified": False}

    @router.post("/confirm")
    def confirm(request: Request, body: Confirmation):
        digest = sha256(body.token.encode()).hexdigest()
        now = int(time.time())
        with closing(auth.connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            account, email = owner(request, conn)
            updated = conn.execute("""UPDATE cm_email_verifications SET confirmed=?, digest=NULL
                WHERE account_id=? AND email=? AND digest=? AND issued>? AND confirmed IS NULL""",
                (now,account,email,digest,now-900))
            if not updated.rowcount:
                raise HTTPException(400, "Invalid or expired confirmation")
        return {"verified": True}

    @router.post("/change", status_code=202)
    def change(request: Request, body: AddressChange):
        if deliver is None:
            raise HTTPException(503, "Email delivery unavailable")
        new_email = body.email.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", new_email):
            raise HTTPException(422, "Invalid address")
        try:
            auth.throttle()
        except ValueError:
            raise HTTPException(429, "Retry later") from None
        token = secrets.token_urlsafe(32)
        digest = sha256(token.encode()).hexdigest()
        now = int(time.time())
        with closing(auth.connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            account, previous = owner(request, conn)
            hashed, = conn.execute("SELECT password FROM fx_owner WHERE id=?", (auth.account_number(account),)).fetchone()
            if not auth.check(hashed, body.password):
                raise HTTPException(403, "Invalid credentials")
            if previous == new_email or conn.execute("SELECT 1 FROM cm_staff WHERE email=? UNION ALL SELECT 1 FROM fx_owner WHERE email=?", (new_email,new_email)).fetchone():
                raise HTTPException(409, "Address unavailable")
            if conn.execute("SELECT 1 FROM cm_pending_email WHERE account_id=? AND issued>?", (account,now-60)).fetchone():
                raise HTTPException(429, "Retry later")
            stamp = sha256(hashed.encode()).hexdigest()
            conn.execute("INSERT OR REPLACE INTO cm_pending_email VALUES(?,?,?,?,?,?)",
                         (account, previous, new_email, stamp, digest, now))
        try:
            deliver(new_email, token)
        except Exception:
            with closing(auth.connect()) as conn, conn:
                conn.execute("DELETE FROM cm_pending_email WHERE account_id=? AND digest=?", (account,digest))
            raise HTTPException(503, "Email delivery unavailable") from None
        return {"pending": True}

    @router.post("/change/confirm")
    def confirm_change(request: Request, body: Confirmation):
        digest = sha256(body.token.encode()).hexdigest()
        now = int(time.time())
        with closing(auth.connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            account, previous = owner(request, conn)
            hashed, = conn.execute("SELECT password FROM fx_owner WHERE id=?", (auth.account_number(account),)).fetchone()
            row = conn.execute("""SELECT new_email FROM cm_pending_email WHERE account_id=? AND old_email=?
                AND credential_stamp=? AND digest=? AND issued>?""",
                (account,previous,sha256(hashed.encode()).hexdigest(),digest,now-900)).fetchone()
            if not row:
                raise HTTPException(400, "Invalid or expired confirmation")
            email, = row
            if conn.execute("SELECT 1 FROM cm_staff WHERE email=? UNION ALL SELECT 1 FROM fx_owner WHERE email=?", (email,email)).fetchone():
                raise HTTPException(409, "Address unavailable")
            conn.execute("UPDATE fx_owner SET email=? WHERE id=?", (email,auth.account_number(account)))
            conn.execute("DELETE FROM cm_pending_email WHERE account_id=?", (account,))
            conn.execute("INSERT OR REPLACE INTO cm_email_verifications VALUES(?,?,NULL,?,?)", (account,email,now,now))
        return {"email":email,"verified":True}

    return router
