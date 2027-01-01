"""Owner-only portable export and explicit account removal on the local installation."""
from contextlib import closing
import json
from pathlib import Path
import shutil
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from starlette.background import BackgroundTask

from .calendar_sync import GOOGLE_PREFIX
from .materials import load_materials
from .private_files import PrivateFiles
from .storage import COLLECTIONS


class DeleteAccount(BaseModel):
    password: str = Field(min_length=1, max_length=128)
    confirmEmail: str = Field(max_length=254)


def account_router(auth, store, calendar):
    router = APIRouter(prefix="/api/v1/account")
    files = PrivateFiles(store.path.parent / "PrivateFiles")
    with closing(store.connect()) as conn, conn:
        conn.execute("CREATE TABLE IF NOT EXISTS cm_file_cleanup(company_id TEXT PRIMARY KEY)")

    def clean_files():
        with closing(store.connect()) as conn, conn:
            for cid, in conn.execute("SELECT company_id FROM cm_file_cleanup").fetchall():
                folder = files.company_dir(cid)
                try:
                    shutil.rmtree(folder)
                except FileNotFoundError:
                    pass
                conn.execute("DELETE FROM cm_file_cleanup WHERE company_id=?", (cid,))
    clean_files()

    @router.get("/export")
    def export(request: Request):
        account = request.state.identity["id"]
        temp = Path(tempfile.mkdtemp(prefix="cm-export-"))
        try:
            archive = temp / "contractor-account.zip"
            with closing(store.connect()) as conn, conn, ZipFile(archive, "w", ZIP_DEFLATED) as out:
                # Keep memberships, documents and immutable files aligned with concurrent deletion.
                conn.execute("BEGIN IMMEDIATE")
                profile = conn.execute("SELECT email,name,language FROM fx_owner WHERE id=?",
                                       (auth.account_number(account),)).fetchone()
                if not profile:
                    raise HTTPException(401,"Session ended")
                out.writestr("account.json",json.dumps(dict(zip(("email","name","language"),profile)),ensure_ascii=False))
                memberships = conn.execute("SELECT company_id FROM cm_owner_memberships WHERE owner_id=?", (account,))
                for cid, in memberships.fetchall():
                    if cid == "legacy":
                        row = conn.execute("SELECT revision,data FROM state WHERE id=1").fetchone()
                        name = conn.execute("SELECT company FROM fx_owner WHERE id=1").fetchone()[0]
                    else:
                        name,rev,data = conn.execute("SELECT name,revision,data FROM cm_companies WHERE id=?", (cid,)).fetchone()
                        row = (rev,data)
                    rev,raw = row or (0,None)
                    data = json.loads(raw) if raw else None
                    if data:
                        load_materials(conn,cid,rev,data)
                    module = conn.execute("SELECT team_enabled FROM cm_modules WHERE company_id=?", (cid,)).fetchone()
                    team = [dict(id=mid,email=email,name=member_name,role=role,language=lang,
                                 active=bool(active),projects=json.loads(assigned))
                            for mid,email,member_name,role,lang,active,assigned in conn.execute(
                                "SELECT id,email,name,role,language,active,projects FROM cm_staff WHERE company_id=?", (cid,))]
                    copies = {}
                    for doc,version in conn.execute("SELECT contract_id,version FROM cm_signed_files WHERE company_id=?", (cid,)):
                        if version not in copies.values():
                            out.writestr(f"{cid}/files/{version}.pdf",files.get(cid,version))
                        copies[doc] = version
                    receipts = {}
                    expense_ids = {x.get("id") for c in (data or {}).get("clients",[]) for x in c.get("expenses",[])}
                    for eid,mime,version,content in conn.execute("SELECT expense_id,content_type,version,content FROM cm_expense_receipts WHERE company_id=?",(cid,)):
                        if eid in expense_ids:
                            ext = {"application/pdf":"pdf","image/jpeg":"jpg","image/png":"png"}[mime]
                            path = f"receipts/{version}.{ext}"
                            if path not in receipts.values():out.writestr(f"{cid}/{path}",content)
                            receipts[eid] = path
                    if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='cm_project_activity'").fetchone():
                        activity=[dict(projectId=pid,created=created,kind=kind,**json.loads(details))
                                  for pid,created,kind,details in conn.execute("SELECT project_id,created,kind,details FROM cm_project_activity WHERE company_id=? ORDER BY sequence",(cid,))]
                        out.writestr(f"{cid}/project-activity.json",json.dumps(activity,ensure_ascii=False))
                    if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='cm_project_files'").fetchone():
                        file_index=[]
                        for pid,fid,kind,category,filename,description,created,mime,version,content in conn.execute(
                            "SELECT project_id,file_id,kind,category,name,description,created,mime,version,content FROM cm_project_files WHERE company_id=?",(cid,)):
                            path=f"project-files/{version}"
                            if path not in {f["path"] for f in file_index}:
                                out.writestr(f"{cid}/{path}",content)
                            file_index.append(dict(projectId=pid,id=fid,kind=kind,category=category,name=filename,description=description,created=created,mime=mime,path=path))
                        out.writestr(f"{cid}/project-files.json",json.dumps(file_index,ensure_ascii=False))
                    out.writestr(f"{cid}/workspace.json",json.dumps(
                        dict(companyId=cid,name=name,revision=rev,data=data,signedFiles=copies,expenseReceipts=receipts,teamEnabled=bool(module and module[0]),team=team),ensure_ascii=False))
            return FileResponse(archive,filename=archive.name,media_type="application/zip",
                                background=BackgroundTask(shutil.rmtree,temp))
        except BaseException:
            shutil.rmtree(temp)
            raise

    @router.post("/delete")
    def delete(request: Request, body: DeleteAccount):
        account = request.state.identity["id"]
        number = auth.account_number(account)
        with calendar.lock, closing(store.connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT email,password FROM fx_owner WHERE id=?", (number,)).fetchone()
            if not row or row[0] != body.confirmEmail.strip().lower() or not auth.check(row[1],body.password):
                raise HTTPException(403,"Account confirmation failed")
            companies = conn.execute("SELECT company_id FROM cm_owner_memberships WHERE owner_id=?", (account,)).fetchall()
            conn.execute("DELETE FROM cm_owner_memberships WHERE owner_id=?", (account,))
            conn.execute("DELETE FROM cm_calendar_links WHERE icloud_owner=?", (account,))
            for cid, in companies:
                if conn.execute("SELECT 1 FROM cm_owner_memberships WHERE company_id=?", (cid,)).fetchone():
                    continue
                for table in ("cm_staff","cm_modules","cm_audit","cm_client_create_requests","cm_estimate_invoice_requests",
                              "cm_signed_files","cm_expense_receipts","cm_material_versions","cm_materials","cm_appointment_requests","cm_project_activity","cm_project_files"):
                    if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone():
                        conn.execute(f"DELETE FROM {table} WHERE company_id=?", (cid,))
                for table in ("cm_calendar_links","cm_calendar_matches","cm_calendar_deletions"):
                    conn.execute(f"DELETE FROM {table} WHERE company IN (?,?)", (cid,GOOGLE_PREFIX+cid))
                if cid == "legacy":
                    for table in ["state","fx_meta",*("fx_"+key for key in COLLECTIONS)]:
                        conn.execute(f"DELETE FROM {table}")
                else:
                    conn.execute("DELETE FROM cm_companies WHERE id=?", (cid,))
                conn.execute("INSERT OR IGNORE INTO cm_file_cleanup VALUES(?)", (cid,))
            for table in ("cm_email_verifications","cm_pending_email","cm_session_epochs"):
                conn.execute(f"DELETE FROM {table} WHERE account_id=?", (account,))
            conn.execute("DELETE FROM fx_recovery WHERE id=?", (number,))
            conn.execute("DELETE FROM cm_local_calendar_owner WHERE owner_id=?", (number,))
            conn.execute("DELETE FROM fx_owner WHERE id=?", (number,))
        clean_files()
        return auth.logout(request)

    return router
