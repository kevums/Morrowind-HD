#!/usr/bin/env python3
"""Compare actual control/candidate submitUi command streams with a recording RSX boundary."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies
from prepare_ui_reuse_current_wp1406 import BASE, BASE_SHA, ROOT, BACKEND, HEADER, DEVICE, digest, methods, foreign_bindings


def body(source, name):
    row, = [r for r in methods(source, 'RsxNativeWorldBackend') if r[0] == name]
    return source[row[1]:row[3]]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    out=args.output.resolve(); assert not out.exists()
    checked={}
    def watch(path, expected=None):
        path=Path(path).resolve(strict=True); h=digest(path)
        assert expected is None or h==expected,str(path)
        checked[str(path)]=h; return path
    def read(path, expected=None): return json.loads(watch(path,expected).read_bytes())
    manifest=read(args.source_root/'source-manifest.json')
    assert manifest['baseline_sha256']==BASE_SHA and manifest['retained_wait_diagnostics']
    base=read(BASE,BASE_SHA)
    watch(manifest['preparer'],manifest['preparer_sha256'])
    for path, expected in manifest['checked_files_sha256'].items(): watch(path, expected)
    rows={r['relative']:r for r in manifest['files']}
    for row in rows.values():
        for role in ('control','candidate'): watch(row[role],row[role+'_sha256'])
    # Audit every program/vertex-constant writing method, including diagnostics.
    audited={}
    for rel,cls,prefix in ((BACKEND,'RsxNativeWorldBackend',''),(DEVICE,'RsxRenderDevice','mNativeWorld.')):
        source=Path(rows[rel]['candidate']).read_text()
        foreign=foreign_bindings(source,cls,('submitUi',))
        assert set(foreign)<=set(manifest['invalidation_methods'][rel])
        audited[rel]=foreign
        for name,_,start,_ in methods(source,cls):
            if name in manifest['invalidation_methods'][rel]:
                assert source[start:].startswith('        '+prefix+'invalidateUiProgramBinding();\n'),name
        control=Path(rows[rel]['control']).read_text()
        if rel==DEVICE:
            assert source.replace('        mNativeWorld.invalidateUiProgramBinding();\n','')==control
        else:
            def without_ui(text):
                return text.replace(body(text,'submitUi'),'SUBMIT_UI\n').replace('        invalidateUiProgramBinding();\n','')
            assert without_ui(source)==without_ui(control)
    controls=dict(base['retained_root_controls'])
    prior=read(base['source_manifest'],base['source_manifest_sha256'])
    for row in prior['files']:
        controls[str(ROOT/row['relative'])]=dict(path=row['candidate'],sha256=row['candidate_sha256'])
    dependencies={}
    def include(relative):
        target=ROOT/relative
        if str(target) in controls:
            row=controls[str(target)]; path=watch(row['path'],row['sha256'])
        else: path=watch(target)
        dependencies[relative]=path
        for inc in re.findall(r'^#include "([^"]+)"',path.read_text(),re.M):
            nested=str((Path(relative).parent/inc))
            normalized=str((ROOT/nested).resolve().relative_to(ROOT))
            if normalized not in dependencies: include(normalized)
    for rel in ('platform/ps3/renderer/NativeWorldBackend.hpp',
        'platform/ps3/renderer/WorldFragmentState.hpp','platform/ps3/renderer/StereoDrawRoutingPolicy.hpp'):
        include(rel)
    out.mkdir(parents=True)
    summaries={}
    for variant in ('control','candidate'):
        tree=out/variant; tree.mkdir()
        for rel,path in dependencies.items():
            dest=tree/rel; dest.parent.mkdir(parents=True,exist_ok=True); dest.write_bytes(path.read_bytes())
        stub=watch(ROOT/'tests/renderer/ui_program_recording_rsxtest_wp1373.hpp')
        (tree/'rsx').mkdir(); (tree/'rsx/rsx.h').write_bytes(stub.read_bytes())
        header=Path(rows[HEADER][variant]).read_text()
        # Only test visibility/vtable plumbing is adapted; fields and inline invalidation stay real.
        header=header.replace('class RsxNativeWorldBackend final : public Renderer::NativeResourceBackend','class RsxNativeWorldBackend')
        header=header.replace(' override','').replace('    private:','    public:')
        header=header.replace('~RsxNativeWorldBackend();','~RsxNativeWorldBackend() = default;')
        dest=tree/HEADER; dest.parent.mkdir(parents=True,exist_ok=True); dest.write_text(header)
        source=Path(rows[BACKEND][variant]).read_text()
        helpers=source[source.index('    Renderer::NativeResourceHandle RsxNativeWorldBackend::makeHandle('):source.index('    bool RsxNativeWorldBackend::uploadGeometry(')]
        texture_boundary=r'''
bool RsxNativeWorldBackend::bindTexture(rsxProgramAttrib* sampler, const TextureResource& resource,
    Renderer::NativeWrapMode s, Renderer::NativeWrapMode t, Renderer::NativeFilterMode min,
    Renderer::NativeFilterMode mag, float aniso, float bias)
{
    if (!sampler || !resource.valid || !resource.pitch || !resource.width || !resource.height
        || !std::isfinite(aniso) || aniso<1.f || !std::isfinite(bias)) return false;
    trace.record("texture_boundary",sampler->index,resource.offset,resource.pitch,resource.width,resource.height,
        resource.depth,resource.mipLevels,static_cast<unsigned>(resource.encoding),
        static_cast<unsigned>(s),static_cast<unsigned>(t),static_cast<unsigned>(min),static_cast<unsigned>(mag),aniso,bias);
    return true;
}
'''
        fixture='#pragma once\n#include "'+HEADER+'"\nnamespace OpenMWPS3::Rsx {\n'+helpers
        fixture+=body(source,'rejectDraw')+body(source,'acceptDraw')+body(source,'submitUi')
        fixture+=body(source,'invalidateDrawSurfaceBinding')+body(source,'observeRsxSurface')+texture_boundary+'}\n'
        (tree/'UiProgramFixture.hpp').write_text(fixture)
        obj=tree/'probe.o'
        command=['g++','-std=c++20','-O1','-g','-Wall','-Wextra','-Wpedantic','-Werror',
            '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-I'+str(tree),
            '-DWP1373_CANDIDATE='+str(int(variant=='candidate')),'-MD','-MF',str(obj)+'.d','-c',
            str(watch(ROOT/'tests/renderer/probe_ui_program_reuse_wp1373.cpp')),'-o',str(obj)]
        subprocess.run(command,check=True)
        subprocess.run(['g++','-no-pie','-fsanitize=address,undefined',str(obj),'-o',str(tree/'probe')],check=True)
        result=subprocess.run([str(tree/'probe'),str(tree/'commands.txt')],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
            text=True,env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1',UBSAN_OPTIONS='halt_on_error=1'))
        (tree/'probe.log').write_text(result.stdout); print(result.stdout,end='',flush=True); result.check_returncode()
        summaries[variant]=json.loads(result.stdout)
        for path in compiled_dependencies(obj): watch(path)
        for path in (obj,Path(str(obj)+'.d'),tree/'probe',tree/'probe.log',tree/'commands.txt'): watch(path)
    assert (out/'control/commands.txt').read_bytes()==(out/'candidate/commands.txt').read_bytes()
    assert summaries['candidate']['program_binds']<summaries['control']['program_binds']
    watch(__file__)
    for p,h in list(checked.items()): assert digest(p)==h,p
    report=dict(work_package='WP-1406',source_manifest=str((args.source_root/'source-manifest.json').resolve()),
        source_manifest_sha256=digest(args.source_root/'source-manifest.json'),actual_submit_ui=True,
        actual_handle_lookup=True,actual_header_fields=True,actual_surface_invalidation=True,
        foreign_program_writers_audited=audited,all_non_program_commands_identical=True,
        program_state_at_every_draw_identical=True,asan_ubsan_passed=True,summaries=summaries,
        checked_files_sha256=checked,texture_binding_boundary_mocked=True,gpu_rendered=False,
        hardware_freeze_resolved=False)
    (out/'result.json').write_text(json.dumps(report,indent=2)+'\n')
    print('WP1406_HOST_PASS command_streams_equal=1 gpu_rendered=0',flush=True)


if __name__=='__main__': main()
