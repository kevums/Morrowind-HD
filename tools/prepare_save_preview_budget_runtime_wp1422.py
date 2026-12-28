"""Prepare an ordinary, isolated load/thumbnail check using the actual WP1419 save."""
import ast
import json
import os
from pathlib import Path
from prepare_save_preview_budget_wp1422 import ROOT, digest


def main():
    assert os.name == 'nt', 'Runtime paths must be Windows paths'
    checked = {}; derivations = []
    def watch(p, expected=None):
        p = Path(p).resolve(strict=True); h = digest(p)
        assert expected is None or h == expected, str(p)
        checked[str(p)] = h; return p
    def read(p): return json.loads(watch(p).read_bytes())
    source = ROOT/'artifacts/diagnostics/wp1421-map-lighting-hardware-v1'
    original = read(source/'result.json')
    manifest = watch(source/'PAYLOAD-SHA256SUMS', original['payload_manifest_sha256'])
    native = ROOT/'artifacts/diagnostics/wp1422-save-preview-budget-isolated-nativepack-v1'
    boot = read(native/'boot-isolation.json')
    audit_path = watch(ROOT/'reports/renderer/wp1422-save-preview-budget-link-audit-v1.json', boot['native_audit_sha256'])
    audit = read(audit_path)
    assert audit['verification_passed'] and boot['native_identity_sha256'] == audit['native_identity_sha256']
    eboot = watch(native/'EBOOT.BIN', boot['eboot_sha256'])
    save = watch(ROOT/'artifacts/diagnostics/wp1419-intro-route-live-0001/stage/USRDIR/userdata/openmw/saves/1/Day_1___16_Last_Seed_11_p_m_.omwsave')
    assert save.stat().st_size == 145524
    out = ROOT/'artifacts/diagnostics/wp1422-save-preview-runtime-fixture-v1'
    assert not out.exists(); rows = []
    for line in manifest.read_text().splitlines():
        h, name = line.split('  ./', 1)
        assert not Path(name).is_absolute() and '..' not in Path(name).parts
        origin = watch(source/'stage'/name, h)
        if name == 'USRDIR/EBOOT.BIN': origin = eboot
        target = out/'stage'/name; target.parent.mkdir(parents=True, exist_ok=True)
        os.link(origin, target); rows.append((digest(target), name))
    assert len(rows) == 399
    mf = out/'PAYLOAD-SHA256SUMS'; mf.write_bytes(''.join(h+'  ./'+n+'\n' for h, n in rows).encode()); watch(mf)
    identity = {k: original[k] for k in ('version', 'stage_files', 'sfo_sha256', 'passive_sentinel', 'config_sha256', 'config_bytes', 'settings_sha256')}
    identity.update(work_package='WP-1422-THUMBNAIL-FIXTURE', payload_manifest_sha256=digest(mf),
        eboot_sha256=digest(eboot), native_identity_sha256=audit['native_identity_sha256'], fresh_profile=boot['fresh_profile'],
        save_fixture=str(save), save_fixture_sha256=digest(save), save_fixture_bytes=save.stat().st_size,
        runtime_tested=False, distributable=False, immutable_payloads_hardlinked=True)
    (out/'result.json').write_bytes((json.dumps(identity, indent=2)+'\n').encode()); watch(out/'result.json')
    def derive(source, output, changes):
        source = watch(ROOT/source); text = source.read_text(); edits = []
        for old, new in changes:
            count = text.count(old); assert count, (str(source), old)
            text = text.replace(old, new); edits.append(dict(old=old, new=new, count=count))
        output = ROOT/output; assert not output.exists()
        if output.suffix == '.py': ast.parse(text)
        output.write_bytes(text.encode()); watch(output)
        derivations.append(dict(source=str(source), output=str(output), edits=edits))
    derive('scripts/wp1399-vgamepad-ui.py', 'scripts/wp1422-vgamepad-ui.py', [('WP1399', 'WP1422')])
    derive('tools/prepare_save_preview_selection_wp1399.py', 'tools/prepare_save_preview_selection_wp1422.py', [('1398', '1422')])
    source_runner = ROOT/'scripts/run-save-preview-roundtrip-rpcs3-wp1399.ps1'
    text = source_runner.read_text()
    remove_checks = ['native_session_contract', 'two_ordinary_save_loads', 'two_save_headers_read',
        'ordinary_save_menu', 'ordinary_save_completed', 'three_save_files', 'interior_loaded',
        'two_inplace_map_restores', 'two_preview_captures', 'two_preview_images', 'two_encoding_admissions',
        'capture_with_fresh_tile', 'populated_scene_cleanup', 'cleanup_final_snapshot']
    edits = [('1399', '1422'), ('1398', '1422'), ('ROUNDTRIP', 'BUDGET'), ('roundtrip', 'budget'),
        ('Day_2___17_Last_Seed_5_p_m_.omwsave', 'WP1419-original.omwsave'),
        ('(1372|1374|1375|1422)', '(1372|1374|1375|1402|1412|1413|1422)'),
        ("$ErrorActionPreference = 'Stop'", "$ErrorActionPreference = 'Stop'\nWrite-Output ('WP1422_RUNNER_PID=' + $PID)")]
    for name in remove_checks:
        lines = [line for line in text.splitlines(True) if line.startswith('    '+name+' = ')]
        assert len(lines) == 1
        edits.append((lines[0].replace('1399', '1422').replace('1398', '1422'), ''))
    edits.append(('    ordinary_load_menu = ', '''    one_ordinary_load = [regex]::Matches($tty, 'Reading save file [^\\r\\n]+\\.omwsave').Count -eq 1
    original_preview_decoded = $tty -match 'SAVE_PREVIEW_DECODE schema=1 decoded=1 width=259 height=133 bytes=55099'
    bounded_decoder_used = $tty -match 'SAVE_PREVIEW_BUDGET schema=1 workspace=[0-9]+ arena_peak=[0-9]+ arena_exhausted=0 decoded=1'
    bounded_admission_used = $tty -match 'SAVE_PREVIEW_MEMORY schema=1 phase=decode query=0 kernel_free=[0-9]+ reserve=8388608 additional=327680 admitted=1'
    only_original_save = @(Get-ChildItem -LiteralPath (Split-Path -Parent $saveCopy) -Filter '*.omwsave').Count -eq 1
    ordinary_load_menu = '''))
    edits.append(('# Native session and two map restores are required; closed save-pixel comparison is a separate gate.',
        '# Host-ended completion is reported separately from this scoped load/thumbnail check.'))
    derive('scripts/run-save-preview-roundtrip-rpcs3-wp1399.ps1', 'scripts/run-save-preview-budget-rpcs3-wp1422.ps1', edits)
    for name in ('scripts/invoke-shared-rpcs3.ps1', 'scripts/rpcs3-process-guard.ps1',
        'scripts/run-native-session-rpcs3-wp1390.ps1', 'tools/send_pad_command_wp1370.py',
        'tools/prepare_rpcs3_virtual_pad_profile.py', 'tools/write_ps3_pregame_display_record_wp1209.py',
        'scripts/invoke-save-preview-budget-wp1422.ps1'):
        watch(ROOT/name)
    watch(__file__)
    report = dict(work_package='WP-1422', scope='One ordinary load, two Load menu visits, native preview capture',
        derivations=derivations, checked_files_sha256=checked, runtime_tested=False, no_live_guest_reads=True)
    report_path = ROOT/'reports/input/wp1422-runtime-inputs-v1.json'
    assert not report_path.exists(); report_path.write_bytes((json.dumps(report, indent=2)+'\n').encode())
    print('WP1422_RUNTIME_PREPARED payloads=399 save=WP1419-original menu_first=1')


if __name__ == '__main__': main()
