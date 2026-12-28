import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openscenegraph-3.6.5/wp1267-ps3-fused-dds-payload-read.patch").read_text(
    encoding="utf-8"
)
PRODUCTION_PATCH = (
    ROOT / "overlays/openscenegraph-3.6.5/wp1267-ps3-fused-dds-payload-read-production.patch"
).read_text(encoding="utf-8")
BASE_BUILD = (ROOT / "scripts/build-openmw-dds-read-phase-timing-wp1262.sh").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-fused-dds-payload-read-wp1267.sh").read_text(encoding="utf-8")
BASE_PACKAGE = (
    ROOT / "scripts/package-openmw-nif-parse-phase-timing-nativepack-wp1256.sh"
).read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-fused-dds-payload-read-nativepack-wp1267.sh").read_text(
    encoding="utf-8"
)
STAGE = (ROOT / "scripts/stage-fused-dds-payload-read-rpcs3-wp1267.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-fused-dds-payload-read-rpcs3-wp1267.ps1").read_text(encoding="utf-8")


class Wp1267FusedDdsPayloadReadTests(unittest.TestCase):
    def test_ps3_fuses_base_and_mip_payload(self):
        for text in (PATCH, PRODUCTION_PATCH):
            self.assertIn("requestedPayloadBytes = sizeWithMipmaps", text)
            self.assertIn("_istream.read((char*)imageData, requestedPayloadBytes)", text)
            self.assertIn("receivedPayloadBytes = _istream.gcount()", text)
            self.assertIn("#if defined(__PSL1GHT__)", text)
            self.assertIn("#else", text)

    def test_partial_mipmap_and_base_failure_contracts_are_preserved(self):
        for text in (PATCH, PRODUCTION_PATCH):
            self.assertIn("receivedPayloadBytes < static_cast<std::streamsize>(size)", text)
            self.assertIn("delete [] imageData", text)
            self.assertIn("receivedPayloadBytes < static_cast<std::streamsize>(requestedPayloadBytes)", text)
            self.assertIn("sizeWithMipmaps = size", text)
            self.assertIn("mipmap_offsets.resize(0)", text)
        self.assertNotIn("OPENMW_PS3_WP1267_FUSED_DDS_PAYLOAD", PRODUCTION_PATCH)

    def test_osg_extra_layer_and_marker_are_verified(self):
        self.assertIn("OPENMW_PS3_WP1262_OSG_EXTRA_PATCH", BASE_BUILD)
        self.assertIn("OPENMW_PS3_WP1262_OSG_EXTRA_MARKER", BASE_BUILD)
        self.assertIn("apply --check --recount", BASE_BUILD)
        self.assertIn("wp1267-ps3-fused-dds-payload-read.patch", BUILD)
        self.assertIn("OPENMW_PS3_WP1267_FUSED_DDS_PAYLOAD schema=1", BUILD)
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA9_MARKER", BASE_PACKAGE)
        self.assertIn("OPENMW_PS3_WP1267_FUSED_DDS_PAYLOAD schema=1", PACKAGE)

    def test_runner_requires_exact_payload_and_archive_shape(self):
        self.assertIn("$fusedMatches.Count -eq 42", RUN)
        self.assertIn("$fusedRequested -eq 928800", RUN)
        self.assertIn("$fusedReturned -eq 928800", RUN)
        self.assertIn("$fusedPairs.Add", RUN)
        self.assertIn("$comparisonStreamLimit = 177", RUN)
        self.assertIn("same_177_stream_identity_passed", RUN)
        self.assertIn("$candidatePrefix.calls -eq 199", RUN)
        self.assertIn("$candidatePrefix.bytes -eq $comparisonBytes", RUN)
        self.assertIn("[switch] $AnalyzeExisting", RUN)

    def test_stage_and_runner_make_no_hardware_or_visual_claim(self):
        for text in (STAGE, RUN):
            self.assertIn("hardware_package_created = $false", text)
            self.assertIn("physical_ps3_evidence = $false", text)
            self.assertIn("candidate_set_changed = $false", text)
            self.assertIn("visual_policy_changed = $false", text)

    def test_report_records_decision_when_present(self):
        report_path = ROOT / "reports/renderer/wp1267-fused-dds-payload-read.json"
        if not report_path.exists():
            self.skipTest("WP1267 report is written after replicated RPCS3 evidence")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(report["work_package"], "WP-1267-FUSED-DDS-PAYLOAD-READ")
        self.assertIn(report["decision"], {"accepted", "rejected"})
        self.assertFalse(report["hardware_package_created"])
        self.assertFalse(report["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
