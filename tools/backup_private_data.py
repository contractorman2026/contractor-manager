"""Copy the local SQLite database and its referenced signed PDFs into a new private directory."""
import argparse
from contextlib import closing
from pathlib import Path
import os
import shutil
import sqlite3
import tempfile
from uuid import uuid4

from backend.private_files import PrivateFiles


def copy_data(database: Path, destination_parent: Path) -> Path:
    """Freeze metadata first, then verify and copy the immutable files it references."""
    source = database.resolve(strict=True)
    parent = destination_parent.resolve(strict=True)
    pending = Path(tempfile.mkdtemp(prefix=".cm-pending-", dir=parent))
    try:
        with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as reader:
            db = pending / "foxfix.db"
            db.touch(mode=0o600)
            with closing(sqlite3.connect(db)) as target:
                reader.backup(target)
                if target.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                    raise ValueError("SQLite integrity check failed")
                tables = {r[0] for r in target.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if not {"state", "fx_meta"} <= tables:
                    raise ValueError("Unrecognized Contractor Manager database")
                if "cm_signed_files" in tables:
                    old = PrivateFiles(source.parent / "PrivateFiles")
                    new = PrivateFiles(pending / "PrivateFiles")
                    for company, version in target.execute("SELECT DISTINCT company_id,version FROM cm_signed_files"):
                        new.put(company, old.get(company, version))
                        new.get(company, version)
        final = parent / ("contractor-backup-" + uuid4().hex)
        os.rename(pending, final)
        return final
    finally:
        if pending.exists():
            shutil.rmtree(pending)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("destination_parent", type=Path)
    args = parser.parse_args()
    print(copy_data(args.database, args.destination_parent))
