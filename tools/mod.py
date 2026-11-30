"""Structural preflight and explicit invocation of the trusted offline SDK."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import unicodedata
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 65536
ALLOWED = {"manifest.json", "layout.json", "file-chooser.json", "settings.schema.json", "README.md", "LICENSE"}
PAYLOADS = {"layout.json": "BMSDEV01", "file-chooser.json": "BMSDEV02"}


def regular(path, directory=False):
    info = path.lstat()
    reparse = getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    expected = stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)
    if reparse or not expected:
        raise ValueError(f"Not a regular {'directory' if directory else 'file'}: {path}")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def invalid_constant(value):
    raise ValueError(f"Non-JSON number: {value}")


def read_json(path):
    regular(path)
    if path.stat().st_size > LIMIT:
        raise ValueError(f"File exceeds {LIMIT} bytes: {path}")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object,
                      parse_constant=invalid_constant)


def schema_check(root, path, schema_name):
    instance = read_json(path)
    return validate_instance(root, instance, schema_name, path.name)


MEDIA_LIMIT = 4 * 1024 * 1024
BUNDLE_LIMIT = 327740
ARTIFACT_NAME = r"[A-Za-z0-9][A-Za-z0-9_.-]*\.bmsdev"


def validate_instance(root, instance, schema_name, label):
    schema = read_json(root / "schemas" / schema_name)
    Draft202012Validator.check_schema(schema)
    errors = sorted(Draft202012Validator(schema).iter_errors(instance), key=lambda error: str(error.path))
    if errors:
        raise ValueError(f"{label}: {errors[0].message}")
    return instance


def listing_strings(value, multiline=False):
    """Keep presentation data plain text; never accept bidi or control escapes."""
    if isinstance(value, str):
        if any(unicodedata.category(char) in {"Cc", "Cf", "Cs"}
               and not (multiline and char in "\n\t") for char in value):
            raise ValueError("Listing contains unsafe control characters")
        if not value.strip():
            raise ValueError("Listing strings cannot be blank")
    elif isinstance(value, dict):
        for key, item in value.items():
            listing_strings(item, key in {"description", "dataUse"})
    elif isinstance(value, list):
        for item in value:
            listing_strings(item)


def reference_bytes(root, relative, media):
    """Resolve only schema-approved relative paths, refusing links at each hop."""
    parts = relative.split("/")
    if any(part in {"", ".", ".."} or "\\" in part or ":" in part for part in parts):
        raise ValueError(f"Unsafe listing path: {relative}")
    path = root
    for part in parts[:-1]:
        path = path / part
        regular(path, directory=True)
    path = path / parts[-1]
    regular(path)
    limit = MEDIA_LIMIT if media else LIMIT
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if not data or len(data) > limit:
        raise ValueError(f"Empty or oversized listing reference: {relative}")
    if media:
        ext = path.suffix
        valid = ((ext == ".png" and data.startswith(b"\x89PNG\r\n\x1a\n"))
                 or (ext in {".jpg", ".jpeg"} and data.startswith(b"\xff\xd8\xff"))
                 or (ext == ".webp" and data.startswith(b"RIFF") and data[8:12] == b"WEBP"))
        if not valid:
            raise ValueError(f"Unexpected raster header: {relative}")
        # Trusted catalog review must also decode, limit pixels, and sanitize images.
    else:
        data.decode("utf-8")
    return {"path": relative, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_listing(root=ROOT):
    listing = schema_check(root, root / "listing.json", "mod-listing.schema.json")
    listing_strings(listing)
    if "homepage" in listing:
        url = urlsplit(listing["homepage"])
        host = url.hostname or ""
        if (url.scheme != "https" or not host or url.username or url.password or url.port
                or "." not in host or host.endswith((".local", ".localhost", ".internal"))
                or all(part.isdigit() for part in host.split("."))):
            raise ValueError("Homepage must be an external HTTPS hostname; no credentials or IP literals")
    refs = [(listing["documentationPath"], False), (listing["changelogPath"], False)]
    if "icon" in listing:
        refs.append((listing["icon"]["path"], True))
    refs.extend((image["path"], True) for image in listing.get("screenshots", []))
    if len({path.lower() for path, _ in refs}) != len(refs):
        raise ValueError("Listing reference paths must be distinct")
    files = [reference_bytes(root, path, media) for path, media in sorted(refs)]
    return listing, files


def check_submission(root=ROOT):
    """Author-side completeness only; this never verifies a publisher or release."""
    listing, _ = load_listing(root)
    manifest = read_json(root / "mod" / "manifest.json")
    if manifest["entry"]["path"] == "file-chooser.json":
        raise ValueError("File chooser policies are offline previews only; signed catalog approval is unsupported")
    if (listing["repository"].lower() == "example/starter-tabs"
            or any(author["name"].casefold() == "example author"
                   or author.get("github", "").casefold() == "example"
                   for author in listing["authors"])
            or manifest["id"].startswith(("org.example.", "com.example.", "net.example."))
            or manifest["license"].casefold() == "licenseref-example-only"):
        raise ValueError("Replace the starter identity, repository, authors and example license before submission")
    license_path = root / "mod" / "LICENSE"
    regular(license_path)
    if not license_path.read_text(encoding="utf-8").strip():
        raise ValueError("Include a nonempty mod/LICENSE before submission")
    print("Submission metadata complete; publisher, licensing rights, compatibility and signature are still unverified.")


def bundle_manifest(root, bundle):
    """Read the manifest from the exact already SDK-verified bundle bytes."""
    regular(bundle)
    with bundle.open("rb") as stream:
        data = stream.read(BUNDLE_LIMIT + 1)
    if (not 60 <= len(data) <= BUNDLE_LIMIT or data[:8] not in {b"BMSDEV01", b"BMSDEV02"}
            or hashlib.sha256(data[:-32]).digest() != data[-32:]):
        raise ValueError("Unexpected developer bundle header, size or checksum")
    length = int.from_bytes(data[8:12], "little")
    if not 1 <= length <= LIMIT or 12 + length > len(data) - 32:
        raise ValueError("Invalid bundled manifest length")
    manifest = json.loads(data[12:12 + length].decode("utf-8"),
                          object_pairs_hook=unique_object, parse_constant=invalid_constant)
    validate_instance(root, manifest, "manifest.schema.json", "Bundled manifest")
    if manifest != read_json(root / "mod" / "manifest.json"):
        raise ValueError("Bundled manifest differs from the source manifest")
    bundle_format = data[:8].decode("ascii")
    if bundle_format != PAYLOADS[manifest["entry"]["path"]]:
        raise ValueError("Bundle format does not match the declarative entry")
    return manifest, len(data), hashlib.sha256(data).hexdigest(), bundle_format


def preview_metadata(root, bundle):
    listing, files = load_listing(root)
    manifest, size, digest, bundle_format = bundle_manifest(root, bundle)
    record = {
        "schemaVersion": 1,
        "kind": "unsigned-developer-preview",
        "manifest": manifest,
        "listing": listing,
        "artifact": {"name": bundle.name, "format": bundle_format, "bytes": size, "sha256": digest},
        "files": files,
    }
    return validate_instance(root, record, "mod-preview-metadata.schema.json", "Preview metadata")

def check(root=ROOT):
    source = root / "mod"
    regular(source, directory=True)
    entries = {entry.name: entry for entry in source.iterdir()}
    if "manifest.json" not in entries or len(PAYLOADS.keys() & entries.keys()) != 1 or entries.keys() - ALLOWED:
        raise ValueError("mod/ must contain manifest.json, exactly one supported payload, and only supported optional files")
    for entry in entries.values():
        regular(entry)
        if entry.stat().st_size > LIMIT:
            raise ValueError(f"File exceeds {LIMIT} bytes: {entry.name}")
        entry.read_text(encoding="utf-8")
    manifest = schema_check(root, entries["manifest.json"], "manifest.schema.json")
    payload = manifest["entry"]["path"]
    if payload not in PAYLOADS or payload not in entries:
        raise ValueError("Manifest entry and payload file must match")
    policy = schema_check(root, entries[payload], payload.removesuffix(".json") + ".schema.json")
    if payload == "layout.json" and "rowPolicy" in policy and "ui.layout.rows" not in manifest["capabilities"]:
        raise ValueError("rowPolicy requires ui.layout.rows")
    if payload == "layout.json" and (("tabGroupPolicy" in policy) !=
                                     ("ui.tab-groups" in manifest["capabilities"])):
        raise ValueError("tabGroupPolicy and ui.tab-groups must be declared together")
    has_settings = "settingsSchema" in manifest
    if has_settings != ("settings.schema.json" in entries):
        raise ValueError("Settings declaration and file must agree")
    if has_settings:
        settings = schema_check(root, entries["settings.schema.json"], "settings.schema.json")
        if payload == "file-chooser.json" and settings["schemaVersion"] != 2:
            raise ValueError("File chooser settings require grouped schema version 2")
    fixtures_dir = root / "tests"
    regular(fixtures_dir, directory=True)
    fixtures = sorted(fixtures_dir.glob("*.json"))
    if not fixtures:
        raise ValueError("At least one mock fixture is required")
    for fixture in fixtures:
        schema_check(root, fixture, "mock-fixture.schema.json")
    listing, _ = load_listing(root)
    if payload == "file-chooser.json" and listing["compatibility"]["testedBraveBuilds"]:
        raise ValueError("Offline file chooser policies cannot declare native build compatibility")
    print(f"Structural preflight passed ({len(fixtures)} fixture(s)); not SDK or browser qualification.", flush=True)
    return fixtures


def find_sdk(explicit):
    configured = explicit or os.environ.get("BMS_SDK")
    binary = Path(configured).expanduser().resolve() if configured else shutil.which("bms")
    if not binary or not Path(binary).is_file():
        raise ValueError("Provide a trusted SDK executable with --sdk, BMS_SDK, or PATH. See README.")
    return str(binary)


def run_sdk(binary, *args):
    subprocess.run([binary, *(str(arg) for arg in args)], cwd=ROOT, check=True)


def test(binary, fixtures):
    source = ROOT / "mod"
    run_sdk(binary, "lint", source)
    run_sdk(binary, "test", "--host", "mock", source)
    for fixture in fixtures:
        run_sdk(binary, "test", "--host", "mock", source, "--scenario", fixture)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", help="Path to trusted bms executable")
    commands = parser.add_subparsers(dest="command", required=True)
    preflight = commands.add_parser("check", help="Structural preflight only")
    preflight.add_argument("--submission", action="store_true", help="Also require non-placeholder submission metadata")
    commands.add_parser("test", help="SDK lint and mock lifecycle/fixtures")
    pack = commands.add_parser("pack", help="Test, create and verify unsigned developer bundle")
    pack.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        fixtures = check()
        if args.command == "check":
            if args.submission:
                check_submission()
            return 0
        binary = find_sdk(args.sdk)
        test(binary, fixtures)
        if args.command == "pack":
            output = args.output.resolve()
            sidecar = output.with_suffix(".metadata.json")
            if (not re.fullmatch(ARTIFACT_NAME, output.name) or len(output.name) > 120
                    or (ROOT / "mod").resolve() in output.parents):
                raise ValueError("Use a new safe .bmsdev filename outside mod/")
            if args.output.is_symlink() or output.exists() or sidecar.is_symlink() or sidecar.exists():
                raise ValueError("Bundle or metadata output already exists; refusing to overwrite")
            output.parent.mkdir(parents=True, exist_ok=True)
            run_sdk(binary, "pack", ROOT / "mod", output)
            run_sdk(binary, "verify", output)
            record = preview_metadata(ROOT, output)
            with sidecar.open("x", encoding="utf-8", newline="\n") as stream:
                json.dump(record, stream, ensure_ascii=False, sort_keys=True, indent=2)
                stream.write("\n")
            print(f"SHA-256: {record['artifact']['sha256']}  {output.name}")
            print(f"Unsigned preview metadata: {sidecar.name}")
            print("Unsigned developer bundle only; no installation or activation authority.")
        return 0
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
