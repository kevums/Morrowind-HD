#pragma once

#include <cerrno>
#include <cstddef>
#include <cstdint>
#include <cstdio>

namespace OpenMWPS3::Diagnostic
{
    // One interior transition per process. No background writer or heap-owned state.
    class CellLoadTrace
    {
    public:
        struct Memory
        {
            std::int64_t time = 0;
            int result = -1;
            unsigned int available = 0;
            int arena = 0;
            int allocated = 0;
            int free = 0;
        };
        using Sample = Memory (*)();
        static constexpr unsigned int RecordLimit = 2048;
        static constexpr unsigned int ObjectLimit = 256;

        CellLoadTrace(const char* path, Sample sample) : mPath(path), mSample(sample) {}
        bool active() const { return mActive; }

        bool begin()
        {
            if (mUsed)
                return false;
            mUsed = mActive = true;
            record("interior_begin");
            return true;
        }

        void end()
        {
            record("interior_scope_exit"); // Also emitted while unwinding; not a success marker.
            mActive = false;
        }

        void record(const char* stage, const char* pass = "none", unsigned int index = 0,
            const char* object = "none")
        {
            if (!mActive || mSequence >= RecordLimit)
                return;
            const int savedErrno = errno;
            if (mSequence + 1 == RecordLimit)
                stage = "record_limit";
            char safeObject[65] {};
            std::size_t length = 0;
            for (; length < sizeof(safeObject) - 1 && object[length] != '\0'; ++length)
            {
                const unsigned char ch = static_cast<unsigned char>(object[length]);
                safeObject[length] = ch > 32 && ch < 127 && ch != '=' ? static_cast<char>(ch) : '_';
            }
            const Memory memory = mSample();
            char line[512];
            const int size = std::snprintf(line, sizeof(line),
                "OPENMW_PS3_CELL_LOAD schema=1 sequence=%u stage=%s pass=%s index=%u object=%s "
                "sampled_us=%lld memory_result=%d kernel_free=%u arena=%d allocated=%d free=%d lost=%u\n",
                ++mSequence, stage, pass, index, safeObject, static_cast<long long>(memory.time),
                memory.result, memory.available, memory.arena, memory.allocated, memory.free, mLost);
            bool written = false;
            if (size > 0 && static_cast<std::size_t>(size) < sizeof(line))
            {
                // Recovery after a failed first open still truncates an older run's file.
                if (std::FILE* output = std::fopen(mPath, mOpened ? "ab" : "wb"))
                {
                    mOpened = true;
                    std::setvbuf(output, nullptr, _IONBF, 0);
                    const bool complete = std::fwrite(line, 1, static_cast<std::size_t>(size), output)
                        == static_cast<std::size_t>(size);
                    const int closed = std::fclose(output);
                    written = complete && closed == 0;
                }
            }
            if (!written)
                ++mLost;
            errno = savedErrno;
        }

        void object(const char* stage, const char* pass, unsigned int index, const char* id)
        {
            if (index <= ObjectLimit)
                record(stage, pass, index, id);
            else if (index == ObjectLimit + 1 && stage[0] == 'b')
                record("object_detail_limit", pass, index);
        }

        class Scope
        {
        public:
            explicit Scope(CellLoadTrace& trace) : mTrace(trace), mOwner(trace.begin()) {}
            ~Scope() { if (mOwner) mTrace.end(); }
            Scope(const Scope&) = delete;
            Scope& operator=(const Scope&) = delete;
        private:
            CellLoadTrace& mTrace;
            bool mOwner;
        };

    private:
        const char* mPath;
        Sample mSample;
        unsigned int mSequence = 0;
        unsigned int mLost = 0;
        bool mUsed = false;
        bool mActive = false;
        bool mOpened = false;
    };
}
