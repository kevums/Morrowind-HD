from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
HEADER = ROOT / "platform" / "ps3" / "renderer" / "GameShellBootstrap.hpp"
SOURCE = ROOT / "platform" / "ps3" / "renderer" / "GameShellBootstrap.cpp"
EVIDENCE = ROOT / "reports" / "dependencies" / "wp625-physical-handoff-trace.json"
REPORT = ROOT / "reports" / "dependencies" / "wp625-physical-handoff-trace.md"
PROCEDURE = ROOT / "docs" / "wp625-hardware-handoff-stage-check.md"
PHYSICAL_RESULT = (
    ROOT
    / "reports"
    / "runtime"
    / "wp620-physical-console-content-backed-handoff-20260820"
    / "result.json"
)


class Wp625PhysicalHandoffTraceTest(unittest.TestCase):
    def test_checkpoint_contract_and_content_backed_input(self) -> None:
        header = HEADER.read_text(encoding="utf-8")
        source = SOURCE.read_text(encoding="utf-8")
        evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        report = REPORT.read_text(encoding="utf-8")
        procedure = PROCEDURE.read_text(encoding="utf-8")
        physical = json.loads(PHYSICAL_RESULT.read_text(encoding="utf-8"))

        self.assertEqual(evidence["work_package"], "WP-625")
        self.assertEqual(evidence["trace"]["schema_version"], 1)
        self.assertEqual(
            evidence["trace"]["guest_path"],
            "/dev_hdd0/tmp/openmw_ps3_wp625_handoff_trace.txt",
        )
        stages = evidence["trace"]["stages"]
        self.assertEqual([stage["sequence"] for stage in stages], list(range(1, 33)))
        self.assertEqual(stages[0]["name"], "legacy_sink_clear_begin")
        self.assertEqual(stages[-1]["name"], "begin_return")

        enum_tokens = [
            f'{"".join(part.title() for part in stage["name"].split("_"))} = {stage["sequence"]}'
            for stage in stages
        ]
        for token in enum_tokens:
            self.assertIn(token, header)

        for token in (
            'HandoffTracePath',
            'append(HandoffTracePath)',
            'append(StartupTracePath)',
            'dedicated=%u startup_mirror=%u',
            'OPENMW_PS3_HANDOFF_STAGE schema=1 sequence=%u value=%u',
            'HandoffStage::NativeRuntimeBegin',
            'HandoffStage::ContextAdoptBegin',
            'HandoffStage::FilterConfigureBegin',
            'HandoffStage::DeviceInitializeBegin',
            'HandoffStage::SinkInstallBegin',
            'HandoffStage::FrameBindingBegin',
            'HandoffStage::FrameSurfaceBegin',
            'HandoffStage::EntryMarkerBegin',
            'HandoffStage::CleanupBegin',
            'HandoffStage::BeginReturn',
        ):
            self.assertIn(token, source)

        ordered_tokens = [
            'HandoffStage::LegacySinkClearBegin',
            'Renderer::installLegacyGlCommandSink(nullptr)',
            'HandoffStage::LegacySinkClearComplete',
            'HandoffStage::BoundaryResetBegin',
            'Renderer::resetLegacyGlBoundary()',
            'HandoffStage::BoundaryResetComplete',
            'HandoffStage::NativeRuntimeBegin',
            'NativeRsxRuntime& runtime = nativeRsxRuntime()',
            'HandoffStage::NativeRuntimeComplete',
            'HandoffStage::ContextAdoptBegin',
            'runtime.device.adoptRsxContext(preGame.rsxContext)',
            'HandoffStage::ContextAdoptComplete',
            'HandoffStage::DeviceInitializeBegin',
            'runtime.device.initialize()',
            'HandoffStage::DeviceInitializeComplete',
            'HandoffStage::SinkInstallBegin',
            'runtime.sink.install()',
            'HandoffStage::SinkInstallComplete',
        ]
        positions = [source.index(token) for token in ordered_tokens]
        self.assertEqual(positions, sorted(positions))

        self.assertTrue(physical["provided_evidence"]["owner_config"]["matches_wp620_retained_config"])
        self.assertTrue(physical["latest_launch"]["renderer_handoff_entered"])
        self.assertTrue(physical["latest_launch"]["returned_to_xmb"])
        self.assertTrue(physical["classification"]["prior_no_content_ambiguity_removed"])
        self.assertFalse(physical["classification"]["specific_failing_operation_identified"])

        build = evidence["production_v117_diagnostic"]
        self.assertFalse(build["contains_proprietary_content"])
        self.assertEqual(build["debug_elf"]["got_bytes"], 51520)
        self.assertEqual(build["debug_elf"]["single_toc_margin_bytes"], 14016)
        self.assertEqual(build["payload_files"], 353)
        self.assertTrue(build["raw_package_verified"])
        self.assertIn("before the risky call", report)
        self.assertIn("| 7 | native RSX runtime construction begins |", procedure)
        self.assertIn("Do not reinstall WP-620", procedure)


if __name__ == "__main__":
    unittest.main()
