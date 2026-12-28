from __future__ import annotations

import collections
import hashlib
import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/runtime/wp974-terrain-blend-rejection-census-rpcs3-0002"
KNOWN_HASH = "a7ac1be9a3c29bd93c0adb61c644bbc062f09b348e9b51810f511013c738b6e8"
FOLLOW_ON_HASH = "8caace95e5f68298bbaab6a888ac227d238a663164bc0f3f07d937fb652932b7"


def records(text: str, marker: str) -> list[dict[str, str]]:
    result = []
    for line in text.splitlines():
        if line.startswith(marker + " "):
            result.append(dict(re.findall(r"([a-z0-9_]+)=([^\s]+)", line)))
    return result


class Wp974TerrainBlendRejectionCensusTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bridge_source = (
            ROOT / "platform/ps3/osg/OsgRenderLeafBridge.cpp"
        ).read_text(encoding="utf-8")
        cls.resource_source = (
            ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT
            / "tools/stage_owned_goty_terrain_blend_rejection_census_rpcs3_wp974.py"
        ).read_text(encoding="utf-8")
        cls.verifier = (
            ROOT
            / "tools/verify_owned_goty_terrain_blend_rejection_census_rpcs3_wp974.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/"
                "wp974-owned-goty-terrain-blend-rejection-census-rpcs3-v3/"
                "result.json"
            ).read_text(encoding="utf-8")
        )
        cls.trace_path = EVIDENCE / "terrain-blend-rejection-census.txt"
        cls.trace = cls.trace_path.read_text(encoding="utf-8")
        cls.bridge = records(
            cls.trace, "OPENMW_PS3_WP974_TERRAIN_BLEND_BRIDGE_REJECTION"
        )
        cls.program = records(
            cls.trace, "OPENMW_PS3_WP974_TERRAIN_BLEND_PROGRAM_REJECTION"
        )
        cls.formal = json.loads(
            (
                EVIDENCE / "terrain-blend-rejection-census-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp974-terrain-blend-rejection-census.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp974-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.adr = (
            ROOT / "docs/adr/0153-bound-terrain-blend-rejection-census.md"
        ).read_text(encoding="utf-8")

    def test_release_disabled_observation_does_not_change_rejection(self) -> None:
        for token in (
            "wp974-terrain-blend-rejection-census.enabled",
            "Wp974MaximumUniqueBridgeRejections = 64",
            "DiagnosticProgramCache",
            "ShaderSourceMode::CapturedCompatibility",
            "traceStarted ? \"ab\" : \"wb\"",
            "return rejectLeaf(RejectReason::BlendingEnabled, leaf, bin)",
        ):
            self.assertIn(token, self.bridge_source)
        for token in (
            "Wp974MaximumUniqueProgramRejections = 64",
            "traceWp974TerrainBlendProgramRejection(draw, mapping)",
            "submitted=0",
        ):
            self.assertIn(token, self.resource_source)

    def test_semantic_key_excludes_changing_traversal_number(self) -> None:
        bridge_key = re.search(
            r"struct Wp974BridgeRejectionKey\s*\{(?P<body>.*?)\};",
            self.bridge_source,
            re.DOTALL,
        )
        program_key = re.search(
            r"struct Wp974ProgramRejectionKey\s*\{(?P<body>.*?)\};",
            self.resource_source,
            re.DOTALL,
        )
        self.assertIsNotNone(bridge_key)
        self.assertIsNotNone(program_key)
        for match in (bridge_key, program_key):
            self.assertIn("mesh", match.group("body"))
            self.assertIn("baseTexture", match.group("body"))
            self.assertIn("blendTexture", match.group("body"))
            self.assertIn("programSha256", match.group("body"))
            self.assertNotIn("traversal", match.group("body"))

    def test_stage_is_hash_pinned_owner_only_and_not_wp973_guard(self) -> None:
        for token in (
            "wp974-terrain-blend-rejection-census-nativepack-v3/EBOOT.BIN",
            "9824bcf39cebffb06e6af148f1c0b15d2e445eb59acc9f8853e8338b4134f69d",
            "a00a8eabcd666933874f204013a62b615debdbb14cf3538f348dada5bc1b17ac",
            "native_submission_enabled=True",
        ):
            self.assertIn(token, self.stager)
        self.assertEqual(self.stage["work_package"], "WP-974")
        self.assertTrue(self.stage["owner_content_linked_not_copied"])
        self.assertTrue(self.stage["payload_manifest_excludes_game_content"])
        self.assertFalse(self.stage["physical_ps3_evidence"])
        sentinels = set(self.stage["enabled_sentinels"])
        self.assertIn("wp970-terrain-blend-native.enabled", sentinels)
        self.assertIn("wp974-terrain-blend-rejection-census.enabled", sentinels)
        self.assertNotIn(
            "wp973-unmatched-orthographic-worldlit-guard.enabled", sentinels
        )
        self.assertIn("'WP-974'", self.runner)

    def test_exact_bounded_rejection_counts_and_ordinals(self) -> None:
        self.assertEqual(len(self.bridge), 17)
        self.assertEqual(len(self.program), 1)
        self.assertEqual(
            [int(record["ordinal"]) for record in self.bridge], list(range(1, 18))
        )
        self.assertEqual([record["ordinal"] for record in self.program], ["1"])
        self.assertTrue(
            all(record["submitted"] == "0" for record in self.bridge + self.program)
        )

    def test_census_proves_exact_hash_distribution_and_common_state(self) -> None:
        self.assertEqual(
            collections.Counter(record["program_sha256"] for record in self.bridge),
            collections.Counter({FOLLOW_ON_HASH: 15, KNOWN_HASH: 2}),
        )
        self.assertEqual(self.program[0]["program_sha256"], FOLLOW_ON_HASH)
        for record in self.bridge + self.program:
            self.assertEqual(record["active_units"], "0x3")
            self.assertEqual(record["texture0_role"], "diffuse")
            self.assertEqual(record["texture0_width"], "256")
            self.assertEqual(record["texture0_height"], "256")
            self.assertEqual(record["texture1_role"], "blend_map")
            self.assertEqual(record["texture1_width"], "10")
            self.assertEqual(record["texture1_height"], "10")
            self.assertEqual(record["material_present"], "1")
            self.assertEqual(record["depth_test"], "1")
            self.assertEqual(record["depth_write"], "1")
            self.assertEqual(len(record["texture0_matrix"].split(",")), 16)
            self.assertEqual(len(record["texture1_matrix"].split(",")), 16)

    def test_formal_verifier_and_artifact_hashes_pass(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertTrue(all(self.formal["checks"].values()))
        self.assertEqual(self.formal["accepted_terrain_base_submissions"], 16)
        self.assertEqual(self.formal["accepted_terrain_blend_submissions"], 15)
        self.assertEqual(
            hashlib.sha256(self.trace_path.read_bytes()).hexdigest(),
            "e9db95cc0c4d4191a569f50a1148f94c7e955b2b1fedf1ef19daab5215803ca5",
        )
        self.assertIn("inspect_linked_elf", self.verifier)
        self.assertEqual(self.formal["linked_elf_imports"]["osabi"], 0x66)
        self.assertEqual(self.formal["linked_elf_imports"]["import_count_total"], 640)

    def test_report_audit_and_adr_select_only_the_unknown_mapper_hash(self) -> None:
        selected = self.report["selected_follow_on"]
        self.assertEqual(selected["work_package"], "WP-975")
        self.assertEqual(selected["program_sha256"], FOLLOW_ON_HASH)
        self.assertEqual(selected["observed_records"], 16)
        self.assertEqual(selected["bridge_rejected_records"], 15)
        self.assertEqual(selected["finite_mapper_rejected_records"], 1)
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-975")
        self.assertIn(FOLLOW_ON_HASH, self.audit["next_work"]["first_gate"])
        self.assertIn(FOLLOW_ON_HASH, self.adr)

    def test_physical_and_correct_rendering_boundaries_remain_open(self) -> None:
        self.assertFalse(self.report["rpcs3"]["correct_exterior_rendering_claimed"])
        hardware = self.report["hardware_boundary"]
        self.assertEqual(
            hardware["single_player_physical_start_to_visible_world"],
            "pending_wp955_v1.84",
        )
        self.assertEqual(
            hardware["tes3mp_physical_start_to_visible_world"],
            "open_not_tested",
        )
        self.assertTrue(hardware["shared_engine_infrastructure"])
        self.assertTrue(hardware["tes3mp_extra_session_network_layer"])
        self.assertFalse(hardware["wp974_hardware_package_created"])
        self.assertFalse(hardware["wp974_hardware_test_requested"])
        self.assertFalse(self.formal["physical_ps3_evidence"])
        self.assertIn("RPCS3", self.adr)


if __name__ == "__main__":
    unittest.main()
