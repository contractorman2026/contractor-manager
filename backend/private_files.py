"""Local immutable file versions, scoped by the caller's verified company identity."""
from hashlib import sha256
from pathlib import Path
import os
import re
import tempfile


class PrivateFiles:
    def __init__(self, root: Path):
        self.root = root

    def company_dir(self, company_id: str) -> Path:
        if not company_id:
            raise ValueError("Company required")
        return self.root / sha256(company_id.encode()).hexdigest()

    def put(self, company_id: str, content: bytes) -> str:
        directory = self.company_dir(company_id)
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        directory.mkdir(mode=0o700, exist_ok=True)
        key = sha256(content).hexdigest()
        with tempfile.NamedTemporaryFile(dir=directory, delete=False) as upload:
            tmp = Path(upload.name)
        try:
            with tmp.open("wb") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            try:
                os.link(tmp, directory / key)
            except FileExistsError:
                if self.get(company_id, key) != content:
                    raise OSError("Stored version differs")
            fd = os.open(directory, os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
            return key
        finally:
            tmp.unlink(missing_ok=True)

    def get(self, company_id: str, key: str) -> bytes:
        if not re.fullmatch(r"[0-9a-f]{64}", key):
            raise ValueError("Invalid file version")
        content = (self.company_dir(company_id) / key).read_bytes()
        if sha256(content).hexdigest() != key:
            raise OSError("Stored version failed verification")
        return content
