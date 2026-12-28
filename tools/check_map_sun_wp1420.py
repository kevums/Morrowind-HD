"""Exercise actual camera-light resolution with real OSG and retained controls."""
import argparse
import json
from pathlib import Path
import subprocess

from prepare_map_sun_wp1420 import ROOT, OUT as SOURCE, digest, transform
from compile_native_world_unit_wp1317 import compiled_dependencies

OSG = Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg')
ENGINE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')


def function(text, signature):
    begin = text.index(signature)
    brace = text.index('{', begin)
    depth = 1
    end = brace + 1
    while depth:
        depth += (text[end] == '{') - (text[end] == '}')
        end += 1
    return text[begin:end]


def actual_header(text):
    helpers = text[text.index('        const osg::StateAttribute* resolvedAttribute('):
        text.index('#if defined(__PSL1GHT__)\n        void traceTerrainGlobalDepthRouting')]
    world = text[text.index('        struct ResolvedWorldState'):
        text.index('        class Extractor')]
    # These switches replace only the platform sentinel-file queries. The UBO,
    # state-stack, uniform batch, fallback and world-state bodies remain actual.
    for name, value in [('wp1096UboLightBridgeEnabled', 'gUboEnabled'),
                        ('wp1097StateStackUboLightBridgeEnabled', 'true')]:
        old = function(world, '        bool '+name+'()')
        assert world.count(old) == 1
        world = world.replace(old, '        bool '+name+'() { return '+value+'; }')
    published = text[text.index('    struct PublishedOpenMwSun'):
        text.index('    bool wp1099PerObjectSunHandoffEnabled')]
    return '''#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <string>
#include <osg/State>
#include <osg/StateSet>
#include <osg/Uniform>
#include <osg/BufferIndexBinding>
#include <osg/LightModel>
#include <osg/Fog>
#include <platform/ps3/renderer/NativeWorldBackend.hpp>
#define __PSL1GHT__ 1
namespace Actual {
namespace Renderer = OpenMWPS3::Renderer;
bool gUboEnabled = false;
bool wp1099PerObjectSunHandoffEnabled() { return true; }
''' + published + helpers + world + '\n}\n#undef __PSL1GHT__\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--attempt', type=int, default=1)
    args = parser.parse_args()
    out = ROOT/f'artifacts/diagnostics/wp1420-map-sun-host-v{args.attempt}'
    assert not out.exists()
    out.mkdir(parents=True)
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        h = digest(path)
        assert expected is None or expected == h, str(path)
        checked[str(path)] = h
        return path

    manifest_path = watch(SOURCE/'source-manifest.json')
    manifest = json.loads(manifest_path.read_bytes())
    row, = manifest['files']
    texts = {role: watch(row[role], row[role+'_sha256']).read_text() for role in ('control', 'candidate')}
    assert transform(texts['control']) == texts['candidate']
    shader = watch(ENGINE/'files/shaders/lib/light/lighting.glsl').read_text()
    assert shader.index('lcalcDiffuse(0)') < shader.index('for (int i = @startLight; i < PointLightCount; ++i)')
    engine = watch(ENGINE/'components/sceneutil/lightmanager.cpp').read_text()
    override = function(engine, '    void configureStateSetSunOverride(')
    assert 'generateLightBufferUniform(lightMat)' in override and 'PointLightCount' not in override
    localmap = watch(ROOT/'artifacts/diagnostics/wp1364-local-map-source-v5/candidate/apps/openmw/mwrender/localmap.cpp').read_text()
    assert 'configureStateSetSunOverride' in localmap and 'osg::Vec4(0.7f, 0.7f, 0.7f, 1.f)' in localmap
    test = watch(ROOT/'tests/renderer/map_sun_wp1420.cpp')
    (out/'used-test.cpp').write_bytes(test.read_bytes())
    (out/'used-checker.py').write_bytes(Path(__file__).read_bytes())
    libs = [watch(OSG/'build-host/lib'/('lib'+name+'.a')) for name in ('osg', 'OpenThreads')]
    results = []
    for role, text in texts.items():
        tree = out/role
        tree.mkdir()
        header = tree/'ActualMapSun.hpp'
        header.write_bytes(actual_header(text).encode())
        command = ['g++', '-std=c++20', '-O1', '-g', '-Wall', '-Wextra', '-Werror',
            '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie',
            '-I'+str(tree), '-I'+str(ROOT), '-isystem', str(OSG/'build-host/include'),
            '-isystem', str(OSG/'source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include'),
            '-MD', '-MF', str(tree/'test.d'),
            str(test), *map(str, libs), '-lGL', '-pthread', '-ldl', '-o', str(tree/'test')]
        compilation = subprocess.run(command, text=True, capture_output=True)
        (tree/'compile.out').write_text(compilation.stdout)
        (tree/'compile.err').write_text(compilation.stderr)
        assert compilation.returncode == 0, compilation.stderr
        result = subprocess.run([str(tree/'test'), role], text=True, capture_output=True)
        (tree/'stdout.txt').write_text(result.stdout)
        (tree/'stderr.txt').write_text(result.stderr)
        expected_warning = ('Cannot assign between Uniform types mat4 and float\n' * 2) if role == 'candidate' else ''
        assert result.returncode == 0 and result.stderr == expected_warning, (result.returncode, result.stdout, result.stderr)
        assert 'WP1420_MAP_SUN_PASS variant='+role in result.stdout
        for path in tree.iterdir(): watch(path)
        for path in compiled_dependencies(tree/'test'): watch(path)
        print(result.stdout, end='', flush=True)
        results.append(dict(role=role, command=command, stdout=result.stdout,
            expected_invalid_uniform_warning=result.stderr))
    watch(__file__)
    watch(ROOT/'tools/prepare_map_sun_wp1420.py')
    result = dict(work_package='WP-1420', source_manifest=str(manifest_path), source_manifest_sha256=digest(manifest_path),
        actual_world_state_resolver=True, actual_uniform_resolution=True, actual_ubo_resolution=True,
        modeled_platform_switches=True, control_reproduces_dropped_sun_override=True,
        camera_override_preserved=True, nonzero_point_counts_preserved=True, ubo_priority_preserved=True,
        asan_ubsan_passed=True, source_scope_verified=True, host_tests_passed=True,
        map_visual_fix_verified=False, native_runtime_tested=False, results=results,
        checked_files_sha256=checked)
    (out/'result.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print('WP1420_HOST_PASS visual_acceptance=0')


if __name__ == '__main__':
    main()
