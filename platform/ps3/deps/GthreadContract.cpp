#include "GthreadContract.hpp"

#include <array>
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <cstdio>
#include <exception>
#include <future>
#include <mutex>
#include <shared_mutex>
#include <thread>

#ifdef __PSL1GHT__
#include <sys/tty.h>
#endif

namespace
{
    constexpr std::uint32_t sThreadCount = 4;
    constexpr std::uint32_t sIterationsPerThread = 4096;
    constexpr std::uint64_t sFnvOffset = UINT64_C(1469598103934665603);
    constexpr std::uint64_t sFnvPrime = UINT64_C(1099511628211);

    struct SharedState;

    struct ThreadLocalState
    {
        std::uint32_t token = 0;
        std::atomic<std::uint32_t>* destructorCount = nullptr;

        ~ThreadLocalState()
        {
            if (token != 0 && destructorCount != nullptr)
                destructorCount->fetch_add(1, std::memory_order_seq_cst);
        }
    };

    thread_local ThreadLocalState sThreadLocal;

    struct WorkerContext
    {
        SharedState* shared = nullptr;
        std::promise<std::uint32_t>* promise = nullptr;
        std::thread::id id;
        std::uint32_t index = 0;
        std::uint32_t token = 0;
        std::uint32_t threadLocalValid = 0;
        std::uint32_t apiErrors = 0;
    };

    struct SharedState
    {
        std::mutex counterMutex;
        std::recursive_mutex recursiveMutex;
        std::shared_mutex sharedMutex;
        std::mutex startMutex;
        std::condition_variable readyCondition;
        std::condition_variable startCondition;
        std::condition_variable timeoutCondition;
        std::once_flag once;
        std::atomic<std::uint32_t> activeCriticalSections{ 0 };
        std::atomic<std::uint32_t> criticalOverlaps{ 0 };
        std::atomic<std::uint32_t> onceCalls{ 0 };
        std::atomic<std::uint32_t> threadLocalDestructors{ 0 };
        std::atomic<std::uint32_t> apiErrors{ 0 };
        std::uint32_t readyThreads = 0;
        std::uint32_t counter = 0;
        std::uint32_t sharedValue = 0;
        bool start = false;
    };

    void trace(const char* phase, std::uint32_t value)
    {
#ifdef __PSL1GHT__
        char line[96];
        u32 written = 0;
        const int length = std::snprintf(line, sizeof(line),
            "gthread_phase phase=%s value=%u\n", phase, value);
        if (length > 0 && static_cast<std::size_t>(length) < sizeof(line))
            (void)sysTtyWrite(1, line, static_cast<u32>(length), &written);
#else
        (void)phase;
        (void)value;
#endif
    }

    void hashU32(std::uint64_t& hash, std::uint32_t value)
    {
        for (unsigned int shift = 0; shift < 32; shift += 8)
        {
            hash ^= (value >> shift) & UINT32_C(0xff);
            hash *= sFnvPrime;
        }
    }

    void worker(WorkerContext* context)
    {
        SharedState& shared = *context->shared;
        try
        {
            trace("worker_enter", context->index);
            context->id = std::this_thread::get_id();
            trace("worker_id", context->index);
            sThreadLocal.token = context->token;
            sThreadLocal.destructorCount = &shared.threadLocalDestructors;
            trace("worker_tls", context->index);
            std::call_once(shared.once,
                [&shared] { shared.onceCalls.fetch_add(1); });
            trace("worker_once", context->index);

            {
                std::unique_lock lock(shared.startMutex);
                ++shared.readyThreads;
                shared.readyCondition.notify_one();
                trace("worker_ready", context->index);
                shared.startCondition.wait(lock, [&shared] { return shared.start; });
            }

            for (std::uint32_t iteration = 0; iteration < sIterationsPerThread;
                 ++iteration)
            {
                std::lock_guard lock(shared.counterMutex);
                if (shared.activeCriticalSections.fetch_add(1) != 0)
                    shared.criticalOverlaps.fetch_add(1);
                ++shared.counter;
                shared.activeCriticalSections.fetch_sub(1);
            }

            {
                std::unique_lock lock(shared.sharedMutex);
                ++shared.sharedValue;
            }
            {
                std::shared_lock lock(shared.sharedMutex);
                if (shared.sharedValue == 0)
                    ++context->apiErrors;
            }

            std::this_thread::yield();
            context->threadLocalValid
                = sThreadLocal.token == context->token ? 1U : 0U;
            context->promise->set_value(context->token);
        }
        catch (const std::exception&)
        {
            ++context->apiErrors;
            shared.apiErrors.fetch_add(1);
        }
        catch (...)
        {
            ++context->apiErrors;
            shared.apiErrors.fetch_add(1);
        }
    }

