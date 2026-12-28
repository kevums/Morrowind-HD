"""Seal the validated tutorial candidate and reproducible source/tool changes."""
import difflib
import json
from pathlib import Path

from prepare_tutorial_prompts_wp1386 import ROOT,digest,transform


def main():
    output=ROOT/'reports/input/wp1386-tutorial-candidate-summary-v1.json'
    assert not output.exists()
    checked={}
    def watch(path,expected=None):
        name=str(path).replace('\\','/')
        if name.startswith('F:/'): name='/mnt/f/'+name[3:]
        path=Path(name)
        if not path.is_absolute(): path=ROOT/path
        path=path.resolve(strict=True); value=digest(path)
        assert expected is None or value==expected,str(path)
        checked[str(path)]=value
        return path
    def read(path): return json.loads(watch(path).read_bytes())
    audit=read('reports/renderer/wp1386-tutorial-prompts-native-audit-v1.json')
    assert audit['verification_passed'] and audit['import_count']==585
    identity=read(watch(audit['native_identity'],audit['native_identity_sha256']))
    assert (identity['rebuilt_game_objects'],identity['retained_game_objects'])==(1,43)
    manifest=read(watch(identity['source_manifest'],identity['source_manifest_sha256']))
    control=watch(manifest['control'],manifest['control_sha256']).read_text()
    candidate=watch(manifest['candidate'],manifest['candidate_sha256']).read_text()
    assert transform(control)==candidate
    relative=manifest['relative']
    patch=''.join(difflib.unified_diff(control.splitlines(True),candidate.splitlines(True),
        fromfile='a/'+relative,tofile='b/'+relative))
    assert watch('overlays/openmw-0.51.0/wp1386-ps3-controller-tutorial-prompts.patch').read_text()==patch
    watch(manifest['preparer'],manifest['preparer_sha256'])
    host=read(watch(identity['host_result'],identity['host_result_sha256']))
    assert host['host_tests_passed'] and host['asan_ubsan_passed'] and host['desktop_unchanged']
    assert len(host['variants']['ps3-candidate']['cases'])==14
    for name,value in host['checked_files_sha256'].items(): watch(name,value)
    content=read('reports/input/wp1386-owned-tutorial-content.json')
    assert content['passed'] and content['master_unchanged']
    watch(content['master'],content['master_sha256'])
    watch('tools/check_tutorial_content_wp1386.py',content['checker_sha256'])
    derivation=read('reports/input/wp1386-native-tool-derivation-v2.json')
    assert derivation['passed'] and derivation['generated_tools_reconstructed']==4
    for target,value in derivation['outputs_sha256'].items():
        changes=[r for r in derivation['replacements'] if r['target']==target]
        source=changes[0]['source']
        text=watch(source,derivation['sources_sha256'][source]).read_text()
        for row in changes:
            assert text.count(row['old'])==row['count']; text=text.replace(row['old'],row['new'])
        assert text.encode()==watch(target,value).read_bytes()
    isolation_derivation=read('reports/input/wp1386-isolation-tool-derivation.json')
    for row in isolation_derivation['derivations']:
        text=watch(row['source'],row['source_sha256']).read_text()
        for change in row['changes']:
            assert text.count(change['old'])==change['count']; text=text.replace(change['old'],change['new'])
        assert text.encode()==watch(row['output'],row['output_sha256']).read_bytes()
    isolated=ROOT/'artifacts/diagnostics/wp1386-tutorial-prompts-isolated-nativepack-v1'
    boot=read(isolated/'boot-isolation.json')
    review=read('reports/input/wp1386-tutorial-isolation-v1.json')
    assert review['passed'] and review['isolation_exact'] and review['executable_sections_unchanged']==5
    assert boot['native_identity_sha256']==review['native_identity_sha256']==audit['native_identity_sha256']
    assert boot['native_audit_sha256']==digest(ROOT/'reports/renderer/wp1386-tutorial-prompts-native-audit-v1.json')
    assert boot['fresh_profile']=='OPENMWPS3-W1386'
    watch(isolated/'openmw-wp1386-runtime-linked.elf',review['isolated_sha256'])
    for line in watch(isolated/'SHA256SUMS').read_text().splitlines():
        value,path=line.split('  ',1); watch(path,value)
    failed=read('artifacts/diagnostics/wp1386-tutorial-prompts-native-v1/compiler-result.json')
    assert failed['original_consumers_reproduced'] and not failed['all_consumers_compiled']
    assert failed['source_restored'] and failed['inputs_unchanged'] and 'error' in failed
    old_host=read('artifacts/diagnostics/wp1386-tutorial-prompts-host-v1/result.json')
    for name in ('prepare_tutorial_prompts_wp1386.py','check_tutorial_prompts_wp1386.py','tutorial_prompts_wp1386.cpp'):
        path=watch(ROOT/'artifacts/diagnostics/wp1386-tutorial-prompts-host-v1'/('executed-'+name))
        assert digest(path) in old_host['checked_files_sha256'].values()
    for name in ('tools/derive_tutorial_native_wp1386.py','tools/derive_tutorial_isolation_wp1386.py',
                 'reports/input/wp1386-native-compile-v1.log','reports/input/wp1386-native-compile-v2.log',
                 'reports/input/wp1386-native-link-v1.log',__file__): watch(name)
    result=dict(work_package='WP-1386',passed=True,native_identity_sha256=audit['native_identity_sha256'],
        native_audit_sha256=digest(ROOT/'reports/renderer/wp1386-tutorial-prompts-native-audit-v1.json'),
        isolated_eboot=str(isolated/'EBOOT.BIN'),isolated_eboot_sha256=digest(isolated/'EBOOT.BIN'),
        isolated_linked_sha256=review['isolated_sha256'],fresh_profile=boot['fresh_profile'],
        rebuilt_game_objects=1,retained_game_objects=43,host_cases_passed=14,old_prompt_failures_reproduced=4,
        real_pointer_wrapper_tested=True,owned_tutorial_script_ids_verified=True,
        patch_reconstructed=True,native_tools_reconstructed=4,isolation_tools_reconstructed=3,
        failed_first_native_attempt_preserved=True,native_runtime_tested=False,physical_ps3_evidence=False,
        hardware_freeze_resolved=False,hardware_package_promoted=False,production_baseline_promoted=False,
        checked_files_sha256=checked)
    output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps({k:v for k,v in result.items() if k!='checked_files_sha256'},indent=2))


if __name__=='__main__': main()
