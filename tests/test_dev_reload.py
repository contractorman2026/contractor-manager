"""Exercise the real development launcher against a disposable copy and database."""
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.request import Request, build_opener, HTTPCookieProcessor

ROOT = Path(__file__).resolve().parents[1]


class DevReloadTests(unittest.TestCase):
    def test_reload_preserves_account_and_serves_new_backend(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shutil.copytree(ROOT / "backend", root / "backend", ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copytree(ROOT / "frontend", root / "frontend")
            shutil.copy(ROOT / "server.py", root)
            with socket.socket() as listener:
                listener.bind(("127.0.0.1", 0))
                port = listener.getsockname()[1]
            env = dict(os.environ, FOXF_FIX_DATA=str(root / "data"))
            for key in ("FOXF_FIX_PUBLIC_ORIGIN", "FOXF_FIX_ICLOUD_KEY"):
                env.pop(key, None)
            url = f"http://127.0.0.1:{port}"
            opener = build_opener(HTTPCookieProcessor())

            def request(path, payload=None):
                req = Request(url + path, data=json.dumps(payload).encode() if payload is not None else None,
                              headers={"X-FoxFix": "local", "Content-Type": "application/json"})
                with opener.open(req, timeout=1) as response:
                    return json.load(response)

            with (root / "server.log").open("w+") as log:
                process = subprocess.Popen([sys.executable, "server.py", "--reload", "--no-browser",
                                            "--port", str(port)], cwd=root, env=env, stdout=log, stderr=log)
                try:
                    def wait_for(predicate):
                        deadline = time.monotonic() + 15
                        while time.monotonic() < deadline and process.poll() is None:
                            try:
                                if predicate():
                                    return
                            except OSError:
                                pass
                            time.sleep(.2)
                        log.seek(0)
                        self.fail("Server did not become ready:\n" + log.read())

                    wait_for(lambda: request("/api/auth/status")["registered"] is False)
                    request("/api/auth/register", dict(name="Tester", company="Synthetic",
                            email="reload@example.test", password="synthetic-password", language="en"))
                    self.assertTrue(request("/api/auth/status")["authenticated"])
                    # Let the stat-based watcher establish its initial timestamps.
                    time.sleep(.8)
                    main = root / "backend" / "main.py"
                    before = main.read_text()
                    after = before.replace("return {'registered':bool(auth.has_accounts())",
                                           "return {'reloadTest':True,'registered':bool(auth.has_accounts())")
                    self.assertNotEqual(before, after)
                    main.write_text(after)
                    wait_for(lambda: request("/api/auth/status").get("reloadTest") is True)
                    self.assertTrue(request("/api/auth/status")["registered"])
                    # Existing security policy intentionally keeps sessions in memory.
                    self.assertFalse(request("/api/auth/status")["authenticated"])
                    request("/api/auth/login", dict(email="reload@example.test", password="synthetic-password"))
                    self.assertTrue(request("/api/auth/status")["authenticated"])
                    self.assertTrue((root / "data" / "foxfix.db").exists())
                finally:
                    process.terminate()
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()

    def test_reload_requires_isolated_data(self):
        env = dict(os.environ)
        env.pop("FOXF_FIX_DATA", None)
        result = subprocess.run([sys.executable, "server.py", "--reload", "--no-browser"],
                                cwd=ROOT, env=env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 2)
        self.assertIn("requires an isolated FOXF_FIX_DATA", result.stderr)
