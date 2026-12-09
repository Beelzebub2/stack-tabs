# Stack Tabs SDK Reference

This unsigned developer package declares a compact tab-strip layout and
a version 1 row policy. The first matching rule moves eligible members of
the active group to row one when at least two members are visible. Headers,
fixed items and unmatched tabs stay on row zero.

The package also declares `ui.tab-groups` for drag-to-stack, group member
movement, collapse, last-active selection, header appearance, and a
`settings.local` setting (`maxStackedTabs`, 2–512, default 512) that caps how
many tabs can be grouped into one stack. Both policies live in `layout.json`
and `settings.schema.json`. A compatible host grants capabilities separately.
This package currently has offline and synthetic test evidence.
