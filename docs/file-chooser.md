# Author a host-owned file chooser policy

The pinned SDK accepts a declarative file chooser policy for offline mock
testing and unsigned developer previews. It is not a native mod, a guest
runtime capability, a signed catalog entry, or a grant of file/clipboard access.

To convert the starter, replace mod/layout.json with mod/file-chooser.json:

```json
{
  "schemaVersion": 1,
  "showRecentDownloads": true,
  "offerClipboardImages": true,
  "offerCopiedFiles": true,
  "maxRecentSuggestions": 24
}
```

In mod/manifest.json use entry kind declarative, entry path file-chooser.json,
capabilities ["ui.file-chooser"], and the single exclusive file-chooser slot.
Optional [grouped v2 settings](settings.md) are accepted with the additional `settings.local` capability and the fixed settings schema file. Scalar v1 chooser settings, native executables, DLLs, custom paths and mixed layout payloads are rejected. Settings describe preview values and do not expand the policy's authority. Change the mod identity, description, license, listing,
and changelog to match the actual policy. Leave testedBraveBuilds empty:
native compatibility has not been established.

Replace the layout fixture with an enable/disable fixture that asserts
assertFileChooser enabled true while active and false after disabling.
For example:

```json
{
  "schemaVersion": 1,
  "steps": [
    {"op": "assertFileChooser", "enabled": false},
    {"op": "enable"},
    {"op": "assertFileChooser", "enabled": true},
    {"op": "disable"},
    {"op": "assertFileChooser", "enabled": false}
  ]
}
```

Run the ordinary check, SDK test and pack commands. The result is an unsigned
BMSDEV02 bundle with metadata, distinct from the BMSDEV01 layout format.
Submission checks deliberately reject this type until the signed catalog and
first-party adapter are approved. The trusted host, not the mod, must perform
profile-scoped suggestions, explicit clipboard requests, selection validation,
native completion/cancellation, and stock fallback. Private windows and
unsupported chooser types must remain stock. Do not ship a picker executable
as a mod payload or advertise a synthetic test as native compatibility.
