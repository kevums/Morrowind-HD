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
    native = ROOT/'artifacts/diagnostics/wp1422-save-preview-budget-isolated-nativepack-v2'
    boot = read(native/'boot-isolation.json')
    audit_path = watch(ROOT/'reports/renderer/wp1422-save-preview-budget-link-audit-v2.json', boot['native_audit_sha256'])
    audit = read(audit_path)
    assert audit['verification_passed'] and boot['native_identity_sha256'] == audit['native_identity_sha256']
    eboot = watch(native/'EBOOT.BIN', boot['eboot_sha256'])
    save = watch(ROOT/'artifacts/diagnostics/wp1419-intro-route-live-0001/stage/USRDIR/userdata/openmw/saves/1/Day_1___16_Last_Seed_11_p_m_.omwsave')
    assert save.stat().st_size == 145524
    out = ROOT/'artifacts/diagnostics/wp1422-save-preview-runtime-fixture-v2'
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
    for name in ('scripts/wp1422-vgamepad-ui.py', 'tools/prepare_save_preview_selection_wp1422.py', 'scripts/run-save-preview-budget-rpcs3-wp1422.ps1'):
        watch(ROOT/name)
    for name in ('scripts/invoke-shared-rpcs3.ps1', 'scripts/rpcs3-process-guard.ps1',
        'scripts/run-native-session-rpcs3-wp1390.ps1', 'tools/send_pad_command_wp1370.py',
        'tools/prepare_rpcs3_virtual_pad_profile.py', 'tools/write_ps3_pregame_display_record_wp1209.py',
        'scripts/invoke-save-preview-budget-v2-wp1422.ps1'):
        watch(ROOT/name)
    watch(__file__)
    report = dict(work_package='WP-1422', scope='One ordinary load, two Load menu visits, native preview capture',
        derivations=derivations, checked_files_sha256=checked, runtime_tested=False, no_live_guest_reads=True)
    report_path = ROOT/'reports/input/wp1422-runtime-inputs-v2.json'
    assert not report_path.exists(); report_path.write_bytes((json.dumps(report, indent=2)+'\n').encode())
    print('WP1422_RUNTIME_PREPARED payloads=399 save=WP1419-original menu_first=1')


if __name__ == '__main__': main()
