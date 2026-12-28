"""Test actual composition bodies and preserve their narrow source delta."""
import json
from pathlib import Path
import re
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies
from prepare_composition_order_wp1403 import ROOT, OUT as SOURCE, digest, transform


def body(text, name, following):
    begin = text.index('    void RsxRenderDevice::'+name)
    end = text.index('    void RsxRenderDevice::'+following, begin)
    return text[begin:end]


def main():
    out = ROOT/'artifacts/diagnostics/wp1403-composition-order-host-v1'
    assert not out.exists()
    checked = {}
    def watch(p, expected=None):
        p = Path(p).resolve(strict=True)
        value = digest(p)
        assert expected is None or value == expected, str(p)
        checked[str(p)] = value
        return p
    manifest = SOURCE/'source-manifest.json'
    m = json.loads(watch(manifest).read_bytes())
    row = m['files'][0]
    texts = {role:watch(row[role], row[role+'_sha256']).read_text() for role in ('control','candidate')}
    assert transform(row['relative'], texts['control']) == texts['candidate']
    methods = [('bindCompositionPipeline()', 'bindUploadPipeline('),
        ('bindTexture(const RenderTarget&', 'drawTriangle()'),
        ('drawCompositionQuad(', 'drawColorTargetFrame()')]
    selected = {role:''.join(body(text, *names) for names in methods) for role,text in texts.items()}
    # No display mode, flip/wait, shader binary, allocation, or class-layout edit.
    outside = {}
    for role,text in texts.items():
        for names in methods: text = text.replace(body(text, *names), '')
        outside[role] = text
    assert outside['control'] == outside['candidate']
    # Both existing diagnostic and production callers bind once before drawing.
    assert texts['candidate'].count('        bindCompositionPipeline();') == 8
    assert texts['candidate'].count('        bindTexture(target, depthTexture);') == 1
    out.mkdir(parents=True)
    source = watch(ROOT/'tests/renderer/composition_order_wp1403.cpp')
    runs=[]
    tokens=sorted(set(re.findall(r'\bGCM_\w+', selected['control'])))
    constants=out/'constants.inc'
    # Distinct harmless host values: values themselves are not being changed or
    # accepted as RSX register encoding by this call-order test.
    constants.write_bytes(('\n'.join(f'constexpr std::uint32_t {name} = {i%29+1};'
        for i,name in enumerate(tokens))+'\n').encode())
    watch(constants)
    for role, text in selected.items():
        directory=out/role; directory.mkdir()
        inc=directory/'body.inc'; inc.write_bytes(text.encode()); watch(inc)
        obj=directory/'test.o'; executable=directory/'test'
        flags=['-std=c++20','-O1','-g','-Wall','-Wextra','-Werror',
            '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie']
        command=['g++',*flags,'-DWP1403_BODY="'+str(inc)+'"',
            '-DWP1403_CONSTANTS="'+str(constants)+'"','-MD','-MF',str(obj)+'.d',
            '-c',str(source),'-o',str(obj)]
        subprocess.run(command,check=True)
        link=['g++','-fsanitize=address,undefined','-no-pie',str(obj),'-o',str(executable)]
        subprocess.run(link,check=True)
        run=subprocess.run([str(executable),role],capture_output=True,text=True)
        (directory/'stdout.txt').write_bytes(run.stdout.encode())
        (directory/'stderr.txt').write_bytes(run.stderr.encode())
        assert run.returncode==0 and not run.stderr,(run.returncode,run.stdout,run.stderr)
        assert f'WP1403_COMPOSITION_HOST_PASS variant={role} cases=16 ' in run.stdout
        for p in compiled_dependencies(obj): watch(p)
        for p in directory.iterdir(): watch(p)
        runs.append(dict(role=role,compile_command=command,link_command=link,stdout=run.stdout))
        print(run.stdout,end='',flush=True)
    watch(__file__); watch(ROOT/'tools/prepare_composition_order_wp1403.py')
    result=dict(work_package='WP-1403',source_manifest_sha256=digest(manifest),
        host_tests_passed=True,asan_ubsan=True,actual_composition_bodies_tested=True,
        unchanged_outside_composition_bind_and_texture=True,class_layout_unchanged=True,
        control_ordering_violation_detected=True,candidate_patch_before_bind=True,
        modeled_binding_visibility=True,physical_ps3_tested=False,runtime_tested=False,
        hardware_freeze_resolved=False,checked_files_sha256=checked,compiler_runs=runs)
    (out/'result.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())


if __name__=='__main__': main()
