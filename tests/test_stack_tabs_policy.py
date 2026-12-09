"""Test the actual packaged policy against the broker's synthetic native target."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PRIMARY_ONLY = 1
ACTIVE = 2
GROUP_HEADER = 4


def model(active_index=2, width=800):
    items = [
        [80, 80, PRIMARY_ONLY, 0],
        [56, 56, PRIMARY_ONLY | GROUP_HEADER, 1],
        [140, 64, 0, 1], [140, 64, 0, 1],
        [56, 56, PRIMARY_ONLY | GROUP_HEADER, 2],
        [140, 64, 0, 2], [140, 64, 0, 2],
    ]
    items[active_index][2] |= ACTIVE
    return {"widthPx": width, "heightPx": 32, "gapPx": 2, "rowGapPx": 4, "items": items}


class StackTabsPolicyTests(unittest.TestCase):
    def test_package_declares_the_active_group_policy(self):
        layout = json.loads((ROOT / "mod/layout.json").read_text(encoding="utf-8"))
        self.assertEqual(layout["rowPolicy"], {
            "version": 1, "rules": [{"group": "activeGroup", "minMembers": 2, "row": 1}],
        })
        manifest = json.loads((ROOT / "mod/manifest.json").read_text(encoding="utf-8"))
        self.assertIn("ui.layout.rows", manifest["capabilities"])
        self.assertIn("ui.tab-groups", manifest["capabilities"])
        self.assertIn("settings.local", manifest["capabilities"])
        self.assertEqual(manifest["settingsSchema"], "settings.schema.json")
        self.assertEqual(layout["tabGroupPolicy"], {
            "version": 1,
            "drag": {"dwellMs": 250, "reorderMembers": True, "unstackToPrimary": True,
                     "dissolveUnnamedSingleton": True, "holdOtherTabs": True,
                     "animateMemberReorder": True},
            "collapseInactive": True, "restoreLastActive": True, "ungroup": True,
            "appearance": {"memberCount": True, "representative": True},
            "maxMembersSetting": "maxStackedTabs",
        })
        settings = json.loads((ROOT / "mod/settings.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(settings["schemaVersion"], 2)
        field = settings["groups"][0]["fields"][0]
        self.assertEqual(field["key"], "maxStackedTabs")
        self.assertEqual((field["type"], field["min"], field["max"], field["default"]),
                         ("number", 2, 512, 512))

    @unittest.skipUnless(os.environ.get("BMS_SDK") and os.environ.get("BMS_ROW_FIXTURE"),
                         "requires trusted pinned SDK and broker development fixture")
    def test_exact_unsigned_package_responds_to_group_switches_and_restores_stock(self):
        fixed = model()
        fixed["items"][3] = [140, 140, PRIMARY_ONLY, 1]
        with tempfile.TemporaryDirectory() as temp:
            bundle = Path(temp) / "rows.bmsdev"
            subprocess.run([os.environ["BMS_SDK"], "pack", str(ROOT / "mod"), str(bundle)],
                           check=True, capture_output=True)
            subprocess.run([os.environ["BMS_SDK"], "verify", str(bundle)],
                           check=True, capture_output=True)
            result = subprocess.run([os.environ["BMS_ROW_FIXTURE"], str(bundle)],
                                    input=json.dumps([model(), model(5), model(0), model(width=120),
                                                      fixed, model(2)]),
                                    text=True, capture_output=True, check=True, timeout=10)
            evidence = json.loads(result.stdout)
        self.assertEqual([item["rows"] for item in evidence["results"]],
                         [[0, 0, 1, 1, 0, 0, 0], [0, 0, 0, 0, 0, 1, 1],
                          None, None, None, [0, 0, 1, 1, 0, 0, 0]])
        self.assertTrue(evidence["restored"])