    void writeResult(const OpenMWPS3GthreadContractResult& result)
    {
#ifdef __PSL1GHT__
        FILE* output
            = std::fopen("/dev_hdd0/tmp/openmw_ps3_wp395_gthread.txt", "wb");
        if (output == nullptr)
            return;
        std::fprintf(output,
            "schema=1\npassed=%u\nthreads=%u\niterations=%u\ncreated=%u\n"
            "joined=%u\nready=%u\ncounter=%u\noverlaps=%u\nonce=%u\n"
            "thread_local_checks=%u\nthread_local_destructors=%u\n"
            "distinct_ids=%u\nfuture_values=%u\nshared_mutex=%u\nrecursive=%u\n"
            "condition=%u\ntimed_wait=%u\nasync=%u\nyield=%u\napi_errors=%u\n"
            "semantic_hash=%016llx\n",
            result.passed, result.threadCount, result.iterationsPerThread,
            result.threadsCreated, result.threadsJoined, result.readyThreads,
            result.counter, result.criticalOverlaps, result.onceCalls,
            result.threadLocalChecks, result.threadLocalDestructors,
            result.distinctThreadIds, result.futureValues,
            result.sharedMutexValue, result.recursiveMutexPassed,
            result.conditionPassed, result.timedWaitPassed, result.asyncPassed,
            result.yieldPassed, result.apiErrors,
            static_cast<unsigned long long>(result.semanticHash));
        std::fclose(output);
#else
        (void)result;
#endif
    }
}

