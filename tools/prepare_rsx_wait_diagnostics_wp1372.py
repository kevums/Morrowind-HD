#!/usr/bin/env python3
"""Add bounded stall observations to the exact delivered renderer source."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'artifacts/diagnostics/wp1368-opaque-preview-nativepack-v2/candidate-identity.json'
BASE_SHA = '1e2a5ebe29f9c87a4fb5613657d941521d5af089a92f020398627e1cf9679ea1'
RELATIVE = 'platform/ps3/rsx/RsxRenderDevice.cpp'
CONTROL = ROOT / 'artifacts/diagnostics/wp1367-preview-native-source-v4/candidate' / RELATIVE
CONTROL_SHA = 'bfe980272d9bcf2cbccf2d057da4db2d47cb7c70fd6089efccd66ae22230484d'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replace(text, before, after):
    assert text.count(before) == 1, before[:120]
    return text.replace(before, after)


HELPERS = r'''        // WP1372: observations never retire resources or satisfy a GPU fence.
        // The renderer thread owns this small, bounded per-initialization trace.
        constexpr const char* RsxWaitTracePath
            = "/dev_hdd0/tmp/openmw_ps3_w1372_rsx_wait_trace.txt";
        constexpr std::uint32_t RsxWaitTraceLimit = 64;
        std::uint32_t rsxWaitTraceSequence = 0;
        bool rsxFirstPresentationTraced = false;

        struct RsxWaitTraceContext
        {
            const char* kind;
            std::uint32_t expected;
            std::uint32_t profile, stereo, resolution, buffer;
            std::uint32_t frameBegins, framesPresented;
            bool initialized;
        };

        void writeRsxWaitTrace(const RsxWaitTraceContext& context,
            const char* phase, std::uint32_t observed,
            std::uint64_t polls = 0, std::int64_t elapsed = 0)
        {
            if (rsxWaitTraceSequence >= RsxWaitTraceLimit)
                return;
            const std::uint32_t sequence = ++rsxWaitTraceSequence;
            const auto write = [&](std::FILE* output)
            {
                return std::fprintf(output,
                    "OPENMW_PS3_RSX_WAIT schema=1 sequence=%u kind=%s phase=%s "
                    "expected=%u observed=%u polls=%llu sampled_elapsed_us=%lld "
                    "display_profile=%u stereo_mode=%u resolution=0x%02x "
                    "buffer=%u frame_begins=%u frames_presented=%u initialized=%u\n",
                    sequence, context.kind, phase, context.expected, observed,
                    static_cast<unsigned long long>(polls),
                    static_cast<long long>(elapsed), context.profile, context.stereo,
                    context.resolution, context.buffer, context.frameBegins,
                    context.framesPresented, context.initialized ? 1U : 0U);
            };
            if (std::FILE* const output = std::fopen(RsxWaitTracePath,
                    sequence == 1 ? "wb" : "ab"))
            {
                static_cast<void>(write(output));
                static_cast<void>(std::fclose(output));
            }
            static_cast<void>(write(stdout));
            std::fflush(stdout);
        }

        class RsxWaitObservation
        {
        public:
            explicit RsxWaitObservation(RsxWaitTraceContext context)
                : mContext(context) {}

            void poll(std::uint32_t observed)
            {
                ++mPolls;
                // Avoid a clock syscall on ordinary short waits. The reported
                // duration starts at the first sampled poll, not wait entry.
                if (mReported || (mPolls & 255U) != 0
                    || rsxWaitTraceSequence >= RsxWaitTraceLimit)
                    return;
                const std::int64_t now = sysGetSystemTime();
                if (now < 0)
                    return;
                if (mStarted < 0 || now < mStarted)
                    mStarted = now;
                if (now - mStarted < 2000000)
                    return;
                mReported = true;
                writeRsxWaitTrace(mContext, "stalled", observed, mPolls, now - mStarted);
            }

            void completed(std::uint32_t observed)
            {
                if (mReported)
                {
                    const std::int64_t now = sysGetSystemTime();
                    writeRsxWaitTrace(mContext, "resumed", observed, mPolls,
                        now >= mStarted ? now - mStarted : -1);
                }
            }

        private:
            RsxWaitTraceContext mContext;
            std::uint64_t mPolls = 0;
            std::int64_t mStarted = -1;
            bool mReported = false;
        };

'''


def context(kind, expected):
    return ('{ "' + kind + '", ' + expected + ',\n'
        '            static_cast<std::uint32_t>(mDisplayProfile),\n'
        '            static_cast<std::uint32_t>(mStereoMode), mConfiguredVideoResolution,\n'
        '            mRenderIndex, mFrameLifecycleStats.beginRequests,\n'
        '            mFrameLifecycleStats.framesPresented, mInitialized }')


def candidate(source):
    source = replace(source, '        constexpr std::uint32_t StateVertexCount = 54;',
        HELPERS + '        constexpr std::uint32_t StateVertexCount = 54;')
    source = replace(source, '        std::uint32_t initializationSequence = 0;',
        '''        rsxWaitTraceSequence = 0;
        rsxFirstPresentationTraced = false;
        writeRsxWaitTrace(''' + context('initialize', '0') + ''', "begin", 0);

        std::uint32_t initializationSequence = 0;''')
    source = replace(source, '''            configuration.pitch = pitch;
            waitForIdle();
            result = videoConfigure(
                VIDEO_PRIMARY, &configuration, nullptr, waitForEvent);''',
        '''            configuration.pitch = pitch;
            const RsxWaitTraceContext trace ''' + context('video', 'resolutionId') + ''';
            writeRsxWaitTrace(trace, "idle_begin", mConfiguredVideoResolution);
            waitForIdle();
            writeRsxWaitTrace(trace, "idle_complete", mConfiguredVideoResolution);
            writeRsxWaitTrace(trace, "configure_begin", mConfiguredVideoResolution);
            result = videoConfigure(
                VIDEO_PRIMARY, &configuration, nullptr, waitForEvent);
            writeRsxWaitTrace(trace, "configure_return", static_cast<std::uint32_t>(result));''')
    source = replace(source, '''        if (!pacePresentation()
            || gcmSetFlip(mContext, mRenderIndex) != 0)
            return false;
        rsxFlushBuffer(mContext);
        gcmSetWaitFlip(mContext);
        mFlipPending = true;''', '''        const bool traceFirst = !rsxFirstPresentationTraced;
        rsxFirstPresentationTraced = true;
        const auto checkpoint = [this, traceFirst](const char* phase, std::uint32_t observed = 0)
        {
            if (traceFirst)
                writeRsxWaitTrace(''' + context('present', 'mRenderIndex') + ''', phase, observed);
        };
        checkpoint("pace_begin");
        if (!pacePresentation())
        {
            checkpoint("pace_failed");
            return false;
        }
        checkpoint("flip_begin");
        const auto flipResult = gcmSetFlip(mContext, mRenderIndex);
        checkpoint("flip_return", static_cast<std::uint32_t>(flipResult));
        if (flipResult != 0)
            return false;
        checkpoint("flush_begin");
        rsxFlushBuffer(mContext);
        checkpoint("flush_complete");
        gcmSetWaitFlip(mContext);
        checkpoint("wait_flip_command_queued");
        mFlipPending = true;''')
    source = replace(source, '''        while (gcmGetFlipStatus() != 0)
            usleep(200);
        gcmResetFlipStatus();''', '''        RsxWaitObservation observation(''' + context('flip', '0') + ''');
        for (std::uint32_t status = gcmGetFlipStatus(); status != 0; status = gcmGetFlipStatus())
        {
            observation.poll(status);
            usleep(200);
        }
        observation.completed(0);
        gcmResetFlipStatus();''')
    source = replace(source, '''        while (*label != value)
            usleep(30);''', '''        RsxWaitObservation observation(''' + context('idle', 'value') + ''');
        for (std::uint32_t observed = *label; observed != value; observed = *label)
        {
            observation.poll(observed);
            usleep(30);
        }
        observation.completed(value);''')
    return source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    assert not out.exists() and digest(BASE) == BASE_SHA and digest(CONTROL) == CONTROL_SHA
    baseline = json.loads(BASE.read_bytes())
    assert baseline['link_passed'] and baseline['source_restored'] and baseline['inputs_unchanged']
    source = CONTROL.read_text()
    transformed = candidate(source)
    destination = out / 'candidate' / RELATIVE
    destination.parent.mkdir(parents=True)
    destination.write_bytes(transformed.encode())
    report = dict(work_package='WP-1372', baseline=str(BASE), baseline_sha256=BASE_SHA,
        preparer=str(Path(__file__).resolve()), preparer_sha256=digest(Path(__file__)),
        files=[dict(relative=RELATIVE, control=str(CONTROL), control_sha256=CONTROL_SHA,
            candidate=str(destination), candidate_sha256=digest(destination))],
        diagnostics_only=True, fence_completion_required=True, wait_timeout_added=False,
        maximum_trace_lines=64, sampled_stall_threshold_us=2000000,
        compiled=False, runtime_tested=False, hardware_freeze_resolved=False)
    (out / 'source-manifest.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1372_SOURCE_READY files=1 fence_completion_required=1 timeout=0')


if __name__ == '__main__':
    main()
