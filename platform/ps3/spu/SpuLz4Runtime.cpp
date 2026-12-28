#if !defined(__PSL1GHT__)
#error "The SPU LZ4 runtime is only for PSL1GHT Cell builds"
#endif

#include "SpuLz4Runtime.hpp"

#include "SpuLz4Shared.h"

#include <cstdlib>
#include <cstring>
#include <malloc.h>
extern "C"
{
#include <pthread.h>
}

#include <sys/event_queue.h>
#include <sys/spu.h>
#include <sys/systime.h>

extern "C"
{
    extern const std::uint8_t openmw_ps3_spu_lz4_worker_elf[];
}

namespace OpenMWPS3::Spu
{
    namespace
    {
        constexpr std::uint64_t EventTimeoutUsecs = 2'000'000U;
        constexpr std::uint32_t MaximumSequence = 0x00fffffeU;

        class LockGuard final
        {
        public:
            explicit LockGuard(pthread_mutex_t& mutex)
                : mMutex(mutex)
            {
                static_cast<void>(pthread_mutex_lock(&mMutex));
            }

            ~LockGuard()
            {
                static_cast<void>(pthread_mutex_unlock(&mMutex));
            }

            LockGuard(const LockGuard&) = delete;
            LockGuard& operator=(const LockGuard&) = delete;

        private:
            pthread_mutex_t& mMutex;
        };

        class Runtime
        {
        public:
            SpuLz4Result decode(const void* source, std::size_t sourceBytes,
                void* output, std::size_t outputCapacity,
                std::size_t& decodedBytes)
            {
                LockGuard lock(mMutex);
                decodedBytes = 0;
                ++mStats.requests;
                if (source == nullptr || output == nullptr || sourceBytes == 0
                    || outputCapacity == 0
                    || sourceBytes > SpuLz4MaximumInputBytes
                    || outputCapacity > SpuLz4MaximumOutputBytes)
                {
                    ++mStats.rejected;
                    return SpuLz4Result::Rejected;
                }
                if (!initialize())
                    return SpuLz4Result::Unavailable;

                std::memcpy(mInput, source, sourceBytes);
                std::memset(mOutput, 0, outputCapacity);
                mSequence = mSequence >= MaximumSequence
                    ? 1U : mSequence + 1U;
                *mJob = {};
                mJob->inputEa = reinterpret_cast<std::uint64_t>(mInput);
                mJob->outputEa = reinterpret_cast<std::uint64_t>(mOutput);
                mJob->inputSize = static_cast<std::uint32_t>(sourceBytes);
                mJob->outputCapacity
                    = static_cast<std::uint32_t>(outputCapacity);
                mJob->sequence = mSequence;
                __sync_synchronize();

                const std::int64_t started = sysGetSystemTime();
                if (sysSpuThreadWriteSignal(mThread, 0, mSequence) != 0)
                    return failProtocol();
                sys_event_t event {};
                if (sysEventQueueReceive(
                        mEventQueue, &event, EventTimeoutUsecs) != 0)
                {
                    ++mStats.timeouts;
                    mHealthy = false;
                    updateFlags();
                    return SpuLz4Result::TimedOut;
                }
                const std::int64_t completed = sysGetSystemTime();
                if (started >= 0 && completed >= started)
                    mStats.workerUsecs += static_cast<std::uint64_t>(
                        completed - started);
                __sync_synchronize();

                const bool expectedEvent
                    = event.source == SPU_THREAD_EVENT_USER_KEY
                    && event.data_1 == mThread
                    && (event.data_2 >> 32U)
                        == OPENMW_PS3_SPU_LZ4_EVENT_PORT
                    && (event.data_2 & 0x00ffffffU) == mSequence;
                if (!expectedEvent || mJob->resultSequence != mSequence)
                    return failProtocol();
                if (mJob->resultCode
                        == OPENMW_PS3_SPU_LZ4_RESULT_DECODE_FAILED
                    || mJob->resultBytes < 0)
                {
                    ++mStats.decodeFailures;
                    return SpuLz4Result::DecodeFailed;
                }
                if (mJob->resultCode != OPENMW_PS3_SPU_LZ4_RESULT_OK
                    || static_cast<std::size_t>(mJob->resultBytes)
                        > outputCapacity)
                    return failProtocol();

                decodedBytes = static_cast<std::size_t>(mJob->resultBytes);
                std::memcpy(output, mOutput, decodedBytes);
                ++mStats.completed;
                mStats.inputBytes += sourceBytes;
                mStats.outputBytes += decodedBytes;
                updateFlags();
                return SpuLz4Result::Decoded;
            }

