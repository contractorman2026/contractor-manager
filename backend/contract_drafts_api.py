"""Save editable contracts against one revision of the owner's workspace."""
from datetime import date
from decimal import Decimal
import re

from fastapi import APIRouter, HTTPException, Query, Request

from .api_common import Revision, find_record, save_workspace
from .history import cents


class DraftWrite(Revision):
    item: dict


class SignedCopy(Revision):
    date: str


def validate_draft(record):
    if record.get("status") not in ("Draft","Sent","Awaiting Signature"):
        raise HTTPException(422,"Invalid editable status")
    if not all(isinstance(record.get(k),str) and record[k].strip() for k in ("client","project")):
        raise HTTPException(422,"Client and project are required")
    try:
        amount = cents(record["amount"])
        for key in ("depositAmount","specialMaterials"):
            value = record.get(key,0)
            # Older forms also store an empty input or a decimal zero string.
            if isinstance(value,bool):
                raise ValueError
            numeric = Decimal(str(value or 0))
            value_cents = 0 if numeric == 0 else cents(value)
            if key=="depositAmount" and value_cents>amount:
                raise ValueError
        for key in ("date","start","end"):
            day = record.get(key)
            if day and date.fromisoformat(day).isoformat()!=day:
                raise ValueError
        if record.get("start") and record.get("end") and record["end"]<record["start"]:
            raise ValueError
    except (ArithmeticError,KeyError,TypeError,ValueError):
        raise HTTPException(422,"Invalid contract amounts or dates") from None


def next_contract_sequence(data):
    numbers = (int(match[1]) for row in data.get("contracts",[])
               if (match:=re.fullmatch(r"CTR-([0-9]+)",str(row.get("number","")))))
    return max(int(data.get("nextContractSequence") or 1),max(numbers,default=0)+1)


def contract_drafts_router(store,auth):
    router = APIRouter(prefix="/api/v1/contracts")

    def write(body,request,contract_id=None):
        identity = request.state.identity
        state = auth.read_state(store,identity["company_id"])
        if state["revision"]!=body.revision:
            raise HTTPException(409,"Workspace changed; reopen the draft")
        data = state["data"] or dict(clients=[],prices=[],estimates=[],invoices=[])
        rows = data.setdefault("contracts",[])
        if contract_id is None:
            record = body.item.copy()
            key = record.get("id")
            if not isinstance(key,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}",key):
                raise HTTPException(422,"Invalid new contract ID")
            if any(str(row.get("id"))==key for row in rows):
                raise HTTPException(409,"Contract ID already exists")
            for field,collection in (("estimateId","estimates"),("clientId","clients")):
                if record.get(field) not in (None,""):
                    find_record(data[collection],str(record[field]),collection)
            seq = next_contract_sequence(data)
            record["number"] = f"CTR-{seq:04d}"
            record.pop("signedRecordedAt",None)
            rows.append(record)
            data["nextContractSequence"] = seq+1
        else:
            record = find_record(rows,contract_id,"Contract")
            if record.get("status") in ("Signed","Cancelled"):
                raise HTTPException(409,"Contract is locked")
            fixed = ("id","number","estimateId","clientId","projectId","estimate","companySnapshot","signedRecordedAt")
            for key in fixed:
                if key in body.item and key in record and body.item[key]!=record[key]:
                    raise HTTPException(422,"Contract identity or snapshot changed")
            record.update({k:v for k,v in body.item.items() if k not in fixed})
            if "companySnapshot" not in record and body.item.get("companySnapshot"):
                record["companySnapshot"]=data.get("company") or body.item["companySnapshot"]
        validate_draft(record)
        revision = save_workspace(store,auth,identity,body.revision,data)
        return {"revision":revision,"item":record,"nextContractSequence":data.get("nextContractSequence",1)}

    @router.delete("/{contract_id}")
    def delete(contract_id:str,request:Request,revision:int=Query(ge=0)):
        identity = request.state.identity
        state = auth.read_state(store,identity["company_id"])
        if state["revision"]!=revision:
            raise HTTPException(409,"Workspace changed; review the contract again")
        data = state["data"] or {}
        record = find_record(data.get("contracts",[]),contract_id,"Contract")
        if record.get("status")=="Signed":
            raise HTTPException(409,"Signed contract is locked")
        data["nextContractSequence"] = next_contract_sequence(data)
        data["contracts"].remove(record)
        saved = save_workspace(store,auth,identity,revision,data)
        return {"revision":saved,"nextContractSequence":data["nextContractSequence"]}

    @router.post("/{contract_id}/signed-copy")
    def signed_copy(contract_id:str,body:SignedCopy,request:Request):
        identity = request.state.identity
        state = auth.read_state(store,identity["company_id"])
        data = state["data"] or {}
        record = find_record(data.get("contracts",[]),contract_id,"Contract")
        if state["revision"]!=body.revision or record.get("status") in ("Signed","Cancelled"):
            raise HTTPException(409,"Contract changed or is locked")
        validate_draft(record)
        required = ("client","address","contractorAddress","contractorPhone","insurance","scope",
                    "start","end","date","payment","subcontractors")
        if any(not isinstance(record.get(k),str) or not record[k].strip() for k in required):
            raise HTTPException(422,"Required contract fields are missing")
        try:
            if date.fromisoformat(body.date).isoformat()!=body.date:
                raise ValueError
        except ValueError:
            raise HTTPException(422,"Invalid recording date") from None
        amount = Decimal(str(record["amount"]))
        deposit = Decimal(str(record.get("depositAmount") or 0))
        materials = Decimal(str(record.get("specialMaterials") or 0))
        if amount>5000 and (deposit-materials)*3>amount:
            raise HTTPException(422,"Review the deposit amount")
        record.update(status="Signed",signedRecordedAt=body.date)
        revision = save_workspace(store,auth,identity,body.revision,data)
        return {"revision":revision,"item":record}

    @router.post("",status_code=201)
    def create(body:DraftWrite,request:Request):
        return write(body,request)

    @router.put("/{contract_id}")
    def update(contract_id:str,body:DraftWrite,request:Request):
        return write(body,request,contract_id)

    return router
