import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1278-ps3-current-osg-graph-phase.patch"
).read_text(encoding="utf-8")
BASE_BUILD = (
    ROOT / "scripts/build-openmw-nif-parse-phase-timing-wp1256.sh"
).read_text(encoding="utf-8")
BUILD = (
    ROOT / "scripts/build-openmw-current-osg-graph-phase-wp1278.sh"
).read_text(encoding="utf-8")
BASE_PACKAGE = (
    ROOT / "scripts/package-openmw-nif-parse-phase-timing-nativepack-wp1256.sh"
).read_text(encoding="utf-8")
PACKAGE = (
    ROOT / "scripts/package-openmw-current-osg-graph-phase-nativepack-wp1278.sh"
).read_text(encoding="utf-8")
STAGE = (
    ROOT / "scripts/stage-current-osg-graph-phase-rpcs3-wp1278.ps1"
).read_text(encoding="utf-8")
RUNNER = (
    ROOT / "scripts/run-current-osg-graph-phase-rpcs3-wp1278.ps1"
).read_text(encoding="utf-8")
BASE_RUNNER = (
    ROOT / "scripts/run-direct-sysfs-shared-read-rpcs3-wp1277.ps1"
).read_text(encoding="utf-8")
REPORT = json.loads(
    (ROOT / "reports/renderer/wp1278-current-osg-graph-phase.json").read_text(
        encoding="utf-8"
    )
)


class Wp1278CurrentOsgGraphPhaseTests(unittest.TestCase):
    def test_probe_times_current_graph_without_changing_render_policy(self):
        for field in (
            "mLoaderUs",
            "mPropertyUs",
            "mGeometryUs",
            "mNodeCount",
            "mGeometryCount",
            "mPropertyCount",
        ):
            self.assertIn(field, PATCH)
        self.assertIn("Ps3OsgGraphPhaseTimer", PATCH)
        self.assertIn("propertyGraphUs", PATCH)
        self.assertIn("OPENMW_PS3_WP1278_CURRENT_OSG_GRAPH_PHASE schema=1", PATCH)
        self.assertNotIn("setVertexArray", PATCH)
        self.assertNotIn("setTexCoordArray", PATCH)

    def test_fourteenth_build_layer_applies_and_rolls_back(self):
        self.assertIn("OPENMW_PS3_WP1256_EXTRA14_APPLY_SCRIPT", BASE_BUILD)
        self.assertIn('if [[ "${extra14_applied}" == "1" ]]', BASE_BUILD)
        self.assertIn("wp1278-ps3-current-osg-graph-phase.patch", BUILD)
        self.assertIn("OPENMW_PS3_WP1278_CURRENT_OSG_GRAPH_PHASE", BUILD)

    def test_eighteenth_package_marker_and_identity_are_locked(self):
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA18_MARKER", BASE_PACKAGE)
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA18_MARKER", PACKAGE)
        self.assertIn(
            "5b691417ea9748d41fba83aea065d4e38c17a02f2ba6ecd7fec1af59b5c17621",
            PACKAGE,
        )
        self.assertIn('OPENMW_PS3_WP1256_PACKAGE_OPD_SIZE="281070"', PACKAGE)
        self.assertIn(
            "265bc9bc10f3dcbb00c3af893ca4492386f77fb19aa50a8e1fb909f7a98f162f",
            STAGE,
        )
        self.assertIn("hardware_package_created = $false", STAGE)

    def test_inherited_runner_is_parameterized_without_changing_defaults(self):
        self.assertIn("ExpectedEbootSha256", BASE_RUNNER)
        self.assertIn("ExpectedStageWorkPackage", BASE_RUNNER)
        self.assertIn("RunnerWorkPackage", BASE_RUNNER)
        self.assertIn("OutputWorkPackage", BASE_RUNNER)
        self.assertIn("work_package = $OutputWorkPackage", BASE_RUNNER)
        self.assertIn("WP-1277-DIRECT-SYSFS-SHARED-READ-RPCS3", BASE_RUNNER)

    def test_runner_requires_exact_corpus_and_arithmetic(self):
        self.assertIn("$matches.Count -eq 42", RUNNER)
        self.assertIn("$expectedGraph = [math]::Max(0,$loader - $image)", RUNNER)
        self.assertIn("$expectedPropertyGraph = [math]::Max(0,$property - $image)", RUNNER)
        self.assertIn("$expectedAccounted = $geometry + $expectedPropertyGraph", RUNNER)
        self.assertIn("current_osg_graph_phase_dominant_phase", RUNNER)
        self.assertIn("hardware_package_created = $false", RUNNER)

    def test_report_selects_geometry_from_current_cumulative_profile(self):
        self.assertEqual(
            REPORT["decision"],
            "diagnostic_complete_geometry_is_current_dominant_graph_phase",
        )
        self.assertEqual(REPORT["corpus"]["samples"], 42)
        self.assertEqual(REPORT["corpus"]["geometries"], 184)
        self.assertEqual(REPORT["aggregate_us"]["graph_excluding_image"], 78710)
        self.assertEqual(REPORT["aggregate_us"]["geometry"], 34781)
        self.assertEqual(REPORT["share_percent"]["geometry_of_graph"], 44.19)
        self.assertEqual(REPORT["dominant_graph_phase"], "geometry")
        self.assertTrue(REPORT["correctness"]["passed"])
        self.assertFalse(REPORT["production_candidate_created"])
        self.assertFalse(REPORT["hardware_package_created"])


if __name__ == "__main__":
    unittest.main()
