#ifndef OPENMW_PS3_GTHR_DEFAULT_H
#define OPENMW_PS3_GTHR_DEFAULT_H

// Target-only gthread adapter for the pinned PTE pthread implementation.
// PTE exposes pthread_t as a C struct, while libstdc++ requires its native
// thread handle to be equality-comparable, ordered, and safely byte-hashable.

#define __GTHREADS 1
#define __GTHREADS_CXX0X 1
#define __GTHREAD_HAS_COND 1

extern "C"
{
#include <pthread.h>
}

#include <cstdint>
#include <cstdlib>
#if __cplusplus >= 202002L
#include <compare>
#endif

struct OpenMWPS3GthreadHandle
{
    std::uintptr_t pointer;
    std::uint32_t reuse;
    std::uint32_t padding;

    OpenMWPS3GthreadHandle() noexcept
        : pointer(0), reuse(0), padding(0)
    {
    }

    OpenMWPS3GthreadHandle(
        std::uintptr_t pointerValue, std::uint32_t reuseValue) noexcept
        : pointer(pointerValue), reuse(reuseValue), padding(0)
    {
    }

    // libstdc++ implements std::thread::id streaming by inserting the native
    // handle. Keep that diagnostic surface usable without including <ostream>
    // here, which would recurse through gthr.h while libstdc++ is incomplete.
    operator std::uintptr_t() const noexcept { return pointer; }

    friend bool operator==(const OpenMWPS3GthreadHandle& left,
        const OpenMWPS3GthreadHandle& right) noexcept
    {
        return left.pointer == right.pointer && left.reuse == right.reuse;
    }

    friend bool operator!=(const OpenMWPS3GthreadHandle& left,
        const OpenMWPS3GthreadHandle& right) noexcept
    {
        return !(left == right);
    }

    friend bool operator<(const OpenMWPS3GthreadHandle& left,
        const OpenMWPS3GthreadHandle& right) noexcept
    {
        return left.pointer < right.pointer
            || (left.pointer == right.pointer && left.reuse < right.reuse);
    }

    friend bool operator>(const OpenMWPS3GthreadHandle& left,
        const OpenMWPS3GthreadHandle& right) noexcept
    {
        return right < left;
    }

    friend bool operator<=(const OpenMWPS3GthreadHandle& left,
        const OpenMWPS3GthreadHandle& right) noexcept
    {
        return !(right < left);
    }

    friend bool operator>=(const OpenMWPS3GthreadHandle& left,
        const OpenMWPS3GthreadHandle& right) noexcept
    {
        return !(left < right);
    }

#if __cplusplus >= 202002L
    friend std::strong_ordering operator<=>(
        const OpenMWPS3GthreadHandle& left,
        const OpenMWPS3GthreadHandle& right) noexcept
    {
        if (left < right)
            return std::strong_ordering::less;
        if (right < left)
            return std::strong_ordering::greater;
        return std::strong_ordering::equal;
    }
#endif
};

using __gthread_t = OpenMWPS3GthreadHandle;
using __gthread_key_t = pthread_key_t;
using __gthread_once_t = pthread_once_t;
using __gthread_mutex_t = pthread_mutex_t;
using __gthread_recursive_mutex_t = pthread_mutex_t;
using __gthread_cond_t = pthread_cond_t;
using __gthread_time_t = timespec;

#define __GTHREAD_ONCE_INIT PTHREAD_ONCE_INIT
#define __GTHREAD_MUTEX_INIT_FUNCTION __gthread_mutex_init_function
#define __GTHREAD_RECURSIVE_MUTEX_INIT_FUNCTION \
    __gthread_recursive_mutex_init_function
#define __GTHREAD_COND_INIT_FUNCTION __gthread_cond_init_function
#define __GTHREAD_TIME_INIT { 0, 0 }

static inline pthread_t openmwPs3ToPthread(__gthread_t thread)
{
    pthread_t result = {};
    result.p = reinterpret_cast<void*>(thread.pointer);
    result.x = thread.reuse;
    return result;
}

static inline __gthread_t openmwPs3FromPthread(pthread_t thread)
{
    return __gthread_t(
        reinterpret_cast<std::uintptr_t>(thread.p), thread.x);
}

static inline int __gthread_active_p()
{
    return 1;
}

struct OpenMWPS3GthreadStart
{
    void* (*function)(void*) = nullptr;
    void* argument = nullptr;
};

static inline void* openmwPs3GthreadStart(void* opaque)
{
    OpenMWPS3GthreadStart* start
        = static_cast<OpenMWPS3GthreadStart*>(opaque);
    void* (*function)(void*) = start->function;
    void* argument = start->argument;
    std::free(start);
    (void)pthread_setcancelstate(PTHREAD_CANCEL_DISABLE, nullptr);
    return function(argument);
}

