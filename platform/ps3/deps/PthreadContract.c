#include "PthreadContract.h"

#include <errno.h>
#include <pthread.h>
#include <sched.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/time.h>
#include <time.h>

#ifdef __PSL1GHT__
#include <sys/systime.h>
#include <sys/tty.h>
#endif

enum
{
    ThreadCount = 4,
    IterationsPerThread = 4096,
    WaitTimeoutSeconds = 10
};

typedef struct WorkerContext
{
    uint32_t index;
    uint32_t token;
    uint32_t api_errors;
    uint32_t error_mask;
    uint32_t tls_valid;
    pthread_t self;
} WorkerContext;

typedef struct SharedState
{
    pthread_mutex_t mutex;
    pthread_once_t once;
    pthread_key_t tls_key;
    pthread_t main_thread;
    WorkerContext workers[ThreadCount];
    uint32_t ready_threads;
    uint32_t start;
    uint32_t counter;
    uint32_t active_critical_sections;
    uint32_t critical_overlaps;
    uint32_t once_calls;
    uint32_t tls_destructors;
    uint32_t invalid_tls_destructors;
} SharedState;

static SharedState g_state = {
    .mutex = PTHREAD_MUTEX_INITIALIZER,
    .once = PTHREAD_ONCE_INIT,
};

typedef struct ConditionProbe
{
    pthread_mutex_t mutex;
    pthread_cond_t condition;
    uint32_t ready;
    uint32_t predicate;
    uint32_t woke;
    uint32_t waits;
    uint32_t api_errors;
} ConditionProbe;

static ConditionProbe g_condition_probe = {
    .mutex = PTHREAD_MUTEX_INITIALIZER,
    .condition = PTHREAD_COND_INITIALIZER,
};

static const uint64_t FnvOffset = UINT64_C(1469598103934665603);
static const uint64_t FnvPrime = UINT64_C(1099511628211);

static void trace_phase(const char* actor, uint32_t index, const char* phase)
{
#ifdef __PSL1GHT__
    char line[96];
    u32 written = 0;
    const int length = snprintf(line, sizeof(line),
        "pthread_phase actor=%s index=%u phase=%s\n", actor, index, phase);
    if (length > 0 && (size_t)length < sizeof(line))
        (void)sysTtyWrite(1, line, (u32)length, &written);
#else
    (void)actor;
    (void)index;
    (void)phase;
#endif
}

static void trace_value(const char* actor, uint32_t index, uint32_t value)
{
#ifdef __PSL1GHT__
    char line[96];
    u32 written = 0;
    const int length = snprintf(line, sizeof(line),
        "pthread_value actor=%s index=%u value=%u\n", actor, index, value);
    if (length > 0 && (size_t)length < sizeof(line))
        (void)sysTtyWrite(1, line, (u32)length, &written);
#else
    (void)actor;
    (void)index;
    (void)value;
#endif
}

static void hash_u32(uint64_t* hash, uint32_t value)
{
    unsigned int shift;
    for (shift = 0; shift < 32; shift += 8)
    {
        *hash ^= (value >> shift) & UINT32_C(0xff);
        *hash *= FnvPrime;
    }
}

static void short_pause(void)
{
#ifdef __PSL1GHT__
    sysUsleep(1000);
#else
    const struct timespec delay = { 0, 1000000L };
    nanosleep(&delay, NULL);
#endif
}

static uint32_t wait_for_value(const uint32_t* value, uint32_t expected)
{
    uint32_t attempt;
    for (attempt = 0; attempt < WaitTimeoutSeconds * 1000U; ++attempt)
    {
        if (__atomic_load_n(value, __ATOMIC_SEQ_CST) == expected)
            return 1;
        short_pause();
    }
    return 0;
}

static void once_routine(void)
{
    __atomic_add_fetch(&g_state.once_calls, 1U, __ATOMIC_SEQ_CST);
}

