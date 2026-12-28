#ifndef OPENMW_PS3_PLATFORM_PS3_DEPS_PTHREAD_CONTRACT_H
#define OPENMW_PS3_PLATFORM_PS3_DEPS_PTHREAD_CONTRACT_H

#include <stdint.h>

typedef struct OpenMWPS3PthreadContractResult
{
    uint32_t thread_count;
    uint32_t iterations_per_thread;
    uint32_t threads_created;
    uint32_t threads_joined;
    uint32_t join_values;
    uint32_t ready_threads;
    uint32_t counter;
    uint32_t critical_overlaps;
    uint32_t once_calls;
    uint32_t tls_checks;
    uint32_t tls_destructors;
    uint32_t distinct_workers;
    uint32_t condition_waits;
    uint32_t condition_signal_passed;
    uint32_t api_errors;
    uint32_t trylock_busy;
    uint32_t recursive_mutex_passed;
    uint32_t rwlock_passed;
    uint32_t yield_passed;
    uint64_t semantic_hash;
    uint32_t passed;
} OpenMWPS3PthreadContractResult;

OpenMWPS3PthreadContractResult openmw_ps3_run_pthread_contract(void);

#endif
