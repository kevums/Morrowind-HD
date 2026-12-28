#pragma once

// WP1427: diagnostic scopes only; collision operations and results are unchanged.
#if defined(__PSL1GHT__)
#include <platform/ps3/diagnostics/StartupScriptTrace.hpp>
#include <atomic>
#include <exception>
#include <optional>
#include <sys/thread.h>

namespace OpenMWPS3::Diagnostic::BulletSweep
{
    struct Context
    {
        std::atomic<unsigned long long> owner { 0 };
        StartupScriptTrace trace { "/dev_hdd0/tmp/openmw_ps3_w1427_bullet_sweep.txt", startupScriptClock };
        bool used = false; // Written only by the synchronous startup caller.
    };
    Context& context();
    inline bool enabled()
    {
        const auto owner = context().owner.load(std::memory_order_acquire);
        if (!owner) return false;
        sys_ppu_thread_t current = 0;
        return sysThreadGetId(&current) == 0 && current == owner;
    }
    class Scope
    {
    public:
        Scope(const char* phase, long long a, long long b)
            : mExceptions(std::uncaught_exceptions())
        {
            const int saved = errno;
            char detail[65];
            std::snprintf(detail, sizeof(detail), "a_%lld_b_%lld", a, b);
            mSpan.emplace(context().trace, phase, detail);
            errno = saved;
        }
        ~Scope() { finish(); }
        void finish()
        {
            if (mSpan && std::uncaught_exceptions() == mExceptions) mSpan->finish();
            mSpan.reset();
        }
    private:
        std::optional<StartupScriptTrace::Span> mSpan;
        int mExceptions;
    };
    class Query
    {
    public:
        Query()
        {
            auto& state = context();
            if (!startupScriptTrace().active() || state.used) return;
            const int saved = errno;
            sys_ppu_thread_t current = 0;
            if (sysThreadGetId(&current) == 0 && current)
            {
                state.used = true;
                mSession.emplace(state.trace);
                state.owner.store(current, std::memory_order_release);
                mOwner = true;
                sys_ppu_thread_stack_t stack {};
                if (sysThreadGetStackInformation(&stack) == 0)
                {
                    const auto here = reinterpret_cast<std::uintptr_t>(&current);
                    const auto base = reinterpret_cast<std::uintptr_t>(stack.addr);
                    Scope info("stack_available", static_cast<long long>(here - base), stack.size);
                }
            }
            errno = saved;
        }
        ~Query()
        {
            if (!mOwner) return;
            context().owner.store(0, std::memory_order_release);
            if (std::uncaught_exceptions() == 0) mSession->complete();
        }
    private:
        std::optional<StartupScriptTrace::Session> mSession;
        bool mOwner = false;
    };
}
#define PS3_BULLET_SCOPE(variable, phase, a, b) \
    std::optional<OpenMWPS3::Diagnostic::BulletSweep::Scope> variable; \
    if (OpenMWPS3::Diagnostic::BulletSweep::enabled()) variable.emplace(phase, a, b);
#define PS3_BULLET_END(variable) if (variable) variable->finish();
#define PS3_BULLET_QUERY(variable) OpenMWPS3::Diagnostic::BulletSweep::Query variable;
#else
#define PS3_BULLET_SCOPE(variable, phase, a, b)
#define PS3_BULLET_END(variable)
#define PS3_BULLET_QUERY(variable)
#endif