            void recordFallback()
            {
                LockGuard lock(mMutex);
                ++mStats.ppuFallbacks;
            }

            SpuLz4Stats stats()
            {
                LockGuard lock(mMutex);
                updateFlags();
                return mStats;
            }

            void shutdown()
            {
                LockGuard lock(mMutex);
                shutdownUnlocked();
            }

        private:
            bool initialize()
            {
                if (mStarted && mHealthy)
                    return true;
                if (mStarted || mInitializationAttempted)
                    return false;
                mInitializationAttempted = true;
                ++mStats.initializationAttempts;
                mInput = static_cast<std::uint8_t*>(
                    memalign(128, OPENMW_PS3_SPU_LZ4_INPUT_CAPACITY));
                mOutput = static_cast<std::uint8_t*>(
                    memalign(128, OPENMW_PS3_SPU_LZ4_OUTPUT_CAPACITY));
                mJob = static_cast<OpenMwPs3SpuLz4Job*>(
                    memalign(128, sizeof(OpenMwPs3SpuLz4Job)));
                if (mInput == nullptr || mOutput == nullptr || mJob == nullptr)
                    return failInitialization();
                *mJob = {};

                if (sysSpuInitialize(6, 0) != 0
                    || sysSpuImageImport(&mImage,
                        openmw_ps3_spu_lz4_worker_elf, 0) != 0)
                    return failInitialization();
                mImageImported = true;

                sysSpuThreadGroupAttribute groupAttribute {};
                sysSpuThreadGroupAttributeInitialize(groupAttribute);
                sysSpuThreadGroupAttributeName(
                    groupAttribute, "openmw-lz4-group");
                if (sysSpuThreadGroupCreate(
                        &mGroup, 1, 250, &groupAttribute) != 0)
                    return failInitialization();
                mGroupCreated = true;

                sys_event_queue_attr_t eventAttribute {
                    SYS_EVENT_QUEUE_FIFO, SYS_EVENT_QUEUE_PPU,
                    {'o', 'm', 'w', 'l', 'z', '4', 0, 0}
                };
                if (sysEventQueueCreate(&mEventQueue, &eventAttribute,
                        SYS_EVENT_QUEUE_KEY_LOCAL, 8) != 0)
                    return failInitialization();
                mEventQueueCreated = true;

                sysSpuThreadAttribute threadAttribute {};
                sysSpuThreadAttributeInitialize(threadAttribute);
                sysSpuThreadAttributeName(
                    threadAttribute, "openmw-lz4-worker");
                sysSpuThreadArgument arguments {};
                sysSpuThreadArgumentInitialize(arguments);
                arguments.arg0 = reinterpret_cast<std::uint64_t>(mJob);
                if (sysSpuThreadInitialize(&mThread, mGroup, 0, &mImage,
                        &threadAttribute, &arguments) != 0)
                    return failInitialization();
                mThreadInitialized = true;
                if (sysSpuThreadSetConfiguration(mThread,
                        SPU_SIGNAL1_OVERWRITE | SPU_SIGNAL2_OVERWRITE) != 0)
                    return failInitialization();
                if (sysSpuThreadConnectEvent(mThread, mEventQueue,
                        SPU_THREAD_EVENT_USER,
                        OPENMW_PS3_SPU_LZ4_EVENT_PORT) != 0)
                    return failInitialization();
                mEventConnected = true;
                if (sysSpuThreadGroupStart(mGroup) != 0)
                    return failInitialization();
                mStarted = true;
                mHealthy = true;
                ++mStats.workerStarts;
                updateFlags();
                return true;
            }

