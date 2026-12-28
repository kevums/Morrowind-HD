"""Freeze matched control/candidate fixtures and bounded host-timed UI runners."""
import ast
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    checked = {}

    def local(path):
        return Path(str(path).replace('/mnt/f/DEV/OpenMW PS3/openmw-ps3/', str(ROOT)+'/'))

    def watch(path, expected=None):
        path = local(path).resolve(strict=True)
        value = hashlib.sha256(path.read_bytes()).hexdigest()
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return path

    def digest(path):
        return checked[str(watch(path))]

    def read(path, expected=None):
        return json.loads(watch(path, expected).read_bytes())

    seal = read(ROOT/'reports/input/wp1406-native-completion-v1.json')
    assert seal['native_candidate_sealed'] and seal['native_session_closed'] and seal['boot_isolation_verified']
    for path, value in seal['checked_files_sha256'].items():
        watch(path, value)
    base = ROOT/'artifacts/diagnostics/wp1404-composition-smoke-payload-v2'
    manifest = watch(base/'PAYLOAD-SHA256SUMS', '0f4b4839ace547eee5e62f5615c10146295f7ec4dccd5daa6547b9e0b94f0ada')
    original = read(base/'result.json')
    derivations = []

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

    fixtures = {}
    for role, number, stem, expected in (
        ('control', '1403', 'composition-order', '036bf3529897c5a80e8e5d9525b686a2b528df8d084a9929bc14f98b2f5fcf66'),
        ('candidate', '1406', 'ui-reuse-current', 'b411f0191e1412f2bb0937d2aa274216c843a709c28c46aabc8f3c453da9aa63'),
    ):
        native = ROOT/f'artifacts/diagnostics/wp{number}-{stem}-isolated-nativepack-v1'
        audit = read(ROOT/f'reports/renderer/wp{number}-{stem}-native-audit-v1.json')
        boot = read(native/'boot-isolation.json')
        assert audit['verification_passed'] and audit['native_identity_sha256'] == boot['native_identity_sha256']
        assert digest(ROOT/f'reports/renderer/wp{number}-{stem}-native-audit-v1.json') == boot['native_audit_sha256']
        watch(native/'EBOOT.BIN', expected)
        watch(native/f'openmw-wp{number}-runtime-linked.elf', boot['linked_sha256'])
        out = ROOT/f'artifacts/diagnostics/wp1407-ui-{role}-payload-v1'
        assert not out.exists()
        payload = []
        for line in manifest.read_text().splitlines():
            value, name = line.split('  ./', 1)
            assert not Path(name).is_absolute() and '..' not in Path(name).parts
            source = watch(base/'stage'/name, value)
            relative = name
            if name == 'USRDIR/EBOOT.BIN': source = native/'EBOOT.BIN'
            if name.endswith('.w1403of'):
                old = '/dev_hdd0/game/OMWP00010/'+name.replace('.w1403of', '.enabled')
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
        identity.update(work_package='WP-1407-TIMED-UI', role=role, native_number=number,
            native_identity_sha256=audit['native_identity_sha256'], native_audit_sha256=boot['native_audit_sha256'],
            eboot_sha256=expected, fresh_profile=boot['fresh_profile'], controller_commands=True,
            executable_unchanged_from_wp1403=(role == 'control'), executable_unchanged_from_wp1406=(role == 'candidate'),
            payload_manifest_sha256=digest(payload_manifest), source_payload_manifest_sha256=digest(manifest),
            runtime_tested=False, distributable=False)
        (out/'result.json').write_bytes((json.dumps(identity, indent=2)+'\n').encode())
        digest(out/'result.json')
        fixtures[role] = str(out)

        derive('tools/prepare_composition_selection_wp1404.py', f'tools/prepare_ui_{role}_selection_wp1407.py',
            [('OPENMWPS3-W1403', f'OPENMWPS3-W{number}')])
        capture_setup = f'''$captureKey = Join-Path $stage 'USRDIR/openmw/wp1182-post-chargen-visible-ui.w{number}of'
[IO.File]::WriteAllText($captureKey, "WP1407 scheduled host capture only`n")
$captureKeyHash = Hash-File $captureKey
'''
        helper_extra = '''    $helperArguments += @('--capture-ready', ('"{0}"' -f (Join-Path $guestTmp 'openmw_ps3_wp1182_post_chargen_visible_ui_readback_ready.txt')),
        '--observation-stop', ('"{0}"' -f $observationStop), '--host-identity', ('"{0}"' -f (Join-Path $EvidenceDirectory 'host-runtime-pid.json')),
        '--schedule', ('"{0}"' -f (Join-Path $root 'tests/fixtures/wp1407-timed-menu-sequence.json')))
'''
        changes = [
            ('# WP1404: timed saved-world rendering; no controller or UI commands.', '# WP1407: fixed host-timed inventory sequence; inspect guest evidence only after closure.'),
            ('1403', number),
            ('[ValidateRange(120,1800)][int] $ObservationSeconds = 600', '[ValidateRange(210,1800)][int] $ObservationSeconds = 240'),
            ('[ValidateSet(0,1,2,3,4)]', '[ValidateSet(0,2)]'),
            ('wp1404-neutral-pad.py', 'wp1407-timed-ui-pad.py'),
            ('WP1404_NEUTRAL_PAD_READY', 'WP1407_TIMED_PAD_READY'),
            ('WP1404_NEUTRAL_PAD_DONE commands=0 guest_reads=0', 'WP1407_TIMED_PAD_DONE commands=6 finished=1 guest_reads=0'),
            ('prepare_composition_selection_wp1404.py', f'prepare_ui_{role}_selection_wp1407.py'),
            ('$config = Get-Content -LiteralPath', capture_setup+'$config = Get-Content -LiteralPath'),
            ('$captureBefore = @{}', "$captureNames += @('openmw_ps3_wp1182_post_chargen_visible_ui_readback_ready.txt','openmw_ps3_wp1182_post_chargen_visible_ui_readback.txt','openmw_ps3_wp1182_post_chargen_visible_ui_frame.ppm')\n$captureBefore = @{}"),
            ('    $helper = Start-Process', helper_extra+'    $helper = Start-Process'),
            ('    no_controller_commands = @(Get-ChildItem -LiteralPath $commands -Force).Count -eq 0',
             "    scheduled_controller_commands = @(Get-ChildItem -LiteralPath $commands -Filter '*.done.json').Count -eq 6\n    capture_key_preserved = (Hash-File $captureKey) -eq $captureKeyHash"),
            ("-Filter '*.w"+number+"of').Count -eq 2", "-Filter '*.w"+number+"of').Count -eq 3"),
            ('WP-1404-COMPOSITION-SMOKE', 'WP-1407-TIMED-UI'),
            ('wp1404-composition-smoke-result.json', 'wp1407-timed-ui-result.json'),
            ('interactive_commands=$false', 'interactive_commands=$true'),
        ]
        derive('scripts/run-composition-smoke-v2-rpcs3-wp1404.ps1', f'scripts/run-ui-{role}-rpcs3-wp1407.ps1', changes)
    for name in ('scripts/wp1407-timed-ui-pad.py', 'tests/fixtures/wp1407-timed-menu-sequence.json',
        'tools/capture_rpcs3_window_wp1370.py', 'tools/prepare_rpcs3_virtual_pad_profile.py',
        'tools/write_ps3_pregame_display_record_wp1209.py', 'scripts/run-game-shell-rpcs3-wp1370.ps1',
        'scripts/rpcs3-process-guard.ps1', 'scripts/invoke-shared-rpcs3.ps1'):
        digest(ROOT/name)
    digest(__file__)
    report = ROOT/'reports/input/wp1407-runtime-tool-derivation-v1.json'
    assert not report.exists()
    report.write_bytes((json.dumps(dict(work_package='WP-1407', derivations=derivations,
        fixtures=fixtures, runtime_tested=False), indent=2)+'\n').encode())
    digest(report)
    frozen = ROOT/'reports/input/wp1407-runtime-inputs-v1.json'
    assert not frozen.exists()
    frozen.write_bytes((json.dumps(checked, indent=2)+'\n').encode())
    print('WP1407_RUNTIME_PREPARED roles=2 payloads_each=402 native_rebuilt=0 frozen_files='+str(len(checked)))


if __name__ == '__main__':
    main()
