from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[2]


class Wp1145DirectInstalledSettingsPathTest(unittest.TestCase):
    def test_ps3_route_no_longer_depends_on_installed_sentinels(self) -> None:
        source = (
            ROOT / "platform/ps3/renderer/GameShellBootstrap.cpp"
        ).read_text(encoding="utf-8")
        function = source.split(
            "unsigned int parseOptionsBatchVariant()", 1
        )[1].split("bool recordParseOptionsStage", 1)[0]
        match = re.search(r"return (\d+);", function)
        self.assertIsNotNone(match)
        self.assertGreaterEqual(int(match.group(1)), 1145)
        self.assertNotIn("readableFile(", function)

    def test_openmw_overlay_uses_literal_installed_defaults_path(self) -> None:
        patch = (
            ROOT
            / "overlays/openmw-0.51.0/wp1145-ps3-direct-installed-settings-path.patch"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "/dev_hdd0/game/OMWP00010/USRDIR/openmw/defaults.bin", patch
        )
        self.assertIn("installedDefaultsBin, defaultsBytes);", patch)
        self.assertIn("openmw_ps3_wp1145_settings_path.txt", patch)
        self.assertIn("computed_readable=%u", patch)
        self.assertIn("direct_readable=%u", patch)
        self.assertIn("OpenMW-WP1145", patch)


if __name__ == "__main__":
    unittest.main()
