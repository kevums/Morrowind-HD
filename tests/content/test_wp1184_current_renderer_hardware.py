from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
STAGE_TOOL = ROOT / "tools/stage_current_renderer_hardware_wp1184.py"
PACKAGE_SCRIPT = ROOT / "scripts/package-current-renderer-hardware-wp1184.sh"
PARAM_XML = ROOT / "config/param-openmw-wp1184-current-renderer-hardware.xml"


class CurrentRendererHardwareTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        spec = importlib.util.spec_from_file_location("stage_wp1184", STAGE_TOOL)
        assert spec is not None and spec.loader is not None
        cls.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.module)
        cls.package = PACKAGE_SCRIPT.read_text(encoding="utf-8")
        cls.param = PARAM_XML.read_text(encoding="utf-8")

    def test_hardware_stage_requires_exact_renderer_and_route_gates(self) -> None:
        expected = self.module.EXPECTED_SENTINELS
        self.assertEqual(len(expected), 21)
        for name in (
            "wp968-terrain-base-opaque.enabled",
            "wp970-terrain-blend-native.enabled",
            "wp976-terrain-blend-second-layer.enabled",
            "wp1134-terrain-blend-third-write-normals.enabled",
            "wp1182-post-chargen-visible-ui.enabled",
        ):
            self.assertIn(Path(f"USRDIR/openmw/{name}"), expected)

    def test_package_targets_existing_install_without_game_data(self) -> None:
        for token in (
            'OPENMW_PS3_PHYSICAL_WORK_PACKAGE="WP1184"',
            'OPENMW_PS3_PHYSICAL_NATIVE_MENU_MODE="1"',
            'OPENMW_PS3_PHYSICAL_RUNTIME_ROOT="/dev_hdd0/game/OMWP00010/USRDIR"',
            'OPENMW_PS3_PHYSICAL_EXPECTED_FILES="391"',
            'OPENMW_PS3_PHYSICAL_EXPECTED_ITEMS="454"',
            'current-renderer-hardware-save-safe',
        ):
            self.assertIn(token, self.package)
        self.assertIn('<value name="TITLE_ID" type="string">OMWP00010</value>', self.param)
        self.assertIn('<value name="VERSION" type="string">02.02</value>', self.param)

    def test_stage_excludes_fixture_save_from_update(self) -> None:
        source = STAGE_TOOL.read_text(encoding="utf-8")
        self.assertIn("fixture.unlink()", source)
        self.assertIn('"existing_save_files_preserved": True', source)
        self.assertIn('"fixture_save_excluded_from_update": True', source)


if __name__ == "__main__":
    unittest.main()
