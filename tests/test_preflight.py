"""Regression tests for structural preflight; not a replacement for SDK tests."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from tools.mod import ROOT, check, check_submission, load_listing, preview_metadata


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ("mod", "schemas", "media"):
            shutil.copytree(ROOT / name, self.root / name)
        for name in ("listing.json", "README.md", "CHANGELOG.md"):
            shutil.copyfile(ROOT / name, self.root / name)
        (self.root / "tests").mkdir()
        shutil.copyfile(ROOT / "tests" / "layout.json", self.root / "tests" / "layout.json")

    def change(self, name, fn):
        path = self.root / name
        data = json.loads(path.read_text(encoding="utf-8"))
        fn(data)
        path.write_text(json.dumps(data), encoding="utf-8")

    def test_starter(self):
        self.assertEqual(len(check(self.root)), 1)

    def test_duplicate_key(self):
        (self.root / "mod" / "layout.json").write_text(
            '{"tabHeightPx":32,"tabHeightPx":34,"tabGapPx":2}', encoding="utf-8")
        with self.assertRaises(ValueError):
            check(self.root)

    def test_invalid_layout(self):
        self.change("mod/layout.json", lambda data: data.update(tabHeightPx=100))
        with self.assertRaises(ValueError):
            check(self.root)

    def test_unapproved_capability(self):
        self.change("mod/manifest.json", lambda data: data.update(capabilities=["network"]))
        with self.assertRaises(ValueError):
            check(self.root)

    def test_group_policy_and_declaration_are_required_together(self):
        cases = (("mod/manifest.json", lambda data: data["capabilities"].remove("ui.tab-groups")),
                 ("mod/layout.json", lambda data: data.pop("tabGroupPolicy")))
        for path, mutate in cases:
            with self.subTest(path=path):
                original = (self.root / path).read_bytes()
                self.change(path, mutate)
                with self.assertRaisesRegex(ValueError, "tabGroupPolicy and ui.tab-groups"):
                    check(self.root)
                (self.root / path).write_bytes(original)

    def test_unexpected_file(self):
        (self.root / "mod" / "unexpected.dll").write_bytes(b"synthetic")
        with self.assertRaises(ValueError):
            check(self.root)

    def test_missing_settings_file(self):
        (self.root / "mod" / "settings.schema.json").unlink(missing_ok=True)
        self.change("mod/manifest.json", lambda data: data.update(
            capabilities=["ui.layout.tabs", "settings.local"], settingsSchema="settings.schema.json"))
        with self.assertRaises(ValueError):
            check(self.root)

    def test_tab_settings_versions(self):
        self.change("mod/manifest.json", lambda data: data.update(
            capabilities=["ui.layout.tabs", "ui.layout.rows", "ui.tab-groups", "settings.local"],
            settingsSchema="settings.schema.json"))
        for schema in ({"schemaVersion": 1, "fields": [
            {"type": "boolean", "id": "compact", "default": True}]},
            {"schemaVersion": 2, "groups": [{"label": "Appearance", "fields": [
                {"key": "compact", "type": "boolean", "label": "Compact", "default": True}]}]}):
            with self.subTest(version=schema["schemaVersion"]):
                (self.root / "mod" / "settings.schema.json").write_text(json.dumps(schema), encoding="utf-8")
                self.assertEqual(len(check(self.root)), 1)

    def test_invalid_fixture(self):
        self.change("tests/layout.json", lambda data: data["steps"].append({"op": "launch"}))
        with self.assertRaises(ValueError):
            check(self.root)

    def test_large_file(self):
        (self.root / "mod" / "README.md").write_bytes(b"x" * 65537)
        with self.assertRaises(ValueError):
            check(self.root)


    def test_multiple_author_credits_and_listing(self):
        self.change("listing.json", lambda data: data["authors"].append(
            {"name": "Second author", "role": "contributor"}))
        listing, files = load_listing(self.root)
        self.assertEqual(len(listing["authors"]), 2)
        self.assertEqual({file["path"] for file in files}, {"README.md", "CHANGELOG.md", "media/icon.png"})
        self.assertTrue(all(len(file["sha256"]) == 64 for file in files))

    def test_required_author(self):
        self.change("listing.json", lambda data: data.update(authors=[
            {"name": "Maintainer only", "role": "maintainer"}]))
        with self.assertRaises(ValueError):
            check(self.root)

    def test_unknown_trust_fields_refused(self):
        self.change("listing.json", lambda data: data.update(verifiedPublisher=True))
        with self.assertRaises(ValueError):
            check(self.root)

    def test_duplicate_runtime_identity_refused(self):
        self.change("listing.json", lambda data: data.update(version="9.0.0"))
        with self.assertRaises(ValueError):
            check(self.root)

    def test_unsafe_listing_paths(self):
        for path in ("../README.md", "media/../icon.png", "media/icon.svg", "https://example.com/icon.png"):
            with self.subTest(path=path):
                self.change("listing.json", lambda data: data.update(icon={"path": path, "alt": "Icon"}))
                with self.assertRaises(ValueError):
                    check(self.root)

    def test_duplicate_listing_keys(self):
        path = self.root / "listing.json"
        path.write_text('{"schemaVersion":1,"schemaVersion":2}', encoding="utf-8")
        with self.assertRaises(ValueError):
            check(self.root)

    def test_unsafe_homepage(self):
        for url in ("http://example.com", "https://user@example.com", "https://127.0.0.1/", "https://server.local/"):
            with self.subTest(url=url):
                self.change("listing.json", lambda data: data.update(homepage=url))
                with self.assertRaises(ValueError):
                    check(self.root)

    def test_control_character_in_author(self):
        self.change("listing.json", lambda data: data["authors"][0].update(name="Name\u202e"))
        with self.assertRaises(ValueError):
            check(self.root)

    def test_missing_media(self):
        self.change("listing.json", lambda data: data.update(icon={"path": "media/missing.png", "alt": "Icon"}))
        with self.assertRaises(OSError):
            check(self.root)

    def test_media_hash_and_header(self):
        image = self.root / "media" / "icon.png"
        # Header-only synthetic fixture: catalog decoding is a separate review gate.
        payload = b"\x89PNG\r\n\x1a\n" + b"synthetic fixture"
        image.write_bytes(payload)
        self.change("listing.json", lambda data: data.update(icon={"path": "media/icon.png", "alt": "Icon"}))
        _, files = load_listing(self.root)
        asset = next(file for file in files if file["path"] == "media/icon.png")
        self.assertEqual(asset["sha256"], hashlib.sha256(payload).hexdigest())
        self.assertEqual(asset["bytes"], len(payload))
        image.write_bytes(b"not a raster image")
        with self.assertRaises(ValueError):
            check(self.root)

    def test_duplicate_media_reference(self):
        ref = {"path": "media/icon.png", "alt": "Icon"}
        self.change("listing.json", lambda data: data.update(icon=ref, screenshots=[ref]))
        with self.assertRaises(ValueError):
            check(self.root)

    def test_sample_submission_refused(self):
        self.change("listing.json", lambda data: data.update(
            repository="example/starter-tabs",
            authors=[{"name": "Example author", "role": "author", "github": "example"}]))
        self.change("mod/manifest.json", lambda data: data.update(id="org.example.starter-tabs"))
        with self.assertRaises(ValueError):
            check_submission(self.root)

    def test_custom_submission_requires_license(self):
        self.change("listing.json", lambda data: data.update(
            repository="sample-owner/real-mod", authors=[{"name": "Sample developer", "role": "author"}]))
        self.change("mod/manifest.json", lambda data: data.update(
            id="dev.sample-owner.real-mod", license="MIT"))
        (self.root / "mod" / "LICENSE").unlink(missing_ok=True)
        with self.assertRaises(OSError):
            check_submission(self.root)
        (self.root / "mod" / "LICENSE").write_text("Synthetic license fixture.", encoding="utf-8")
        check(self.root)
        check_submission(self.root)

    def fixture_bundle(self):
        # Test metadata extraction, not SDK validity; real SDK smoke is run separately.
        data = bytearray(b"BMSDEV01")
        for name in ("manifest.json", "layout.json", "settings.schema.json", "README.md", "LICENSE"):
            path = self.root / "mod" / name
            if not path.exists():
                data.extend((0xffffffff).to_bytes(4, "little"))
                continue
            payload = path.read_bytes()
            data.extend(len(payload).to_bytes(4, "little"))
            data.extend(payload)
        data.extend(hashlib.sha256(data).digest())
        bundle = self.root / "example.bmsdev"
        bundle.write_bytes(data)
        return bundle

    def test_preview_record_is_bound_to_bundle(self):
        bundle = self.fixture_bundle()
        record = preview_metadata(self.root, bundle)
        self.assertEqual(record["kind"], "unsigned-developer-preview")
        self.assertEqual(record["manifest"]["id"], "github.repository.r1477317975")
        self.assertEqual(record["manifest"]["version"], "0.2.0")
        self.assertEqual(record["listing"]["repository"], "Beelzebub2/stack-tabs")
        self.assertEqual(record["listing"]["authors"][0]["name"], "Beelzebub2")
        self.assertEqual(record["artifact"]["sha256"], hashlib.sha256(bundle.read_bytes()).hexdigest())
        self.assertEqual(record["artifact"]["bytes"], bundle.stat().st_size)
        self.change("mod/manifest.json", lambda data: data.update(version="1.0.0"))
        with self.assertRaises(ValueError):
            preview_metadata(self.root, bundle)

    def test_legacy_bundle_cannot_be_relabelled(self):
        manifest_path = self.root / "mod" / "manifest.json"
        migrated_manifest = manifest_path.read_bytes()
        self.change("mod/manifest.json", lambda data: data.update(
            id="org.bravemodworks.stack-tabs", version="0.1.0"))
        bundle = self.fixture_bundle()
        original_bytes = bundle.read_bytes()
        record = preview_metadata(self.root, bundle)
        self.assertEqual(record["manifest"]["id"], "org.bravemodworks.stack-tabs")

        manifest_path.write_bytes(migrated_manifest)
        with self.assertRaisesRegex(ValueError, "Bundled manifest differs"):
            preview_metadata(self.root, bundle)
        self.assertEqual(bundle.read_bytes(), original_bytes)

    def test_preview_tamper_refused(self):
        bundle = self.fixture_bundle()
        data = bytearray(bundle.read_bytes())
        data[12] ^= 1
        bundle.write_bytes(data)
        with self.assertRaises(ValueError):
            preview_metadata(self.root, bundle)


if __name__ == "__main__":
    unittest.main()
