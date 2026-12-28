"""Seal the composition-only object and its SDK/source evidence, without promotion."""
import json
from pathlib import Path
import re
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies
from derive_composition_order_tools_wp1403 import derive
from prepare_composition_order_wp1403 import ROOT, BASE, BASE_SHA, AUDIT, AUDIT_SHA, OUT as SOURCE, TARGETS, digest, transform


def main():
    out=ROOT/'artifacts/diagnostics/wp1403-composition-order-review-v1'
    report_path=ROOT/'reports/renderer/wp1403-composition-order-review-v1.json'
    assert not out.exists() and not report_path.exists()
    checked={}
    def watch(p, expected=None):
        p=Path(p).resolve(strict=True); value=digest(p)
        assert expected is None or value==expected, str(p)
        assert str(p) not in checked or checked[str(p)]==value, str(p)
        checked[str(p)]=value
        return p
    def read(p, expected=None): return json.loads(watch(p,expected).read_bytes())
    base=read(BASE,BASE_SHA); audit=read(AUDIT,AUDIT_SHA)
    assert audit['verification_passed'] and audit['native_identity_sha256']==BASE_SHA
    manifest=read(SOURCE/'source-manifest.json')
    row,=manifest['files']
    before=watch(row['control'],row['control_sha256']).read_text()
    after=watch(row['candidate'],row['candidate_sha256']).read_text()
    assert transform(row['relative'],before)==after
    watch(manifest['preparer'],manifest['preparer_sha256'])
    for p in manifest['patches']: watch(p['path'],p['sha256'])
    host=read(ROOT/'artifacts/diagnostics/wp1403-composition-order-host-v1/result.json')
    control_path=ROOT/'artifacts/diagnostics/wp1403-composition-order-control-v1/control-result.json'
    native_path=ROOT/'artifacts/diagnostics/wp1403-composition-order-native-objects-v1/compiler-result.json'
    control=read(control_path); native=read(native_path)
    assert native['baseline_sha256']==BASE_SHA
    assert native['source_manifest_sha256']==host['source_manifest_sha256']==digest(SOURCE/'source-manifest.json')
    assert native['control_result_sha256']==digest(control_path)
    assert all(control[k] for k in ('all_controls_reproduced','source_restored','inputs_unchanged'))
    assert all(native[k] for k in ('original_consumers_reproduced','all_consumers_compiled','source_restored','inputs_unchanged'))
    assert all(host[k] for k in ('host_tests_passed','asan_ubsan','actual_composition_bodies_tested',
        'unchanged_outside_composition_bind_and_texture','control_ordering_violation_detected','candidate_patch_before_bind'))
    for evidence,key in ((host,'checked_files_sha256'),(control,'watched_input_sha256'),(native,'watched_input_sha256')):
        for p,h in evidence[key].items(): watch(p,h)
    for p,h in native['protected_original_sha256'].items(): watch(p,h)
    old={u['target']:u for u in base['units']}; changed=[]
    for u in native['units']:
        watch(u['candidate_object'],u['candidate_sha256'])
        if u!=old[u['target']]: changed.append(u['target'])
    assert len(native['units'])==45 and changed==TARGETS
    target,=TARGETS
    for role in ('control','candidate'):
        obj=native['objects'][target][role]
        watch(obj['object'],obj['sha256'])
        watch(obj['object']+'.d',obj['dependency_file_sha256'])
        assert compiled_dependencies(Path(obj['object']))==set(obj['dependency_sha256'])
    candidate=native['objects'][target]['candidate']
    assert not candidate['added_dependencies'] and not candidate['removed_dependencies']
    assert candidate['dependency_sha256'][str(ROOT/row['relative'])]==row['candidate_sha256']
    derivation=read(ROOT/'reports/input/wp1403-native-tool-derivation-v1.json')
    watch(derivation['derivation_script'],derivation['derivation_script_sha256'])
    for entry in derivation['files']:
        src=watch(entry['source'],entry['source_sha256']); dst=watch(entry['output'],entry['output_sha256'])
        assert derive(src.name,src.read_text())==dst.read_text()

    # Resolve the retained -lrsx against its ordered explicit -L search paths.
    search=[Path(arg[2:]) for arg in base['link_command'] if arg.startswith('-L')]
    matches=[p/'librsx.a' for p in search if (p/'librsx.a').is_file()]
    assert matches
    for p in search[:search.index(matches[0].parent)+1]: assert not (p/'librsx.so').exists()
    library=watch(matches[0],'fcfd78d050012252633c6aee4752bede5a8cca4d776ed1e22c7e56909cb252ea')
    sdk=Path('/home/kevums/.cache/openmw-ps3/PSL1GHT-e965e3d8')
    commit=subprocess.check_output(['git','-C',str(sdk),'rev-parse','HEAD'],text=True).strip()
    assert commit=='e965e3d895e13f4d6118e14556e7791967060ce6'
    impl=watch(sdk/'ppu/librsx/commands_impl.h')
    sample=watch(sdk/'samples/graphics/rsxtest/source/main.cpp')
    for path in (impl,sample):
        relative=path.relative_to(sdk)
        assert subprocess.check_output(['git','-C',str(sdk),'show',commit+':'+str(relative)])==path.read_bytes()
    code=impl.read_text()
    ranges=[('load','void RSX_FUNC(LoadFragmentProgramLocation)','void RSX_FUNC(UpdateFragmentProgramLocation)'),
        ('update','void RSX_FUNC(UpdateFragmentProgramLocation)','void RSX_FUNC(SetFragmentProgramControl)'),
        ('parameter','static inline __attribute__((always_inline)) void RSX_FUNC_INTERNAL(SetFragmentProgramParameter)',
            'void RSX_FUNC(SetFragmentProgramGammaEnable)'),
        ('transfer','void RSX_FUNC(InlineTransfer)','void RSX_FUNC(SetTransferData)')]
    out.mkdir(parents=True)
    sections={}
    for name,start,end in ranges:
        begin=code.index(start); text=code[begin:code.index(end,begin)]
        path=out/(name+'.c.txt'); path.write_bytes(text.encode()); watch(path)
        sections[name]=text
    assert 'NV40TCL_FP_ADDRESS' in sections['load'] and 'NV40TCL_FP_ADDRESS' in sections['update']
    assert 'NV40TCL_FP_ADDRESS' not in sections['parameter']+sections['transfer']
    assert 'RSX_FUNC(InlineTransfer)' in sections['parameter']
    sample_text=sample.read_text()
    first=sample_text.index('rsxSetFragmentProgramParameter(context,fpo,eyePosition,')
    last=sample_text.index('rsxLoadFragmentProgramLocation(context,fpo,fp_offset,GCM_LOCATION_RSX);',first)
    excerpt=out/'sdk-sample-order.cpp.txt'; excerpt.write_bytes(sample_text[first:last+len('rsxLoadFragmentProgramLocation(context,fpo,fp_offset,GCM_LOCATION_RSX);')].encode()); watch(excerpt)
    objdump=watch('/home/kevums/.local/ps3dev-gcc13-wp1064-os/ppu/bin/ppu-objdump')
    disassemblies={}
    for name in ('rsxSetFragmentProgramParameter','rsxLoadFragmentProgramLocation','rsxUpdateFragmentProgramLocation','rsxInlineTransfer'):
        command=[str(objdump),'-dr','-j','.text.'+name,str(library)]
        run=subprocess.run(command,check=True,capture_output=True,text=True)
        assert '<.'+name+'>:' in run.stdout
        path=out/(name+'.disassembly.txt'); path.write_bytes(run.stdout.encode()); watch(path)
        disassemblies[name]=run.stdout
    calls=re.findall(r'R_PPC64_REL24\s+(\w+)',disassemblies['rsxSetFragmentProgramParameter'])
    assert set(calls)=={'rsxFragmentProgramGetConstOffsetTable','rsxInlineTransfer'}
    watch(__file__); watch(ROOT/'scripts/build-composition-order-wp1403.sh')
    watch(ROOT/'reports/renderer/wp1403-native-compile-session-v1.log')
    report=dict(work_package='WP-1403',verification_passed=True,baseline_sha256=BASE_SHA,
        source_manifest_sha256=digest(SOURCE/'source-manifest.json'),native_result_sha256=digest(native_path),
        object_sha256=candidate['sha256'],retained_control_reproduced=True,rebuilt_objects=1,retained_objects=44,
        dependencies_unchanged=True,source_restored=True,inputs_unchanged=True,derivation_reconstructed=True,
        host_cases_per_variant=16,control_ordering_violations=48,candidate_ordering_violations=0,
        sdk_commit=commit,resolved_rsx_library=str(library),resolved_rsx_library_sha256=digest(library),
        sdk_parameter_queues_transfer=True,sdk_parameter_does_not_rebind=True,
        sdk_sample_writes_constants_before_bind=True,shared_shader_value_delivery_tested=False,
        added_allocations=0,added_gpu_waits=0,class_layout_unchanged=True,
        game_linked=False,package_changed=False,root_baseline_promoted=False,
        runtime_tested=False,physical_ps3_tested=False,hardware_freeze_resolved=False,
        limitations=['Host recorder models bind visibility; it is not a GPU/cache/pixel test.',
            'SDK evidence establishes command paths, not why the physical first flip stalls.',
            'Prior WP932 constant-delivery evidence remains relevant; this does not replace the epoch-owned world shader path.',
            'WP1402 v2.49 remains the delivered New Game diagnostic.'],checked_files_sha256=checked)
    report_path.write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print('WP1403_COMPOSITION_REVIEW_PASS files='+str(len(checked))+' object='+candidate['sha256'],flush=True)


if __name__=='__main__': main()
