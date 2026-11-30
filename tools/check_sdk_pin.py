"""Verify the reviewed SDK pin and exact schema snapshot before structural tests."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = "BraveModworks/sdk"
SCHEMAS = (
    "file-chooser.schema.json",
    "layout.schema.json",
    "manifest.schema.json",
    "mock-fixture.schema.json",
    "mod-listing.schema.json",
    "mod-preview-metadata.schema.json",
    "settings.schema.json",
    "LICENSE",
)


def verify(root=ROOT):
    lock = json.loads((root / "sdk.lock.json").read_text(encoding="utf-8"))
    if lock["sourceRepository"] != REPOSITORY or not re.fullmatch(
        r"[0-9a-f]{40}", lock["sourceCommit"]
    ):
        raise ValueError("Invalid standalone SDK source pin")
    hashes = lock["schemaSha256"]
    if set(hashes) != set(SCHEMAS):
        raise ValueError("SDK snapshot file list differs from the reviewed contract")
    for name in SCHEMAS:
        data = (root / "schemas" / name).read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(data).hexdigest() != hashes[name]:
            raise ValueError(f"SDK snapshot drift: {name}")
    return lock


if __name__ == "__main__":
    reviewed = verify()
    print("Verified SDK schema snapshot:", reviewed["sourceCommit"])
