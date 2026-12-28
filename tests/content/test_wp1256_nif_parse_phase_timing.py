from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp1256-ps3-nif-parse-phase-timing.patch"
APPLY = ROOT / "scripts/apply-openmw-nif-parse-phase-timing-wp1256.sh"


def test_wp1256_is_diagnostic_only_and_cumulative():
    text = PATCH.read_text(encoding="utf-8")
    assert "OPENMW_PS3_WP1256_NIF_PARSE_PHASE schema=1" in text
    assert "mDirectPrebufferHash" in text
    assert "mHeaderUs" in text
    assert "mRecordsUs" in text
    assert "mRecordRouteUs" in text
    assert "mRecordConstructUs" in text
    assert "mRecordReadUs" in text
    assert "mRecordCommitUs" in text
    assert "mRootsUs" in text
    assert "mPostUs" in text
    added = "\n".join(
        line[1:] for line in text.splitlines() if line.startswith("+") and not line.startswith("+++")
    )
    assert "mRecordName = std::move(rec)" not in added
    assert "r->read(&nif)" not in added
    assert "mRecords.push_back" not in added


def test_wp1256_reports_both_accounting_levels():
    text = PATCH.read_text(encoding="utf-8")
    for field in (
        "body_us=%llu",
        "header_us=%llu",
        "records_us=%llu",
        "route_us=%llu",
        "construct_us=%llu",
        "read_us=%llu",
        "commit_us=%llu",
        "record_residual_us=%llu",
        "roots_us=%llu",
        "post_us=%llu",
        "residual_us=%llu",
    ):
        assert field in text


def test_wp1256_apply_requires_wp1255_timing_surface():
    text = APPLY.read_text(encoding="utf-8")
    assert "direct_prebuffer_hash=%u" in text
    assert "git -C" in text and "apply --recount" in text


def test_wp1256_runner_requires_exact_coverage_and_accounting():
    text = (ROOT / "scripts/run-nif-parse-phase-timing-rpcs3-wp1256.ps1").read_text(encoding="utf-8")
    assert "$phaseMatches.Count -eq 42" in text
    assert "$totals.records -eq 980" in text
    assert "$directBytes -eq 736620" in text
    assert "$phaseAccounting" in text
    assert "physical_ps3_evidence = $false" in text
    assert "ExpectedEbootSha256 = 'fc489469401cac4f7546b3f6014a56bf39bac579eb2e85ed6e8410fe4c4cb469'" in text
    assert "ExpectedStageWorkPackage = 'WP-1256-NIF-PARSE-PHASE-TIMING'" in text
    assert "OutputWorkPackage = 'WP-1256-NIF-PARSE-PHASE-TIMING-RPCS3'" in text


def test_wp1256_report_keeps_diagnostic_out_of_production():
    import json

    report = json.loads(
        (ROOT / "reports/renderer/wp1256-nif-parse-phase-timing.json").read_text(encoding="utf-8")
    )
    assert report["decision"] == "diagnostic_complete"
    assert report["production_candidate_warranted"] is False
    assert report["hardware_package_created"] is False
    assert report["paired_median_share_percent"]["read_of_body"] == 62.70
    assert report["passed_correctness"] is True


class NifParsePhaseTimingTests(unittest.TestCase):
    def test_diagnostic_is_cumulative_without_behavior_changes(self):
        test_wp1256_is_diagnostic_only_and_cumulative()

    def test_both_accounting_levels_are_reported(self):
        test_wp1256_reports_both_accounting_levels()

    def test_apply_requires_wp1255_timing_surface(self):
        test_wp1256_apply_requires_wp1255_timing_surface()

    def test_runner_requires_exact_coverage_and_accounting(self):
        test_wp1256_runner_requires_exact_coverage_and_accounting()

    def test_report_keeps_diagnostic_out_of_production(self):
        test_wp1256_report_keeps_diagnostic_out_of_production()


if __name__ == "__main__":
    unittest.main()