OpenMWPS3GthreadContractResult openmwPs3RunGthreadContract()
{
    OpenMWPS3GthreadContractResult result;
    SharedState shared;
    std::array<WorkerContext, sThreadCount> contexts;
    std::array<std::promise<std::uint32_t>, sThreadCount> promises;
    std::array<std::future<std::uint32_t>, sThreadCount> futures;
    std::array<std::thread, sThreadCount> threads;

    result.threadCount = sThreadCount;
    result.iterationsPerThread = sIterationsPerThread;
    trace("begin", 0);

    for (std::uint32_t index = 0; index < sThreadCount; ++index)
    {
        contexts[index].shared = &shared;
        contexts[index].promise = &promises[index];
        contexts[index].index = index;
        contexts[index].token = UINT32_C(0x39500000) + index;
        futures[index] = promises[index].get_future();
        try
        {
            threads[index] = std::thread(worker, &contexts[index]);
            ++result.threadsCreated;
            trace("main_created", result.threadsCreated);
        }
        catch (const std::exception&)
        {
            ++result.apiErrors;
            break;
        }
    }

    {
        std::unique_lock lock(shared.startMutex);
        shared.readyCondition.wait(lock,
            [&shared, &result] {
                return shared.readyThreads == result.threadsCreated;
            });
        result.readyThreads = shared.readyThreads;
        shared.start = true;
    }
    shared.startCondition.notify_all();
    result.conditionPassed
        = result.readyThreads == result.threadsCreated ? 1U : 0U;

    for (std::uint32_t index = 0; index < result.threadsCreated; ++index)
    {
        try
        {
            if (futures[index].get() == contexts[index].token)
                ++result.futureValues;
        }
        catch (const std::exception&)
        {
            ++result.apiErrors;
        }
    }

    for (std::uint32_t index = 0; index < result.threadsCreated; ++index)
    {
        if (threads[index].joinable())
        {
            threads[index].join();
            ++result.threadsJoined;
        }
    }
    trace("joined", result.threadsJoined);

    trace("statistics_begin", 0);
    result.counter = shared.counter;
    result.criticalOverlaps = shared.criticalOverlaps.load();
    result.onceCalls = shared.onceCalls.load();
    result.threadLocalDestructors = shared.threadLocalDestructors.load();
    result.sharedMutexValue = shared.sharedValue;
    result.apiErrors += shared.apiErrors.load();

    for (std::uint32_t index = 0; index < result.threadsCreated; ++index)
    {
        result.threadLocalChecks += contexts[index].threadLocalValid;
        result.apiErrors += contexts[index].apiErrors;
        bool unique = contexts[index].id != std::this_thread::get_id();
        for (std::uint32_t other = 0; other < index; ++other)
            unique = unique && contexts[index].id != contexts[other].id;
        result.distinctThreadIds += unique ? 1U : 0U;
    }
    trace("statistics_end", result.distinctThreadIds);

    trace("recursive_begin", 0);
    try
    {
        shared.recursiveMutex.lock();
        shared.recursiveMutex.lock();
        shared.recursiveMutex.unlock();
        shared.recursiveMutex.unlock();
        result.recursiveMutexPassed = 1;
    }
    catch (const std::exception&)
    {
        ++result.apiErrors;
    }
    trace("recursive_end", result.recursiveMutexPassed);

    trace("timed_wait_begin", 0);
    {
        std::unique_lock lock(shared.startMutex);
        const std::cv_status status = shared.timeoutCondition.wait_for(
            lock, std::chrono::milliseconds(2));
        result.timedWaitPassed
            = status == std::cv_status::timeout ? 1U : 0U;
    }
    trace("timed_wait_end", result.timedWaitPassed);

    trace("async_begin", 0);
    try
    {
        std::future<std::uint32_t> asynchronous
            = std::async(std::launch::async, [] { return UINT32_C(0x395a5a5a); });
        result.asyncPassed
            = asynchronous.get() == UINT32_C(0x395a5a5a) ? 1U : 0U;
    }
    catch (const std::exception&)
    {
        ++result.apiErrors;
    }
    trace("async_end", result.asyncPassed);

    std::this_thread::yield();
    result.yieldPassed = 1;

    result.passed = result.threadsCreated == sThreadCount
            && result.threadsJoined == sThreadCount
            && result.readyThreads == sThreadCount
            && result.counter == sThreadCount * sIterationsPerThread
            && result.criticalOverlaps == 0 && result.onceCalls == 1
            && result.threadLocalChecks == sThreadCount
            && result.threadLocalDestructors == sThreadCount
            && result.distinctThreadIds == sThreadCount
            && result.futureValues == sThreadCount
            && result.sharedMutexValue == sThreadCount
            && result.recursiveMutexPassed != 0 && result.conditionPassed != 0
            && result.timedWaitPassed != 0 && result.asyncPassed != 0
            && result.yieldPassed != 0 && result.apiErrors == 0
        ? 1U
        : 0U;

    result.semanticHash = sFnvOffset;
    hashU32(result.semanticHash, result.threadCount);
    hashU32(result.semanticHash, result.iterationsPerThread);
    hashU32(result.semanticHash, result.threadsCreated);
    hashU32(result.semanticHash, result.threadsJoined);
    hashU32(result.semanticHash, result.readyThreads);
    hashU32(result.semanticHash, result.counter);
    hashU32(result.semanticHash, result.criticalOverlaps);
    hashU32(result.semanticHash, result.onceCalls);
    hashU32(result.semanticHash, result.threadLocalChecks);
    hashU32(result.semanticHash, result.threadLocalDestructors);
    hashU32(result.semanticHash, result.distinctThreadIds);
    hashU32(result.semanticHash, result.futureValues);
    hashU32(result.semanticHash, result.sharedMutexValue);
    hashU32(result.semanticHash, result.recursiveMutexPassed);
    hashU32(result.semanticHash, result.conditionPassed);
    hashU32(result.semanticHash, result.timedWaitPassed);
    hashU32(result.semanticHash, result.asyncPassed);
    hashU32(result.semanticHash, result.yieldPassed);
    hashU32(result.semanticHash, result.apiErrors);
    hashU32(result.semanticHash, result.passed);
    return result;
}

int main()
{
    const OpenMWPS3GthreadContractResult result
        = openmwPs3RunGthreadContract();
    std::printf("OPENMW_PS3_WP395_GTHREAD schema=1\n");
    std::printf(
        "gthread_result passed=%u threads=%u/%u counter=%u/%u overlaps=%u "
        "once=%u tls=%u/%u tls_dtors=%u/%u ids=%u/%u futures=%u/%u "
        "shared=%u/%u recursive=%u condition=%u timed_wait=%u async=%u "
        "yield=%u api_errors=%u hash=%016llx\n",
        result.passed, result.threadsJoined, result.threadCount, result.counter,
        result.threadCount * result.iterationsPerThread,
        result.criticalOverlaps, result.onceCalls, result.threadLocalChecks,
        result.threadCount, result.threadLocalDestructors, result.threadCount,
        result.distinctThreadIds, result.threadCount, result.futureValues,
        result.threadCount, result.sharedMutexValue, result.threadCount,
        result.recursiveMutexPassed, result.conditionPassed,
        result.timedWaitPassed, result.asyncPassed, result.yieldPassed,
        result.apiErrors,
        static_cast<unsigned long long>(result.semanticHash));
    writeResult(result);
    std::printf("OPENMW_PS3_WP395_GTHREAD_END failures=%u\n",
        result.passed != 0 ? 0U : 1U);
    return result.passed != 0 ? 0 : 1;
}
