#!/usr/bin/env python3

from __future__ import annotations

import json
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path


REPOSITORY = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPOSITORY / "tools"))

import extract_frontend_replay as replay  # noqa: E402


def command_hash(records: list[list[int]]) -> int:
    result = replay.FNV_OFFSET
    for record in records:
        if record[5] == 0:
            continue
        for value in record:
            result = replay.mix_u64(result, value)
    return result


def compatibility_hash(events: list[list[int]]) -> tuple[int, int]:
    pass_key = program_key = array_buffer = element_buffer = 0
    textures: dict[int, int] = {}
    material: dict[int, int] = {}
    geometry: dict[int, int] = {}
    result = replay.FNV_OFFSET
    draws = 0
    for opcode, slot, indexed, count, mode, key, value in events:
        if opcode == replay.OPCODES["set_pass"]:
            pass_key = key
        elif opcode == replay.OPCODES["set_program"]:
            program_key = key
        elif opcode == replay.OPCODES["bind_array_buffer"]:
            array_buffer = key
        elif opcode == replay.OPCODES["bind_element_buffer"]:
            element_buffer = key
        elif opcode == replay.OPCODES["bind_texture"]:
            textures[slot] = key
        elif opcode == replay.OPCODES["set_material_state"]:
            material[key] = value
        elif opcode == replay.OPCODES["set_geometry_state"]:
            geometry[key] = value
        elif opcode == replay.OPCODES["draw"]:
            if count == 0:
                continue
            material_values = [program_key]
            for item_slot, item_value in sorted(textures.items()):
                material_values.extend((item_slot, item_value))
            for item_key, item_value in sorted(material.items()):
                material_values.extend((item_key, item_value))
            mesh_values = [array_buffer, element_buffer]
            for item_key, item_value in sorted(geometry.items()):
                mesh_values.extend((item_key, item_value))
            record = [
                pass_key,
                program_key,
                replay.mix_values(material_values),
                replay.mix_values(mesh_values),
                mode,
                count,
                indexed,
            ]
            for item in record:
                result = replay.mix_u64(result, item)
            draws += 1
        else:
            raise AssertionError(f"unknown event opcode {opcode}")
    return result, draws


class FrontendReplayTest(unittest.TestCase):
    def setUp(self) -> None:
        self.path = REPOSITORY / "reports/renderer/wp125-frontend-replay.json"
        self.fixture = json.loads(self.path.read_text(encoding="utf-8"))

    def test_routes_resolve_to_the_same_commands(self) -> None:
        self.assertEqual(self.fixture["work_package"], "WP-125")
        self.assertFalse(self.fixture["event_model"]["asset_payloads"])
        for scene in self.fixture["scenes"]:
            expected = int(scene["expected_command_hash"], 16)
            self.assertEqual(command_hash(scene["direct_records"]), expected)
            compatibility, draws = compatibility_hash(scene["compatibility_events"])
            self.assertEqual(compatibility, expected)
            self.assertEqual(draws, scene["submitted_draws"])
            self.assertEqual(
                scene["submitted_draws"] + scene["no_op_draws"],
                scene["selected_draws"],
            )
            self.assertFalse(scene["raw_trace"]["tracked"])

    def test_generated_header_is_current(self) -> None:
        expected = REPOSITORY / "platform/ps3/renderer/FrontendReplayFixture.hpp"
        with tempfile.TemporaryDirectory() as temporary:
            actual = Path(temporary) / expected.name
            replay.write_header(actual, self.fixture)
            self.assertEqual(actual.read_bytes(), expected.read_bytes())

    def test_fixture_contains_no_game_payload_names(self) -> None:
        folded = self.path.read_text(encoding="utf-8").casefold()
        for forbidden in (".esm", ".esp", ".bsa", ".nif", "data files", "morrowind"):
            self.assertNotIn(forbidden, folded)

    def test_decision_report_matches_tracked_evidence(self) -> None:
        report = json.loads(
            (REPOSITORY / "reports/renderer/wp125-front-end-decision.json").read_text(
                encoding="utf-8"
            )
        )
        wp110 = json.loads(
            (REPOSITORY / "reports/renderer/wp110-desktop-trace.json").read_text(
                encoding="utf-8"
            )
        )
        replay_input = report["inputs"]["replay_fixture"]
        header_input = report["inputs"]["generated_header"]
        header_path = REPOSITORY / header_input["path"]
        self.assertEqual(replay_input["bytes"], self.path.stat().st_size)
        self.assertEqual(replay_input["sha256"], hashlib.sha256(self.path.read_bytes()).hexdigest())
        self.assertEqual(header_input["bytes"], header_path.stat().st_size)
        self.assertEqual(header_input["sha256"], hashlib.sha256(header_path.read_bytes()).hexdigest())
        unique_gl = {
            function
            for scene in wp110["scenes"]
            for function in scene["function_counts"]
            if function.startswith("gl")
        }
        unique_platform = {
            function
            for scene in wp110["scenes"]
            for function in scene["function_counts"]
            if not function.startswith("gl")
        }
        self.assertEqual(report["surface"]["complete_wp110_unique_gl_calls"], len(unique_gl))
        self.assertEqual(report["surface"]["complete_wp110_platform_calls"], len(unique_platform))
        self.assertEqual(report["selection"]["route"], "direct_render_records")
        for fixture_scene, report_scene in zip(self.fixture["scenes"], report["workloads"], strict=True):
            self.assertEqual(fixture_scene["scene"], report_scene["scene"])
            self.assertEqual(fixture_scene["submitted_draws"], report_scene["submitted_draws"])
            self.assertEqual(fixture_scene["mapped_draws"], report_scene["mapped_shader_draws"])
            self.assertEqual(fixture_scene["expected_command_hash"], report_scene["command_hash"])


if __name__ == "__main__":
    unittest.main()
