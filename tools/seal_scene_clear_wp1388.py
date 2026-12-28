"""Seal the scene-cleanup candidate and the evidence motivating its runtime test."""
import difflib
import json
from pathlib import Path
import re

from prepare_scene_clear_wp1388 import ROOT, digest, transform, clear_body, REPORTER


def main():
    output=ROOT/'reports/input/wp1388-scene-clear-candidate-v1.json'; assert not output.exists()
    checked={}
    def watch(path,expected=None):
        path=Path(path)
        if not path.is_absolute(): path=ROOT/path
        path=path.resolve(strict=True); h=digest(path)
        assert expected is None or h==expected,str(path)
        checked[str(path)]=h; return path
    def read(path): return json.loads(watch(path).read_bytes())
    audit=read('reports/renderer/wp1388-scene-clear-native-audit-v1.json')
    assert audit['verification_passed'] and audit['import_count']==585
    for p,h in audit['checked_files_sha256'].items():
        assert digest(p)==h,p
    native=read(watch(audit['native_identity'],audit['native_identity_sha256']))
    assert (native['rebuilt_game_objects'],native['retained_game_objects'])==(1,43)
    manifest=read(watch(native['source_manifest'],native['source_manifest_sha256']))
    control=watch(manifest['control'],manifest['control_sha256']).read_text()
    candidate=watch(manifest['candidate'],manifest['candidate_sha256']).read_text()
    assert transform(control)==candidate
    assert candidate.replace(REPORTER,'').replace(clear_body(candidate),clear_body(control))==control
    relative=manifest['relative']
    patch=''.join(difflib.unified_diff(control.splitlines(True),candidate.splitlines(True),
        fromfile='a/'+relative,tofile='b/'+relative))
    assert watch(manifest['patch'],manifest['patch_sha256']).read_text()==patch
    host=read(watch(native['host_result'],native['host_result_sha256']))
    for p,h in host['checked_files_sha256'].items(): watch(p,h)
    assert host['host_tests_passed'] and host['actual_scene_clear_body'] and host['asan_ubsan_passed']
    assert host['desktop_unchanged']
    assert host['variants']['ps3-control']['exit_code']==1
    assert host['variants']['ps3-candidate']['exit_code']==0
    assert len(re.findall(r'WP1388_CASE cells=\d+ passed=1',host['variants']['ps3-candidate']['stdout']))==3
    for label in ('native','isolation'):
        derivation=read('reports/input/wp1388-'+label+'-tool-derivation.json')
        assert derivation['passed'] and derivation['generated_tools_reconstructed']==3
        for row in derivation['derivations']:
            text=watch(row['source'],row['source_sha256']).read_text()
            for change in row['changes']:
                assert text.count(change['old'])==change['count']; text=text.replace(change['old'],change['new'])
            assert text.encode()==watch(row['output'],row['output_sha256']).read_bytes()
    isolation=read('reports/input/wp1388-scene-clear-isolation-v1.json')
    isolated=ROOT/'artifacts/diagnostics/wp1388-scene-clear-isolated-nativepack-v1'
    boot=read(isolated/'boot-isolation.json')
    assert isolation['passed'] and isolation['isolation_exact'] and isolation['executable_sections_unchanged']==5
    assert boot['native_identity_sha256']==isolation['native_identity_sha256']==audit['native_identity_sha256']
    assert boot['native_audit_sha256']==digest(ROOT/'reports/renderer/wp1388-scene-clear-native-audit-v1.json')
    assert boot['fresh_profile']=='OPENMWPS3-W1388'
    for line in watch(isolated/'SHA256SUMS').read_text().splitlines():
        h,p=line.split('  ',1); watch(p,h)
    evidence=read('reports/input/wp1388-memory-evidence-v1.json')
    tty=watch('reports/runtime/wp1387-tutorial-rpcs3-0001/TTY.log',evidence['tty_sha256']).read_text()
    lines=tty.splitlines()
    for row in evidence['selected_memory_observations']: assert lines[row['line']-1]==row['text']
    load=tty.split('Reading save file Day_2___17_Last_Seed_3_p_m_.omwsave',1)[1]
    updates=[dict(re.findall(r'([a-z_]+)=([^ ]+)',s)) for s in load.splitlines()
             if s.startswith('OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE ')]
    assert len(updates)==evidence['post_reload_residency_updates']==1176
    assert all(s['memory_blocked']=='1' and s['activated']=='0' and s['after_available']=='2990080' for s in updates)
    trims=[row['text'] for row in evidence['selected_memory_observations'] if row['text'].startswith('OPENMW_PS3_EXTERIOR_ALLOCATOR_TRIM ')]
    last=dict(re.findall(r'([a-z_]+)=([^ ]+)',trims[-1]))
    assert int(last['after_free'])==evidence['last_departing_interior_heap_free']==19592256
    assert int(last['after_available'])==evidence['last_departing_interior_kernel_free']==10854400
    package=watch('artifacts/updates/wp1385-v2.47-controller-release/openmw-ps3-wp1385-v2.47-controller-release-update.gnpdrm.pkg',
                  '314c40f997e459d0ceda49128dfe0a51288d395862a63c92440b39d2f7086e02')
    for name in ('tools/prepare_scene_clear_wp1388.py','tools/check_scene_clear_wp1388.py',
                 'tools/compile_scene_clear_wp1388.py','tools/derive_scene_clear_native_wp1388.py',
                 'tools/derive_scene_clear_isolation_wp1388.py','tools/seal_scene_clear_wp1388.py',
                 'docs/wp1388-scene-clear-reclaim.md','docs/current-handoff.md',
                 'reports/input/wp1388-native-compile-v1.log','reports/input/wp1388-native-link-v1.log',
                 'reports/input/wp1388-isolation-v1.log'): watch(name)
    result=dict(work_package='WP-1388',native_candidate_verified=True,full_port_goal_status='active',
        native_identity_sha256=audit['native_identity_sha256'],native_files_rehashed=audit['files_rehashed'],
        isolated_eboot=str(isolated/'EBOOT.BIN'),isolated_eboot_sha256=digest(isolated/'EBOOT.BIN'),
        rebuilt_game_objects=1,retained_game_objects=43,dependency_count=887,
        generated_tools_reconstructed=6,patch_reconstructed=True,activation_policy_unchanged=True,
        source_restored=True,host_reclamation_order_passed=True,host_cases=3,desktop_unchanged=True,
        kernel_and_allocator_memory_distinguished=True,latest_hardware_package=str(package),
        native_runtime_tested=False,visual_reload_fixed=False,physical_ps3_evidence=False,
        hardware_freeze_resolved=False,hardware_package_promoted=False,production_baseline_promoted=False,
        checked_files_sha256=checked)
    output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps({k:v for k,v in result.items() if k!='checked_files_sha256'},indent=2))


if __name__=='__main__': main()
