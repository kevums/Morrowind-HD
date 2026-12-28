"""Seal closed cache observations while retaining the rejected strict comparison."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    output=ROOT/'reports/input/wp1413-completion-v1.json';assert not output.exists()
    checked={}
    def local(p):
        p=str(p)
        if p.startswith('/mnt/f/'):return Path('F:/'+p[7:])
        if p.startswith('/home/'):return Path('//wsl.localhost/Ubuntu-24.04'+p)
        return Path(p)
    def read(p,h=None):
        p=local(p).resolve(strict=True);raw=p.read_bytes();actual=hashlib.sha256(raw).hexdigest()
        assert h is None or h==actual,str(p);checked[str(p)]=actual;return raw
    def load(p):return json.loads(read(p))
    loader=load(ROOT/'reports/input/wp1413-loader-mono-review-v1.json')
    attribution=load(ROOT/'reports/input/wp1413-startup-attribution-v1.json')
    comparison=load(ROOT/'reports/input/wp1413-cache-observation-v1.json')
    workload=load(ROOT/'reports/input/wp1413-workload-review-v1.json')
    visual=load(ROOT/'reports/input/wp1413-visual-review-v1.json')
    audit_path=ROOT/'reports/renderer/wp1413-startup-ref-cache-native-audit-v1.json';audit=load(audit_path)
    assert loader['scoped_checks_passed'] and len(loader['checks'])==62 and attribution['complete_startup_trace']
    assert comparison['cache_accounting_passed'] and comparison['same_owned_goty_inputs']
    assert not comparison['same_script_workload'] and not comparison['strict_comparison_passed']
    assert not comparison['controlled_speedup_established'] and workload['strict_gate_retained']
    assert comparison['startup_reduction_fraction']>0
    assert visual['first_interior_and_name_prompt_visually_verified'] and visual['inspected_after_runtime_closure']
    assert audit['verification_passed'] and audit['shared_reference_cache_verified']
    closure=load(Path(loader['evidence'])/'host-closure.json')
    assert closure['exit_code']==0 and closure['owned_processes_stopped'] and not closure['rpcs3_running']
    assert closure['exclusive_lease_probe_passed'] and closure['lock_retained']
    for report in (loader,attribution,comparison,visual,workload):
        for p,h in report['checked_files_sha256'].items():read(p,h)
    native=load(audit['native_identity']);read(audit['native_identity'],audit['native_identity_sha256'])
    for name in ('source_manifest','host_result','compiler_result'):read(native[name],native[name+'_sha256'])
    iso=ROOT/'artifacts/diagnostics/wp1413-startup-ref-cache-isolated-nativepack-v1'
    boot=load(iso/'boot-isolation.json');assert boot['native_audit_sha256']==checked[str(audit_path)]
    read(iso/'EBOOT.BIN',loader['eboot_sha256']);read(iso/'openmw-wp1413-runtime-linked.elf',boot['linked_sha256'])
    d=load(ROOT/'reports/input/wp1413-runtime-derivation-v1.json')
    for row in d['derivations']:
        text=read(ROOT/row['source'],row['source_sha256']).decode().replace('\r\n','\n')
        for change in row['changes']:
            assert text.count(change['old'])==change['count'];text=text.replace(change['old'],change['new'])
        assert text.encode()==read(ROOT/row['path'],row['sha256'])
    observation=load(ROOT/'reports/input/wp1413-observation-derivation-v1.json')
    text=read(observation['source'],observation['source_sha256']).decode().replace('\r\n','\n')
    for change in observation['changes']:
        assert text.count(change['old'])==change['count'];text=text.replace(change['old'],change['new'])
    assert text.encode()==read(observation['output'],observation['output_sha256'])
    for directory in ('tools','scripts','tests/renderer','overlays/openmw-0.51.0'):
        for p in (ROOT/directory).glob('*1413*'):
            if p.is_file():read(p)
    for name in ('platform/ps3/world/StartupReferenceCache.hpp','docs/wp1413-startup-reference-cache.md',
        'reports/input/wp1413-loader-mono-session-v1.out','reports/input/wp1413-native-tool-derivation-v1.json'):
        read(ROOT/name)
    result=dict(work_package='WP-1413',native_candidate_built=True,native_audit_passed=True,
        eboot_sha256=loader['eboot_sha256'],native_identity_sha256=audit['native_identity_sha256'],
        runtime_session_id=closure['session_id'],all_owned_sessions_closed=True,scoped_runtime_checks=62,
        cache_accounting_verified=True,same_script_workload=False,strict_comparison_passed=False,
        controlled_speedup_established=False,first_interior_and_name_prompt_visually_verified=True,
        control_startup_seconds=comparison['control_startup_seconds'],candidate_startup_seconds=comparison['candidate_startup_seconds'],
        startup_reduction_fraction=comparison['startup_reduction_fraction'],cache_payload_bytes=comparison['cache']['bytes'],
        hardware_package_changed=False,latest_hardware_package='WP1410 v2.51',
        physical_ps3_tested=False,hardware_freeze_resolved=False,full_chargen_complete=False,full_goal_complete=False,
        files_rehashed=len(checked),checked_files_sha256=checked)
    output.write_bytes((json.dumps(result,indent=2)+'\n').encode());print('WP1413_SEALED files='+str(len(checked)))


if __name__=='__main__':main()
