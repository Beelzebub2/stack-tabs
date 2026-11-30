# Prepare a shop listing

The template keeps the strict SDK manifest in mod/manifest.json and author-facing
listing metadata in the repository root listing.json. Do not add fields to the
SDK manifest or put listing.json/media into mod/.

| Field | What the shop can display |
| --- | --- |
| authors | Public display names, roles, optional GitHub logins; at least one author |
| summary, description | Search card and details (plain text) |
| category, tags | Browse filters and local search |
| repository | Your GitHub owner/repository; source, issues and release links |
| homepage | Optional external HTTPS link |
| documentationPath, changelogPath | Repository-relative Markdown |
| compatibility | Intended platform and exact author-reported test builds; leave empty if untested |
| dataUse | Explain requested access and data handling |
| icon, screenshots | Optional paths under media/ with alt text |

Name, ID, version, license, SDK range, capabilities and slots come from the SDK
manifest. There is no second source of truth. Use a stable unique ID. Replace
sample authors and repository before submitting; choose or confirm a valid license and put the license
text in mod/LICENSE. Authors may use a public pseudonym; never add private email,
legal identity, credentials or browser data.

Use the optional media directory for raster PNG/JPEG/WebP. For example, add a
file media/icon.png and then add to listing.json:

```json
"icon": {"path": "media/icon.png", "alt": "Stylized tab layout"}
```

Screenshots use the same object shape, up to six. Each image is at most 4 MiB,
must have an appropriate raster header, and requires separate catalog decoding,
dimension limits and provenance review. Use synthetic screenshots. Missing
images use the shop default.

Run:

```sh
python tools/mod.py check
python tools/mod.py check --submission
python tools/mod.py --sdk /path/to/bms pack --output dist/preview.bmsdev
```

The normal check permits the starter placeholders. The submission check also
requires a customized identity and nonempty license text. It does not establish
rights, publisher identity or installation safety. The pack command runs the
actual SDK and writes two new files: the unsigned developer bundle and
dist/preview.metadata.json. The latter includes the actual bundled manifest,
listing, exact package filename/format/hash/size and hashes/sizes of referenced
docs, changelog and media. Never present this sidecar as signed metadata.

File chooser BMSDEV02 previews can carry this unsigned author metadata, but
submission checks intentionally refuse them until the signed catalog supports
the new host-only policy. Existing tab BMSDEV01 metadata is unchanged.

The future trusted catalog job must fetch the approved repository/commit,
rebuild and independently compare bytes, derive canonical repository/publisher
IDs and immutable release/asset URLs, check licenses, review permissions,
approve exact compatibility, and sign the resulting catalog with revocation
information. Authors cannot set a verified badge, approved capability,
trusted publisher status or signed compatibility themselves. An author listing
or unsigned preview is never authorization to install. Signed package release
and catalog submission remain gated on the platform's distribution review.
