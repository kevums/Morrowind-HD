from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class Wp1165SingleContentConfigTest(unittest.TestCase):
    def test_stage_owns_content_in_exactly_one_config(self) -> None:
        script = (
            ROOT / "scripts/stage-single-content-config-rpcs3-wp1165.ps1"
        ).read_text(encoding="utf-8")
        self.assertIn("WP-1165-SINGLE-CONTENT-CONFIG", script)
        self.assertIn("installation_content_declarations = 1", script)
        self.assertIn("user_content_declarations = 0", script)
        self.assertIn("[byte[]](0x0a)", script)
        self.assertIn(
            "01ba4719c80b6fe911b091a7c05124b64eeece964e09c058ef8f9805daca546b",
            script,
        )

    def test_repair_keeps_the_accepted_cell_image(self) -> None:
        script = (
            ROOT / "scripts/stage-single-content-config-rpcs3-wp1165.ps1"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "5e82d8941c736bce880f9a4ac3f7b60e3298c74550278449371a99913146ab28",
            script,
        )
        self.assertIn("eboot_unchanged_from_wp1163", script)
        self.assertNotIn("TES3MP", script)

    def test_runner_requires_both_configs_without_the_duplicate(self) -> None:
        script = (
            ROOT / "scripts/run-single-content-config-rpcs3-wp1165.ps1"
        ).read_text(encoding="utf-8")
        self.assertIn("wp1165_installation_config_loaded", script)
        self.assertIn("wp1165_managed_user_config_loaded", script)
        self.assertIn("wp1165_duplicate_content_absent", script)
        self.assertIn("Content file specified more than once", script)
        self.assertIn("required_content_loaded", script)
        self.assertIn("engine_loop_observed", script)


if __name__ == "__main__":
    unittest.main()
