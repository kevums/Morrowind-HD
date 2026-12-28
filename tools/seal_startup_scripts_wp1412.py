"""Seal the diagnostic result, preserving the distinction from a hardware fix."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    output=ROOT/'reports/input/wp1412-completion-v1.json'; assert not output.exists()
    checked={}
    def path(p):
        p=str(p)
        if p.startswith('/mnt/f/'): return Path('F:/'+p[7:])
        if p.startswith('/home/'): return Path('//wsl.localhost/Ubuntu-24.04'+p)
        return Path(p)
    def read(p,h=None):
        p=path(p).resolve(strict=True); raw=p.read_bytes(); actual=hashlib.sha256(raw).hexdigest()
        assert h is None or actual==h,str(p); checked[str(p)]=actual; return raw
    def load(p): return json.loads(read(p))
    loader=load(ROOT/'reports/input/wp1412-loader-mono-review-v1.json')
    scripts=load(ROOT/'reports/input/wp1412-startup-attribution-v1.json')
    visual=load(ROOT/'reports/input/wp1412-visual-review-v1.json')
    audit=load(ROOT/'reports/renderer/wp1412-startup-scripts-native-audit-v1.json')
    assert loader['scoped_checks_passed'] and len(loader['checks'])==62 and scripts['complete_startup_trace']
    assert scripts['eboot_sha256']==loader['eboot_sha256']
    assert visual['first_interior_and_name_prompt_visually_verified'] and visual['inspected_after_runtime_closure']
    assert audit['verification_passed'] and audit['shared_startup_trace_verified'] and audit['cell_load_diagnostics_retained']
    closure=load(Path(loader['evidence'])/'host-closure.json')
    assert closure['exit_code']==0 and closure['owned_processes_stopped'] and not closure['rpcs3_running']
    assert closure['exclusive_lease_probe_passed'] and closure['lock_retained']
    for report in (loader,scripts,visual):
        for p,h in report['checked_files_sha256'].items(): read(p,h)
    native=load(audit['native_identity']); assert hashlib.sha256(read(audit['native_identity'])).hexdigest()==audit['native_identity_sha256']
    for name in ('source_manifest','host_result','compiler_result'):
        read(native[name],native[name+'_sha256'])
    iso=ROOT/'artifacts/diagnostics/wp1412-startup-scripts-isolated-nativepack-v1'
    boot=load(iso/'boot-isolation.json')
    assert boot['native_audit_sha256']==checked[str((ROOT/'reports/renderer/wp1412-startup-scripts-native-audit-v1.json').resolve())]
    read(iso/'EBOOT.BIN',loader['eboot_sha256']); read(iso/'openmw-wp1412-runtime-linked.elf',boot['linked_sha256'])
    derivation=load(ROOT/'reports/input/wp1412-runtime-derivation-v1.json')
    for row in derivation['derivations']:
        text=read(ROOT/row['source'],row['source_sha256']).decode().replace('\r\n','\n')
        for edit in row['changes']:
            assert text.count(edit['old'])==edit['count']; text=text.replace(edit['old'],edit['new'])
        assert text.encode()==read(ROOT/row['path'],row['sha256'])
    for directory in ('tools','scripts','tests/renderer','platform/ps3/diagnostics','overlays/openmw-0.51.0'):
        for p in (ROOT/directory).glob('*1412*'):
            if p.is_file(): read(p)
    for name in ('docs/wp1412-startup-script-profile.md','reports/input/wp1412-loader-mono-session-v1.out',
        'reports/input/wp1412-native-tool-derivation-v1.json','reports/input/wp1412-audit-tool-derivation-v1.json',
        'reports/input/wp1412-link-recovery-v1.json'):
        read(ROOT/name)
    result=dict(work_package='WP-1412',native_diagnostic_built=True,native_audit_passed=True,
        native_identity_sha256=audit['native_identity_sha256'],eboot_sha256=loader['eboot_sha256'],
        runtime_session_id=closure['session_id'],all_owned_sessions_closed=True,
        startup_attribution_verified=True,scoped_runtime_checks=62,first_interior_and_name_prompt_visually_verified=True,
        hardware_package_changed=False,latest_hardware_package='WP1410 v2.51',
        hardware_freeze_resolved=False,full_chargen_complete=False,full_goal_complete=False,
        optimization_applied=False,physical_ps3_tested=False,files_rehashed=len(checked),checked_files_sha256=checked)
    output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1412_SEALED files='+str(len(checked))+' runtime_checks=62 hardware_package_changed=0')


if __name__=='__main__': main()
