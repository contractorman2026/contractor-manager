"""Shared contracts for resources backed by workspace revisions."""
import sqlite3
from typing import Annotated

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from .history import HistoryConflict
from .storage import Conflict

Text = Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]


class Revision(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    revision: int = Field(ge=0)


def find_record(rows, record_id, label):
    matches = [row for row in rows if row.get("id") is not None and str(row["id"]) == record_id]
    if not matches:
        raise HTTPException(404, f"{label} not found")
    if len(matches) != 1:
        raise HTTPException(409, f"Ambiguous legacy {label} ID")
    return matches[0]


def save_workspace(store, auth, identity, revision, data, *, payment_void=None, reopen_change_order=None, delete_approved_change_order=None):
    try:
        return auth.save_state(store,identity,revision,data,payment_void=payment_void,reopen_change_order=reopen_change_order,delete_approved_change_order=delete_approved_change_order)["revision"]
    except Conflict:
        raise HTTPException(409,"Workspace changed; reload") from None
    except (HistoryConflict,ValueError):
        raise HTTPException(422,"Workspace validation failed") from None
    except (OSError,sqlite3.DatabaseError):
        raise HTTPException(503,"Workspace could not be saved") from None
