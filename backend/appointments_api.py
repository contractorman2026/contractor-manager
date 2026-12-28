"""Internal appointments; EventKit is optional and is never queried by these routes."""
from contextlib import closing
from hashlib import sha256
import json
import sqlite3
from typing import Annotated
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Header, HTTPException, Query, Request, Response
from pydantic import Field

from .api_common import Name, Text, Revision, find_record, save_workspace
from .calendar_sync import BridgeError, validate_fields
from .history import HistoryConflict
from .storage import Conflict, REQUIRED


class AppointmentDetails(Revision):
    revision: int | None = Field(default=None,ge=0)
    title: Name
    start: int
    end: int
    address: Text = ""
    done: bool = False
    projectId: str | None = None
    timeZone: str | None = Field(default=None,min_length=1,max_length=128)


def locations(data):
    yield None,data
    for project in data.get("projects",[]):
        yield project.get("id"),project


def record_version(company_id, event, project_id):
    encoded = json.dumps([company_id,project_id,event],sort_keys=True,separators=(",",":"))
    return '"' + sha256(encoded.encode()).hexdigest() + '"'


def appointment_view(event, project_id, company_id):
    fields = ("id","title","address","start","end","done","timeZone")
    return {"projectId":project_id, "version":record_version(company_id,event,project_id),
            **{key:event[key] for key in fields if key in event}}


def locate(data, eid):
    for project_id,container in locations(data):
        for event in container.get("calendarEvents",[]):
            if event["id"] == eid:
                return project_id,container,event
    return None,None,None


def check_precondition(state, expected, company_id, event, project_id, version):
    if version is not None:
        if event is None or version != record_version(company_id,event,project_id):
            raise HTTPException(412,"Appointment changed; reload")
    elif expected is None:
        raise HTTPException(428,"Appointment version or workspace revision required")
    elif state["revision"] != expected:
        raise HTTPException(409,"Workspace changed; reload")


def appointments_router(store, auth, calendar):
    router = APIRouter(prefix="/api/v1/appointments")

    with closing(store.connect()) as connection, connection:
        connection.execute("""CREATE TABLE IF NOT EXISTS cm_appointment_requests (
            company_id TEXT NOT NULL, request_key TEXT NOT NULL, fingerprint TEXT NOT NULL,
            response TEXT NOT NULL, PRIMARY KEY(company_id,request_key))""")

    @router.get("")
    def list_appointments(request:Request, start: int | None = None, end: int | None = None):
        if start is not None and end is not None and start>=end:
            raise HTTPException(422,"Invalid time range")
        company_id = request.state.identity["company_id"]
        state = auth.read_state(store,company_id)
        items = [appointment_view(event,pid,company_id) for pid,container in locations(state["data"] or {})
                 for event in container.get("calendarEvents",[])
                 if (start is None or event["end"]>start) and (end is None or event["start"]<end)]
        items.sort(key=lambda event:(event["start"],event["id"]))
        return {"revision":state["revision"],"items":items}

    @router.get("/{eid}")
    def get_appointment(eid:UUID, request:Request, response:Response):
        company_id = request.state.identity["company_id"]
        state = auth.read_state(store,company_id)
        pid,_,event = locate(state["data"] or {},str(eid))
        if event is None:
            raise HTTPException(404,"Appointment not found")
        item = appointment_view(event,pid,company_id)
        response.headers["ETag"] = item["version"]
        return {"revision":state["revision"],"item":item}

    def apply_appointment(eid, body, state, company_id, if_match):
        data = state["data"] if state["data"] is not None else {key:[] for key in REQUIRED}
        pid,source,event = locate(data,str(eid))
        check_precondition(state,body.revision,company_id,event,pid,if_match)
        target = data if body.projectId is None else find_record(data.get("projects",[]),body.projectId,"Project")
        fields = body.model_dump(exclude={"revision","projectId","timeZone"})
        try:
            validate_fields(fields)
            if body.timeZone is not None:
                ZoneInfo(body.timeZone)
        except (ValueError, ZoneInfoNotFoundError):
            raise HTTPException(422,"Invalid appointment time or time zone") from None
        if event is None:
            event = {"id":str(eid)}
        elif source is not target:
            source["calendarEvents"].remove(event)
        event.update(fields)
        if "timeZone" in body.model_fields_set:
            if body.timeZone is None:
                event.pop("timeZone",None)
            else:
                event["timeZone"]=body.timeZone
        rows = target.setdefault("calendarEvents",[])
        if event not in rows:
            rows.append(event)
        project_id = target.get("id") if target is not data else None
        return data,appointment_view(event,project_id,company_id)

    @router.put("/{eid}")
    def put_appointment(eid:UUID, body:AppointmentDetails, request:Request,
                        if_match:Annotated[str | None,Header()] = None,
                        idempotency_key:Annotated[UUID | None,Header()] = None):
        identity = request.state.identity
        company_id = identity["company_id"]
        state = auth.read_state(store,company_id)
        if idempotency_key is None:
            data,item = apply_appointment(eid,body,state,company_id,if_match)
            revision = save_workspace(store,auth,identity,state["revision"],data)
            return {"revision":revision,"item":item}

        fingerprint = sha256(json.dumps([str(eid),if_match,body.model_dump(exclude_unset=True)],
                                        sort_keys=True).encode()).hexdigest()
        key = str(idempotency_key)
        try:
            with closing(store.connect()) as connection, connection:
                connection.execute("BEGIN IMMEDIATE")
                receipt = connection.execute("""SELECT fingerprint,response FROM cm_appointment_requests
                    WHERE company_id=? AND request_key=?""", (company_id,key)).fetchone()
                if receipt:
                    if receipt[0] != fingerprint:
                        raise HTTPException(409,"Appointment request already used")
                    return json.loads(receipt[1])
                data,item = apply_appointment(eid,body,state,company_id,if_match)
                result = auth.save_state_transaction(connection,store,identity,state["revision"],data)
                response = {"revision":result["revision"],"item":item}
                connection.execute("INSERT INTO cm_appointment_requests VALUES(?,?,?,?)",
                                   (company_id,key,fingerprint,json.dumps(response)))
                return response
        except Conflict:
            raise HTTPException(409,"Workspace changed; reload") from None
        except (HistoryConflict,ValueError):
            raise HTTPException(422,"Workspace validation failed") from None
        except (OSError,sqlite3.DatabaseError):
            raise HTTPException(503,"Workspace could not be saved") from None

    @router.delete("/{eid}")
    def delete_appointment(eid:UUID, request:Request, revision:Annotated[int | None,Query(ge=0)] = None,
                           if_match:Annotated[str | None,Header()] = None):
        company_id = request.state.identity["company_id"]
        state = auth.read_state(store,company_id)
        pid,_,event = locate(state["data"] or {},str(eid))
        check_precondition(state,revision,company_id,event,pid,if_match)
        revision = state["revision"]
        try:
            calendar.delete(company_id,{"id":str(eid),"revision":revision})
        except BridgeError as error:
            raise HTTPException(409,str(error)) from None
        return {"revision":revision+1}

    return router
