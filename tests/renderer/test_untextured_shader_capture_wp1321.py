import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from inspect_untextured_shader_wp1321 import parse_capture, sha


class UntexturedCaptureTests(unittest.TestCase):
    def fixture(self, kind='smoke'):
        # Use real, independently verified four-stage program bytes as a
        # decoder control. This does not label those programs as untextured.
        captures = json.loads((ROOT / 'reports/renderer/wp1318-particle-shader-source-comparison.json').read_bytes())
        captured = captures['captures'][kind]
        shaders = captured['shaders']
        raw = (f'OPENMW_PS3_WP1321_SHADER_CAPTURE schema=1 kind=untextured frame=192 drawable=0x1234 '
               f'shaders={len(shaders)} source_mode=CapturedCompatibility\n').encode()
        count = 0
        for shader in shaders:
            source, defines = shader['raw_source'].encode(), shader['define_string'].encode()
            stage = {'GL_VERTEX_SHADER': 35633, 'GL_FRAGMENT_SHADER': 35632}[shader['stage']]
            raw += (f'SHADER index={shader["index"]} stage={stage} source_bytes={len(source)} '
                    f'define_bytes={len(defines)} source_sha={sha(source)} define_sha={sha(defines)}\n').encode()
            raw += source + defines + b'\n'
            count += len(source) + len(defines)
        raw += f'END shaders={len(shaders)} bytes={count}\n'.encode()
        return raw, captured['program_sha256']

    def test_known_program_reconstruction(self):
        for kind in ['fire', 'smoke']:
            raw, expected = self.fixture(kind)
            result = parse_capture(raw)
            self.assertEqual(result['host_reconstructed_program_sha256'], expected)
            self.assertFalse(result['native_program_mapping_observed'])
            self.assertEqual(len(result['shaders']), 4)

    def test_corrupt_or_incomplete_capture_rejected(self):
        raw, _ = self.fixture()
        broken = [raw[:-1], raw[:500], raw + b'extra',
                  raw.replace(b'stage=35633', b'stage=0', 1),
                  raw.replace(b'index=0', b'index=1', 1),
                  raw.replace(b'define_bytes=0', b'define_bytes=65537', 1),
                  raw.replace(b'shaders=4', b'shaders=9', 1),
                  raw.replace(b'frame=192', b'frame=0', 1),
                  raw.replace(b'CapturedCompatibility', b'OsgGenerated', 1),
                  raw.replace(b'schema=1', b'schema=1 schema=1', 1),
                  raw.replace(b'kind=untextured', b'kind=fire', 1),
                  raw.replace(b'#version', b'#versioN', 1)]
        for value in broken:
            self.assertNotEqual(value, raw)
            with self.subTest(value=value[:100]), self.assertRaises((ValueError, KeyError)):
                parse_capture(value)


if __name__ == '__main__':
    unittest.main()
