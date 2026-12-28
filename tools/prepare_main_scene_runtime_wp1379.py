#!/usr/bin/env python3
"""Prepare isolated runtime tools for the unpromoted main-scene clear candidate."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    rows = []
    output = ROOT/'reports/renderer/wp1379-runtime-tool-derivation.json'
    assert not output.exists()

    def derive(source, destination, edits):
        before = (ROOT/source).read_bytes()
        text = before.decode().replace('\r\n', '\n')
        for old, new in edits:
            assert old in text, (source, old)
            text = text.replace(old, new)
        path = ROOT/destination
        after = text.encode()
        if path.exists():
            assert path.read_bytes() == after, path
        else:
            path.write_bytes(after)
        rows.append(dict(source=source, destination=destination,
            source_sha256=hashlib.sha256(before).hexdigest(), destination_sha256=hashlib.sha256(after).hexdigest(),
            replacements=edits))

    common = [('1378-stereo-clear', '1379-main-scene'), ('1378', '1379')]
    derive('tools/isolate_stereo_clear_trace_wp1378.py', 'tools/isolate_main_scene_clear_wp1379.py', [
        ('audited stereo clear trace image', 'audited main-scene clear candidate'),
        ('from prepare_stereo_clear_trace_wp1378 import', 'from control_main_scene_clear_wp1379 import'),
        (",'w1378_stereo_clear'", ''),
        ('diagnostic_only=True', 'diagnostic_only=False,experimental_candidate=True'), *common])
    derive('scripts/isolate-stereo-clear-trace-wp1378.sh', 'scripts/isolate-main-scene-clear-wp1379.sh', [
        ('isolate_stereo_clear_trace_wp1378', 'isolate_main_scene_clear_wp1379'), *common])
    derive('tools/verify_stereo_clear_isolation_wp1378.py', 'tools/verify_main_scene_isolation_wp1379.py', [
        (", 'openmw_ps3_w1378_stereo_clear.txt'", ''),
        ('WP-1378-TRACE', 'WP-1379-MAIN-SCENE'), ('WP1378_TRACE', 'WP1379_MAIN_SCENE'), *common])
    derive('scripts/stage-stereo-clear-trace-wp1378.ps1', 'scripts/stage-main-scene-clear-wp1379.ps1', [
        ('STEREO-CLEAR-TRACE', 'MAIN-SCENE-CLEAR'),
        ('Latest v2.45 renderer with bounded native stereo clear observation',
         'Explicit per-eye main-scene clear candidate over v2.45'),
        ('diagnostic_only=$true', 'diagnostic_only=$false; experimental_candidate=$true'),
        ('TRACE_SCENE_STAGE', 'MAIN_SCENE_STAGE'), *common])
    derive('tools/prepare_boot_selection_wp1378.py', 'tools/prepare_boot_selection_wp1379.py', [('1378', '1379')])
    derive('scripts/run-stereo-clear-trace-rpcs3-wp1378.ps1', 'scripts/run-main-scene-clear-rpcs3-wp1379.ps1', [
        ('# WP1378: v2.45 with bounded native clear tracing and the established scene/input protocol.',
         '# WP1379: per-eye main-stage clear candidate over v2.45; established scene/input protocol.'),
        ('STEREO-CLEAR-TRACE', 'MAIN-SCENE-CLEAR'),
        ('wp1378-stereo-clear-trace-result', 'wp1379-main-scene-clear-result'),
        ('(1372|1374|1375|1378)', '(1372|1374|1375|1379)'), ('1378', '1379')])
    derive('tools/assess_stereo_clear_trace_wp1378.py', 'tools/assess_main_scene_clear_wp1379.py', [
        ('CLOSED native-clear-trace evidence', 'CLOSED main-scene-clear candidate evidence'),
        ('wp1378-stereo-clear-trace-result', 'wp1379-main-scene-clear-result'),
        ('run-stereo-clear-trace-rpcs3-wp1378.ps1', 'run-main-scene-clear-rpcs3-wp1379.ps1'),
        ('WP-1378-TRACE', 'WP-1379-MAIN-SCENE')])
    output.write_bytes((json.dumps(dict(derivations=rows, runtime_tested=False), indent=2)+'\n').encode())
    print('WP1379_RUNTIME_TOOLS_PREPARED files='+str(len(rows))+' runtime_tested=0')


if __name__ == '__main__': main()
