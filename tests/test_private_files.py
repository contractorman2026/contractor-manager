from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from backend.private_files import PrivateFiles


class PrivateFileTests(unittest.TestCase):
    def test_versions_isolation_and_retry(self):
        with TemporaryDirectory() as tmp:
            files = PrivateFiles(Path(tmp) / "files")
            with ThreadPoolExecutor(max_workers=4) as pool:
                keys = list(pool.map(lambda _: files.put("first", b"signed copy"), range(8)))
            self.assertEqual(len(set(keys)), 1)
            key = keys[0]
            new = files.put("first", b"new draft")
            self.assertNotEqual(new, key)
            self.assertEqual(PrivateFiles(files.root).get("first", key), b"signed copy")
            with self.assertRaises(FileNotFoundError):
                files.get("second", key)
            with self.assertRaises(ValueError):
                files.get("first", "../other")
            (files.company_dir("first") / key).write_bytes(b"damaged")
            with self.assertRaises(OSError):
                files.get("first", key)
            with self.assertRaises(OSError):
                files.put("first", b"signed copy")
