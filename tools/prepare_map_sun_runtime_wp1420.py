"""Prepare matched nighttime map fixtures with no live host or guest capture reads."""
import ast
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    checked, derivations, fixtures = {}, [], {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        h = hashlib.sha256(path.read_bytes()).hexdigest()
        assert expected is None or h == expected, str(path)
        checked[str(path)] = h
        return path

    def digest(path): return checked[str(watch(path))]
    def read(path): return json.loads(watch(path).read_bytes())

    def derive(source, destination, edits):
        text = watch(ROOT/source).read_text(); changes = []
        for old, new in edits:
            count = text.count(old); assert count, (source, old)
            text = text.replace(old, new); changes.append(dict(old=old, new=new, count=count))
        output = ROOT/destination; assert not output.exists()
        if output.suffix == '.py': ast.parse(text)
        output.write_bytes(text.encode())
        derivations.append(dict(source=source, source_sha256=digest(ROOT/source),
            output=destination, output_sha256=digest(output), changes=changes))

    startup = watch(ROOT/'tests/fixtures/wp1409-static-actors-dagger.txt').read_text()
    assert startup.count('set gamehour to 12\n') == 1
    startup = startup.replace('set gamehour to 12\n', 'set gamehour to 23\nset timescale to 0\n')
    startup_path = ROOT/'tests/fixtures/wp1420-night-static-map.txt'
    assert not startup_path.exists(); startup_path.write_bytes(startup.encode())
    startup_hash = digest(startup_path)
    schedule = [dict(at_seconds=300, kind='button', button='b', duration_ms=2000),
        dict(at_seconds=310, kind='capture'),
        dict(at_seconds=330, kind='button', button='b', duration_ms=2000),
        dict(at_seconds=360, kind='finish')]
    schedule_path = ROOT/'tests/fixtures/wp1420-night-map-sequence.json'
    assert not schedule_path.exists(); schedule_path.write_bytes((json.dumps(schedule, indent=2)+'\n').encode())
    helper = watch(ROOT/'scripts/wp1407-timed-ui-pad-v3.py').read_text()
    begin = helper.index('    assert schedule == ['); end = helper.index('    root = ', begin)
    expected_block = helper[begin:end]
    branch_begin = helper.index("            elif planned['kind'] == 'host_snapshot':")
    branch_end = helper.index('            else:\n', branch_begin)
    derive('scripts/wp1407-timed-ui-pad-v3.py', 'scripts/wp1420-map-sun-pad.py', [
        (expected_block, '    assert schedule == '+repr(schedule)+'\n'),
        (helper[branch_begin:branch_end], ''),
        ('import subprocess\n', ''), ('WP1407', 'WP1420')])
    source = ROOT/'artifacts/diagnostics/wp1409-static-candidate-payload-v1'
    source_identity = read(source/'result.json')
    manifest = watch(source/'PAYLOAD-SHA256SUMS', source_identity['payload_manifest_sha256'])
    # The rendering assets match the latest delivered package. The fixture's
    # differences are EBOOT, metadata, test configuration, save and marker files.
    shipped = ROOT/'artifacts/diagnostics/wp1418-new-game-intro-hardware-v1'
    ship_id = read(shipped/'result.json')
    shipped_manifest = watch(shipped/'PAYLOAD-SHA256SUMS', ship_id['payload_manifest_sha256'])
    maps = [dict((name, h) for h, name in (line.split('  ./', 1) for line in p.read_text().splitlines()))
        for p in (manifest, shipped_manifest)]
    differing = sorted(name for name in maps[0].keys() & maps[1].keys() if maps[0][name] != maps[1][name])
    assert differing == ['PARAM.SFO', 'USRDIR/EBOOT.BIN', 'USRDIR/config/openmw/openmw.cfg', 'USRDIR/openmw/openmw.cfg']
    for role, number, stem in [('control', '1417', 'movie-queue'), ('candidate', '1420', 'map-sun')]:
        native = ROOT/f'artifacts/diagnostics/wp{number}-{stem}-isolated-nativepack-v1'
        audit_path = ROOT/f'reports/renderer/wp{number}-{stem}-native-audit-v1.json'
        if role == 'candidate': audit_path = ROOT/'reports/renderer/wp1420-map-sun-link-audit-v1.json'
        audit, boot = read(audit_path), read(native/'boot-isolation.json')
        assert audit['verification_passed'] and audit['native_identity_sha256'] == boot['native_identity_sha256']
        assert digest(audit_path) == boot['native_audit_sha256']
        eboot = watch(native/'EBOOT.BIN')
        out = ROOT/f'artifacts/diagnostics/wp1420-map-sun-{role}-fixture-v1'
        assert not out.exists(); rows = []
        for line in manifest.read_text().splitlines():
            h, name = line.split('  ./', 1)
            assert not Path(name).is_absolute() and '..' not in Path(name).parts
            origin = watch(source/'stage'/name, h)
            relative = name.replace('.w1408of', f'.w{number}of')
            target = out/'stage'/relative; target.parent.mkdir(parents=True, exist_ok=True)
            if name == 'USRDIR/openmw/wp1310-seyda-neen-startup.txt': target.write_bytes(startup.encode())
            elif name == 'USRDIR/EBOOT.BIN': os.link(eboot, target)
            else: os.link(origin, target)
            rows.append((digest(target), relative))
        assert len(rows) == 402
        mf = out/'PAYLOAD-SHA256SUMS'
        mf.write_bytes(''.join(h+'  ./'+name+'\n' for h, name in rows).encode())
        identity = dict(work_package='WP-1420-NIGHT-MAP-FIXTURE', role=role, stage_files=len(rows),
            eboot_sha256=digest(eboot), native_identity_sha256=audit['native_identity_sha256'],
            fresh_profile=boot['fresh_profile'], payload_manifest_sha256=digest(mf),
            source_manifest_sha256=digest(manifest), startup_sha256=startup_hash,
            runtime_tested=False, distributable=False, diagnostic_ai_toggle_requested=True,
            requested_hour=23, requested_timescale=0, shared_renderer_assets_match_wp1418=True)
        (out/'result.json').write_bytes((json.dumps(identity, indent=2)+'\n').encode())
        watch(out/'result.json'); fixtures[role] = str(out)
        selection = f'tools/prepare_map_sun_{role}_selection_wp1420.py'
        derive('tools/prepare_uniform_candidate_selection_wp1408.py', selection, [('1408', number)])
        derive('scripts/run-uniform-candidate-mono-rpcs3-wp1408.ps1',
            f'scripts/run-map-sun-{role}-rpcs3-wp1420.ps1', [
                ('1408', number),
                ('wp1407-timed-ui-pad-v3.py', 'wp1420-map-sun-pad.py'),
                ('wp1407-timed-menu-sequence-v3.json', 'wp1420-night-map-sequence.json'),
                (f'prepare_uniform_candidate_selection_wp{number}.py', Path(selection).name),
                ('WP1407', 'WP1420'), ('commands=6', 'commands=4'), ('Count -eq 6\n', 'Count -eq 4\n'),
                ('05b60ee5a2a2d690423c13dd82940e5dddd90f91ba07a32cb64020238f70862f', startup_hash),
                (f'(1372|1374|1375|1402|{number})', f'(1372|1374|1375|1402|1412|1413|{number})'),
                (f'wp{number}-uniform-runtime-result.json', 'wp1420-map-sun-runtime-result.json'),
                (f'WP-{number}-UNIFORM-RUNTIME', 'WP-1420-MAP-SUN'),
                ("$ErrorActionPreference = 'Stop'", "$ErrorActionPreference = 'Stop'\nWrite-Output ('WP1420_RUNNER_PID=' + $PID)")])
    derive('scripts/close-uniform-observation-wp1408.ps1', 'scripts/close-map-sun-wp1420.ps1', [
        ("work_package='WP-1408'", "work_package='WP-1420'"), ('WP1408_CLOSED', 'WP1420_CLOSED'),
        ('*wp1407-timed-ui-pad*', '*wp1420-map-sun-pad*')])
    watch(ROOT/'scripts/run-game-shell-rpcs3-wp1370.ps1'); watch(schedule_path); watch(__file__)
    target = ROOT/'reports/input/wp1420-map-runtime-inputs-v1.json'; assert not target.exists()
    target.write_bytes((json.dumps(dict(work_package='WP-1420', fixtures=fixtures,
        derivations=derivations, checked_files_sha256=checked, runtime_tested=False,
        native_readback_inspected_only_after_exit=True, host_screenshots_requested=False), indent=2)+'\n').encode())
    print('WP1420_MAP_FIXTURES_READY roles=2 payloads_each=402 night=23 snapshots=0')


if __name__ == '__main__':
    main()