static void tls_destructor(void* value)
{
    uint32_t index;
    uint32_t valid = 0;
    for (index = 0; index < ThreadCount; ++index)
    {
        if (value == &g_state.workers[index].token)
        {
            valid = 1;
            break;
        }
    }
    __atomic_add_fetch(&g_state.tls_destructors, 1U, __ATOMIC_SEQ_CST);
    if (valid == 0)
        __atomic_add_fetch(&g_state.invalid_tls_destructors, 1U, __ATOMIC_SEQ_CST);
}

static void note_worker_error(
    WorkerContext* worker, int status, uint32_t error_bit)
{
    if (status != 0)
    {
        ++worker->api_errors;
        worker->error_mask |= error_bit;
    }
}

static void* condition_waiter(void* opaque)
{
    ConditionProbe* probe = opaque;
    int status = pthread_mutex_lock(&probe->mutex);
    if (status != 0)
    {
        ++probe->api_errors;
        return NULL;
    }
    __atomic_store_n(&probe->ready, 1U, __ATOMIC_SEQ_CST);
    while (probe->predicate == 0)
    {
        ++probe->waits;
        status = pthread_cond_wait(&probe->condition, &probe->mutex);
        if (status != 0)
        {
            ++probe->api_errors;
            break;
        }
    }
    status = pthread_mutex_unlock(&probe->mutex);
    if (status != 0)
        ++probe->api_errors;
    if (probe->predicate != 0 && probe->api_errors == 0)
        __atomic_store_n(&probe->woke, 1U, __ATOMIC_SEQ_CST);
    return NULL;
}

static uint32_t test_condition_signal(uint32_t* api_errors, uint32_t* waits)
{
    pthread_attr_t attributes;
    pthread_t thread;
    int status = pthread_attr_init(&attributes);
    if (status != 0)
    {
        ++*api_errors;
        return 0;
    }
    status = pthread_attr_setdetachstate(&attributes, PTHREAD_CREATE_DETACHED);
    if (status == 0)
        status = pthread_create(&thread, &attributes, condition_waiter,
            &g_condition_probe);
    if (pthread_attr_destroy(&attributes) != 0)
        ++*api_errors;
    if (status != 0)
    {
        ++*api_errors;
        return 0;
    }

    if (wait_for_value(&g_condition_probe.ready, 1U) == 0)
        return 0;
    status = pthread_mutex_lock(&g_condition_probe.mutex);
    if (status != 0)
    {
        ++*api_errors;
        return 0;
    }
    g_condition_probe.predicate = 1;
    status = pthread_cond_signal(&g_condition_probe.condition);
    if (status != 0)
        ++*api_errors;
    status = pthread_mutex_unlock(&g_condition_probe.mutex);
    if (status != 0)
        ++*api_errors;

    const uint32_t passed = wait_for_value(&g_condition_probe.woke, 1U);
    *waits = g_condition_probe.waits;
    *api_errors += g_condition_probe.api_errors;
    return passed;
}

static void* worker_routine(void* opaque)
{
    WorkerContext* worker = opaque;
    uint32_t iteration;
    int status;

    trace_phase("worker", worker->index, "enter");
    worker->self = pthread_self();
    note_worker_error(worker, pthread_once(&g_state.once, once_routine), 1U);
    trace_phase("worker", worker->index, "once");
    note_worker_error(worker,
        pthread_setspecific(g_state.tls_key, &worker->token), 2U);
    worker->tls_valid
        = pthread_getspecific(g_state.tls_key) == &worker->token ? 1U : 0U;
    trace_phase("worker", worker->index, "tls");

    __atomic_add_fetch(&g_state.ready_threads, 1U, __ATOMIC_SEQ_CST);
    trace_phase("worker", worker->index, "ready");
    while (__atomic_load_n(&g_state.start, __ATOMIC_SEQ_CST) == 0)
        sched_yield();
    trace_phase("worker", worker->index, "started");

    for (iteration = 0; iteration < IterationsPerThread; ++iteration)
    {
        status = pthread_mutex_lock(&g_state.mutex);
        note_worker_error(worker, status, 4U);
        if (status != 0)
            break;

        if (__atomic_add_fetch(&g_state.active_critical_sections, 1U,
                __ATOMIC_SEQ_CST) != 1U)
        {
            __atomic_add_fetch(&g_state.critical_overlaps, 1U,
                __ATOMIC_SEQ_CST);
        }
        ++g_state.counter;
        __atomic_sub_fetch(&g_state.active_critical_sections, 1U,
            __ATOMIC_SEQ_CST);

        status = pthread_mutex_unlock(&g_state.mutex);
        note_worker_error(worker, status, 8U);
        if (status != 0)
            break;
    }
    worker->tls_valid = worker->tls_valid != 0
            && pthread_getspecific(g_state.tls_key) == &worker->token
        ? 1U
        : 0U;
    trace_phase("worker", worker->index, "return");
    return &worker->token;
}

