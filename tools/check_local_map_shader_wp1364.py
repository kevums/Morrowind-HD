#!/usr/bin/env python3
"""Reconstruct the certified terrain reference and test actual OSG resolution."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OSG = Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg')
MAP = '63a2a99ba71a91f6ae5cfce41456a21389c8191123199f1b7d13c3b0dd7c5d2f'
REFERENCE = '0be5581e01d72c4b36d1792ab7f8d94356ab20d9634c852a5f632fa6bbb0d180'
STAGES = {35633: 'GL_VERTEX_SHADER', 35632: 'GL_FRAGMENT_SHADER'}


def path(value):
    value = str(value).replace('\\', '/')
    return Path('/mnt/' + value[0].lower() + value[2:]) if len(value) > 2 and value[1] == ':' else Path(value)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    out = args.output_root.resolve()
    assert not out.exists()
    checked = {}
    def read(p, expected=None):
        p = path(p).resolve(strict=True)
        data = p.read_bytes()
        assert expected is None or sha(data) == expected, str(p)
        checked[str(p)] = sha(data)
        return data
    capture = json.loads(read(args.capture))
    assert capture['closed_and_audited'] and capture['source_records'] == 4
    assessment = json.loads(read(capture['assessment'], capture['assessment_sha256']))
    assert assessment['restored_and_audited']
    for p, h in assessment['checked_files_sha256'].items(): read(p, h)
    shaders = capture['shaders']
    raw = []
    for i, row in enumerate(shaders):
        assert row['index'] == i and row['complete'] and row['permutation_sha256'] == MAP
        data = read(row['path'], row['source_sha256'])
        assert len(data) == row['bytes']
        raw.append(data)
    def program(sources):
        return sha(json.dumps([dict(sha256=sha(s), stage=STAGES[r['stage']])
            for s, r in zip(sources, shaders)], separators=(',', ':')).encode())
    assert program(raw) == MAP
    guard = b'#if !1 && 1\n    gl_FragData[1].xyz = viewNormal * 0.5 + 0.5;'
    assert raw[1].count(guard) == 1
    reference = list(raw)
    reference[1] = raw[1].replace(guard, guard.replace(b'&& 1', b'&& 0', 1))
    assert program(reference) == REFERENCE, 'Only unused normal MRT output may differ'
    manifest = json.loads(read(args.source_root/'source-manifest.json'))
    catalog = next(r for r in manifest['files'] if r['relative'] == 'platform/ps3/shader_pack/ShaderPermutationCatalog.hpp')
    out.mkdir(parents=True)
    fixture = ['#pragma once', '#include <array>', '#include <osg/Shader>', 'namespace WP1364 {',
        'struct Source { osg::Shader::Type type; const char* text; };',
        'inline constexpr const char* MapSha = "'+MAP+'";',
        'inline constexpr const char* ReferenceSha = "'+REFERENCE+'";',
        'inline const std::array<Source, 4> Shaders {{']
    def literal(s):
        assert b')WP1364"' not in s
        return 'R"WP1364('+s.decode()+')WP1364"'
    for row, data in zip(shaders, raw):
        stage = 'VERTEX' if row['stage'] == 35633 else 'FRAGMENT'
        fixture.append('{osg::Shader::'+stage+', '+literal(data)+'},')
    fixture += ['}};', 'inline const char* ReferenceFragment = '+literal(reference[1])+';', '}']
    (out/'LocalMapShaderFixture.hpp').write_text('\n'.join(fixture)+'\n')
    read(out/'LocalMapShaderFixture.hpp')
    common = ['platform/ps3/osg/OsgProgramPermutation.hpp', 'platform/ps3/osg/OsgProgramPermutation.cpp',
        'platform/common/hash/Sha256.hpp', 'platform/common/hash/Sha256.cpp']
    for variant in ('control', 'candidate'):
        tree = out/variant
        for relative in common:
            dest = tree/relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(read(ROOT/relative))
        dest = tree/catalog['relative']
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(read(catalog[variant], catalog[variant+'_sha256']))
        test = ROOT/'tests/renderer/test_local_map_shader_wp1364.cpp'
        read(test)
        command = ['g++', '-std=c++20', '-O1', '-g', '-Wall', '-Wextra', '-Wpedantic', '-Werror',
            '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-I'+str(tree), '-I'+str(out),
            '-isystem', str(OSG/'build-host/include'), '-isystem',
            str(OSG/'source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include'),
            str(test), str(tree/common[1]), str(tree/common[3]),
            str(OSG/'build-host/lib/libosg.a'), str(OSG/'build-host/lib/libOpenThreads.a'),
            '-lGL', '-pthread', '-ldl', '-o', str(tree/'test')]
        subprocess.run(command, check=True)
        result = subprocess.run([str(tree/'test'), variant], check=True, text=True, stdout=subprocess.PIPE)
        (tree/'test.log').write_text(result.stdout)
        assert 'WP1364_MAP_SHADER_PASS ' in result.stdout
        print(result.stdout, end='', flush=True)
        read(tree/'test'); read(tree/'test.log')
        for relative in common + [catalog['relative']]: read(tree/relative)
    for lib in ('libosg.a', 'libOpenThreads.a'): read(OSG/'build-host/lib'/lib)
    read(__file__)
    result = dict(work_package='WP-1364', passed=True, exact_reference_reconstruction=True,
        map_sha256=MAP, reference_sha256=REFERENCE, difference='writeNormals guard in branch disabled by forceOpaque in both',
        candidate_catalog_sha256=catalog['candidate_sha256'], asan_ubsan=True,
        checked_files_sha256=checked, gpu_rendering_tested=False)
    (out/'result.json').write_text(json.dumps(result, indent=2)+'\n')


if __name__ == '__main__': main()
