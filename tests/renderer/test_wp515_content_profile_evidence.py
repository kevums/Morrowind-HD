from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "content" / "wp515-content-profile-pipeline.json"
AUDIT = ROOT / "reports" / "content" / "wp515-local-goty-content-audit.json"
PROFILE = ROOT / "config" / "content-profile-v1.json"
TOOL = ROOT / "tools" / "ps3_content_tool.py"
ADR = ROOT / "docs" / "adr" / "0057-deterministic-user-owned-content-profile.md"
WORKFLOW = ROOT / ".github" / "workflows" / "no-assets.yml"


class Wp515ContentProfileEvidenceTest(unittest.TestCase):
    def test_wp515_certificate(self) -> None:
        evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        audit = json.loads(AUDIT.read_text(encoding="utf-8"))
        profile = json.loads(PROFILE.read_text(encoding="utf-8"))
        tool = TOOL.read_text(encoding="utf-8")
        adr = ADR.read_text(encoding="utf-8")
        workflow = WORKFLOW.read_text(encoding="utf-8")

        self.assertEqual(evidence["work_package"], "WP-515")
        self.assertEqual(
            hashlib.sha256(TOOL.read_bytes()).hexdigest(),
            evidence["tool"]["sha256"],
        )
        self.assertEqual(
            hashlib.sha256(PROFILE.read_bytes()).hexdigest(),
            evidence["certified_profile"]["sha256"],
        )
        self.assertEqual(
            hashlib.sha256(AUDIT.read_bytes()).hexdigest(),
            evidence["local_goty_audit"]["sha256"],
        )

        expected_mods = [
            "modern_gamepad_ui",
            "patch_for_purists",
            "morrowind_optimization_patch",
            "project_atlas",
            "expansion_delay",
        ]
        self.assertEqual(
            evidence["certified_profile"]["required_mod_components"],
            expected_mods,
        )
        self.assertEqual(audit["missing_required_components"], expected_mods)
        self.assertEqual(audit["unresolved_content_order_components"], expected_mods)
        self.assertFalse(audit["release_ready"])
        self.assertFalse(audit["source_paths_included"])
        self.assertNotIn("F:\\DEV", AUDIT.read_text(encoding="utf-8"))
        self.assertTrue(
            all(
                component["distribution"] == "user_supplied_only"
                for component in profile["components"]
            )
        )
        self.assertEqual(
            [
                component["content_mode"]
                for component in profile["components"]
                if component["id"] in expected_mods
            ],
            ["review_required"] * 5,
        )

        goty = audit["components"][0]
        self.assertEqual(goty["id"], "goty")
        self.assertEqual(goty["files"], 7212)
        self.assertEqual(goty["bytes"], 967009633)
        self.assertEqual(len(goty["required_goty_files"]), 6)
        self.assertEqual(
            {item["path"] for item in goty["required_goty_files"]},
            {
                "Morrowind.esm",
                "Morrowind.bsa",
                "Tribunal.esm",
                "Tribunal.bsa",
                "Bloodmoon.esm",
                "Bloodmoon.bsa",
            },
        )
        self.assertEqual(
            goty["tree_sha256"], evidence["local_goty_audit"]["tree_sha256"]
        )

        lock = evidence["lock_contract"]
        stage = evidence["stage_contract"]
        verify = evidence["verify_contract"]
        self.assertTrue(all(lock.values()))
        self.assertTrue(stage["copy_hash_verified"])
        self.assertTrue(stage["atomic_final_rename"])
        self.assertFalse(stage["existing_destination_replaced"])
        self.assertTrue(all(verify.values()))
        verification = evidence["verification"]
        self.assertEqual(verification["content_pipeline_tests_passed"], 11)
        self.assertEqual(verification["renderer_evidence_tests_passed"], 106)
        for key, value in verification.items():
            if key.endswith("_passed") and not key.endswith("tests_passed"):
                self.assertTrue(value)
        self.assertTrue(verification["destination_absent_after_refusal"])
        for token in (
            "component_tree_sha256",
            "changed after lock",
            "lock is incomplete",
            "uuid.uuid4",
            "shutil.copyfile",
            "os.replace",
            "unmanifested or missing file",
            "symbolic link",
        ):
            self.assertIn(token, tool)

        boundary = evidence["evidence_boundary"]
        self.assertTrue(boundary["host_pipeline_implemented"])
        self.assertTrue(boundary["synthetic_complete_profile_staged_and_verified"])
        self.assertTrue(boundary["real_goty_source_audited"])
        for key in (
            "real_required_mod_sources_audited",
            "real_complete_content_lock",
            "real_complete_content_stage",
            "content_transferred_to_ps3",
            "openmw_loaded_goty_content_on_ps3",
            "expansion_smoke_suite_passed",
            "required_mod_profile_runtime_tested",
            "tamriel_rebuilt_profile_runtime_tested",
            "bethesda_or_mod_payloads_tracked",
        ):
            self.assertFalse(boundary[key])
        self.assertIn("release_ready=false", adr)
        self.assertIn("tests/content", workflow)


if __name__ == "__main__":
    unittest.main()
