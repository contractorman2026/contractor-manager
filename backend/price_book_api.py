"""Price-book writes. A workspace revision identifies positions in historical lists."""
from decimal import Decimal
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Path, Query, Request
from pydantic import Field

from .api_common import Name, Revision, Text, save_workspace


class PriceFields(Revision):
    name: Name | None = None
    unit: Text | None = None
    rateCents: int | None = Field(default=None,ge=0,le=9007199254740991)


def price_book_router(store, auth):
    router = APIRouter(prefix="/api/v1/price-book")

    def workspace(request,revision):
        state = auth.read_state(store,request.state.identity["company_id"])
        if state["revision"] != revision:
            raise HTTPException(409,"Workspace changed; reload")
        return state["data"] or dict(clients=[],estimates=[],invoices=[],prices=[])

    def fields(body):
        values = body.model_dump(exclude_unset=True,exclude={"revision"})
        if not values or any(value is None for value in values.values()):
            raise HTTPException(422,"Price fields are required")
        if "rateCents" in values:
            values["rate"] = str(Decimal(values.pop("rateCents")).scaleb(-2))
        return values

    def checked_row(data,position):
        if position>=len(data["prices"]):
            raise HTTPException(404,"Price not found")
        return data["prices"][position]

    @router.post("",status_code=201)
    def create(body:PriceFields,request:Request):
        data = workspace(request,body.revision)
        row = fields(body)
        if not {"name","unit","rate"} <= row.keys():
            raise HTTPException(422,"Name, unit and rate are required")
        row["id"] = str(uuid4())
        data["prices"].append(row)
        rev = save_workspace(store,auth,request.state.identity,body.revision,data)
        return {"revision":rev,"item":row}

    @router.patch("/rows/{position}")
    def edit(body:PriceFields,request:Request,position:int=Path(ge=0)):
        data = workspace(request,body.revision)
        row = checked_row(data,position)
        row.update(fields(body))
        rev = save_workspace(store,auth,request.state.identity,body.revision,data)
        return {"revision":rev,"item":row}

    @router.delete("/rows/{position}")
    def delete(request:Request,position:int=Path(ge=0),revision:int=Query(ge=0)):
        data = workspace(request,revision)
        checked_row(data,position)
        del data["prices"][position]
        return {"revision":save_workspace(store,auth,request.state.identity,revision,data)}

    return router
