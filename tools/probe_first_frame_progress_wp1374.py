#!/usr/bin/env python3
"""Exercise actual first-frame instrumentation and all WP1372 wait regressions."""
import argparse
import json
import os
from pathlib import Path
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies
from prepare_first_frame_progress_wp1374 import BASE, BASE_SHA, ROOT, RELATIVE, candidate, digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    assert not out.exists()
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        value = digest(path)
        assert expected is None or value == expected, path
        checked[str(path)] = value
        return path

    manifest = json.loads(watch(args.source_root / 'source-manifest.json').read_bytes())
    assert manifest['baseline_sha256'] == BASE_SHA and manifest['fence_completion_required']
    watch(BASE, BASE_SHA)
    watch(manifest['preparer'], manifest['preparer_sha256'])
    row, = manifest['files']
    assert row['relative'] == RELATIVE
    source = watch(row['candidate'], row['candidate_sha256']).read_text()
    control = watch(row['control'], row['control_sha256']).read_text()
    assert source == candidate(control)
    helpers = source[source.index('        // WP1374:'):source.index('        constexpr std::uint32_t StateVertexCount')]
    waits = source[source.index('    void RsxRenderDevice::waitForFlip()'):source.index('    void RsxRenderDevice::transferFrameToReadback(')]
    present = source[source.index('    bool RsxRenderDevice::present()'):source.index('    bool RsxRenderDevice::pacePresentation()')]
    out.mkdir(parents=True)
    for original, target in (('/dev_hdd0/tmp/openmw_ps3_w1372_rsx_wait_trace.txt', 'trace.txt'),
        ('/dev_hdd0/tmp/openmw_ps3_w1374_gpu_progress.txt', 'progress.txt')):
        assert helpers.count(json.dumps(original)) == 1
        helpers = helpers.replace(json.dumps(original), json.dumps(str(out / target)))
    fixture = '#pragma once\n#include "first_frame_progress_fixture_wp1374.hpp"\nnamespace OpenMWPS3::Rsx {\n'
    fixture += helpers + r'''
class RsxRenderDevice {
public:
    void waitForFlip(); void waitForIdle(); bool present();
    bool pacePresentation() { gEvents += 'P'; return mPace; }
    gcmContextData* mContext = &gContext;
    bool mPace = true, mFlipPending = true, mInitialized = true;
    unsigned mDisplayProfile = 0, mStereoMode = 0, mConfiguredVideoResolution = 2, mRenderIndex = 0;
    unsigned mCompletionValue = 7;
    struct { unsigned beginRequests = 12, framesPresented = 11; } mFrameLifecycleStats;
    static constexpr unsigned CompletionLabel = 254;
};
''' + waits + present + '}\n'
    header = out / 'RsxWaitFixture.hpp'
    header.write_text(fixture)
    # The inherited test's renamed main lacks an explicit return (legal only for
    # main). Preserve its checked assertions and add a return to this host copy.
    old_test = watch(ROOT / 'tests/renderer/probe_rsx_wait_diagnostics_wp1372.cpp')
    old_text = old_test.read_text()
    index = old_text.rindex('\n}')
    (out / old_test.name).write_text(old_text[:index] + '\n    return 0;' + old_text[index:])
    obj, program = out / 'probe.o', out / 'probe'
    command = ['g++', '-std=c++20', '-O1', '-g', '-Wall', '-Wextra', '-Wpedantic', '-Werror',
        '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie',
        '-I'+str(out), '-I'+str(ROOT / 'tests/renderer'), '-MD', '-MF', str(obj)+'.d',
        '-c', str(watch(ROOT / 'tests/renderer/probe_first_frame_progress_wp1374.cpp')), '-o', str(obj)]
    # Copy the new driver beside the adapted regression so quoted includes use
    # the intended host copy without touching the tracked historical test.
    driver = out / 'driver.cpp'
    driver.write_bytes((ROOT / 'tests/renderer/probe_first_frame_progress_wp1374.cpp').read_bytes())
    command[command.index('-c') + 1] = str(driver)
    subprocess.run(command, check=True)
    subprocess.run(['g++', '-no-pie', '-fsanitize=address,undefined', str(obj), '-o', str(program)], check=True)
    run = subprocess.run([str(program)], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        env=dict(os.environ, ASAN_OPTIONS='detect_leaks=1', UBSAN_OPTIONS='halt_on_error=1'))
    log = out / 'probe.log'
    log.write_text(run.stdout)
    if run.returncode:
        print(run.stdout[-4000:], flush=True)
    run.check_returncode()
    assert 'WP1372_WAIT_HOST_PASS' in run.stdout and 'WP1374_FIRST_FRAME_HOST_PASS' in run.stdout
    for path in compiled_dependencies(obj): watch(path)
    for path in (Path(__file__), obj, Path(str(obj)+'.d'), program, log): watch(path)
    for path, expected in list(checked.items()): watch(path, expected)
    report = dict(work_package='WP-1374', source_manifest=str((args.source_root/'source-manifest.json').resolve()),
        source_manifest_sha256=digest(args.source_root/'source-manifest.json'),
        actual_helpers_wait_present=True, asan_ubsan_passed=True, wp1372_wait_regressions_passed=True,
        unsignaled_fences_remain_pending=True, missing_label_control_and_file_safe=True,
        command_and_backend_progress_independent=True, first_flip_only=True, trace_and_commands_bounded=True,
        four_display_profiles=True, source_reconstruction_passed=True,
        full_frame_methods_executed=False, gpu_rendered=False, hardware_freeze_resolved=False,
        checked_files_sha256=checked)
    (out/'result.json').write_text(json.dumps(report, indent=2)+'\n')
    print('WP1374_FIRST_FRAME_HOST_PASS sanitizer=1 files='+str(len(checked)), flush=True)


if __name__ == '__main__':
    main()
