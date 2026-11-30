# Mod listing contract v1

This repository keeps `listing.json` at its root, separate from the declarative
manifest under `mod/`. Listing metadata describes the author-facing preview;
it does not grant permissions, establish publisher verification, or claim
browser compatibility.

The `compatibility.testedBraveBuilds` array is intentionally empty. This
reference has only been exercised against the offline SDK mock. Its
`ui.layout.rows` declaration requests an experimental synthetic capability;
an actual host must explicitly support that capability, and stock Brave does
not. The bundle is unsigned and test-only.

Keep repository-relative documentation and changelog paths in the listing.
Do not put listing metadata or presentation assets inside `mod/`; the package
directory is restricted to the manifest, fixed declarative payload, and the
optional in-package README and license accepted by the SDK.
