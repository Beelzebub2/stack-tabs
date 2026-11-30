import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from check_sdk_pin import ROOT, verify


class SdkPinTests(unittest.TestCase):
    def test_current_snapshot(self):
        self.assertEqual(verify()["sourceRepository"], "BraveModworks/sdk")

    def test_modified_schema_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shutil.copytree(ROOT / "schemas", root / "schemas")
            shutil.copyfile(ROOT / "sdk.lock.json", root / "sdk.lock.json")
            path = root / "schemas" / "settings.schema.json"
            path.write_bytes(path.read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "snapshot drift"):
                verify(root)

    def test_unexpected_repository_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            lock = json.loads((ROOT / "sdk.lock.json").read_text(encoding="utf-8"))
            lock["sourceRepository"] = "other/sdk"
            (root / "sdk.lock.json").write_text(json.dumps(lock), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "source pin"):
                verify(root)
