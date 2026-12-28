#!/usr/bin/env python3
"""Exercise the exact submitUi resource gate and handle lookups, before RSX commands."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    out = args.output_root.resolve(); assert not out.exists()
    checked = {}
    def watch(path, expected=None):
        path = Path(path).resolve(strict=True); h = hashlib.sha256(path.read_bytes()).hexdigest()
        assert expected is None or h == expected, str(path)
        checked[str(path)] = h; return path
    def read(path, expected=None): return json.loads(watch(path, expected).read_bytes())
    prior_host = read(ROOT/'artifacts/diagnostics/wp1368-opaque-preview-host-v2/result.json')
    for p, h in prior_host['checked_files_sha256'].items(): watch(p, h)
    assert prior_host['asan_ubsan_passed'] and prior_host['native_packet_flag']
    manifest = read(args.source_root/'source-manifest.json')
    assert manifest['recovery_changed_files'] == ['platform/ps3/rsx/RsxNativeWorldBackend.cpp']
    rows = {r['relative']: r for r in manifest['files']}
    backend = rows['platform/ps3/rsx/RsxNativeWorldBackend.cpp']
    header = rows['platform/ps3/rsx/RsxNativeWorldBackend.hpp']
    source_header = watch(header['candidate'], header['candidate_sha256']).read_text()
    structures = source_header[source_header.index('        struct GeometryResource'):source_header.index('        struct RetiredAllocation')]
    runtime_manifest = read(manifest['prior_manifest'], manifest['prior_manifest_sha256'])
    runtime_backend = next(r for r in runtime_manifest['files'] if r['relative'] == backend['relative'])
    runtime_source = watch(runtime_backend['candidate'], runtime_backend['candidate_sha256']).read_text()
    def gate_prefix(source):
        start = source.index('    bool RsxNativeWorldBackend::submitUi(')
        begin = source.index('    {\n', start) + len('    {\n')
        return source[begin:source.index("        // Restore every packet's channels", begin)]
    out.mkdir(parents=True)
    for variant, enabled in (('control', 0), ('candidate', 1)):
        tree = out/variant; tree.mkdir()
        for rel in ('platform/ps3/renderer/NativeWorldBackend.hpp', 'platform/ps3/shader_pack/ShaderPermutationCatalog.hpp'):
            row = rows[rel]; source = watch(row['candidate'], row['candidate_sha256'])
            dest = tree/rel; dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(source.read_bytes())
        rel = 'platform/ps3/renderer/NativeColorWriteMask.hpp'
        (tree/rel).write_bytes(watch(ROOT/rel).read_bytes())
        source = watch(backend[variant], backend[variant+'_sha256']).read_text()
        gate = gate_prefix(source)
        if variant == 'control': assert gate == gate_prefix(runtime_source)
        helpers = source[source.index('    Renderer::NativeResourceHandle RsxNativeWorldBackend::makeHandle('):
            source.index('    bool RsxNativeWorldBackend::uploadGeometry(')]
        fixture = '''#pragma once
#include "platform/ps3/renderer/NativeWorldBackend.hpp"
#include <algorithm>
namespace OpenMWPS3::RSX {
class RsxNativeWorldBackend {
public:
'''+structures+'''
    static Renderer::NativeResourceHandle makeHandle(std::size_t, std::uint16_t);
    static bool decodeHandle(Renderer::NativeResourceHandle, std::size_t, std::size_t&, std::uint16_t&);
    static std::uint16_t nextGeneration(std::uint16_t);
    GeometryResource* geometry(Renderer::NativeResourceHandle);
    const GeometryResource* geometry(Renderer::NativeResourceHandle) const;
    TextureResource* texture(Renderer::NativeResourceHandle);
    const TextureResource* texture(Renderer::NativeResourceHandle) const;
    void rejectDraw() { ++rejections; }
    bool mInitialized=true, mFrameActive=true, mShadowCascadeActive=false;
    std::uint16_t mFrameWidth=1280, mFrameHeight=720;
    Renderer::NativeBackendRejectReason mLastRejectReason{};
    unsigned rejections=0;
    std::array<GeometryResource,4> mGeometry{};
    std::array<TextureResource,4> mTextures{};
    std::array<FrameTextureEntry,4> mFrameTextures{};
    bool submitUiGate(const Renderer::NativeDrawPacket& packet) {
'''+gate+'''        return true;
    }
};
'''+helpers+'}\n'
        (tree/'PreviewUiGateFixture.hpp').write_text(fixture)
        obj = tree/'probe.o'
        command = ['g++', '-std=c++20', '-O1', '-g', '-Wall', '-Wextra', '-Wpedantic', '-Werror',
            '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-I'+str(tree),
            '-DWP1368_UI_CANDIDATE='+str(enabled), '-MD', '-MF', str(obj)+'.d', '-c',
            str(watch(ROOT/'tests/renderer/probe_preview_ui_gate_wp1368.cpp')), '-o', str(obj)]
        subprocess.run(command, check=True)
        subprocess.run(['g++', '-no-pie', '-fsanitize=address,undefined', str(obj), '-o', str(tree/'probe')], check=True)
        run = subprocess.run([str(tree/'probe')], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            env=dict(os.environ, ASAN_OPTIONS='detect_leaks=1', UBSAN_OPTIONS='halt_on_error=1'))
        (tree/'probe.log').write_text(run.stdout); print(run.stdout, end='', flush=True); run.check_returncode()
        for p in compiled_dependencies(obj): watch(p)
        for p in (obj, Path(str(obj)+'.d'), tree/'probe', tree/'probe.log'): watch(p)
    watch(__file__)
    for p, h in list(checked.items()): watch(p, h)
    result = copy.deepcopy(prior_host)
    result.update(actual_submit_ui_resource_gate=True, actual_handle_lookup=True, registered_preview_only=True,
        closed_failure_gate_reproduced=True,
        borrowed_ownership_unchanged=True, stale_depth_world_and_shadow_rejected=True,
        source_manifest=str((args.source_root/'source-manifest.json').resolve()),
        source_manifest_sha256=checked[str((args.source_root/'source-manifest.json').resolve())],
        checked_files_sha256=checked, gpu_rendered=False)
    (out/'result.json').write_text(json.dumps(result, indent=2)+'\n')
    print('WP1368_UI_GATE_HOST_PASS files='+str(len(checked))+' gpu_rendered=0', flush=True)


if __name__ == '__main__': main()