            bool failInitialization()
            {
                ++mStats.initializationFailures;
                shutdownUnlocked();
                updateFlags();
                return false;
            }

            SpuLz4Result failProtocol()
            {
                ++mStats.protocolFailures;
                mHealthy = false;
                updateFlags();
                return SpuLz4Result::ProtocolFailed;
            }

            void shutdownUnlocked()
            {
                if (mStarted)
                {
                    if (mHealthy)
                        static_cast<void>(
                            sysSpuThreadWriteSignal(mThread, 0, 0));
                    else
                        static_cast<void>(
                            sysSpuThreadGroupTerminate(mGroup, 1));
                    std::uint32_t cause = 0;
                    std::uint32_t status = 0;
                    static_cast<void>(
                        sysSpuThreadGroupJoin(mGroup, &cause, &status));
                    ++mStats.workerStops;
                }
                mStarted = false;
                mHealthy = false;
                if (mEventConnected)
                    static_cast<void>(sysSpuThreadDisconnectEvent(mThread,
                        SPU_THREAD_EVENT_USER,
                        OPENMW_PS3_SPU_LZ4_EVENT_PORT));
                mEventConnected = false;
                if (mEventQueueCreated)
                    static_cast<void>(
                        sysEventQueueDestroy(mEventQueue, 0));
                mEventQueueCreated = false;
                if (mGroupCreated)
                    static_cast<void>(sysSpuThreadGroupDestroy(mGroup));
                mGroupCreated = false;
                mThreadInitialized = false;
                if (mImageImported)
                    static_cast<void>(sysSpuImageClose(&mImage));
                mImageImported = false;
                std::free(mInput);
                std::free(mOutput);
                std::free(mJob);
                mInput = nullptr;
                mOutput = nullptr;
                mJob = nullptr;
                updateFlags();
            }

            void updateFlags()
            {
                mStats.initialized = mStarted;
                mStats.healthy = mStarted && mHealthy;
            }

            pthread_mutex_t mMutex = PTHREAD_MUTEX_INITIALIZER;
            SpuLz4Stats mStats {};
            sysSpuImage mImage {};
            sys_spu_group_t mGroup = 0;
            sys_spu_thread_t mThread = 0;
            sys_event_queue_t mEventQueue = 0;
            std::uint8_t* mInput = nullptr;
            std::uint8_t* mOutput = nullptr;
            OpenMwPs3SpuLz4Job* mJob = nullptr;
            std::uint32_t mSequence = 0;
            bool mInitializationAttempted = false;
            bool mImageImported = false;
            bool mGroupCreated = false;
            bool mThreadInitialized = false;
            bool mEventQueueCreated = false;
            bool mEventConnected = false;
            bool mStarted = false;
            bool mHealthy = false;
        };

        Runtime& runtime()
        {
            static Runtime* const instance = new Runtime;
            return *instance;
        }
    }

    SpuLz4Result trySpuLz4Decompress(const void* source,
        std::size_t sourceBytes, void* output, std::size_t outputCapacity,
        std::size_t& decodedBytes)
    {
        return runtime().decode(
            source, sourceBytes, output, outputCapacity, decodedBytes);
    }

    void recordSpuLz4PpuFallback(SpuLz4Result)
    {
        runtime().recordFallback();
    }

    SpuLz4Stats spuLz4Stats()
    {
        return runtime().stats();
    }

    void shutdownSpuLz4Runtime()
    {
        runtime().shutdown();
    }
}
