# Changelog

## Unreleased

- Add `maxStackedTabs` grouped local setting (`settings.local`, `mod/settings.schema.json`, 2–512 tabs per stack, default 512) bound to `tabGroupPolicy.maxMembersSetting` in package version `0.1.2`.

- Use GitHub repository ID `github.repository.r1477317975` in package version
  `0.1.1`; existing `0.1.0` bundles retain their old identity and are not
  automatically upgraded or granted permissions under the new ID.

- Keep peer tabs stationary during drag and animate member reorder on release.

- Declare the SDK tab group policy for grouping, drag, collapse, and appearance.

- Package the active-group row selection as a validated SDK row policy instead of test-only behavior.
- Exercise the exact unsigned package through the broker development fixture; live browser qualification remains pending.

- Added a declarative Stack Tabs reference with exclusive `tab-strip` layout, `ui.layout.tabs`, and experimental `ui.layout.rows` capability metadata.
- Documented that the row declaration is synthetic/offline-only and requires a live host capability unavailable in stock Brave.
- Retained the pinned SDK 0.1 schemas, mock lifecycle fixture, structural checks, and unsigned preview workflow from the official template.
