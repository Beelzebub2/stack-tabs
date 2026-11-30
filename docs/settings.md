# Optional local settings

This template supports optional mod-scoped settings in two formats: scalar v1 for tab layouts, and grouped v2 for tab layouts and file chooser policies. Both are validated by the pinned SDK. Settings are offline preview metadata, not authority to change Brave.

## Scalar v1 (tab layouts)

To try scalar settings:

1. Add `"settings.local"` alongside `"ui.layout.tabs"` in the manifest's capabilities.
2. Add `"settingsSchema": "settings.schema.json"` to the manifest.
3. Create `mod/settings.schema.json`, for example:

```json
{
  "schemaVersion": 1,
  "fields": [
    {"type": "boolean", "id": "compact", "default": true},
    {"type": "integer", "id": "spacing", "min": 0, "max": 8, "default": 2}
  ]
}
```

Each field ID must be unique; integer defaults must be within their bounds. Add steps after `enable` in a mock fixture to exercise local settings:

```json
[
  {"op": "assertSetting", "key": "spacing", "value": 2},
  {"op": "set", "key": "spacing", "value": 6},
  {"op": "assertSetting", "key": "spacing", "value": 6}
]
```

Keep the fixture's disable and stock-layout assertions. Test re-enabling and resetting defaults. In this pinned SDK's mock host, settings are synthetic and discarded on disable. They do **not** dynamically bind to layout dimensions. This is a statement about the mock host, not the newer desktop manager's preview preference store. Do not claim otherwise. Use the authoritative SDK checks to validate cross-file and lifecycle rules.

## Grouped v2 (tab layouts and file chooser policies)

Add `settings.local` to the existing payload capability in the manifest and set `settingsSchema` to `settings.schema.json`. For a file chooser, keep the existing exclusive file-chooser slot. Create `mod/settings.schema.json`:

```json
{
  "schemaVersion": 2,
  "groups": [
    {
      "label": "Appearance",
      "fields": [
        {
          "key": "theme",
          "type": "select",
          "label": "Picker theme",
          "options": ["system", "light", "dark"],
          "default": "system"
        }
      ]
    }
  ]
}
```

Use `bms settings-lint mod/settings.schema.json` and the ordinary template check, SDK test, and pack commands. Grouped forms are validated preview metadata; existing scalar fixture operations must not be assumed to exercise grouped values. The SDK's `bms chooser-policy <bundle>` inspection returns the validated schema and defaults alongside the unchanged policy and digest. It does not return a saved user value or grant native authority. File chooser packages with scalar v1 settings are rejected.

See the [grouped settings reference](https://bravemodworks-docs.rrmtools.uk/reference/grouped-settings/) for control types and bounds.
