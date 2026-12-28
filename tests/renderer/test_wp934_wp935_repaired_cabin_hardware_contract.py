from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp934Wp935RepairedCabinHardwareContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stage = (
            ROOT / "tools/stage_repaired_cabin_hardware_wp934_wp935.py"
        ).read_text(encoding="utf-8")
        cls.sp_sfo = (
            ROOT / "config/param-openmw-wp934-single-player-cabin.xml"
        ).read_text(encoding="utf-8")
        cls.mp_sfo = (
            ROOT / "config/param-openmw-wp935-tes3mp-cabin.xml"
        ).read_text(encoding="utf-8")
        cls.packager = (
            ROOT / "scripts/package-repaired-cabin-hardware-wp934-wp935.sh"
        ).read_text(encoding="utf-8")
        cls.instructions = (
            ROOT / "docs/wp934-wp935-hardware-cabin-check.md"
        ).read_text(encoding="utf-8")

    def test_both_stages_lock_the_visible_wp933_runtime(self) -> None:
        self.assertIn("36901a4", self.stage)
        self.assertIn(
            "ffc41c03ec41c5db14e518c37a2ed081cb5a02a5a4f98f37849196c0b6e9febf",
            self.stage,
        )
        self.assertIn('"expected_scene": "Unknown Shipwreck, Cabin"', self.stage)

    def test_single_player_and_tes3mp_automation_are_independent(self) -> None:
        self.assertIn('"single-player"', self.stage)
        self.assertIn('"tes3mp"', self.stage)
        self.assertIn("SINGLE_PLAYER_SENTINEL", self.stage)
        self.assertIn('"SinglePlayer" if session == "single-player" else "Tes3mp"', self.stage)

    def test_hardware_payload_excludes_ab_diagnostics_and_owned_content(self) -> None:
        self.assertIn("if relative == Path(\"PARAM.SFO\") or relative == AB_SENTINEL", self.stage)
        self.assertIn('"diagnostic_draw_or_shader_sentinel_present": False', self.stage)
        self.assertIn('"owned_content_included": False', self.stage)
        self.assertIn('"requires_installed_wp620_owner_content": True', self.stage)
        self.assertIn('"bethesda_game_data_included": False', self.stage)

    def test_user_supplied_xmb_media_is_hash_locked_for_both_iterations(self) -> None:
        for name in ("ICON0.PNG", "ICON1.PAM", "PIC1.PNG", "SND0.AT3"):
            self.assertIn(name, self.stage)
        self.assertIn('"owner_provided_branding_assets_included": True', self.stage)
        self.assertIn('"distributable": False', self.stage)

    def test_sfo_versions_force_single_player_then_tes3mp_order(self) -> None:
        self.assertIn("01.72", self.sp_sfo)
        self.assertIn("OpenMW PS3 WP934 SP CABIN", self.sp_sfo)
        self.assertIn("01.73", self.mp_sfo)
        self.assertIn("OpenMW PS3 WP935 MP CABIN", self.mp_sfo)

    def test_packager_requires_exact_manifests_and_inventory(self) -> None:
        self.assertIn(
            "f3bddb44b9f690a0c0991e55e854e87016980260da50ab2d2de7c9c7f247c497",
            self.packager,
        )
        self.assertIn(
            "e2b4f6c8885753b9e1f05b6d14d00582d9283ff5612c73f9641678d1dd2df8cf",
            self.packager,
        )
        self.assertIn("--forbid-path /USRDIR/openmw/wp903-single-player-world-ab.enabled", self.packager)
        self.assertIn("--expected-path /ICON1.PAM", self.packager)
        self.assertIn("--expected-path /SND0.AT3", self.packager)

    def test_handoff_locks_install_order_and_final_package_hashes(self) -> None:
        self.assertLess(
            self.instructions.index("WP934 single-player cabin"),
            self.instructions.index("WP935 TES3MP cabin"),
        )
        self.assertIn(
            "f342a1a68667ea84082655a4d4ba92ce7d185417ff872095210ca1ad8ad6a238",
            self.instructions,
        )
        self.assertIn(
            "7be914801bce54803986e87ecf6d9766ff34faabdcc1e7365c8f24311af75b60",
            self.instructions,
        )


if __name__ == "__main__":
    unittest.main()
