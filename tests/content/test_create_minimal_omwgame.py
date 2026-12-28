from __future__ import annotations

import hashlib
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import create_minimal_omwgame  # noqa: E402


class CreateMinimalOmwgameTest(unittest.TestCase):
    def test_exact_engine_entry_master(self) -> None:
        data = create_minimal_omwgame.build_minimal_omwgame(
            "OpenMW PS3",
            "Legal engine-entry diagnostic; no Bethesda content.",
        )
        self.assertEqual(len(data), 3058)
        parsed = create_minimal_omwgame.parse_minimal_omwgame(data)
        self.assertEqual(parsed.version_bits, 0x3FA66666)
        self.assertEqual(parsed.file_type, 1)
        self.assertEqual(parsed.records, 42)
        self.assertEqual(parsed.globals, create_minimal_omwgame.CORE_GLOBALS)
        self.assertEqual(parsed.class_id, "openmw_ps3_class")
        self.assertEqual(parsed.race_id, "openmw_ps3_race")
        self.assertEqual(parsed.player_id, "Player")
        self.assertEqual(parsed.game_settings[0][0], "fSwimHeightScale")
        self.assertAlmostEqual(parsed.game_settings[0][1], 0.9)
        self.assertEqual(parsed.game_settings[1][0], "fStromWindSpeed")
        self.assertAlmostEqual(parsed.game_settings[1][1], 0.7)
        self.assertEqual(parsed.game_settings[2][0], "fPCbaseMagickaMult")
        self.assertAlmostEqual(parsed.game_settings[2][1], 1.0)
        self.assertEqual(parsed.game_settings[3][0], "fUnarmoredBase1")
        self.assertAlmostEqual(parsed.game_settings[3][1], 0.1)
        self.assertEqual(parsed.game_settings[4][0], "fUnarmoredBase2")
        self.assertAlmostEqual(parsed.game_settings[4][1], 0.065)
        self.assertEqual(parsed.game_settings[5][0], "fMessageTimePerChar")
        self.assertAlmostEqual(parsed.game_settings[5][1], 0.1)
        self.assertEqual(parsed.integer_game_settings, ())
        self.assertEqual(parsed.skill_indices, tuple(range(27)))
        self.assertEqual(parsed.magic_effect_indices, ())
        self.assertIsNone(parsed.cell_name)
        self.assertEqual(parsed.author, "OpenMW PS3")
        self.assertEqual(
            parsed.description,
            "Legal engine-entry diagnostic; no Bethesda content.",
        )
        self.assertEqual(
            hashlib.sha256(data).hexdigest(),
            "d3b4810107de94d9cd5cb7fff558b04b8d060456d3dbf82c3771d77cf97e3093",
        )

    def test_metadata_limits_fail_closed(self) -> None:
        with self.assertRaisesRegex(ValueError, "author exceeds"):
            create_minimal_omwgame.build_minimal_omwgame("x" * 33, "ok")
        with self.assertRaisesRegex(ValueError, "description exceeds"):
            create_minimal_omwgame.build_minimal_omwgame("ok", "x" * 257)

    def test_optional_empty_interior_cell_is_exact_and_self_parsing(self) -> None:
        data = create_minimal_omwgame.build_minimal_omwgame(
            "OpenMW PS3",
            "Legal empty-cell diagnostic; no Bethesda content.",
            include_empty_cell=True,
        )
        parsed = create_minimal_omwgame.parse_minimal_omwgame(data)
        self.assertEqual(parsed.records, 81)
        self.assertEqual(
            parsed.globals,
            create_minimal_omwgame.CORE_GLOBALS
            + create_minimal_omwgame.EMPTY_CELL_GLOBALS,
        )
        self.assertEqual(
            parsed.cell_name, create_minimal_omwgame.DIAGNOSTIC_CELL_NAME
        )
        self.assertEqual(
            parsed.integer_game_settings,
            create_minimal_omwgame.EMPTY_CELL_INTEGER_GMSTS,
        )
        self.assertEqual(parsed.magic_effect_indices, (3, 45))
        actual_cell_gmsts = parsed.game_settings[
            -len(create_minimal_omwgame.EMPTY_CELL_FLOAT_GMSTS) :
        ]
        for actual, expected in zip(
            actual_cell_gmsts,
            create_minimal_omwgame.EMPTY_CELL_FLOAT_GMSTS,
            strict=True,
        ):
            self.assertEqual(actual[0], expected[0])
            self.assertAlmostEqual(actual[1], expected[1])
        self.assertIn(b"CELL", data)
        self.assertNotIn(b"FRMR", data)

    def test_optional_diagnostic_geometry_is_exact_and_self_parsing(self) -> None:
        data = create_minimal_omwgame.build_minimal_omwgame(
            "OpenMW PS3",
            "Legal triangle-cell diagnostic; no Bethesda content.",
            include_empty_cell=True,
            include_diagnostic_geometry=True,
        )
        self.assertEqual(len(data), 5355)
        self.assertEqual(
            hashlib.sha256(data).hexdigest(),
            "173cdb9868280773f9505f260ce27db8e43605caa1ac525cc72059c3536ec48c",
        )
        parsed = create_minimal_omwgame.parse_minimal_omwgame(data)
        self.assertEqual(parsed.records, 82)
        self.assertEqual(parsed.static_id, "openmw_ps3_triangle")
        self.assertEqual(parsed.static_model, "openmw_ps3_triangle.nif")
        self.assertEqual(parsed.cell_reference_count, 1)
        self.assertEqual(
            parsed.cell_reference_position,
            create_minimal_omwgame.DIAGNOSTIC_REFERENCE_POSITION,
        )
        self.assertIn(b"STAT", data)
        self.assertIn(b"FRMR", data)

    def test_diagnostic_geometry_requires_the_optional_cell(self) -> None:
        with self.assertRaisesRegex(ValueError, "requires"):
            create_minimal_omwgame.build_minimal_omwgame(
                "OpenMW PS3",
                "Legal diagnostic.",
                include_diagnostic_geometry=True,
            )

    def test_parser_rejects_layout_drift(self) -> None:
        data = create_minimal_omwgame.build_minimal_omwgame("a", "b")
        with self.assertRaisesRegex(ValueError, "truncated|invalid|unexpected"):
            create_minimal_omwgame.parse_minimal_omwgame(data[:-1])
        damaged = bytearray(data)
        damaged[0:4] = b"BAD!"
        with self.assertRaisesRegex(ValueError, "TES3 record header"):
            create_minimal_omwgame.parse_minimal_omwgame(bytes(damaged))


if __name__ == "__main__":
    unittest.main()
