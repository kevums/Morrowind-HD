#!/usr/bin/env python3

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path


REPOSITORY = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("inspect_openmw_trace", REPOSITORY / "tools" / "inspect_openmw_trace.py")
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class TraceAnalyzerTest(unittest.TestCase):
    def test_shader_permutation_and_normalized_draw_dependency(self) -> None:
        analyzer = MODULE.TraceAnalyzer("synthetic", Path(__file__))
        lines = [
            "1 glCreateShader(type = GL_VERTEX_SHADER) = 7",
            '2 glShaderSource(shader = 7, count = 1, string = &"#version 120\\n#define TEST 1\\nvoid main(){}\\n", length = NULL)',
            "3 glCreateProgram() = 9",
            "4 glAttachShader(program = 9, shader = 7)",
            "5 glLinkProgram(program = 9)",
            "6 glUseProgram(program = 9)",
            "7 glGenBuffers(n = 1, buffers = &23)",
            "8 glBindBuffer(target = GL_ARRAY_BUFFER, buffer = 23)",
            "9 glGenTextures(n = 1, textures = &41)",
            "10 glBindTexture(target = GL_TEXTURE_2D, texture = 41)",
            "11 glDrawArrays(mode = GL_TRIANGLES, first = 0, count = 3)",
            "12 wglSwapBuffers(hdc = 0x1) = TRUE",
        ]
        for line in lines:
            analyzer.process(line)
        result = analyzer.result(0, "")
        self.assertEqual(result["draws"], 1)
        self.assertEqual(result["frames"], 1)
        self.assertEqual(result["resource_counts"]["buffer"], 1)
        self.assertEqual(result["resource_counts"]["texture"], 1)
        self.assertEqual(len(result["shader_sources"]), 1)
        self.assertEqual(result["shader_sources"][0]["defines"], {"TEST": "1"})
        self.assertEqual(len(result["program_permutations"]), 1)
        self.assertEqual(result["pass_order"]["unique_frame_sequences"], 1)
        self.assertEqual(
            result["pass_order"]["most_common_frame_sequences"][0]["framebuffer_order"],
            ["default"],
        )
        self.assertEqual(result["dump"]["unparsed_call_lines"], 0)


if __name__ == "__main__":
    unittest.main()
