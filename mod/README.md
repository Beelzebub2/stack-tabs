# Stack Tabs SDK Reference

This is a small declarative reference package for the offline SDK mock. It requests a 32 px tab height and 2 px tab gap through the exclusive `tab-strip` slot, with `ui.layout.tabs` and the experimental `ui.layout.rows` capability declaration. The mock restores the stock 40 px / 4 px layout when disabled.

The package contains only `manifest.json`, the fixed `layout.json` payload,
this README, and the MIT license. The repository's separate synthetic author
policy test demonstrates row-1 assignment for eligible active-group members,
recomputation after a group switch, and stock behavior when the capability is
disabled or unavailable.

The package is an unsigned, test-only SDK preview. `ui.layout.rows` requests a synthetic row capability and requires explicit support from a live host; stock Brave does not provide that capability, so no Brave build compatibility is claimed. The package does not launch or modify a browser and has no native, injection, launcher, network, or persistent-data behavior.
