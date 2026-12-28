import hashlib
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import prepare_nearby_hardware_wp1306 as hardware


def fixture():
    header = bytearray(128)
    header[:6] = b'\x7fELF\x02\x02'
    struct.pack_into('>Q', header, 40, 64)
    struct.pack_into('>HH', header, 58, 64, 1)
    struct.pack_into('>IIQQQQIIQQ', header, 64, 0, 1, 4, 0, 128, 16, 0, 0, 4, 0)
    strings = ['OPENMWPS3-INPUT', hardware.PREFIX + 'session-mode.txt']
    for key in hardware.LOGS:
        value = '/dev_hdd0/tmp/openmw_ps3_' + key + '.txt'
        strings.extend([value] * (2 if key.startswith('wp665_') else 1))
    names = sorted(hardware.EXCLUDED | {'wp894-single-player.enabled'})
    names.extend(f'wp{2000+i}-fixture.enabled' for i in range(147-len(names)))
    strings.extend(hardware.PREFIX + name for name in names)
    return bytes(header) + b'\x12' * 16 + '\0'.join(strings).encode() + b'\0'


class HardwareBootIsolation(unittest.TestCase):
    def test_only_packaged_features_keep_legacy_enabled_paths(self):
        source = fixture()
        result, report = hardware.isolate(source, hashlib.sha256(source).hexdigest(),
                                          {'wp894-single-player.enabled'})
        self.assertEqual(source[:144], result[:144])
        self.assertEqual(len(source), len(result))
        self.assertIn(b'OPENMWPS3-W1306\0', result)
        self.assertNotIn(b'OPENMWPS3-INPUT\0', result)
        self.assertIn((hardware.PREFIX + 'wp894-single-player.enabled\0').encode(), result)
        for name in hardware.EXCLUDED:
            self.assertNotIn((hardware.PREFIX + name).encode(), result)
        self.assertFalse(report['code_bytes_changed'])
        self.assertEqual(report['compiled_absolute_probe_count'], 147)

    def test_wrong_image_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'identity'):
            hardware.isolate(fixture(), '0' * 64, set())

    def test_code_overlap_is_rejected(self):
        source = bytearray(fixture())
        struct.pack_into('>Q', source, 64 + 24, 144)
        with self.assertRaisesRegex(ValueError, 'executable code'):
            hardware.isolate(bytes(source), hashlib.sha256(source).hexdigest(), set())

    def test_unexpected_probe_inventory_is_rejected(self):
        source = fixture() + (hardware.PREFIX + 'wp9999-new-probe.enabled\0').encode()
        with self.assertRaisesRegex(ValueError, 'inventory'):
            hardware.isolate(source, hashlib.sha256(source).hexdigest(), set())

    def test_hardware_payload_excludes_saves_and_automation(self):
        self.assertFalse(hardware.kept(Path('USRDIR/userdata/openmw/saves/player/Autosave.omwsave')))
        for name in hardware.EXCLUDED:
            self.assertFalse(hardware.kept(Path('USRDIR/openmw') / name))
        self.assertTrue(hardware.kept(Path('USRDIR/openmw/wp1193-ps3-controller-ui.enabled')))


if __name__ == '__main__':
    unittest.main()
