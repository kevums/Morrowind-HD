#!/usr/bin/env python3
"""Exercise the candidate's actual wait/present bodies with deterministic GPU status."""
import argparse
import json
import os
from pathlib import Path
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies
from prepare_rsx_wait_diagnostics_wp1372 import BASE, BASE_SHA, ROOT, RELATIVE, digest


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
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return path

    manifest = json.loads(watch(args.source_root / 'source-manifest.json').read_bytes())
    assert manifest['baseline_sha256'] == BASE_SHA and manifest['fence_completion_required']
    watch(BASE, BASE_SHA)
    watch(manifest['preparer'], manifest['preparer_sha256'])
    row, = manifest['files']
    assert row['relative'] == RELATIVE
    source = watch(row['candidate'], row['candidate_sha256']).read_text()
    watch(row['control'], row['control_sha256'])
    helpers = source[source.index('        // WP1372:'):source.index('        constexpr std::uint32_t StateVertexCount')]
    waits = source[source.index('    void RsxRenderDevice::waitForFlip()'):source.index('    void RsxRenderDevice::transferFrameToReadback(')]
    present = source[source.index('    bool RsxRenderDevice::present()'):source.index('    bool RsxRenderDevice::pacePresentation()')]
    out.mkdir(parents=True)
    # The sole substitution in the extracted implementation is the trace filename.
    helpers = helpers.replace('"/dev_hdd0/tmp/openmw_ps3_w1372_rsx_wait_trace.txt"', json.dumps(str(out / 'trace.txt')))
    fixture = r'''#pragma once
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <string>
struct ObservationStop {};
static unsigned gSleeps, gClockCalls, gStatusReads, gResets, gCompleteAt, gInterruptAt;
static std::uint32_t gLabel, gExpectedLabel;
static std::int64_t gNow;
static int gFlipResult;
static bool gClockError, gClockRollback, gFlushInterrupt;
static std::string gEvents;
static std::int64_t sysGetSystemTime()
{
    ++gClockCalls;
    if (gClockError) return -1;
    if (gClockRollback && gClockCalls == 3) gNow = 0;
    return gNow;
}
static int usleep(unsigned)
{
    ++gSleeps;
    gNow += 1000;
    if (gSleeps == gCompleteAt) gLabel = gExpectedLabel;
    if (gInterruptAt && gSleeps == gInterruptAt) throw ObservationStop{};
    return 0;
}
static std::uint32_t gcmGetFlipStatus() { ++gStatusReads; return gSleeps >= gCompleteAt ? 0 : 5; }
static void gcmResetFlipStatus() { ++gResets; gEvents += 'R'; }
static void rsxSetWriteBackendLabel(void*, unsigned, unsigned value) { gExpectedLabel = value; gEvents += 'L'; }
static void rsxFlushBuffer(void*)
{
    gEvents += 'F';
    if (gFlushInterrupt) throw ObservationStop{};
    if (!gCompleteAt) gLabel = gExpectedLabel;
}
static std::uint32_t* gcmGetLabelAddress(unsigned) { return &gLabel; }
static int gcmSetFlip(void*, unsigned) { gEvents += 'G'; return gFlipResult; }
static void gcmSetWaitFlip(void*) { gEvents += 'W'; }
namespace OpenMWPS3::Renderer {
enum class RenderWorkKind { FlipWait, IdleWait };
struct RenderWorkScope { explicit RenderWorkScope(RenderWorkKind) {} };
}
namespace OpenMWPS3::Rsx {
'''+helpers+r'''
class RsxRenderDevice {
public:
    void waitForFlip(); void waitForIdle(); bool present();
    bool pacePresentation() { gEvents += 'P'; return mPace; }
    void* mContext = this;
    bool mPace = true, mFlipPending = true, mInitialized = true;
    unsigned mDisplayProfile = 0, mStereoMode = 0, mConfiguredVideoResolution = 2, mRenderIndex = 0;
    unsigned mCompletionValue = 7;
    struct { unsigned beginRequests = 12, framesPresented = 11; } mFrameLifecycleStats;
    static constexpr unsigned CompletionLabel = 254;
};
'''+waits+present+'}\n'
    header = out / 'RsxWaitFixture.hpp'
    header.write_text(fixture)
    obj, program = out / 'probe.o', out / 'probe'
    command = ['g++', '-std=c++20', '-O1', '-g', '-Wall', '-Wextra', '-Wpedantic', '-Werror',
        '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-I'+str(out),
        '-MD', '-MF', str(obj)+'.d', '-c', str(watch(ROOT / 'tests/renderer/probe_rsx_wait_diagnostics_wp1372.cpp')),
        '-o', str(obj)]
    subprocess.run(command, check=True)
    subprocess.run(['g++', '-no-pie', '-fsanitize=address,undefined', str(obj), '-o', str(program)], check=True)
    run = subprocess.run([str(program)], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        env=dict(os.environ, ASAN_OPTIONS='detect_leaks=1', UBSAN_OPTIONS='halt_on_error=1'))
    log = out / 'probe.log'
    log.write_text(run.stdout)
    if run.returncode:
        print(run.stdout[-4000:], flush=True)
    run.check_returncode()
    assert 'WP1372_WAIT_HOST_PASS' in run.stdout
    for path in compiled_dependencies(obj): watch(path)
    for path in (Path(__file__), header, obj, Path(str(obj)+'.d'), program, log): watch(path)
    for path, expected in list(checked.items()): watch(path, expected)
    report = dict(work_package='WP-1372', source_manifest=str((args.source_root/'source-manifest.json').resolve()),
        source_manifest_sha256=digest(args.source_root/'source-manifest.json'),
        actual_wait_methods=True, actual_present_method=True, asan_ubsan_passed=True,
        short_waits_without_clock_or_file_io=True, unsignaled_fences_remain_pending=True,
        normal_completion_and_first_present_order_preserved=True, failed_clock_and_file_safe=True,
        trace_bounded=True, mono_and_frame_packed_contexts=True,
        gpu_rendered=False, hardware_freeze_resolved=False, checked_files_sha256=checked)
    (out/'result.json').write_text(json.dumps(report, indent=2)+'\n')
    print('WP1372_WAIT_HOST_PASS actual_methods=1 sanitizer=1 files='+str(len(checked)), flush=True)


if __name__ == '__main__':
    main()