static inline int __gthread_create(
    __gthread_t* thread, void* (*function)(void*), void* argument)
{
    // std::thread and libstdc++ do not expose POSIX cancellation. Disabling it
    // lets PTE use blocking semaphore waits instead of its polling fallback.
    (void)pthread_setcancelstate(PTHREAD_CANCEL_DISABLE, nullptr);
    OpenMWPS3GthreadStart* start = static_cast<OpenMWPS3GthreadStart*>(
        std::malloc(sizeof(OpenMWPS3GthreadStart)));
    if (start == nullptr)
        return EAGAIN;
    start->function = function;
    start->argument = argument;
    pthread_t native = {};
    const int result
        = pthread_create(&native, nullptr, openmwPs3GthreadStart, start);
    if (result == 0)
        *thread = openmwPs3FromPthread(native);
    else
        std::free(start);
    return result;
}

static inline int __gthread_join(__gthread_t thread, void** value)
{
    return pthread_join(openmwPs3ToPthread(thread), value);
}

static inline int __gthread_detach(__gthread_t thread)
{
    return pthread_detach(openmwPs3ToPthread(thread));
}

static inline int __gthread_equal(__gthread_t left, __gthread_t right)
{
    return pthread_equal(
        openmwPs3ToPthread(left), openmwPs3ToPthread(right));
}

static inline __gthread_t __gthread_self()
{
    return openmwPs3FromPthread(pthread_self());
}

static inline int __gthread_yield()
{
    return sched_yield();
}

static inline int __gthread_once(
    __gthread_once_t* once, void (*function)())
{
    return pthread_once(once, function);
}

static inline int __gthread_key_create(
    __gthread_key_t* key, void (*destructor)(void*))
{
    return pthread_key_create(key, destructor);
}

static inline int __gthread_key_delete(__gthread_key_t key)
{
    return pthread_key_delete(key);
}

static inline void* __gthread_getspecific(__gthread_key_t key)
{
    return pthread_getspecific(key);
}

static inline int __gthread_setspecific(
    __gthread_key_t key, const void* value)
{
    return pthread_setspecific(key, value);
}

static inline void __gthread_mutex_init_function(__gthread_mutex_t* mutex)
{
    (void)pthread_mutex_init(mutex, nullptr);
}

static inline int __gthread_mutex_destroy(__gthread_mutex_t* mutex)
{
    return pthread_mutex_destroy(mutex);
}

static inline int __gthread_mutex_lock(__gthread_mutex_t* mutex)
{
    return pthread_mutex_lock(mutex);
}

static inline int __gthread_mutex_trylock(__gthread_mutex_t* mutex)
{
    return pthread_mutex_trylock(mutex);
}

static inline int __gthread_mutex_timedlock(
    __gthread_mutex_t* mutex, const __gthread_time_t* timeout)
{
    return pthread_mutex_timedlock(mutex, timeout);
}

static inline int __gthread_mutex_unlock(__gthread_mutex_t* mutex)
{
    return pthread_mutex_unlock(mutex);
}

static inline int __gthread_recursive_mutex_init_function(
    __gthread_recursive_mutex_t* mutex)
{
    pthread_mutexattr_t attributes = nullptr;
    int result = pthread_mutexattr_init(&attributes);
    if (result != 0)
        return result;
    if (result == 0)
        result = pthread_mutexattr_settype(
            &attributes, PTHREAD_MUTEX_RECURSIVE);
    if (result == 0)
        result = pthread_mutex_init(mutex, &attributes);
    const int destroyResult = pthread_mutexattr_destroy(&attributes);
    return result != 0 ? result : destroyResult;
}

static inline int __gthread_recursive_mutex_lock(
    __gthread_recursive_mutex_t* mutex)
{
    return __gthread_mutex_lock(mutex);
}

static inline int __gthread_recursive_mutex_trylock(
    __gthread_recursive_mutex_t* mutex)
{
    return __gthread_mutex_trylock(mutex);
}

static inline int __gthread_recursive_mutex_timedlock(
    __gthread_recursive_mutex_t* mutex, const __gthread_time_t* timeout)
{
    return __gthread_mutex_timedlock(mutex, timeout);
}

static inline int __gthread_recursive_mutex_unlock(
    __gthread_recursive_mutex_t* mutex)
{
    return __gthread_mutex_unlock(mutex);
}

static inline int __gthread_recursive_mutex_destroy(
    __gthread_recursive_mutex_t* mutex)
{
    return __gthread_mutex_destroy(mutex);
}

static inline void __gthread_cond_init_function(__gthread_cond_t* condition)
{
    (void)pthread_cond_init(condition, nullptr);
}

static inline int __gthread_cond_broadcast(__gthread_cond_t* condition)
{
    return pthread_cond_broadcast(condition);
}

static inline int __gthread_cond_signal(__gthread_cond_t* condition)
{
    return pthread_cond_signal(condition);
}

static inline int __gthread_cond_wait(
    __gthread_cond_t* condition, __gthread_mutex_t* mutex)
{
    return pthread_cond_wait(condition, mutex);
}

static inline int __gthread_cond_timedwait(__gthread_cond_t* condition,
    __gthread_mutex_t* mutex, const __gthread_time_t* timeout)
{
    return pthread_cond_timedwait(condition, mutex, timeout);
}

static inline int __gthread_cond_wait_recursive(__gthread_cond_t* condition,
    __gthread_recursive_mutex_t* mutex)
{
    return __gthread_cond_wait(condition, mutex);
}

static inline int __gthread_cond_destroy(__gthread_cond_t* condition)
{
    return pthread_cond_destroy(condition);
}

#endif