static uint32_t test_recursive_mutex(uint32_t* api_errors)
{
    pthread_mutexattr_t attributes;
    pthread_mutex_t mutex;
    int statuses[7];

    statuses[0] = pthread_mutexattr_init(&attributes);
    statuses[1] = statuses[0] == 0
        ? pthread_mutexattr_settype(&attributes, PTHREAD_MUTEX_RECURSIVE)
        : EINVAL;
    statuses[2] = statuses[1] == 0
        ? pthread_mutex_init(&mutex, &attributes)
        : EINVAL;
    statuses[3] = statuses[2] == 0 ? pthread_mutex_lock(&mutex) : EINVAL;
    statuses[4] = statuses[3] == 0 ? pthread_mutex_lock(&mutex) : EINVAL;
    statuses[5] = statuses[4] == 0 ? pthread_mutex_unlock(&mutex) : EINVAL;
    statuses[6] = statuses[5] == 0 ? pthread_mutex_unlock(&mutex) : EINVAL;

    if (statuses[2] == 0)
    {
        const int status = pthread_mutex_destroy(&mutex);
        if (status != 0)
            ++*api_errors;
    }
    if (statuses[0] == 0)
    {
        const int status = pthread_mutexattr_destroy(&attributes);
        if (status != 0)
            ++*api_errors;
    }

    for (uint32_t index = 0; index < 7; ++index)
    {
        if (statuses[index] != 0)
            ++*api_errors;
    }
    return statuses[6] == 0 ? 1U : 0U;
}

static uint32_t test_rwlock(uint32_t* api_errors)
{
    pthread_rwlock_t lock;
    int status;
    uint32_t passed = 1;

    status = pthread_rwlock_init(&lock, NULL);
    if (status != 0)
    {
        ++*api_errors;
        return 0;
    }
    status = pthread_rwlock_rdlock(&lock);
    if (status != 0)
    {
        ++*api_errors;
        passed = 0;
    }
    else
    {
        status = pthread_rwlock_trywrlock(&lock);
        if (status != EBUSY)
        {
            ++*api_errors;
            passed = 0;
            if (status == 0)
                pthread_rwlock_unlock(&lock);
        }
        status = pthread_rwlock_unlock(&lock);
        if (status != 0)
        {
            ++*api_errors;
            passed = 0;
        }
    }
    status = pthread_rwlock_wrlock(&lock);
    if (status != 0)
    {
        ++*api_errors;
        passed = 0;
    }
    else
    {
        status = pthread_rwlock_unlock(&lock);
        if (status != 0)
        {
            ++*api_errors;
            passed = 0;
        }
    }
    status = pthread_rwlock_destroy(&lock);
    if (status != 0)
    {
        ++*api_errors;
        passed = 0;
    }
    return passed;
}

