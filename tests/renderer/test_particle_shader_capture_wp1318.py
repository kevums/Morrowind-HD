import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch


spec = importlib.util.spec_from_file_location('capture', Path(__file__).resolve().parents[2]
                                            / 'tools/inspect_particle_shaders_wp1318.py')
capture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(capture)


class ParticleShaderCaptureTests(unittest.TestCase):
    def fixture(self):
        source, defines = b' #version 120\r\nvoid main() {}\n', b'#define TEST 1\n'
        source_hash, define_hash = capture.sha(source), capture.sha(defines)
        program_hash = capture.sha(json.dumps([{'sha256': capture.sha(capture.final_source(source, defines)),
                                               'stage': 'GL_FRAGMENT_SHADER'}], separators=(',', ':')).encode())
        raw = (f'OPENMW_PS3_WP1318_SHADER_CAPTURE schema=1 kind=fixture program_sha={program_hash} '
               'shaders=1 mapping_status=8 source_mode=CapturedCompatibility\n'
               f'SHADER index=0 stage=35632 source_bytes={len(source)} define_bytes={len(defines)} '
               f'source_sha={source_hash} define_sha={define_hash}\n').encode() + source + defines \
            + f'\nEND shaders=1 bytes={len(source) + len(defines)}\n'.encode()
        return raw, program_hash

    def test_exact_byte_reconstruction(self):
        source = b' #version 120\r\nvoid main() {}\n'
        self.assertEqual(capture.final_source(source, b''), source)
        self.assertEqual(capture.final_source(source, b'#define TEST 1\n'),
                         b'#version 120 \n#define TEST 1\n '
                         b'// following version spec has been automatically reassigned to start of source list: '
                         b'#version 120 \nvoid main() {}\n')
        self.assertEqual(capture.final_source(b'#version 120', b'D\n'), b'D\n#version 120')

    def test_valid_length_delimited_capture(self):
        raw, identity = self.fixture()
        with patch.dict(capture.EXPECTED, {'fixture': (identity, '8')}):
            result = capture.parse_capture(raw, 'fixture')
        self.assertTrue(result['program_identity_reproduced'])
        self.assertEqual(result['program_sha256'], identity)
        self.assertEqual(result['shaders'][0]['define_string'], '#define TEST 1\n')

    def test_incomplete_corrupt_or_wrong_contract_rejected(self):
        raw, identity = self.fixture()
        invalid = [raw[:-1], raw[:-10], raw + b'extra', raw.replace(b'void main', b'void fail'),
                   raw.replace(b'index=0', b'index=1'), raw[:20],
                   raw.replace(b'shaders=1', b'shaders=9', 1),
                   raw.replace(b'stage=35632', b'stage=0'),
                   raw.replace(b'define_bytes=15', b'define_bytes=65537'),
                   raw.replace(b'CapturedCompatibility', b'OsgGenerated'),
                   raw.replace(b'schema=1', b'schema=1 schema=1'),
                   raw.replace(b'mapping_status=8', b'mapping_status=0')]
        with patch.dict(capture.EXPECTED, {'fixture': (identity, '8')}):
            for broken in invalid:
                self.assertNotEqual(broken, raw)
                with self.subTest(broken=broken[:100]), self.assertRaises((ValueError, KeyError)):
                    capture.parse_capture(broken, 'fixture')

    def test_payload_hash_alone_cannot_approve_program(self):
        raw, identity = self.fixture()
        wrong = '0' * 64
        with patch.dict(capture.EXPECTED, {'fixture': (wrong, '8')}):
            with self.assertRaisesRegex(ValueError, 'Reconstructed program'):
                capture.parse_capture(raw.replace(identity.encode(), wrong.encode()), 'fixture')


if __name__ == '__main__':
    unittest.main()
