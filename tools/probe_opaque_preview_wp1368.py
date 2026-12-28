#!/usr/bin/env python3
"""Compile the actual finite shader/resource path with a recording backend."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies
from prepare_opaque_preview_wp1368 import ROOT, BASE, BASE_SHA, OPAQUE

OSG = Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    out = args.output_root.resolve(); assert not out.exists()
    checked = {}
    def watch(path, expected=None):
        path = str(path).replace('\\', '/')
        if len(path) > 2 and path[1] == ':':
            path = '/mnt/' + path[0].lower() + path[2:]
        path = Path(path).resolve(strict=True); h = hashlib.sha256(path.read_bytes()).hexdigest()
        assert expected is None or h == expected, str(path)
        assert str(path) not in checked or checked[str(path)] == h, str(path)
        checked[str(path)] = h; return path
    def read(path, expected=None): return json.loads(watch(path, expected).read_bytes())
    base = read(BASE, BASE_SHA)
    manifest = read(args.source_root/'source-manifest.json')
    prior = read(base['source_manifest'], base['source_manifest_sha256'])
    controls = dict(base['retained_root_controls'])
    for row in prior['files']:
        if row['relative'].startswith('platform/'):
            controls[str(ROOT/row['relative'])] = dict(path=row['candidate'], sha256=row['candidate_sha256'])
    for logical, row in prior['helpers'].items():
        controls[logical] = dict(path=row['candidate'], sha256=row['sha256'])
    capture = read(ROOT/'artifacts/diagnostics/wp1367-preview-shaders-v2/result.json')
    proof = read(ROOT/'reports/renderer/wp1367-preview-shader-proof-v1.json')
    assert capture['closed_and_audited'] and proof['exact_final_program_reconstructed']
    for path, h in proof['checked_files_sha256'].items(): watch(path, h)
    out.mkdir(parents=True)
    fixture = ['#pragma once', '#include <array>', '#include <osg/Shader>', 'namespace WP1368 {',
        'struct Source { osg::Shader::Type type; const char* text; };',
        'inline constexpr const char* WorldSha = "'+proof['reference_world_program_sha256']+'";',
        'inline constexpr const char* OpaqueSha = "'+OPAQUE+'";',
        'inline const std::array<Source, 4> Shaders {{']
    for row in capture['shaders']:
        raw = watch(row['path'], row['source_sha256']).read_text()
        assert ')WP1368"' not in raw
        stage = 'VERTEX' if row['stage'] == 35633 else 'FRAGMENT'
        fixture.append('{osg::Shader::'+stage+', R"WP1368('+raw+')WP1368"},')
    fixture += ['}};', '}']
    (out/'OpaquePreviewShaderFixture.hpp').write_text('\n'.join(fixture)+'\n')
    watch(out/'OpaquePreviewShaderFixture.hpp')
    sources = ['platform/ps3/osg/'+name+'.cpp' for name in
        ('OsgProgramPermutation', 'OsgFiniteShaderSink', 'OsgNativeResourceSink', 'OsgResourceLowering', 'OsgRenderLeafBridge')]
    sources += ['platform/common/hash/Sha256.cpp']
    test = watch(ROOT/'tests/renderer/probe_opaque_preview_wp1368.cpp')
    headers = list((ROOT/'platform/ps3').rglob('*.hpp')) + list((ROOT/'platform/common').rglob('*.hpp'))
    for variant, enabled in (('control', 0), ('candidate', 1)):
        tree = out/variant
        for original in headers + [ROOT/p for p in sources]:
            logical = str(original)
            row = controls.get(logical)
            source = watch(row['path'], row['sha256']) if row else watch(original)
            dest = tree/original.relative_to(ROOT)
            dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(source.read_bytes())
        for row in manifest['files']:
            dest = tree/row['relative']
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(watch(row[variant], row[variant+'_sha256']).read_bytes())
        flags = ['g++', '-std=c++20', '-O1', '-g', '-Wall', '-Wextra', '-Wpedantic', '-Werror',
            '-ffunction-sections', '-fdata-sections', '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie',
            '-I'+str(tree), '-I'+str(out), '-I'+str(tree/'platform/ps3/osg'), '-I'+str(tree/'platform/ps3/renderer'),
            '-isystem', str(OSG/'build-host/include'), '-isystem',
            str(OSG/'source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include')]
        objects = []
        for source in [tree/p for p in sources] + [test]:
            obj = tree/(source.stem+'.o')
            print('WP1368_HOST_COMPILE variant='+variant+' unit='+source.name, flush=True)
            subprocess.run(flags+['-DWP1368_CANDIDATE='+str(enabled), '-MD', '-MF', str(obj)+'.d',
                '-c', str(source), '-o', str(obj)], check=True)
            objects.append(obj)
            watch(obj); watch(str(obj)+'.d')
            for p in compiled_dependencies(obj): watch(p)
        libraries = [watch(OSG/'build-host/lib'/name) for name in ('libosgUtil.a', 'libosg.a', 'libOpenThreads.a')]
        subprocess.run(['g++', '-no-pie', '-fsanitize=address,undefined', '-Wl,--gc-sections']
            +[str(p) for p in objects+libraries]+['-lGL', '-pthread', '-ldl', '-o', str(tree/'probe')], check=True)
        env = dict(os.environ, ASAN_OPTIONS='detect_leaks=1', UBSAN_OPTIONS='halt_on_error=1')
        run = subprocess.run([str(tree/'probe')], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
        (tree/'probe.log').write_text(run.stdout)
        print(run.stdout, end='', flush=True); run.check_returncode()
        assert 'WP1368_OPAQUE_PIPELINE_PASS candidate='+str(enabled) in run.stdout
        watch(tree/'probe'); watch(tree/'probe.log')
    watch(__file__)
    for path, h in list(checked.items()): watch(path, h)
    result = dict(work_package='WP-1368', actual_finite_sink=True, actual_resource_sink=True,
        control_rejection_reproduced=True, exact_inherited_define=True, native_packet_flag=True,
        alpha_test_preserved=True, ordinary_return_preserved=True, forged_flag_rejected=True,
        unreviewed_stages_rejected=True, fragment_cache_separated=True, asan_ubsan_passed=True,
        gpu_rendered=False, native_built=False, checked_files_sha256=checked)
    (out/'result.json').write_text(json.dumps(result, indent=2)+'\n')
    print('WP1368_OPAQUE_HOST_PASS files='+str(len(checked))+' gpu_rendered=0', flush=True)


if __name__ == '__main__': main()
