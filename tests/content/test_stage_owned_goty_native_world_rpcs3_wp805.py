from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805


class StageOwnedGotyNativeWorldRpcs3Wp805Test(unittest.TestCase):
    def test_config_uses_all_three_owned_masters_in_order(self) -> None:
        config = stage_wp805.CONFIG_SUFFIX
        expected = [
            "content=Morrowind.esm",
            "content=Tribunal.esm",
            "content=Bloodmoon.esm",
        ]
        self.assertEqual([line for line in config.splitlines() if line.startswith("content=")], expected)
        for archive in ("Morrowind.bsa", "Tribunal.bsa", "Bloodmoon.bsa"):
            self.assertIn(f"fallback-archive={archive}", config)

    def test_config_starts_a_real_owned_interior_without_the_smoke_fixture(self) -> None:
        self.assertEqual(stage_wp805.START_CELL, "Unknown Shipwreck, Cabin")
        self.assertEqual(stage_wp805.START_CELL_REFERENCE_COUNT, 7)
        self.assertFalse(stage_wp805.START_CELL_HAS_WATER)
        self.assertEqual(stage_wp805.START_CELL_ACTOR_REFERENCE_COUNT, 0)
        self.assertIn(f"start={stage_wp805.START_CELL}", stage_wp805.CONFIG_SUFFIX)
        self.assertIn("skip-menu=true", stage_wp805.CONFIG_SUFFIX)
        self.assertIn("new-game=false", stage_wp805.CONFIG_SUFFIX)
        self.assertIn("no-sound=true", stage_wp805.CONFIG_SUFFIX)
        self.assertNotIn("OpenMWPS3Smoke", stage_wp805.CONFIG_SUFFIX)
        self.assertNotIn("/app_home/smoke", stage_wp805.CONFIG_SUFFIX)

    def test_low_memory_data_path_overrides_owned_splashes(self) -> None:
        config_lines = stage_wp805.CONFIG_SUFFIX.splitlines()
        owned = config_lines.index(f'data="{stage_wp805.GUEST_CONTENT_ROOT}"')
        low_memory = config_lines.index(
            f'data="{stage_wp805.GUEST_LOW_MEMORY_DATA_ROOT}"'
        )
        self.assertLess(owned, low_memory)
        self.assertEqual(len(stage_wp805.PS3_LOW_MEMORY_SPLASH_TGA), 47)
        self.assertEqual(stage_wp805.PS3_LOW_MEMORY_SPLASH_TGA[2], 2)
        self.assertEqual(
            stage_wp805.PS3_LOW_MEMORY_SPLASH_TGA[12:16],
            b"\x01\x00\x01\x00",
        )
        self.assertEqual(
            stage_wp805.PS3_LOW_MEMORY_SPLASH_TGA[-26:],
            b"\0\0\0\0\0\0\0\0TRUEVISION-XFILE.\0",
        )
        self.assertEqual(stage_wp805.EXPECTED_OWNED_SPLASH_FILES, 11)

    def test_stage_is_owner_only_linked_and_never_distributable(self) -> None:
        source = Path(stage_wp805.__file__).read_text(encoding="utf-8")
        self.assertIn('"owned_content_linked_not_copied": True', source)
        self.assertIn('"contains_bethesda_content": True', source)
        self.assertIn('"hardware_test_target": False', source)
        self.assertIn('"distributable": False', source)
        self.assertIn("verify_owned_content", source)
        self.assertIn('("files", "bytes", "tree_sha256", "required_goty_files")', source)

    def test_boot_floor_replaces_desktop_memory_defaults_without_removing_scalability(self) -> None:
        settings = stage_wp805.PS3_BOOT_FLOOR_SETTINGS
        for value in (
            "viewing distance = 4096",
            "preload enabled = false",
            "preload cell cache max = 1",
            "buffer cache max = 4",
            "enable = false",
            "max tiles number = 64",
            "async num threads = 0",
            "lua num threads = 0",
            "enable shadows = false",
        ):
            self.assertIn(value, settings)
        self.assertIn('"settings_profile": "ps3_boot_floor"', Path(stage_wp805.__file__).read_text(encoding="utf-8"))

    def test_composition_requires_the_telemetry_eboot_and_sentinels(self) -> None:
        self.assertEqual(
            stage_wp805.EXPECTED_EBOOT_SHA256,
            "536e2c03fc6095ae0c18e5e77382c3890a452eab9780a07342255df29a7b34e0",
        )
        self.assertEqual(
            stage_wp805.READBACK_SENTINEL_DATA,
            b"OPENMW_PS3_WP800_NATIVE_WORLD_READBACK=1\n",
        )
        self.assertEqual(
            stage_wp805.CONTENT_MEMORY_SENTINEL_DATA,
            b"OPENMW_PS3_WP810_CONTENT_MEMORY=1\n",
        )
        source = Path(stage_wp805.__file__).read_text(encoding="utf-8")
        self.assertIn("READBACK_SENTINEL_PATH", source)
        self.assertIn("CONTENT_MEMORY_SENTINEL_PATH", source)
        self.assertIn('"content_memory_telemetry_enabled": True', source)
        self.assertIn('"streaming_global_reference_lookup_enabled": True', source)
        self.assertIn('"compact_static_id_index_enabled": True', source)
        self.assertIn('"compact_reference_count_index_enabled": True', source)
        self.assertIn('"early_tiled_readback_reservation_enabled": True', source)
        self.assertIn('"post_capture_readback_release_enabled": True', source)
        self.assertIn('"frame_bad_alloc_stage_diagnostic_enabled": True', source)
        self.assertIn('"world_bad_alloc_stage_diagnostic_enabled": True', source)
        self.assertIn('"rendering_bad_alloc_stage_diagnostic_enabled": True', source)
        self.assertIn('"camera_bad_alloc_stage_diagnostic_enabled": True', source)
        self.assertIn('"camera_tracking_path_cache_enabled": True', source)
        self.assertIn('"osg_warning_allocation_suppression_enabled": True', source)
        self.assertIn('"osg_legacy_gl_error_polling_disabled": True', source)
        self.assertIn("source_work_package", source)
        self.assertIn("cached-camera-path free runtime", source)
        self.assertEqual(stage_wp805.EXPECTED_FREE_STAGE_FILES, 367)


if __name__ == "__main__":
    unittest.main()
