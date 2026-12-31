"""Private project files and image thumbnails, included in SQLite backups."""
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
from urllib.parse import quote
from uuid import UUID
from zipfile import ZipFile, BadZipFile

from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from .api_common import find_record
from .project_activity import append_activity

PHOTO_CATEGORIES = ("Before","During","After","Issues","Other")
DOC_CATEGORIES = ("Permits","Drawings","Floor Plans","Specifications","Warranties","Material Lists","Other")
MIMES = {
    "jpg":"image/jpeg","jpeg":"image/jpeg","png":"image/png","webp":"image/webp",
    "pdf":"application/pdf","docx":"application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx":"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}
MAX_BYTES = 15*1024*1024
MAX_PIXELS = 40_000_000
INFO = "file_id,kind,category,name,description,created,mime,size,version"


class FileDetails(BaseModel):
    model_config = ConfigDict(extra="forbid",strict=True)
    name: str = Field(min_length=1,max_length=240)
    description: str = Field(default="",max_length=5000)
    category: str
    revision: int = Field(ge=0)


def init_files(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS cm_project_files (
        company_id TEXT NOT NULL, project_id TEXT NOT NULL, file_id TEXT NOT NULL,
        kind TEXT NOT NULL, category TEXT NOT NULL, name TEXT NOT NULL,
        description TEXT NOT NULL, created TEXT NOT NULL, mime TEXT NOT NULL,
        size INTEGER NOT NULL, version TEXT NOT NULL, content BLOB NOT NULL, thumb BLOB,
        PRIMARY KEY(company_id,project_id,file_id))""")


def metadata(row):
    return dict(zip(("id","kind","category","name","description","created","mime","size","version"),row))


def clean_details(kind,name,category,description):
    name=name.strip()
    if not name or len(name)>240 or any(c in name for c in ("/","\\","\x00")) or any(ord(c)<32 or ord(c)==127 for c in name):
        raise HTTPException(422,"Invalid filename")
    if category not in (PHOTO_CATEGORIES if kind=="photo" else DOC_CATEGORIES):
        raise HTTPException(422,"Invalid file category")
    if len(description)>5000:
        raise HTTPException(422,"Description too long")
    ext=name.rsplit(".",1)[-1].lower()
    mime=MIMES.get(ext)
    if not mime or kind=="photo" and not mime.startswith("image/"):
        raise HTTPException(415,"Unsupported file type")
    return name,mime


def validate_file(mime, content):
    thumb=None
    if mime.startswith("image/"):
        # Pillow is optional until the developer installs the updated requirements.
        try:
            from PIL import Image, ImageOps, UnidentifiedImageError
        except ImportError:
            raise HTTPException(503,"Install Pillow to upload images") from None
        expected={"image/jpeg":"JPEG","image/png":"PNG","image/webp":"WEBP"}[mime]
        try:
            with Image.open(BytesIO(content)) as im:
                if im.format!=expected or im.width*im.height>MAX_PIXELS:
                    raise ValueError
                im.verify()
            with Image.open(BytesIO(content)) as im:
                im=ImageOps.exif_transpose(im)
                im.thumbnail((480,480))
                buf=BytesIO()
                im.convert("RGB").save(buf,format="JPEG",quality=80)
                thumb=buf.getvalue()
        except (OSError,ValueError,Image.DecompressionBombError,UnidentifiedImageError):
            raise HTTPException(422,"Invalid or oversized image") from None
    elif mime=="application/pdf":
        if not content.startswith(b"%PDF-"):
            raise HTTPException(422,"Invalid PDF")
    else:
        required="word/document.xml" if mime==MIMES["docx"] else "xl/workbook.xml"
        try:
            with ZipFile(BytesIO(content)) as z:
                if not {"[Content_Types].xml",required}.issubset(z.namelist()):
                    raise ValueError
        except (BadZipFile,ValueError):
            raise HTTPException(422,"Invalid Office document") from None
    return thumb


def project_files_router(store):
    router=APIRouter(prefix="/api/v1/projects")
    with closing(store.connect()) as conn,conn:
        init_files(conn)

    def scope(conn, request, pid, expected=None):
        company=request.state.identity["company_id"]
        row=conn.execute("SELECT revision,data FROM state WHERE id=1").fetchone() if company=="legacy" else conn.execute(
            "SELECT revision,data FROM cm_companies WHERE id=?",(company,)).fetchone()
        if not row or not row[1]:
            raise HTTPException(404,"Project not found")
        if expected is not None and expected!=row[0]:
            raise HTTPException(409,"Workspace changed; reload")
        find_record(json.loads(row[1]).get("projects",[]),pid,"Project")
        return company

    def backup():
        with closing(store.connect()) as reader:
            store.snapshot(reader)

    @router.get("/{pid}/files")
    def list_files(pid:str,request:Request):
        with closing(store.connect()) as conn,conn:
            conn.execute("BEGIN")
            company=scope(conn,request,pid)
            rows=conn.execute(f"SELECT {INFO} FROM cm_project_files WHERE company_id=? AND project_id=? ORDER BY created DESC",(company,pid))
            return {"items":[metadata(row) for row in rows]}

    @router.put("/{pid}/files/{fid}")
    async def upload(pid:str,fid:UUID,request:Request,kind:str,name:str,category:str,revision:int=Query(ge=0),description:str=""):
        if kind not in ("photo","document"):
            raise HTTPException(422,"Invalid file kind")
        name,mime=clean_details(kind,name,category,description)
        with closing(store.connect()) as conn:
            scope(conn,request,pid,revision)
        content=bytearray()
        async for chunk in request.stream():
            if len(content)+len(chunk)>MAX_BYTES:
                raise HTTPException(413,"File exceeds 15 MiB")
            content.extend(chunk)
        content=bytes(content)
        thumb=validate_file(mime,content)
        version=sha256(content).hexdigest()
        fid=str(fid)
        with closing(store.connect()) as conn,conn:
            conn.execute("BEGIN IMMEDIATE")
            company=scope(conn,request,pid,revision)
            old=conn.execute(f"SELECT {INFO} FROM cm_project_files WHERE company_id=? AND project_id=? AND file_id=?",(company,pid,fid)).fetchone()
            if old:
                if old[8]!=version:
                    raise HTTPException(409,"File ID already exists")
                return metadata(old)
            backup()
            created=datetime.now(timezone.utc).isoformat()
            conn.execute("INSERT INTO cm_project_files VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                         (company,pid,fid,kind,category,name,description,created,mime,len(content),version,content,thumb))
            append_activity(conn,company,pid,"Record changed",recordType=kind,action="added",label=name)
            return metadata((fid,kind,category,name,description,created,mime,len(content),version))

    @router.get("/{pid}/files/{fid}")
    def download(pid:str,fid:str,request:Request,thumbnail:bool=False):
        with closing(store.connect()) as conn,conn:
            conn.execute("BEGIN")
            company=scope(conn,request,pid)
            row=conn.execute("SELECT name,mime,version,content,thumb FROM cm_project_files WHERE company_id=? AND project_id=? AND file_id=?",(company,pid,fid)).fetchone()
        if not row:
            raise HTTPException(404,"File not found")
        name,mime,version,content,thumb=row
        if sha256(content).hexdigest()!=version:
            raise HTTPException(503,"File integrity check failed")
        if thumbnail:
            if thumb is None:
                raise HTTPException(404,"Thumbnail not available")
            return Response(thumb,media_type="image/jpeg")
        return Response(content,media_type=mime,headers={"Content-Disposition":"attachment; filename*=UTF-8''"+quote(name,safe="")})

    @router.patch("/{pid}/files/{fid}")
    def edit(pid:str,fid:str,body:FileDetails,request:Request):
        with closing(store.connect()) as conn,conn:
            conn.execute("BEGIN IMMEDIATE")
            company=scope(conn,request,pid,body.revision)
            row=conn.execute(f"SELECT {INFO} FROM cm_project_files WHERE company_id=? AND project_id=? AND file_id=?",(company,pid,fid)).fetchone()
            if not row:raise HTTPException(404,"File not found")
            name,mime=clean_details(row[1],body.name,body.category,body.description)
            if mime!=row[6]:raise HTTPException(422,"File extension cannot change")
            backup()
            conn.execute("UPDATE cm_project_files SET name=?,category=?,description=? WHERE company_id=? AND project_id=? AND file_id=?",
                         (name,body.category,body.description,company,pid,fid))
            append_activity(conn,company,pid,"Record changed",recordType=row[1],action="changed",label=name)
        return {"ok":True}

    @router.delete("/{pid}/files/{fid}")
    def delete(pid:str,fid:str,revision:int,request:Request):
        with closing(store.connect()) as conn,conn:
            conn.execute("BEGIN IMMEDIATE")
            company=scope(conn,request,pid,revision)
            row=conn.execute("SELECT name,kind FROM cm_project_files WHERE company_id=? AND project_id=? AND file_id=?",(company,pid,fid)).fetchone()
            if not row:raise HTTPException(404,"File not found")
            backup()
            conn.execute("DELETE FROM cm_project_files WHERE company_id=? AND project_id=? AND file_id=?",(company,pid,fid))
            append_activity(conn,company,pid,"Record changed",recordType=row[1],action="removed",label=row[0])
        return {"ok":True}
    return router
