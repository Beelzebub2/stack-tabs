# BraveModworks Mod Template

Start your own independent BraveModworks mod repository with a small, working declarative example. The starter requests a compact tab strip in the **offline mock host** and restores the stock layout when disabled.

> Development preview: SDK 0.1 is experimental. Mock tests do not launch Brave, prove native compatibility, or authorize installation. No mods are bundled with the shop. This MIT-licensed template remains private pending public distribution and provenance review.

## Supported SDK snapshot

This starter pins a reviewed SDK 0.1 development revision (see `sdk.lock.json`). Its preflight supports tab layouts (BMSDEV01) with optional scalar v1 or grouped v2 settings, and host-owned file chooser policies (BMSDEV02) with optional grouped v2 settings. See the [current SDK documentation](https://bravemodworks-docs.rrmtools.uk/) for additional SDK capabilities; this starter still accepts only these two payload types. Update the standalone SDK pin, schema hashes, schemas, and authoring tools together. Preview settings do not authorize live Brave changes.

## 1. Create your mod

On GitHub, choose **Use this template → Create a new repository**. Clone the generated repository. During private development, authorized collaborators can use the template; public distribution is not open yet.

Install Python 3.10 or newer. The only Python dependencies are pinned structural validation tools:

```sh
python -m pip install -r requirements.txt
python tools/mod.py check
```

On Windows, use `py -3` instead of `python` if needed.

## 2. Customize it

| File | What to edit |
| --- | --- |
| `listing.json` | Public author credits, summary, description, tags, repository, media and compatibility claims |
| `mod/manifest.json` | Your unique reverse-domain ID, display name, version, SDK range, license and capabilities |
| `mod/layout.json` | Requested tab height and gap |
| `mod/README.md` | Description, requested permissions and limitations shipped inside the developer bundle |
| `tests/layout.json` | Synthetic expected behavior when enabling/disabling your mod |
| `schemas/` | Editor and structural validation schemas from the pinned SDK; do not modify independently |
| `sdk.lock.json` | Exact SDK source revision and version used by the template |

Choose a unique ID with at least three lowercase dot-separated segments (for example, `com.example.roomy-tabs`). Keep the ID stable after publishing. Use stable semantic versions such as `0.1.0`. The starter declares MIT in its manifest and includes `mod/LICENSE`. Choose a license for your own original additions and update the manifest and license file as appropriate, retaining the MIT notice for reused starter material. The template is licensed under [MIT](LICENSE); this does not grant rights to the proprietary host or branding. SDK components have separate license terms.

The supported layout fields are integer `tabHeightPx` (28–48) and `tabGapPx` (0–8). For example:

```json
{
  "tabHeightPx": 34,
  "tabGapPx": 3
}
```

Update the expected active layout in the fixture when changing these values. Stock mock layout is 40 px high with a 4 px gap. These bounds are provisional; they are not a claim about native Brave layout.

The default starter uses the exclusive `tab-strip` slot and `ui.layout.tabs`. See [optional local settings](docs/settings.md) and the experimental row capability in the pinned SDK. A separate [host-owned file chooser policy](docs/file-chooser.md) is available for offline authoring. It cannot grant access to files or clipboard data and is not eligible for catalog submission yet. No arbitrary JavaScript, CSS injection, WASM, DLLs, browser profiles, network access or undeclared assets are supported.

Read the [shop listing guide](docs/listing.md) and fill in listing.json. Keep metadata outside mod/. Run `python tools/mod.py check --submission` before submitting to catch sample identities and a missing license.

## 3. Test with the actual SDK

Obtain the authorized SDK source checkout or a trusted build of the CLI from the project maintainers. The standalone SDK repository and exact reviewed revision are in `sdk.lock.json`. From an isolated SDK checkout at that revision, build the CLI using its pinned Rust toolchain:

```sh
cargo build --locked -p bms-sdk
```

The executable is `target/debug/bms` (Windows: `target/debug/bms.exe`). Return to your mod repository and provide the executable path, or put the trusted executable on PATH as `bms`:

```sh
python tools/mod.py --sdk /path/to/bms test
python tools/mod.py --sdk /path/to/bms pack --output dist/preview.bmsdev
```

The test command runs schema checks, authoritative SDK lint, the mock lifecycle and every fixture. Packing runs those checks again, creates a **new** unsigned bundle outside the source package, verifies it, prints its SHA-256, and writes a separate `.metadata.json` sidecar containing listing, manifest, package and reference-file digests. Existing files are never overwritten. No browser is launched.

Equivalent direct CLI commands:

```sh
bms lint mod
bms test --host mock mod
bms test --host mock mod --scenario tests/layout.json
bms pack mod preview.bmsdev
bms verify preview.bmsdev
```

`check` alone is structural preflight, not the authoritative SDK validator. A green schema job is not evidence of mock or native acceptance.

## 4. CI and distribution

The GitHub Actions workflow runs schema checks and negative regression tests on Windows and Linux. When the SDK is publicly accessible, configure the repository Actions variable `BMS_SDK_REPOSITORY` to the official public repository recorded in the SDK lock; an additional job checks out the pinned SDK commit, builds it, runs the mock and creates an unsigned preview bundle and metadata sidecar. Until then, run the full SDK checks locally with authorized access. No cross-repository credentials or signing secrets are required by this template.

An unsigned `.bmsdev` is a development artifact, not an installable or signed release. Do not rename it, self-sign it, or bypass verification to activate it. The future community catalog will accept independently hosted source repositories and reviewed, verified releases only. Keep your mod separate from the shop; installation must be explicit.

Before requesting catalog review when submissions open, prepare a real license, public source link, immutable release reference and package hash, permissions and compatibility scope, reproducible build instructions, test evidence, changelog and recovery behavior. Signed packaging and installation depend on the host's trust and review gates.

## Working on the template

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). This is an independent, unofficial project and is not endorsed by Brave Software.
