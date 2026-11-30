"""Exercise an author policy against synthetic SDK row snapshots."""

import unittest

PRIMARY_ONLY = 1
ACTIVE = 2
GROUP_HEADER = 4


def assign_active_group(snapshot):
    """Return the revision and row vector for an eligible active group."""
    if snapshot is None:
        return None
    items = snapshot["model"]["items"]
    active_group = next((group for _, _, flags, group in items if flags & ACTIVE), 0)
    if active_group == 0:
        return None

    members = [
        index for index, (_, _, flags, group) in enumerate(items)
        if group == active_group and not flags & GROUP_HEADER
    ]
    if len(members) < 2 or any(items[index][2] & PRIMARY_ONLY for index in members):
        return None

    rows = [0] * len(items)
    for index in members:
        rows[index] = 1
    return {"revision": snapshot["revision"], "rows": rows}


def snapshot(active_index=2, revision=4):
    items = [
        [80, 80, PRIMARY_ONLY, 0],
        [56, 56, PRIMARY_ONLY | GROUP_HEADER, 1],
        [140, 64, 0, 1],
        [140, 64, 0, 1],
        [56, 56, PRIMARY_ONLY | GROUP_HEADER, 2],
        [140, 64, 0, 2],
        [140, 64, 0, 2],
    ]
    items[active_index][2] |= ACTIVE
    return {
        "revision": revision,
        "model": {"widthPx": 800, "heightPx": 32, "gapPx": 2, "rowGapPx": 4, "items": items},
    }


class StackTabsPolicyTests(unittest.TestCase):
    def test_active_group_members_map_to_row_one(self):
        self.assertEqual(
            assign_active_group(snapshot()),
            {"revision": 4, "rows": [0, 0, 1, 1, 0, 0, 0]},
        )

    def test_switching_active_group_recomputes_assignments(self):
        self.assertEqual(
            assign_active_group(snapshot(active_index=5, revision=5)),
            {"revision": 5, "rows": [0, 0, 0, 0, 0, 1, 1]},
        )

    def test_missing_snapshot_or_ungrouped_selection_leaves_stock(self):
        self.assertIsNone(assign_active_group(None))
        self.assertIsNone(assign_active_group(snapshot(active_index=0)))

    def test_fixed_group_members_leave_stock(self):
        current = snapshot()
        current["model"]["items"][3] = [140, 140, PRIMARY_ONLY, 1]
        self.assertIsNone(assign_active_group(current))
