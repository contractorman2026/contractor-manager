"""Owner-editable company details and defaults for future contracts."""
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import Field

from .api_common import Name, Revision, Text, save_workspace
from .history import LEGACY_BRAND
from .storage import REQUIRED


class CompanySettings(Revision):
    name: Name
    address: Text = ""
    phone: Text = ""
    email: Text = ""
    website: Text = ""
    license: Text = ""
    insurance: Text = ""
    color: str = Field(default="#e77827", pattern=r"^#[a-fA-F0-9]{6}$")
    logo: str = Field(default="", max_length=2_700_000, pattern=r"^($|data:image/(png|jpeg|webp);base64,[A-Za-z0-9+/]+={0,2})$")
    documentLanguage: Literal["en", "es", "ru"] = "en"


Clause = Annotated[str, Field(max_length=60000)]


class ContractTemplate(Revision):
    contractorAddress: Clause
    contractorPhone: Clause
    insurance: Clause
    warranty: Clause
    permits: Clause
    subcontractors: Clause
    conditions: Clause


def settings_router(store, auth):
    router = APIRouter(prefix="/api/v1/settings")

    def read(request, key):
        state = auth.read_state(store, request.state.identity["company_id"])
        return {"revision": state["revision"], "item": (state["data"] or {}).get(key, {})}

    def write(request, key, body):
        identity = request.state.identity
        state = auth.read_state(store, identity["company_id"])
        if body.revision != state["revision"]:
            raise HTTPException(409, "Workspace changed; reload")
        data = state["data"] or {name: [] for name in REQUIRED}
        if key == "company" and not data.get("company"):
            for collection in ("estimates", "invoices", "contracts"):
                for document in data.get(collection, []):
                    if not document.get("companySnapshot"):
                        document["companySnapshot"] = LEGACY_BRAND.copy()
        item = data.setdefault(key, {})
        item.update(body.model_dump(exclude={"revision"}))
        revision = save_workspace(store, auth, identity, body.revision, data)
        return {"revision": revision, "item": item}

    @router.get("/company")
    def company(request: Request):
        return read(request, "company")

    @router.put("/company")
    def update_company(request: Request, body: CompanySettings):
        return write(request, "company", body)

    @router.get("/contract-template")
    def template(request: Request):
        return read(request, "contractTemplate")

    @router.put("/contract-template")
    def update_template(request: Request, body: ContractTemplate):
        return write(request, "contractTemplate", body)

    return router
