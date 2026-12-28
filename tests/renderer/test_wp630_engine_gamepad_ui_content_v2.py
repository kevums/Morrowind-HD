from __future__ import annotations

import hashlib
import json
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
UPSTREAM = ROOT / "upstream" / "openmw"
OVERLAY = ROOT / "overlays" / "openmw-0.51.0" / "wp630-ps3-controller-menus-default.patch"
PROFILE = ROOT / "config" / "content-profile-v2.json"
CATALOG = ROOT / "config" / "content-source-catalog-v2.json"
AUDIT = ROOT / "reports" / "content" / "wp630-local-goty-content-audit-v2.json"
EVIDENCE = ROOT / "reports" / "content" / "wp630-engine-gamepad-ui-and-content-v2.json"
REPORT = ROOT / "reports" / "content" / "wp630-engine-gamepad-ui-and-content-v2.md"
ADR = ROOT / "docs" / "adr" / "0061-engine-gamepad-ui-and-four-layer-content-profile.md"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Wp630EngineGamepadUiContentV2Test(unittest.TestCase):
    def test_engine_ui_and_external_content_boundary(self) -> None:
        profile = json.loads(PROFILE.read_text(encoding="utf-8"))
        catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
        audit = json.loads(AUDIT.read_text(encoding="utf-8"))
        evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        report = REPORT.read_text(encoding="utf-8")
        adr = ADR.read_text(encoding="utf-8")
        defaults = (UPSTREAM / "files" / "settings-default.cfg").read_text(encoding="utf-8")
        gui_header = (UPSTREAM / "components/settings/categories/gui.hpp").read_text(encoding="utf-8")
        controller = (UPSTREAM / "apps/openmw/mwinput/controllermanager.cpp").read_text(encoding="utf-8")
        lua = (UPSTREAM / "files/data/scripts/omw/input/gamepadcontrols.lua").read_text(encoding="utf-8")

        self.assertEqual(evidence["work_package"], "WP-630")
        self.assertEqual(sha256(OVERLAY), evidence["engine_gamepad_ui"]["overlay"]["sha256"])
        self.assertEqual(sha256(PROFILE), evidence["content_profile_v2"]["sha256"])
        self.assertEqual(sha256(CATALOG), evidence["source_catalog"]["sha256"])
        self.assertEqual(sha256(AUDIT), evidence["local_content_audit_v2"]["sha256"])

        self.assertIn("controller menus = false", defaults)
        self.assertIn("controller menus = true", OVERLAY.read_text(encoding="utf-8"))
        self.assertIn('mControllerMenus', gui_header)
        self.assertIn('gamepadToGuiControl', controller)
        self.assertIn('GamepadControls', lua)
        subprocess.run(
            ["git", "-C", str(UPSTREAM), "apply", "--cached", "--check", str(OVERLAY)],
            check=True,
            capture_output=True,
            text=True,
        )

        external = [component["id"] for component in profile["components"] if component["kind"] == "mod"]
        expected = [
            "patch_for_purists",
            "morrowind_optimization_patch",
            "project_atlas",
            "expansion_delay",
        ]
        self.assertEqual(profile["profile_id"], "openmw-ps3-certified-content-v2")
        self.assertEqual(external, expected)
        self.assertNotIn("modern_gamepad_ui", external)
        self.assertTrue(all(
            component["distribution"] == "user_supplied_only"
            for component in profile["components"]
        ))
        self.assertEqual(audit["missing_required_components"], expected)
        self.assertEqual(audit["unresolved_content_order_components"], expected)
        self.assertFalse(audit["release_ready"])
        self.assertFalse(audit["source_paths_included"])
        self.assertNotIn("F:/DEV", AUDIT.read_text(encoding="utf-8"))
        self.assertEqual(audit["components"][0]["tree_sha256"],
            "50ad65b9755edbfe46a7a1fa5c811b22f3aa08f3312601105a639636ffcbcd6a")

        candidates = {item["id"]: item["candidate_version"] for item in catalog["external_components"]}
        self.assertEqual(candidates, {
            "patch_for_purists": "5.0.6",
            "morrowind_optimization_patch": "1.18.0",
            "project_atlas": "0.7.5",
            "expansion_delay": "1.3",
        })
        self.assertFalse(catalog["policy"]["download_automation_allowed"])
        self.assertIn("not present in v1.17 diagnostic", evidence["engine_gamepad_ui"]["shipping_boundary"])
        self.assertIn("four missing external sources", report)
        self.assertIn("supersedes ADR 0057", adr)


if __name__ == "__main__":
    unittest.main()
