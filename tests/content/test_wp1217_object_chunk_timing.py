import pathlib
import re
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1217-ps3-object-chunk-phase-timing.patch").read_text(
    encoding="utf-8"
)
APPLY = (ROOT / "scripts/apply-openmw-object-chunk-timing-wp1217.sh").read_text(
    encoding="utf-8"
)
BUILD = (ROOT / "scripts/build-openmw-object-chunk-timing-wp1217.sh").read_text(
    encoding="utf-8"
)
PACKAGE = (ROOT / "scripts/package-openmw-object-chunk-timing-nativepack-wp1217.sh").read_text(
    encoding="utf-8"
)
STAGE = (ROOT / "scripts/stage-object-chunk-timing-rpcs3-wp1217.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-object-chunk-timing-rpcs3-wp1217.ps1").read_text(encoding="utf-8")


class ObjectChunkTimingTests(unittest.TestCase):
    def test_trace_is_ps3_only_and_bounded(self):
        self.assertIn("#if defined(OPENMW_PS3_BOUNDED_OBJECT_PAGING)", PATCH)
        self.assertIn("const bool ps3TraceChunk = traceIndex < 32", PATCH)
        self.assertIn("if (ps3TraceChunk)", PATCH)

    def test_trace_covers_exclusive_chunk_phases(self):
        marker = re.search(
            r'"OPENMW_PS3_WP1217_OBJECT_CHUNK_TIMING schema=1 sample=%u "(?P<body>.*?)candidate_set=unchanged',
            PATCH,
            re.DOTALL,
        )
        self.assertIsNotNone(marker)
        body = marker.group("body")
        for field in (
            "total_us=",
            "collection_us=",
            "prepare_us=",
            "selection_us=",
            "assembly_us=",
            "optimize_us=",
            "compile_us=",
            "finalize_us=",
        ):
            self.assertIn(field, body)

    def test_trace_has_nested_selection_and_assembly_costs(self):
        for field in (
            "resolve_model_us=",
            "template_us=",
            "bounds_us=",
            "analyze_us=",
            "copy_us=",
            "state_compile_us=",
        ):
            self.assertIn(field, PATCH)

    def test_no_render_policy_or_budget_change(self):
        self.assertNotRegex(PATCH, r"sPs3Maximum[A-Za-z]+PerChunk[+-]")
        self.assertNotIn("return { 47,", PATCH)
        self.assertIn("candidate_set=unchanged", PATCH)

    def test_reproducible_apply_and_build_routes(self):
        self.assertIn("wp1217-ps3-object-chunk-phase-timing.patch", APPLY)
        self.assertIn("OPENMW_PS3_WP1217_OBJECT_CHUNK_TIMING", BUILD)
        self.assertIn("openmw-wp1217-v1-raw.elf", BUILD)
        self.assertIn("wp1183-source-base", BUILD)
        self.assertIn("image contains parked WP1183 diagnostics", BUILD)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)
        self.assertIn("verify_ps3_linked_elf_import_table.py", PACKAGE)
        self.assertIn("OPENMW_PS3_WP1217_OBJECT_CHUNK_TIMING schema=1", PACKAGE)
        self.assertIn("WP-1217-OBJECT-CHUNK-TIMING-DIAGNOSTIC", STAGE)
        self.assertIn("hardware_package_created = $false", STAGE)
        self.assertIn("candidate_set_changed = $false", STAGE)
        self.assertIn("WP1217_OBJECT_CHUNK_TIMING", RUN)
        self.assertIn("$matches.Count -le 32", RUN)


if __name__ == "__main__":
    unittest.main()
