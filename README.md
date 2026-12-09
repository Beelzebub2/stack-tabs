# Stack Tabs SDK Reference

This independent mod repository demonstrates how to declare tab-row support in
the BraveModworks SDK. The unsigned preview requests a 32 px tab height and a
2 px gap through the exclusive tab-strip slot. The SDK mock returns to its
stock layout when the preview is disabled.

The package's ordered SDK row policy lives in `mod/layout.json`. It assigns
eligible active-group members to row one, keeps fixed items on the primary
row, and restores stock when no complete placement fits. The SDK mock
exercises the package lifecycle; the separate broker fixture evaluates the
actual unsigned package against synthetic native observations.

The same package declares `ui.tab-groups` for drag-to-stack, reorder and
transfer, unstacking, collapse, last-active selection, and representative
badges. The same policy holds other tabs stationary during drag and animates
member reorder on release when system motion permits. A compatible browser host must grant and implement both capabilities.
Live feature and stock restoration qualification is pending, so the listing
claims no tested Brave builds.

## Package identity and migration

Starting with package version `0.1.1`, Stack Tabs uses the ID
`github.repository.r1477317975`, derived from the immutable GitHub repository
ID of `Beelzebub2/stack-tabs`. Repository renames do not change this ID.
The ID alone does not establish publisher trust; a catalog review must bind
the exact new package to independently verified release and source metadata.

Existing `0.1.0` bundles retain `org.bravemodworks.stack-tabs`. The new ID is
a separate candidate, not an in-place update or an alias of the old one.
Disable the old preview, import the newly built bundle explicitly, and grant
any supported preview capability again through the compatible host. Remove
the old candidate separately if it is no longer needed. No existing bundle,
settings, permission grants, or review decisions are migrated automatically.
Stack Tabs declares `settings.local` with a grouped settings schema (`mod/settings.schema.json`) exposing **Max stacked tabs** (`maxStackedTabs`, 2–512, default 512) bound via `tabGroupPolicy.maxMembersSetting`. The unsigned package remains for
development and synthetic QA; live browser qualification is still pending.

## Repository structure

| Path | Purpose |
| --- | --- |
| `listing.json` | Author credits, description, license links and compatibility claims for review. See the [listing guide](docs/mod-listing.md). |
| `mod/` | Strict SDK package containing the manifest, fixed layout, README and MIT license. |
| `tests/` | SDK mock lifecycle and packaged-policy regression tests. |
| `sdk.lock.json` and `schemas/` | Pinned SDK source and schema checksums. |
| `tools/` | Template validation, testing and unsigned packaging tools. |

## Validate and package offline

Use Python 3.10 or later and an authorized build of `bms` from the revision in
`sdk.lock.json`. To build that executable, run `cargo build --locked -p bms-sdk`
in a separate checkout of the pinned SDK. The resulting executable is
`target/debug/bms`, or `target/debug/bms.exe` on Windows.

Run these commands from this repository. Put the pinned executable on your
`PATH`, or pass `--sdk /path/to/bms` before the `test` and `pack` subcommands.

```sh
python -m pip install -r requirements.txt
python -B tools/check_sdk_pin.py
python -B tools/mod.py check
python -B -m unittest discover -s tests -v
python -B tools/mod.py test
python -B tools/mod.py pack --output dist/stack-tabs-preview.bmsdev
bms verify dist/stack-tabs-preview.bmsdev
```

Set `BMS_SDK` and `BMS_ROW_FIXTURE` to the trusted pinned SDK executable
and development broker fixture to run the packaged row-policy integration
test. The fixture uses synthetic native observations only.

Packing produces an unsigned developer bundle and a separate listing metadata
sidecar. The browser never starts during these checks. The bundle is for offline
authoring and QA.

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md) and
[LICENSE](LICENSE). This is an independent project.
