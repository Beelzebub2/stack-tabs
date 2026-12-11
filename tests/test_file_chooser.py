"""Author preflight coverage for host-only file chooser policy packages."""
import hashlib
import json
import os
import subprocess
from pathlib import Path
import shutil
import tempfile
import unittest

from tools.mod import ROOT, check, check_submission, preview_metadata


class FileChooserTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ("mod", "schemas", "media"):
            shutil.copytree(ROOT / name, self.root / name)
        for name in ("listing.json", "README.md", "CHANGELOG.md"):
            shutil.copyfile(ROOT / name, self.root / name)
        listing = json.loads((self.root / "listing.json").read_text(encoding="utf-8"))
        listing["compatibility"]["testedBraveBuilds"] = []
        self.write("listing.json", listing)
        (self.root / "tests").mkdir()
        (self.root / "mod" / "layout.json").unlink()
        (self.root / "mod" / "settings.schema.json").unlink(missing_ok=True)
        self.write("mod/manifest.json", {
            "schemaVersion": 1, "id": "dev.example.file-chooser",
            "name": "Example chooser", "version": "0.1.0", "sdk": ">=0.1.0 <0.2.0",
            "entry": {"kind": "declarative", "path": "file-chooser.json"},
            "capabilities": ["ui.file-chooser"],
            "slots": [{"id": "file-chooser", "mode": "exclusive"}], "license": "MIT"
        })
        self.write("mod/file-chooser.json", {
            "schemaVersion": 1, "showRecentDownloads": True,
            "offerClipboardImages": True, "offerCopiedFiles": True,
            "maxRecentSuggestions": 24
        })
        self.write("tests/file-chooser.json", {"schemaVersion": 1, "steps": [
            {"op": "enable"}, {"op": "assertFileChooser", "enabled": True},
            {"op": "disable"}, {"op": "assertFileChooser", "enabled": False}
        ]})

    def write(self, name, value):
        (self.root / name).write_text(json.dumps(value), encoding="utf-8")

    def test_policy_and_submission_gate(self):
        self.assertEqual(len(check(self.root)), 1)
        with self.assertRaisesRegex(ValueError, "offline previews only"):
            check_submission(self.root)

    def test_mixed_payload_and_undeclared_settings_refused(self):
        self.write("mod/layout.json", {"tabHeightPx": 32, "tabGapPx": 2})
        with self.assertRaises(ValueError):
            check(self.root)
        (self.root / "mod" / "layout.json").unlink()
        self.write("mod/settings.schema.json", {})
        with self.assertRaises(ValueError):
            check(self.root)

    def declare_settings(self, schema):
        manifest = json.loads((self.root / "mod/manifest.json").read_text(encoding="utf-8"))
        manifest["capabilities"].append("settings.local")
        manifest["settingsSchema"] = "settings.schema.json"
        self.write("mod/manifest.json", manifest)
        self.write("mod/settings.schema.json", schema)

    @staticmethod
    def grouped_settings():
        return {"schemaVersion": 2, "groups": [{
            "label": "Appearance", "fields": [{
                "key": "theme", "type": "select", "label": "Theme",
                "options": ["system", "light", "dark"], "default": "system"
            }]
        }]}

    def test_grouped_settings_and_submission_gate(self):
        self.declare_settings(self.grouped_settings())
        self.assertEqual(len(check(self.root)), 1)
        with self.assertRaisesRegex(ValueError, "offline previews only"):
            check_submission(self.root)

    def test_scalar_settings_refused(self):
        self.declare_settings({"schemaVersion": 1, "fields": [
            {"id": "compact", "type": "boolean", "default": True}
        ]})
        with self.assertRaisesRegex(ValueError, "grouped schema version 2"):
            check(self.root)

    def test_settings_capability_required(self):
        self.declare_settings(self.grouped_settings())
        manifest = json.loads((self.root / "mod/manifest.json").read_text(encoding="utf-8"))
        manifest["capabilities"].remove("settings.local")
        self.write("mod/manifest.json", manifest)
        with self.assertRaises(ValueError):
            check(self.root)

    @unittest.skipUnless(os.environ.get("BMS_SDK"), "requires trusted pinned SDK")
    def test_sdk_grouped_chooser_bundle(self):
        self.declare_settings(self.grouped_settings())
        check(self.root)
        sdk = os.environ["BMS_SDK"]
        source = self.root / "mod"
        bundle = self.root / "preview.bmsdev"
        for args in (("settings-lint", source / "settings.schema.json"),
                     ("lint", source), ("test", "--host", "mock", source),
                     ("test", "--host", "mock", source, "--scenario", self.root / "tests/file-chooser.json"),
                     ("pack", source, bundle), ("verify", bundle)):
            subprocess.run([sdk, *map(str, args)], check=True, capture_output=True)
        inspection = json.loads(subprocess.check_output([sdk, "chooser-policy", str(bundle)]))
        metadata = preview_metadata(self.root, bundle)
        self.assertEqual(inspection["settings"]["defaults"], {"theme": "system"})
        self.assertEqual(inspection["sha256"], metadata["artifact"]["sha256"])
        self.assertEqual(metadata["artifact"]["format"], "BMSDEV02")
        self.assertFalse(inspection["activation_authorized"])
        self.assertFalse(inspection["signature_verified"])

    def test_private_or_path_fields_rejected(self):
        path = self.root / "mod" / "file-chooser.json"
        original = json.loads(path.read_text())
        for change in ({"allowPrivate": True}, {"downloadDirectory": "synthetic"},
                       {"maxRecentSuggestions": 25}, {"maxRecentSuggestions": 0}):
            self.write("mod/file-chooser.json", {**original, **change})
            with self.assertRaises(ValueError):
                check(self.root)

    def test_native_claim_refused(self):
        path = self.root / "listing.json"
        listing = json.loads(path.read_text())
        listing["compatibility"]["testedBraveBuilds"] = ["158.1.100.59"]
        self.write("listing.json", listing)
        with self.assertRaisesRegex(ValueError, "native build compatibility"):
            check(self.root)

    def test_metadata_format_matches_manifest(self):
        bundle = self.root / "preview.bmsdev"
        def write_bundle(magic):
            data = bytearray(magic)
            for name in ("manifest.json", "file-chooser.json", "settings.schema.json", "README.md", "LICENSE"):
                entry = self.root / "mod" / name
                if not entry.exists():
                    data.extend((0xffffffff).to_bytes(4, "little"))
                else:
                    payload = entry.read_bytes()
                    data.extend(len(payload).to_bytes(4, "little"))
                    data.extend(payload)
            data.extend(hashlib.sha256(data).digest())
            bundle.write_bytes(data)
        write_bundle(b"BMSDEV02")
        self.assertEqual(preview_metadata(self.root, bundle)["artifact"]["format"], "BMSDEV02")
        write_bundle(b"BMSDEV01")
        with self.assertRaisesRegex(ValueError, "format does not match"):
            preview_metadata(self.root, bundle)


if __name__ == "__main__":
    unittest.main()