OpenMWPS3PthreadContractResult openmw_ps3_run_pthread_contract(void)
{
    OpenMWPS3PthreadContractResult result = { 0 };
    uint32_t index;
    int status;

    result.thread_count = ThreadCount;
    result.iterations_per_thread = IterationsPerThread;
    trace_phase("main", 0, "begin");
    status = pthread_key_create(&g_state.tls_key, tls_destructor);
    if (status != 0)
    {
        ++result.api_errors;
        return result;
    }

    g_state.main_thread = pthread_self();
    status = pthread_mutex_lock(&g_state.mutex);
    if (status != 0)
    {
        ++result.api_errors;
        pthread_key_delete(g_state.tls_key);
        return result;
    }
    trace_phase("main", 0, "locked");

    status = pthread_mutex_trylock(&g_state.mutex);
    result.trylock_busy = status == EBUSY ? 1U : 0U;
    if (status != EBUSY)
    {
        ++result.api_errors;
        if (status == 0)
            pthread_mutex_unlock(&g_state.mutex);
    }
    status = pthread_mutex_unlock(&g_state.mutex);
    if (status != 0)
        ++result.api_errors;

    for (index = 0; index < ThreadCount; ++index)
    {
        WorkerContext* worker = &g_state.workers[index];
        worker->index = index;
        worker->token = UINT32_C(0x50530000) + index;
        status = pthread_create(&worker->self, NULL, worker_routine, worker);
        if (status != 0)
        {
            ++result.api_errors;
            break;
        }
        ++result.threads_created;
    }
    trace_phase("main", result.threads_created, "created");

    if (wait_for_value(&g_state.ready_threads, result.threads_created) == 0)
        ++result.api_errors;
    trace_phase("main", g_state.ready_threads, "ready");
    __atomic_store_n(&g_state.start, 1U, __ATOMIC_SEQ_CST);
    trace_phase("main", 0, "start");

    for (index = 0; index < result.threads_created; ++index)
    {
        void* returned = NULL;
        WorkerContext* worker = &g_state.workers[index];
        trace_phase("main", index, "join_begin");
        status = pthread_join(worker->self, &returned);
        if (status != 0)
        {
            ++result.api_errors;
            continue;
        }
        ++result.threads_joined;
        trace_phase("main", index, "join_end");
        if (returned == &worker->token)
            ++result.join_values;
        else
        {
            trace_value("join_return", index, 1U);
        }
    }

    result.ready_threads = g_state.ready_threads;
    result.counter = g_state.counter;
    result.critical_overlaps = g_state.critical_overlaps;
    result.once_calls = g_state.once_calls;
    result.tls_destructors = g_state.tls_destructors;
    for (index = 0; index < result.threads_created; ++index)
    {
        const WorkerContext* worker = &g_state.workers[index];
        uint32_t other;
        result.api_errors += worker->api_errors;
        trace_value("worker_error_mask", index, worker->error_mask);
        result.tls_checks += worker->tls_valid;
        if (!pthread_equal(worker->self, g_state.main_thread))
        {
            uint32_t unique = 1;
            for (other = 0; other < index; ++other)
            {
                if (pthread_equal(worker->self, g_state.workers[other].self))
                    unique = 0;
            }
            result.distinct_workers += unique;
        }
    }
    result.api_errors += g_state.invalid_tls_destructors;
    trace_phase("errors", result.api_errors, "core");

    result.recursive_mutex_passed = test_recursive_mutex(&result.api_errors);
    trace_phase("errors", result.api_errors, "recursive");
    result.rwlock_passed = test_rwlock(&result.api_errors);
    trace_phase("errors", result.api_errors, "rwlock");
    result.condition_signal_passed = test_condition_signal(
        &result.api_errors, &result.condition_waits);
    trace_phase("errors", result.api_errors, "condition");
    result.yield_passed = sched_yield() == 0 ? 1U : 0U;
    if (result.yield_passed == 0)
        ++result.api_errors;

    status = pthread_key_delete(g_state.tls_key);
    if (status != 0)
        ++result.api_errors;
    status = pthread_mutex_destroy(&g_state.mutex);
    if (status != 0)
        ++result.api_errors;
    trace_phase("errors", result.api_errors, "cleanup");

    result.passed = result.threads_created == ThreadCount
            && result.threads_joined == ThreadCount
            && result.join_values == ThreadCount
            && result.ready_threads == ThreadCount
            && result.counter == ThreadCount * IterationsPerThread
            && result.critical_overlaps == 0 && result.once_calls == 1
            && result.tls_checks == ThreadCount
            && result.tls_destructors == ThreadCount
            && result.distinct_workers == ThreadCount
            && result.condition_waits >= 1
            && result.condition_signal_passed != 0 && result.api_errors == 0
            && result.trylock_busy != 0
            && result.recursive_mutex_passed != 0
            && result.rwlock_passed != 0 && result.yield_passed != 0
        ? 1U
        : 0U;

    result.semantic_hash = FnvOffset;
    hash_u32(&result.semantic_hash, result.thread_count);
    hash_u32(&result.semantic_hash, result.iterations_per_thread);
    hash_u32(&result.semantic_hash, result.threads_created);
    hash_u32(&result.semantic_hash, result.threads_joined);
    hash_u32(&result.semantic_hash, result.join_values);
    hash_u32(&result.semantic_hash, result.ready_threads);
    hash_u32(&result.semantic_hash, result.counter);
    hash_u32(&result.semantic_hash, result.critical_overlaps);
    hash_u32(&result.semantic_hash, result.once_calls);
    hash_u32(&result.semantic_hash, result.tls_checks);
    hash_u32(&result.semantic_hash, result.tls_destructors);
    hash_u32(&result.semantic_hash, result.distinct_workers);
    hash_u32(&result.semantic_hash, result.condition_signal_passed);
    hash_u32(&result.semantic_hash, result.api_errors);
    hash_u32(&result.semantic_hash, result.trylock_busy);
    hash_u32(&result.semantic_hash, result.recursive_mutex_passed);
    hash_u32(&result.semantic_hash, result.rwlock_passed);
    hash_u32(&result.semantic_hash, result.yield_passed);
    hash_u32(&result.semantic_hash, result.passed);
    return result;
}

