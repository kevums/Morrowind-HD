#!/usr/bin/env python3
"""Prepare 1080p settings-write validation without changing the running v1 tools."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    output = ROOT/'reports/renderer/wp1380-profile-tool-derivation-v2.json'
    assert not output.exists()
    frozen = json.loads((ROOT/'reports/input/wp1380-main-scene-profile-inputs-v1.json').read_bytes())
    for name, value in frozen.items():
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == value, name
    rows = []

    def derive(source, destination, edits):
        before = (ROOT/source).read_bytes()
        text = before.decode().replace('\r\n', '\n')
        for old, new in edits:
            assert text.count(old) == 1, (source,old,text.count(old))
            text = text.replace(old,new)
        after = text.encode()
        with (ROOT/destination).open('xb') as stream: stream.write(after)
        rows.append(dict(source=source,destination=destination,
            source_sha256=hashlib.sha256(before).hexdigest(),destination_sha256=hashlib.sha256(after).hexdigest(),replacements=edits))

    derive('scripts/run-main-scene-profiles-rpcs3-wp1380.ps1', 'scripts/run-main-scene-profiles-v2-rpcs3-wp1380.ps1', [
        ('# WP1380: saved-display-profile observations of the unchanged audited WP1379 EBOOT.',
         '# WP1380 v2: profile-specific logical-window settings audit; unchanged WP1379 EBOOT.'),
        ('$payloadAudit = @(', "$logicalWidth = if ($DisplayProfile -in @(1,4)) { 1920 } else { 1280 }\n"
         "$logicalHeight = if ($DisplayProfile -in @(1,4)) { 1080 } else { 720 }\n$payloadAudit = @("),
        ('resolution x = 1280`nresolution y = 720`n', 'resolution x = $logicalWidth`nresolution y = $logicalHeight`n'),
        ('expected_720p_settings_write=', 'expected_logical_resolution_settings_write='),
        ("'wp1380-main-scene-profiles-result.json'", "'wp1380-main-scene-profiles-v2-result.json'")])
    derive('tools/assess_main_scene_profiles_wp1380.py', 'tools/assess_main_scene_profiles_v2_wp1380.py', [
        ('scripts/run-main-scene-profiles-rpcs3-wp1380.ps1', 'scripts/run-main-scene-profiles-v2-rpcs3-wp1380.ps1'),
        ('wp1380-main-scene-profiles-result.json', 'wp1380-main-scene-profiles-v2-result.json')])
    policy = ROOT/'overlays/openmw-0.51.0/wp1332-ps3-native-window-resolution.patch'
    output.write_bytes((json.dumps(dict(derivations=rows,settings_policy_source=str(policy),
        settings_policy_sha256=hashlib.sha256(policy.read_bytes()).hexdigest(),
        executable_changed=False,runtime_tested=False),indent=2)+'\n').encode())
    print('WP1380_PROFILE_V2_TOOLS_PREPARED files='+str(len(rows)))


if __name__ == '__main__': main()
