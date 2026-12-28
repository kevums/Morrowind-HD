#!/usr/bin/env python3
"""Instrument the first presentation without changing draws or bypassing waits."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'artifacts/diagnostics/wp1372-rsx-wait-nativepack-v1/candidate-identity.json'
BASE_SHA = 'bdfccf0ddf726ab1e4a68f0e76ebca738258bd284a284a705657a173e007f807'
RELATIVE = 'platform/ps3/rsx/RsxRenderDevice.cpp'
CONTROL = ROOT / 'artifacts/diagnostics/wp1372-rsx-wait-source-v1/candidate' / RELATIVE
CONTROL_SHA = '606e77946792fcf620242082ef5e3c658eeed0ed5ce6c541b6155cf543fb4ea8'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replace(text, before, after):
    assert text.count(before) == 1, before[:160]
    return text.replace(before, after)


HELPERS = r'''        // WP1374: first-presentation GPU milestones, not completion overrides.
        // Labels 248/249 are separate from uploads 240..242, retirement
        // 244..246 and the device idle fence 250. No milestone is polled.
        // Backend labels add GPU ordering, so this is diagnostic instrumentation,
        // not a performance baseline or a claim to preserve hardware timing.
        constexpr std::uint8_t FirstFrameCommandLabel = 248;
        constexpr std::uint8_t FirstFrameBackendLabel = 249;
        constexpr const char* FirstFrameProgressPath
            = "/dev_hdd0/tmp/openmw_ps3_w1374_gpu_progress.txt";
        constexpr std::uint32_t FirstFrameProgressLimit = 32;
        bool firstFrameProgressAttempted = false;
        bool firstFrameProgressActive = false;
        std::uint32_t firstFrameProgressQueued = 0;
        std::uint32_t firstFrameProgressValue = 0;
        std::uint32_t firstFrameProgressRecords = 0;
        volatile std::uint32_t* firstFrameCommandProgress = nullptr;
        volatile std::uint32_t* firstFrameBackendProgress = nullptr;
        gcmControlRegister* firstFrameControl = nullptr;

        void resetFirstFrameProgress()
        {
            firstFrameProgressAttempted = firstFrameProgressActive = false;
            firstFrameProgressQueued = firstFrameProgressValue = firstFrameProgressRecords = 0;
            firstFrameCommandProgress = firstFrameBackendProgress = nullptr;
            firstFrameControl = nullptr;
        }

        void snapshotFirstFrameProgress(const char* event)
        {
            if (!firstFrameProgressAttempted
                || firstFrameProgressRecords >= FirstFrameProgressLimit)
                return;
            // Read each volatile register once. These are deliberately separate
            // observations, not an atomic snapshot of GPU/flip state.
            const auto command = firstFrameCommandProgress ? *firstFrameCommandProgress : 0U;
            const auto backend = firstFrameBackendProgress ? *firstFrameBackendProgress : 0U;
            const auto put = firstFrameControl ? firstFrameControl->put : 0U;
            const auto get = firstFrameControl ? firstFrameControl->get : 0U;
            const auto reference = firstFrameControl ? firstFrameControl->ref : 0U;
            const auto sequence = ++firstFrameProgressRecords;
            const auto write = [&](std::FILE* output)
            {
                std::fprintf(output,
                    "OPENMW_PS3_FIRST_FRAME_GPU schema=1 sequence=%u event=%s "
                    "active=%u labels_available=%u control_available=%u "
                    "queued_count=%u queued_value=%u command_observed=%u backend_observed=%u "
                    "put=0x%08x get=0x%08x ref=0x%08x snapshot_atomic=0\n",
                    sequence, event, firstFrameProgressActive ? 1U : 0U,
                    firstFrameCommandProgress && firstFrameBackendProgress ? 1U : 0U,
                    firstFrameControl ? 1U : 0U, firstFrameProgressQueued,
                    firstFrameProgressValue, command, backend, put, get, reference);
            };
            if (std::FILE* const output = std::fopen(FirstFrameProgressPath,
                    sequence == 1 ? "wb" : "ab"))
            {
                write(output);
                static_cast<void>(std::fclose(output));
            }
            write(stdout);
            std::fflush(stdout);
        }

        void armFirstFrameProgress(gcmContextData* context)
        {
            if (firstFrameProgressAttempted || context == nullptr)
                return;
            firstFrameProgressAttempted = true;
            firstFrameCommandProgress = reinterpret_cast<volatile std::uint32_t*>(
                gcmGetLabelAddress(FirstFrameCommandLabel));
            firstFrameBackendProgress = reinterpret_cast<volatile std::uint32_t*>(
                gcmGetLabelAddress(FirstFrameBackendLabel));
            firstFrameControl = gcmGetControlRegister();
            if (firstFrameCommandProgress && firstFrameBackendProgress)
            {
                *firstFrameCommandProgress = 0;
                *firstFrameBackendProgress = 0;
                __sync_synchronize();
                firstFrameProgressActive = true;
            }
            snapshotFirstFrameProgress("armed");
        }

        void markFirstFrameProgress(gcmContextData* context, std::uint8_t stage)
        {
            if (!firstFrameProgressActive || context == nullptr
                || firstFrameProgressQueued >= FirstFrameProgressLimit)
                return;
            const auto value = ((++firstFrameProgressQueued) << 8) | stage;
            // Command-consumption and backend-completion labels are distinct.
            // The CPU never satisfies or resets either label after arming.
            rsxSetWriteCommandLabel(context, FirstFrameCommandLabel, value);
            rsxSetWriteBackendLabel(context, FirstFrameBackendLabel, value);
            firstFrameProgressValue = value;
            snapshotFirstFrameProgress("queued");
        }

        void completeFirstFrameProgress()
        {
            if (!firstFrameProgressActive)
                return;
            snapshotFirstFrameProgress("flip_complete");
            firstFrameProgressActive = false;
        }

'''


def candidate(source):
    source = replace(source, '        // WP1372: observations never retire resources or satisfy a GPU fence.',
        HELPERS + '        // WP1372: observations never retire resources or satisfy a GPU fence.')
    source = replace(source, '            const std::uint32_t sequence = ++rsxWaitTraceSequence;',
        '''            if (std::strcmp(phase, "stalled") == 0 || std::strcmp(phase, "resumed") == 0)
                snapshotFirstFrameProgress(phase);
            const std::uint32_t sequence = ++rsxWaitTraceSequence;''')
    source = replace(source, '        rsxWaitTraceSequence = 0;\n        rsxFirstPresentationTraced = false;',
        '        resetFirstFrameProgress();\n        rsxWaitTraceSequence = 0;\n        rsxFirstPresentationTraced = false;')
    source = replace(source, '        waitForFlip();\n        std::uint16_t logicalWidth',
        '''        waitForFlip();
        armFirstFrameProgress(mContext);
        markFirstFrameProgress(mContext, 10); // Before target clears.
        std::uint16_t logicalWidth''')
    source = replace(source, '        mNativeWorld.endWorldFrame();\n        mPreviewPool.endFrame();',
        '''        markFirstFrameProgress(mContext, 30); // All ordinary frame draws queued.
        mNativeWorld.endWorldFrame();
        markFirstFrameProgress(mContext, 31); // Resource retirement queued.
        mPreviewPool.endFrame();''')
    source = replace(source, '            compositeSequentialEyeTarget(0);\n        if (!applyPresentationFilter())',
        '''            compositeSequentialEyeTarget(0);
        markFirstFrameProgress(mContext, 50); // Eye composition queued (or mono).
        if (!applyPresentationFilter())''')
    source = replace(source, '        checkpoint("flip_begin");\n        const auto flipResult',
        '''        markFirstFrameProgress(mContext, 60); // Includes any presentation filter.
        checkpoint("flip_begin");
        const auto flipResult''')
    source = replace(source, '        gcmResetFlipStatus();\n        mFlipPending = false;',
        '''        gcmResetFlipStatus();
        mFlipPending = false;
        completeFirstFrameProgress();''')
    # Work inside the exact method bodies so probe-only paths do not change.
    start = source.index('    void RsxRenderDevice::clearStereoEyeTargets()')
    end = source.index('    void RsxRenderDevice::compositeFramePackedEyeTargets()', start)
    before = source[start:end]
    after = replace(before, '        for (const RenderTarget& target : mEyeTargets)',
        '        std::uint8_t diagnosticEye = 0;\n        for (const RenderTarget& target : mEyeTargets)')
    after = replace(after, '                    | GCM_CLEAR_S | GCM_CLEAR_Z);',
        '''                    | GCM_CLEAR_S | GCM_CLEAR_Z);
            markFirstFrameProgress(mContext, static_cast<std::uint8_t>(20 + diagnosticEye++));''')
    source = replace(source, before, after)
    for method, following in (('compositeFramePackedEyeTargets()', 'compositeSideBySideEyeTargets()'),
        ('compositeSideBySideEyeTargets()', 'compositeSequentialEyeTarget('),
        ('compositeSequentialEyeTarget(', 'drawUploadEpochFrame()')):
        start = source.index('    void RsxRenderDevice::' + method)
        end = source.index(('    bool ' if following == 'drawUploadEpochFrame()' else '    void ')
            + 'RsxRenderDevice::' + following, start)
        before = source[start:end]
        after = replace(before, '        setSurface(mRenderIndex);',
            '        markFirstFrameProgress(mContext, 40);\n        setSurface(mRenderIndex);')
        after = replace(after, '        bindCompositionPipeline();',
            '''        markFirstFrameProgress(mContext, 41); // Display target cleared.
        bindCompositionPipeline();
        markFirstFrameProgress(mContext, 42); // Composition program bound.''')
        if 'Sequential' in method:
            after = replace(after, '        drawCompositionQuad(mEyeTargets[eyeIndex], 0, false);',
                '''        drawCompositionQuad(mEyeTargets[eyeIndex], 0, false);
        markFirstFrameProgress(mContext, static_cast<std::uint8_t>(43 + eyeIndex));''')
        else:
            after = replace(after, '            drawCompositionQuad(mEyeTargets[eye], 0, false);',
                '''            drawCompositionQuad(mEyeTargets[eye], 0, false);
            markFirstFrameProgress(mContext, static_cast<std::uint8_t>(43 + eye));''')
        source = replace(source, before, after)
    return source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    assert digest(BASE) == BASE_SHA and digest(CONTROL) == CONTROL_SHA
    output = (args.output / 'candidate' / RELATIVE).resolve()
    output.parent.mkdir(parents=True)
    output.write_text(candidate(CONTROL.read_text()))
    manifest = dict(work_package='WP-1374', baseline=str(BASE), baseline_sha256=BASE_SHA,
        preparer=str(Path(__file__).resolve()), preparer_sha256=digest(Path(__file__)),
        files=[dict(relative=RELATIVE, control=str(CONTROL), control_sha256=CONTROL_SHA,
            candidate=str(output), candidate_sha256=digest(output))],
        diagnostics_only=True, fence_completion_required=True, wait_timeout_added=False,
        first_presentation_only=True, gpu_command_label=248, gpu_backend_label=249,
        maximum_gpu_milestones=32, maximum_gpu_trace_records=32,
        backend_markers_may_change_timing=True, compiled=False, runtime_tested=False,
        hardware_freeze_resolved=False)
    (args.output / 'source-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print('WP1374_FIRST_FRAME_SOURCE_READY ' + digest(output))


if __name__ == '__main__':
    main()
