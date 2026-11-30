# Stack Tabs SDK Reference

This unsigned developer package declares a compact tab-strip layout and
a version 1 row policy. The first matching rule moves eligible members of
the active group to row one when at least two members are visible. Headers,
fixed items and unmatched tabs stay on row zero.

Both `ui.layout.tabs` and `ui.layout.rows` are declared; host grants and
native compatibility are separate. The policy is included in `layout.json`,
not executable mod code. It can be tested with a synthetic broker target.
No tested Brave build, native activation or signed installation is claimed.
