from __future__ import annotations

import hashlib
import json
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "platform" / "ps3" / "renderer" / "GameShellBootstrap.cpp"
ANALYZER = ROOT / "tools" / "analyze_wp625_handoff_trace.py"
PACKAGER = ROOT / "scripts" / "package-openmw-runtime-wp550.sh"
PARAM = ROOT / "config" / "param-openmw-wp660-handoff.xml"
EVIDENCE = (
    ROOT
    / "reports"
    / "dependencies"
    / "wp660-self-identifying-dual-channel-handoff.json"
)
REPORT = (
    ROOT
    / "reports"
    / "dependencies"
    / "wp660-self-identifying-dual-channel-handoff.md"
)
PROCEDURE = ROOT / "docs" / "wp660-hardware-dual-trace-check.md"
ADR = ROOT / "docs" / "adr" / "0070-self-identifying-dual-channel-handoff-trace.md"


class Wp660DualChannelHandoffEvidenceTest(unittest.TestCase):
    def test_trace_is_durable_through_either_channel(self) -> None:
        source = SOURCE.read_text(encoding="utf-8")
        for token in (
            "const bool dedicatedWritten = append(HandoffTracePath);",
            "const bool startupMirrorWritten = append(StartupTracePath);",
            "return dedicatedWritten || startupMirrorWritten;",
            "dedicated=%u startup_mirror=%u",
            'std::fopen(path, "ab")',
            "std::fclose(file) == 0",
        ):
            self.assertIn(token, source)
        self.assertLess(
            source.index("const bool dedicatedWritten"),
            source.index("const bool startupMirrorWritten"),
        )

    def test_mixed_wp530_trace_is_supported_without_weakening_validation(self) -> None:
        analyzer = ANALYZER.read_text(encoding="utf-8")
        self.assertIn("STARTUP_TRACE_RE", analyzer)
        self.assertIn("1 <= startup_sequence <= 6", analyzer)
        self.assertIn('"companion_startup_record_count"', analyzer)
        self.assertIn("malformed_lines.append", analyzer)

    def test_package_has_explicit_nonambiguous_identity(self) -> None:
        param = PARAM.read_text(encoding="utf-8")
        packager = PACKAGER.read_text(encoding="utf-8")
        for token in (
            '<value name="APP_VER" type="string">01.18</value>',
            '<value name="TITLE" type="string">OpenMW PS3 WP660 Handoff Trace</value>',
            '<value name="TITLE_ID" type="string">OMWP00010</value>',
            '<value name="VERSION" type="string">01.18</value>',
        ):
            self.assertIn(token, param)
        self.assertIn("OPENMW_PS3_PARAM_TEMPLATE", packager)
        self.assertIn("OPENMW_PS3_PACKAGE_TITLE", packager)
        self.assertIn('[[ -n "${package_title}" ]]', packager)

    def test_certificate_and_hardware_boundary_agree(self) -> None:
        evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        report = REPORT.read_text(encoding="utf-8")
        procedure = PROCEDURE.read_text(encoding="utf-8")
        adr = ADR.read_text(encoding="utf-8")

        self.assertEqual(evidence["work_package"], "WP-660")
        self.assertFalse(evidence["physical_input"]["wp625_dedicated_trace_present"])
        self.assertEqual(evidence["trace"]["checkpoint_count"], 32)
        self.assertEqual(
            evidence["trace"]["success_condition"],
            "dedicated_or_startup_mirror_written",
        )
        identity = evidence["package_identity"]
        self.assertEqual(identity["xmb_title"], "OpenMW PS3 WP660 Handoff Trace")
        self.assertEqual(identity["app_ver"], "01.18")
        snapshot = evidence["source_snapshot_commit"]
        for certificate in evidence["source_identity"].values():
            source = subprocess.check_output(
                ["git", "show", f"{snapshot}:{certificate['path']}"],
                cwd=ROOT,
            )
            self.assertEqual(len(source), certificate["bytes"])
            self.assertEqual(
                hashlib.sha256(source).hexdigest(), certificate["sha256"]
            )
        build = evidence["production_v118_diagnostic"]
        self.assertEqual(build["payload_files"], 353)
        self.assertTrue(build["raw_package_verified"])
        self.assertTrue(build["raw_package_inventory"]["userdata_absent"])
        self.assertIn("does not claim", report)
        self.assertIn("Do not reinstall WP-620", procedure)
        self.assertIn("must read exactly", procedure)
        self.assertIn("already-proven WP-530 startup trace", adr)


if __name__ == "__main__":
    unittest.main()
