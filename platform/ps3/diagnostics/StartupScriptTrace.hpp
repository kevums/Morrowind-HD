#pragma once

#include <cerrno>
#include <cstdint>
#include <cstdio>
#if defined(__PSL1GHT__)
#include <sys/systime.h>
#endif

namespace OpenMWPS3::Diagnostic
{
    // Synchronous main-thread startup only. No script ordering or lifetime changes.
    class StartupScriptTrace
    {
    public:
        using Clock = std::int64_t (*)();
        static constexpr unsigned RecordLimit = 2048;
        StartupScriptTrace(const char* path, Clock clock) : mPath(path), mClock(clock) {}
        bool active() const noexcept { return mActive; }

        class Session
        {
        public:
            explicit Session(StartupScriptTrace& trace) noexcept : mTrace(trace), mOwner(!trace.mUsed)
            {
                if (mOwner)
                {
                    trace.mUsed = trace.mActive = true;
                    trace.record("begin", "startup", "none", 0, 0, -1);
                }
            }
            void complete() noexcept { mComplete = true; }
            ~Session()
            {
                if (mOwner)
                {
                    // Reserve one terminal record even when the detail limit is exhausted.
                    mTrace.record("exit", "startup", "none", 0, 0, mComplete ? 1 : -1, true);
                    mTrace.mActive = false;
                }
            }
            Session(const Session&) = delete;
            Session& operator=(const Session&) = delete;
        private:
            StartupScriptTrace& mTrace;
            bool mOwner;
            bool mComplete = false;
        };

        class Span
        {
        public:
            Span(StartupScriptTrace& trace, const char* phase, const char* script) noexcept
                : mTrace(trace), mPhase(phase), mEnabled(trace.active())
            {
                if (mEnabled)
                {
                    for (unsigned i = 0; i < sizeof(mScript) - 1 && script[i]; ++i)
                    {
                        const unsigned char c = static_cast<unsigned char>(script[i]);
                        mScript[i] = c > 32 && c < 127 && c != '=' ? static_cast<char>(c) : '_';
                    }
                    mParent = trace.mCurrent;
                    mId = ++trace.mNext;
                    trace.mCurrent = mId;
                    trace.record("begin", mPhase, mScript, mId, mParent, -1);
                }
            }
            void complete(bool result = true) noexcept { mResult = result ? 1 : 0; }
            void finish() noexcept { complete(); close(); }
            ~Span() { close(); }
        private:
            void close() noexcept
            {
                if (mEnabled)
                {
                    mTrace.record("exit", mPhase, mScript, mId, mParent, mResult);
                    mTrace.mCurrent = mParent;
                    mEnabled = false;
                }
            }
        public:
            Span(const Span&) = delete;
            Span& operator=(const Span&) = delete;
        private:
            StartupScriptTrace& mTrace;
            const char* mPhase;
            bool mEnabled;
            unsigned mId = 0;
            unsigned mParent = 0;
            int mResult = -1; // Scope exit without complete() may be unwinding, not success.
            char mScript[65] {};
        };

        void setPass(unsigned pass) noexcept { if (mActive) mPass = pass; }

    private:
        void record(const char* event, const char* phase, const char* script,
            unsigned span, unsigned parent, int result, bool terminal = false) noexcept
        {
            if (!mActive)
                return;
            if (mSequence >= RecordLimit && !terminal)
            {
                ++mDropped;
                return;
            }
            const int savedErrno = errno;
            const auto time = mClock();
            char line[384];
            const int size = std::snprintf(line, sizeof(line),
                "OPENMW_PS3_STARTUP_SCRIPT schema=1 sequence=%u sampled_us=%lld pass=%u "
                "event=%s phase=%s span=%u parent=%u script=%s result=%d lost=%u dropped=%u\n",
                ++mSequence, static_cast<long long>(time), mPass, event, phase, span, parent,
                script, result, mLost, mDropped);
            bool written = false;
            if (size > 0 && static_cast<unsigned>(size) < sizeof(line))
            {
                if (std::FILE* output = std::fopen(mPath, mOpened ? "ab" : "wb"))
                {
                    mOpened = true;
                    std::setvbuf(output, nullptr, _IONBF, 0);
                    const bool complete = std::fwrite(line, 1, size, output) == static_cast<unsigned>(size);
                    const int closed = std::fclose(output);
                    written = complete && closed == 0;
                }
            }
            if (!written)
                ++mLost;
            errno = savedErrno;
        }

        const char* mPath;
        Clock mClock;
        unsigned mSequence = 0, mLost = 0, mDropped = 0, mPass = 0, mNext = 0, mCurrent = 0;
        bool mUsed = false, mActive = false, mOpened = false;
    };

#if defined(__PSL1GHT__)
    inline std::int64_t startupScriptClock() { return sysGetSystemTime(); }
    inline StartupScriptTrace& startupScriptTrace()
    {
        static StartupScriptTrace trace("/dev_hdd0/tmp/openmw_ps3_w1412_startup_scripts.txt", startupScriptClock);
        return trace;
    }
#endif
}
