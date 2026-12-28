from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
TOOL = ROOT / "tools/stage_owned_goty_canonical_race_traversal_wp1055.py"
RUNNER = ROOT / (
    "scripts/run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1"
)
SENTINEL = Path("USRDIR/openmw/wp1055-canonical-race-traversal.enabled")


def load_tool():
    spec = importlib.util.spec_from_file_location("stage_wp1055", TOOL)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CanonicalRaceTraversalContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.module = load_tool()
        cls.source = TOOL.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")

    def test_stage_derives_from_wp1054_single_player(self) -> None:
        self.assertIn(
            "wp1054-owned-goty-canonical-name-commit-rpcs3-v1", cls_source := self.source
        )
        self.assertIn('b"single-player\\n"', cls_source)
        self.assertIn('"skip-menu=true"', cls_source)
        self.assertIn('"new-game=true"', cls_source)
        self.assertIn('if "start=" in config', cls_source)

    def test_stage_adds_only_new_eboot_and_fixed_sentinel(self) -> None:
        self.assertEqual(self.module.TRAVERSAL_SENTINEL, SENTINEL)
        self.assertIn('"only_payload_changes_from_wp1054"', self.source)
        self.assertIn("EBOOT_PATH.as_posix()", self.source)
        self.assertIn("TRAVERSAL_SENTINEL.as_posix()", self.source)
        self.assertIn("stage_files != 374", self.source)

    def test_stage_keeps_diagnostic_out_of_hardware(self) -> None:
        for token in (
            '"rpcs3_only": True',
            '"physical_hardware_target": False',
            '"physical_ps3_evidence": False',
            '"tes3mp_specific_work_parked": True',
        ):
            self.assertIn(token, self.source)

    def test_runner_requires_single_player_and_real_route(self) -> None:
        self.assertIn("[ValidateRange(30, 1200)]", self.runner)
        self.assertIn("'-ExpectedSessionMode', 'SinglePlayer'", self.runner)
        self.assertIn("OPENMW_PS3_WP1054_OSK_AUTOCOMMIT", self.runner)
        self.assertIn("stage=name_stage_advanced creation_stage=1", self.runner)
        self.assertIn("stage=cabin_movement_begin", self.runner)
        self.assertIn("stage=hatch_press", self.runner)
        self.assertIn("stage=exterior_reached", self.runner)
        self.assertIn("stage=dock_guard_acquired", self.runner)
        self.assertIn("stage=dock_trigger_hold", self.runner)
        self.assertIn("OPENMW_PS3_WP1055_RACE_TRAVERSAL_COMPLETE", self.runner)
        self.assertIn("OPENMW_PS3_STARTUP_SENTINEL_CACHE", self.runner)
        self.assertIn("wp1055_sim_fps_average", self.runner)
        self.assertIn("OPENMW_PS3_WP1055_OSK_CONTAINER_RELEASE", self.runner)
        self.assertIn("OPENMW_PS3_SUN_OCCLUSION_POLICY", self.runner)
        self.assertIn("OPENMW_PS3_MUSIC_MEMORY_POLICY", self.runner)

    def test_runner_stops_claim_at_race_selection(self) -> None:
        self.assertIn("wp1055_race_selection_reached", self.runner)
        self.assertIn("wp1055_race_selected = $false", self.runner)
        self.assertIn(
            "wp1055_character_creation_completion_claimed = $false", self.runner
        )
        self.assertIn("wp1055_tes3mp_implementation_in_scope = $false", self.runner)
        self.assertIn("physical_ps3_evidence = $false", self.runner)

    def test_cell_image_identity_is_pinned(self) -> None:
        self.assertEqual(
            self.module.EBOOT_SHA256,
            "2fc13361b19aafc79c70e18efcc79e02933abf8077295d2f4e5449f3e1ddd7ea",
        )
        self.assertEqual(
            self.module.LINKED_ELF_SHA256,
            "db02d837cb369f433834163d6cb85ac77ebfdf908430553e690c13b22f514568",
        )
        self.assertIn("linked_imports\": 640", self.source)

    def test_performance_optimization_contract_is_recorded(self) -> None:
        for token in (
            '"startup_sentinel_paths_cached": 32',
            '"startup_sentinel_cached_flags": 28',
            '"per_draw_fragment_sentinel_checks_cached": 3',
            '"race_progress_sim_fps_instrumented": True',
            '"race_trigger_script_goal_x": -8914.0',
            '"race_trigger_script_goal_y": -73093.0',
            '"race_trigger_script_distance": 108.0',
            '"race_trigger_guard_ref": "chargen dock guard"',
            '"race_trigger_guard_refresh_seconds": 0.5',
            '"race_trigger_hold_distance": 80.0',
            '"race_trigger_hold_expected": False',
            '"race_trigger_controls_disable_precedes_hold": True',
            '"race_trigger_slowdown_distance": 160.0',
            '"race_trigger_final_raw_magnitude": 8000',
            '"osk_container_post_use_release_enabled": True',
            '"later_osk_container_recreated_on_demand": True',
            '"native_sun_disc_enabled": True',
            '"legacy_sun_occlusion_queries_enabled": False',
            '"music_start_minimum_available_bytes": 8 * 1024 * 1024',
            '"low_memory_music_retry_seconds": 2.0',
            '"repeated_music_request_deduplicated": True',
            '"exterior_initial_reference_minimum": 8',
            '"exterior_initial_reference_maximum": 20',
            '"exterior_activation_memory_floor_bytes": 8 * 1024 * 1024',
            '"exterior_nearby_actor_priority": True',
            '"exterior_actor_corridor_priority": False',
            '"exterior_static_radial_priority": False',
            '"exterior_collision_skeleton_priority": True',
            '"exterior_collision_skeleton_route_priority": True',
            '"exterior_radial_fallback": True',
            '"exterior_initial_reference_trace_enabled": True',
            '"dock_collision_minimum_player_z": 50.0',
            '"dock_collision_continuity_expected": True',
            '"spatial_sound_load_minimum_available_bytes": 8 * 1024 * 1024',
            '"low_memory_spatial_sound_retry_seconds": 2.0',
            '"spatial_sound_load_deferral_enabled": True',
            '"race_selection_preview_width": 256',
            '"race_selection_preview_height": 256',
            '"race_selection_preview_baseline_width": 512',
            '"race_selection_preview_baseline_height": 512',
            '"chargen_world_suspension_enabled": True',
            '"chargen_world_suspension_preserves_actors": True',
            '"character_preview_memory_stages_instrumented": True',
            '"race_selection_preview_low_memory_fallback_enabled": True',
            '"race_selection_preview_minimum_available_bytes": 6 * 1024 * 1024',
            '"race_selection_preview_model_expected": False',
            '"race_selection_controls_expected": True',
        ):
            self.assertIn(token, self.source)

    def test_runner_requires_world_reclaim_and_explicit_preview_fallback(self) -> None:
        self.assertIn("OPENMW_PS3_CHARGEN_WORLD_SUSPENSION", self.runner)
        self.assertIn("stage=before_animation", self.runner)
        self.assertIn("stage=animation_ready", self.runner)
        self.assertIn("stage=setup_ready", self.runner)
        self.assertIn("stage=redraw_ready", self.runner)
        self.assertIn("OPENMW_PS3_RACE_PREVIEW_FALLBACK", self.runner)
        self.assertIn("$previewFailureCount -eq 0", self.runner)
        self.assertIn("$previewDeferredCount -eq 1", self.runner)
        self.assertIn("$previewFallbackCount -eq 1", self.runner)

    def test_runner_accepts_vanilla_control_disable_before_guard_hold(self) -> None:
        self.assertIn("$dockGuardAcquiredCount -eq 1", self.runner)
        self.assertIn("$dockGuardStateCount -ge 1", self.runner)
        self.assertIn("$dockTriggerHoldCount -le 1", self.runner)
        ordered = self.runner[self.runner.index("$orderedStages = @(") :]
        ordered = ordered[: ordered.index(")\n$ordered")]
        self.assertNotIn("stage=dock_trigger_hold", ordered)

    def test_runner_requires_dock_collision_continuity(self) -> None:
        self.assertIn("$terminalPlayerZ", self.runner)
        self.assertIn("$dockCollisionContinuity", self.runner)
        self.assertIn("wp1057_dock_collision_continuity", self.runner)
        self.assertIn("collision_skeleton=[1-9][0-9]*", self.runner)
        self.assertIn("skeleton_priority=1 route_priority=1 radial_fallback=1", self.runner)
        self.assertIn("radial_distance_squared", self.runner)

    def test_runner_rejects_per_frame_music_request_spam(self) -> None:
        self.assertIn("wp1055_music_start_queued_count", self.runner)
        self.assertIn("$musicStartQueuedCount -le 2", self.runner)
        self.assertIn(
            "$musicMemoryDeferCount -le $musicStartQueuedCount", self.runner
        )


if __name__ == "__main__":
    unittest.main()
