"""Prepare matched WP1406/WP1408 fixtures and reuse the established timed UI schedule."""
import ast
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    checked = {}

    def watch(path, expected=None):
        path = Path(str(path).replace('/mnt/f/DEV/OpenMW PS3/openmw-ps3/', str(ROOT)+'/')).resolve(strict=True)
        value = hashlib.sha256(path.read_bytes()).hexdigest()
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return path

    def digest(path): return checked[str(watch(path))]
    def load(path): return json.loads(watch(path).read_bytes())

    isolation = load(ROOT/'reports/renderer/wp1408-leaf-uniform-isolation-v1.json')
    assert isolation['passed'] and isolation['isolation_exact']
    base = ROOT/'artifacts/diagnostics/wp1407-ui-candidate-payload-v1'
    original = load(base/'result.json')
    manifest = watch(base/'PAYLOAD-SHA256SUMS', original['payload_manifest_sha256'])
    derivations, fixtures, hashes = [], {}, {}

    def derive(source, output, changes):
        text = watch(ROOT/source).read_text()
        edits = []
        for old, new in changes:
            count = text.count(old)
            assert count, (source, old)
            text = text.replace(old, new)
            edits.append(dict(old=old, new=new, count=count))
        destination = ROOT/output
        assert not destination.exists()
        if destination.suffix == '.py': ast.parse(text)
        destination.write_bytes(text.encode())
        derivations.append(dict(source=source, source_sha256=digest(ROOT/source), output=output,
            output_sha256=digest(destination), changes=edits))

    for role, number, stem in (('control', '1406', 'ui-reuse-current'),
                                ('candidate', '1408', 'leaf-uniform-batch')):
        native = ROOT/f'artifacts/diagnostics/wp{number}-{stem}-isolated-nativepack-v1'
        audit_path = ROOT/f'reports/renderer/wp{number}-{stem}-native-audit-v1.json'
        audit = load(audit_path)
        boot = load(native/'boot-isolation.json')
        assert audit['verification_passed'] and audit['native_identity_sha256'] == boot['native_identity_sha256']
        assert digest(audit_path) == boot['native_audit_sha256']
        watch(native/f'openmw-wp{number}-runtime-linked.elf', boot['linked_sha256'])
        hashes[role] = digest(native/'EBOOT.BIN')
        if role == 'control':
            assert hashes[role] == 'b411f0191e1412f2bb0937d2aa274216c843a709c28c46aabc8f3c453da9aa63'
        out = ROOT/f'artifacts/diagnostics/wp1408-uniform-{role}-payload-v1'
        assert not out.exists()
        payload = []
        for line in manifest.read_text().splitlines():
            value, name = line.split('  ./', 1)
            assert not Path(name).is_absolute() and '..' not in Path(name).parts
            source = watch(base/'stage'/name, value)
            relative = name
            if name == 'USRDIR/EBOOT.BIN': source = native/'EBOOT.BIN'
            if name.endswith('.w1406of'):
                old = '/dev_hdd0/game/OMWP00010/'+name.replace('.w1406of', '.enabled')
                mapping, = [row for row in boot['replacements'] if row['old'] == old]
                relative = mapping['new'].removeprefix('/dev_hdd0/game/OMWP00010/')
                assert relative.startswith('USRDIR/openmw/') and relative.endswith(f'.w{number}of')
            target = out/'stage'/relative
            target.parent.mkdir(parents=True, exist_ok=True)
            os.link(source, target)
            assert os.path.samefile(source, target)
            payload.append((digest(target), relative))
        assert len(payload) == 402
        payload_manifest = out/'PAYLOAD-SHA256SUMS'
        payload_manifest.write_bytes(''.join(f'{value}  ./{name}\n' for value, name in sorted(payload, key=lambda row: row[1])).encode())
        identity = dict(original)
        identity.update(work_package='WP-1408-UNIFORM-RUNTIME', role=role, native_number=number,
            native_identity_sha256=audit['native_identity_sha256'], native_audit_sha256=boot['native_audit_sha256'],
            eboot_sha256=hashes[role], fresh_profile=boot['fresh_profile'],
            executable_unchanged_from_wp1403=False, executable_unchanged_from_wp1406=(role == 'control'),
            executable_unchanged_from_wp1408=(role == 'candidate'),
            payload_manifest_sha256=digest(payload_manifest), source_payload_manifest_sha256=digest(manifest),
            runtime_tested=False, distributable=False)
        (out/'result.json').write_bytes((json.dumps(identity, indent=2)+'\n').encode())
        digest(out/'result.json')
        fixtures[role] = str(out)
        selection = 'tools/prepare_ui_candidate_selection_wp1407.py'
        if role == 'candidate':
            selection = 'tools/prepare_uniform_candidate_selection_wp1408.py'
            derive('tools/prepare_ui_candidate_selection_wp1407.py', selection,
                [('OPENMWPS3-W1406', 'OPENMWPS3-W1408')])
        digest(ROOT/selection)
        for mode, source_mode in (('mono', 'v3'), ('frame-packed', 'stereo')):
            edits = [('wp1407-timed-ui-result.json', 'wp1408-uniform-runtime-result.json'),
                ('WP-1407-TIMED-UI', 'WP-1408-UNIFORM-RUNTIME')]
            if number != '1406': edits.append(('1406', number))
            if role == 'candidate':
                edits.append(('prepare_ui_candidate_selection_wp1407.py', Path(selection).name))
            derive(f'scripts/run-ui-candidate-{source_mode}-rpcs3-wp1407.ps1',
                f'scripts/run-uniform-{role}-{mode}-rpcs3-wp1408.ps1', edits)

    for mode, source_mode in (('mono', 'v3'), ('frame-packed', 'stereo')):
        derive(f'tools/review_timed_ui_runtime_{source_mode}_wp1407.py',
            f'tools/review_uniform_runtime_{mode.replace("-", "_")}_wp1408.py', [
                ('wp1407-timed-ui-result.json', 'wp1408-uniform-runtime-result.json'),
                (f'wp1407-runtime-inputs-{source_mode}.json', 'wp1408-runtime-inputs-v1.json'),
                (f'scripts/run-ui-{{role}}-{source_mode}-rpcs3-wp1407.ps1',
                 f'scripts/run-uniform-{{role}}-{mode}-rpcs3-wp1408.ps1'),
                ("expected = {'control': '036bf3529897c5a80e8e5d9525b686a2b528df8d084a9929bc14f98b2f5fcf66',\n"
                 "                'candidate': 'b411f0191e1412f2bb0937d2aa274216c843a709c28c46aabc8f3c453da9aa63'}[role]",
                 f'expected = {hashes!r}[role]'),
                ("work_package='WP-1407'", "work_package='WP-1408'"),
                ('WP1407_CLOSED_REVIEW', 'WP1408_CLOSED_REVIEW'),
            ])
    derive('scripts/close-timed-ui-observation-wp1407.ps1', 'scripts/close-uniform-observation-wp1408.ps1',
        [("work_package='WP-1407'", "work_package='WP-1408'"), ('WP1407_CLOSED', 'WP1408_CLOSED')])
    for name in ('scripts/wp1407-timed-ui-pad-v3.py', 'scripts/wp1407-timed-ui-pad-stereo.py',
        'tests/fixtures/wp1407-timed-menu-sequence-v3.json', 'tests/fixtures/wp1407-timed-menu-sequence-stereo.json',
        'tools/capture_rpcs3_window_wp1370.py', 'tools/prepare_rpcs3_virtual_pad_profile.py',
        'tools/write_ps3_pregame_display_record_wp1209.py', 'scripts/run-game-shell-rpcs3-wp1370.ps1',
        'scripts/rpcs3-process-guard.ps1', 'scripts/invoke-shared-rpcs3.ps1'):
        digest(ROOT/name)
    digest(__file__)
    report = ROOT/'reports/input/wp1408-runtime-tool-derivation-v1.json'
    assert not report.exists()
    report.write_bytes((json.dumps(dict(work_package='WP-1408', derivations=derivations,
        fixtures=fixtures, hashes=hashes, runtime_tested=False), indent=2)+'\n').encode())
    digest(report)
    frozen = ROOT/'reports/input/wp1408-runtime-inputs-v1.json'
    assert not frozen.exists()
    frozen.write_bytes((json.dumps(checked, indent=2)+'\n').encode())
    print('WP1408_RUNTIME_PREPARED roles=2 payloads_each=402 frozen_files='+str(len(checked)))


if __name__ == '__main__':
    main()