static void write_result(const OpenMWPS3PthreadContractResult* result)
{
#ifdef __PSL1GHT__
    const char* path = "/dev_hdd0/tmp/openmw_ps3_wp390_pthread.txt";
    FILE* output = fopen(path, "wb");
    if (output == NULL)
        return;
    fprintf(output,
        "schema=1\npassed=%u\nthreads=%u\niterations=%u\ncreated=%u\n"
        "joined=%u\njoin_values=%u\nready=%u\ncounter=%u\noverlaps=%u\nonce=%u\n"
        "tls_checks=%u\ntls_destructors=%u\ndistinct=%u\ncondition_waits=%u\n"
        "condition_signal=%u\napi_errors=%u\ntrylock_busy=%u\nrecursive=%u\n"
        "rwlock=%u\nyield=%u\nsemantic_hash=%016llx\n",
        result->passed, result->thread_count, result->iterations_per_thread,
        result->threads_created, result->threads_joined, result->join_values,
        result->ready_threads, result->counter, result->critical_overlaps,
        result->once_calls,
        result->tls_checks, result->tls_destructors, result->distinct_workers,
        result->condition_waits, result->condition_signal_passed,
        result->api_errors, result->trylock_busy,
        result->recursive_mutex_passed, result->rwlock_passed,
        result->yield_passed, (unsigned long long)result->semantic_hash);
    fclose(output);
#else
    (void)result;
#endif
}

int main(void)
{
    const OpenMWPS3PthreadContractResult result
        = openmw_ps3_run_pthread_contract();
    printf("OPENMW_PS3_WP390_PTHREAD schema=1\n");
    printf(
        "pthread_result passed=%u threads=%u/%u join_values=%u/%u "
        "counter=%u/%u overlaps=%u "
        "once=%u tls=%u/%u distinct=%u condition=%u/%u api_errors=%u "
        "trylock=%u recursive=%u rwlock=%u yield=%u hash=%016llx\n",
        result.passed, result.threads_joined, result.thread_count,
        result.join_values, result.thread_count, result.counter,
        result.thread_count * result.iterations_per_thread,
        result.critical_overlaps, result.once_calls, result.tls_checks,
        result.tls_destructors, result.distinct_workers,
        result.condition_signal_passed, result.condition_waits,
        result.api_errors, result.trylock_busy,
        result.recursive_mutex_passed, result.rwlock_passed,
        result.yield_passed, (unsigned long long)result.semantic_hash);
    write_result(&result);
    printf("OPENMW_PS3_WP390_PTHREAD_END failures=%u\n",
        result.passed != 0 ? 0U : 1U);
    return result.passed != 0 ? 0 : 1;
}
