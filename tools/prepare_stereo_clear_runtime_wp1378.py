#!/usr/bin/env python3
"""Derive the bounded WP1378 observation from the frozen WP1377 protocol."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    derivation = []
    output = ROOT/'reports/renderer/wp1378-runtime-tool-derivation.json'
    prior = json.loads(output.read_bytes()) if output.exists() else None

    def derive(source, destination, replacements):
        before = (ROOT/source).read_bytes()
        text = before.decode().replace('\r\n', '\n')
        for old, new in replacements:
            assert old in text, (source, old)
            text = text.replace(old, new)
        target = ROOT/destination
        if target.exists():
            previous = next(row for row in prior['derivations'] if row['destination'] == destination)
            assert hashlib.sha256(target.read_bytes()).hexdigest() == previous['destination_sha256']
        after = text.encode()
        target.write_bytes(after)
        derivation.append(dict(source=source, destination=destination,
            source_sha256=hashlib.sha256(before).hexdigest(),
            destination_sha256=hashlib.sha256(after).hexdigest(), replacements=replacements))

    derive('scripts/stage-stereo-clear-control-wp1377.ps1',
        'scripts/stage-stereo-clear-trace-wp1378.ps1', [
            ('wp1372-rsx-wait', 'wp1378-stereo-clear'),
            ('WP1377', 'WP1378'), ('WP-1377-STEREO-CLEAR-CONTROL', 'WP-1378-STEREO-CLEAR-TRACE'),
            ('w1372of', 'w1378of'), ('OPENMWPS3-W1372', 'OPENMWPS3-W1378'),
            ('Exact pre-UI-change renderer with matched saved-game stereo fixture',
             'Latest v2.45 renderer with bounded native stereo clear observation'),
            ('WP1378_CONTROL_SCENE_STAGE_PASS', 'WP1378_TRACE_SCENE_STAGE_PASS')])
    derive('tools/prepare_boot_selection_wp1373.py', 'tools/prepare_boot_selection_wp1378.py',
        [('1373', '1378')])
    derive('scripts/run-stereo-clear-control-rpcs3-wp1377-v2.ps1',
        'scripts/run-stereo-clear-trace-rpcs3-wp1378.ps1', [
            ('# WP1377: unchanged WP1372 renderer with the WP1373 scene and input protocol.',
             '# WP1378: v2.45 with bounded native clear tracing and the established scene/input protocol.'),
            ('WP1372', 'WP1378'), ('WP-1372', 'WP-1378'), ('w1372of', 'w1378of'),
            ('OPENMWPS3-W1372', 'OPENMWPS3-W1378'),
            ('prepare_boot_selection_wp1372', 'prepare_boot_selection_wp1378'),
            ('(1372|1373)', '(1372|1374|1375|1378)'),
            ('openmw_ps3_w1372_pregame_handoff', 'openmw_ps3_w1378_pregame_handoff'),
            ('openmw_ps3_w1372_handoff_trace', 'openmw_ps3_w1378_handoff_trace'),
            ('WP-1377-STEREO-CLEAR-CONTROL', 'WP-1378-STEREO-CLEAR-TRACE'),
            ('-WorkPackage WP-1377', '-WorkPackage WP-1378'),
            ('wp1377-stereo-clear-control-result', 'wp1378-stereo-clear-trace-result')])
    derive('tools/assess_stereo_clear_control_wp1377_v2.py',
        'tools/assess_stereo_clear_trace_wp1378.py', [
            ('CLOSED pre-UI-change control evidence', 'CLOSED native-clear-trace evidence'),
            ('wp1377-stereo-clear-control-result', 'wp1378-stereo-clear-trace-result'),
            ('run-stereo-clear-control-rpcs3-wp1377-v2.ps1', 'run-stereo-clear-trace-rpcs3-wp1378.ps1'),
            ('WP-1377-CONTROL', 'WP-1378-TRACE')])
    derive('tools/verify_stereo_control_isolation_wp1377.py',
        'tools/verify_stereo_clear_isolation_wp1378.py', [
            ('wp1372-rsx-wait', 'wp1378-stereo-clear'),
            ('openmw-wp1372-v1-linked', 'openmw-wp1378-v1-linked'),
            (" == 'b67fbfab861dc1757ac0ea6bc4b75506a86cd9b1abf0ae2ff790052ee686bf00'", " == audit['linked_sha256']"),
            ('openmw-wp1372-hardware-linked', 'openmw-wp1378-runtime-linked'),
            ("replace('1369', '1372')", "replace('1369', '1378')"),
            ('OPENMWPS3-W1372', 'OPENMWPS3-W1378'),
            ("('openmw_ps3_w1372_rsx_wait_trace.txt',)",
             "('openmw_ps3_w1372_rsx_wait_trace.txt', 'openmw_ps3_w1374_gpu_progress.txt', 'openmw_ps3_w1375_new_game_trace.txt', 'openmw_ps3_w1378_stereo_clear.txt')"),
            ('WP-1377-CONTROL', 'WP-1378-TRACE'), ('WP1377_CONTROL', 'WP1378_TRACE')])
    output.write_bytes((json.dumps(dict(derivations=derivation), indent=2)+'\n').encode())
    print('WP1378_RUNTIME_TOOLS_DERIVED files=5')


if __name__ == '__main__':
    main()
