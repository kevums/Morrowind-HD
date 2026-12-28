// Claude 2026-12-20 (v5.15 candidate, build-504-v515interpb): build-504-v515refid + Interpreter::Interpreter::run wrapped (claude/v515/interp/build_alloc_interp.py).
// Claude 2026-12-20 (v5.15 candidate, build-504-v515refid): build-504-v508logs + ESM::StringRefId::operator< wrapped (claude/v515/refid/build_alloc_refid.py).
// Claude 2026-12-18 (v5.08, build-504-v508logs): build-504-eh + the periodic openmw-claude-*.txt files written by the log thread (claude/v508/build_alloc.py).
// Claude 2026-12-17 (v5.04, build-504-eh): build-498-peak502 + the unwind store (claude/v504/build_alloc.py).
// Claude 2026-12-15 (v4.94, build-94): slab.y.cpp + claude/v494/alloc/FastCopy.hpp (make_alloc_94.py).
// Claude 2026-12-13 (v4.90, build-y): slab.v.cpp + the cold store (claude/v490/make_alloc_y.py; see its
// docstring). Generated: edit the generator, not this file.
// Claude 2026-12-05 (v4.56): the game's allocator entry points.
//
// Three tiers, by request size:
//   below 64 KiB   SlabHeap: size classes in their own address range, backed 128 KiB at a time through the
//                  memory mapper and handed back to the kernel when a chunk empties
//   64 KiB and up  LargeBufferPool: every buffer on its own kernel pages (unchanged)
//   libc           newlib's dlmalloc: what newlib allocates for itself, and the last resort
//
// Before this unit small objects lived in dlmalloc, whose arena only grows: over a long session it took
// everything down to the kernel floor while tens of MiB inside it were free but fragmented, and every
// buffer that needs pages (load wallpaper, title background, saved map image, sound, scenery) failed.
//
// Kernel floors (free kernel memory that a request may not cut into):
//   first attempt   8 MiB for both tiers (2 MiB / 4 MiB inside a critical UI or save scope)
//   recovery        4 MiB (2 MiB for page buffers inside a critical scope), after idle memory was returned
//   last resort     2 MiB (1 MiB inside a critical scope): only for a request that would otherwise fail,
//                   which for a C++ caller ends the game
//   libc growth     768 KiB (openmwPs3HeapGrowthReserve, used by the sbrk guard): what still grows libc's
//                   heap is newlib itself (number formatting, stdio), which does not check for a null
//                   result. Requests of the game reach libc only above its old floor of 12 MiB / 4 MiB.
//
// v4.72 (build-p, Claude 2026-12-08): pthread mutexes take their kernel semaphore only when a thread first has
// to wait on them (see "Kernel semaphores of pthread mutexes" below), and the session log counts the kernel
// objects of the process (kernel_objects, kernel_objects_lw) and names the error of a refused mapper chunk
// (slab_commit_failed). A v4.71 console session of 57 minutes ended in a frozen container window: from minute
// 46 on, no 128 KiB chunk could be mapped although the kernel still had 10 MiB free (page buffers, which need
// no kernel object, were still allocated), and every widget of the window failed with bad_alloc.
//
// v4.73 (build-q, Claude 2026-12-08): the OpenAL mixer thread gets an LV2 priority above the main thread. OpenAL
// Soft asks for real-time scheduling from its mixer thread (pthread_setschedparam with SCHED_RR); pthreads-embedded
// only takes SCHED_OTHER, so the request failed and the mixer stayed at the default 1001, level with every game
// worker and below the main thread. A mixer that misses its 5.3 ms blocks for more than ~40 ms replays old blocks
// (crackles), and that is likeliest outdoors while cells stream in. --wrap pthread_setschedparam turns a real-time
// request into sysThreadSetPriority(950) on the calling thread (the mixer is the only caller); a file
// USRDIR/config/no-mixer-priority (any content) keeps the old behaviour. One audio_mixer_priority line is logged.
//
// v4.78 (build-s, Claude 2026-12-09): the OpenAL audio port gets 32 blocks and the mixer writes them by
// the port's read index; the RSX local-memory heap keeps its records in main memory (end of file).
//
// v4.84 (build-t, Claude 2026-12-10): the SPU probe (claude/v484/spu/SpuProbe.hpp, included at the end of this
// file): off unless USRDIR/config/spu-probe exists. Nothing else differs from build-s.
//
// v4.86 (build-v, Claude 2026-12-11): the SPU service of claude/v486/spu: a ring of 16 jobs that callers
// can hand over without waiting (skinning during the cull, right-eye batches), and the PACK job (animated
// meshes refreshed in place in video memory). Switch files as before plus spu-async and spu-pack*.
// v4.85 (build-u, Claude 2026-12-11): the probe is gone; in its place the SPU service
// (claude/v485/spu/ClaudeSpuService.hpp, included at the end of this file): one persistent SPU worker for
// skinning (claude-skin-v2) and the right eye's command words (backend v42), off unless a switch file
// exists. Its lines go to /dev_hdd0/tmp/openmw-claude-spu.txt through the log thread (log Spu).
//
// -DOPENMW_PS3_ALLOC_PROFILE builds a diagnostic unit that also accounts bytes per engine phase and per
// call site (alloc_phase / alloc_site log lines; claude/v456/tools/resolve.py names the sites).
#include "LargeBufferPool.hpp"
#include "/mnt/h/OpenMW PS3/claude/v456/alloc/build-498-runs/SlabHeap.hpp"
#include "/mnt/h/OpenMW PS3/claude/v490/alloc/ColdStore.hpp"
#include "/mnt/h/OpenMW PS3/claude/v494/alloc/FastCopy.hpp"
#include "/mnt/h/OpenMW PS3/claude/v504/eh/EhStore.hpp"
#include "../world/HeapGrowthGuard.hpp"
// This unit's copy of the session log header: event() is declared there and defined below.
#include "/mnt/h/OpenMW PS3/claude/v456/alloc/log/FailureLog.hpp"

#include <cerrno>
#include <cstdarg>
#include <cstdio>
#include <cstddef>
#include <cstdlib>
#include <cstring>
#include <malloc.h>
#include <new>
#include <sys/file.h>
#include <sys/reent.h>
#include <sys/memory.h>
#include <sys/sem.h>
#include <sys/systime.h>
#include <sys/thread.h>
#include <lv2/thread.h>
#include <lv2/memory.h>
#include <lv2/sysfs.h>
#include <rsx/rsx.h>
#include <algorithm>
#include <atomic>
namespace ClaudeInterp
{
extern std::atomic<unsigned long long> state, fastRuns, walks, fallbacks, checks, mismatches, hits;
}
namespace ClaudeRefId
{
extern std::atomic<unsigned long long> checks, mismatches, same;
}
#include <audio/audio.h>

namespace OpenMWPS3::Diagnostic
{
const char RuntimeBuildId[] = "wp1711-world0001";
}

namespace
{
struct Pages
{
    static bool available(std::size_t& bytes)
    {
        struct Memory { std::uint32_t total, available; } info {};
        lv2syscall1(352, reinterpret_cast<std::uint64_t>(&info));
        const auto result = static_cast<std::int32_t>(p1);
        bytes = info.available;
        return result == 0;
    }
    static void* allocate(std::size_t bytes)
    {
        sys_mem_addr_t address = 0;
        if (sysMemoryAllocate(bytes, SYS_MEMORY_PAGE_SIZE_64K, &address) != 0) return nullptr;
        return reinterpret_cast<void*>(static_cast<std::uintptr_t>(address));
    }
    static bool release(void* pointer)
    { return sysMemoryFree(static_cast<sys_mem_addr_t>(reinterpret_cast<std::uintptr_t>(pointer))) == 0; }
};

// The size-class heap's memory: one mapper address range (as libc's sbrk heap has), one mapper memory
// object per 128 KiB chunk (the size and the calls the sbrk heap uses), mapped at the chunk's address.
std::atomic<std::uint32_t> mapperFailures {0};
std::atomic<bool> mapperReturnsBroken {false};
// v4.72: chunks the kernel would not give (sys_mmapper_allocate_memory failed) and the last error it gave.
std::atomic<std::uint32_t> commitFailures {0};
std::atomic<std::int32_t> lastCommitError {0};
struct SlabPages
{
    static bool available(std::size_t& bytes) { return Pages::available(bytes); }
    static std::uintptr_t reserve(std::size_t bytes)
    {
        sys_mem_addr_t address = 0;
        if (sysMMapperAllocateAddress(bytes, SYS_MEMORY_PAGE_SIZE_64K | SYS_MEMORY_ACCESS_RIGHT_ANY, 0, &address) != 0)
            return 0;
        return address;
    }
    static bool commit(std::uintptr_t address, std::size_t bytes)
    {
        sys_mem_id_t id = 0;
        if (const std::int32_t error = sysMMapperAllocateMemory(bytes, SYS_MEMORY_PAGE_SIZE_64K, &id); error != 0)
        {
            lastCommitError.store(error, std::memory_order_relaxed);
            commitFailures.fetch_add(1, std::memory_order_relaxed);
            return false;
        }
        if (sysMMapperMapMemory(static_cast<sys_mem_addr_t>(address), id, SYS_MEMORY_PROT_READ_WRITE) == 0) return true;
        sysMMapperFreeMemory(id);
        mapperFailures.fetch_add(1, std::memory_order_relaxed);
        return false;
    }
    // A chunk the kernel will not unmap stays backed and in use by the heap. If memory cannot be freed
    // after its unmapping, nothing more is returned: the heap then simply keeps what it has, as libc did.
    static bool decommit(std::uintptr_t address, std::size_t)
    {
        if (mapperReturnsBroken.load(std::memory_order_relaxed)) return false;
        sys_mem_id_t id = 0;
        if (sysMMapperUnmapMemory(static_cast<sys_mem_addr_t>(address), &id) != 0)
        {
            if (mapperFailures.fetch_add(1, std::memory_order_relaxed) >= 8)
                mapperReturnsBroken.store(true, std::memory_order_relaxed);
            return false;
        }
        if (sysMMapperFreeMemory(id) != 0)
        {
            mapperFailures.fetch_add(1, std::memory_order_relaxed);
            mapperReturnsBroken.store(true, std::memory_order_relaxed);
        }
        return true;
    }
    // LV2 does not run a preempted lower-priority lock holder while a waiter spins or yields: sleep.
    static void pause() { sysUsleep(50); }
};
using Slab = OpenMWPS3::Memory::SlabHeap<SlabPages>;
constinit Slab slab;
// 1024 page buffers (512 before): a buffer that finds no slot falls to libc's heap, which only grows.
constinit OpenMWPS3::Memory::LargeBufferPool<Pages, 1024> pool;
// Objects of a class whose size is a power of two are aligned to that size.
static_assert(Slab::classInfo(Slab::classOf(32)).size == 32 && Slab::classInfo(Slab::classOf(64)).size == 64
    && Slab::classInfo(Slab::classOf(128)).size == 128 && Slab::classInfo(Slab::classOf(256)).size == 256
    && Slab::classInfo(Slab::classOf(512)).size == 512 && Slab::classInfo(Slab::classOf(1024)).size == 1024
    && Slab::classInfo(Slab::classOf(2048)).size == 2048 && Slab::classInfo(Slab::classOf(4096)).size == 4096
    && Slab::classInfo(Slab::classOf(8192)).size == 8192 && Slab::classInfo(Slab::classOf(16384)).size == 16384
    && Slab::classInfo(Slab::classOf(32768)).size == 32768 && Slab::classInfo(Slab::classOf(65536)).size == 65536);
static_assert(pool.Threshold <= Slab::MaxBytes);

std::atomic<unsigned> criticalDepth {0};
std::atomic<unsigned> recoveryDepth {0};
using HeapGuard = OpenMWPS3::World::HeapGrowthGuard;
struct RecoveryScope
{
    RecoveryScope() { recoveryDepth.fetch_add(1, std::memory_order_relaxed); }
    ~RecoveryScope() { recoveryDepth.fetch_sub(1, std::memory_order_relaxed); }
};
// The floor of ordinary growth, for page buffers and for size-class runs alike. The scene fills memory
// until about 7 MiB of kernel memory are left (see __wrap_mallinfo): with the page pool's own 8 MiB floor
// every buffer and every new run in that state went through recover(), which empties the idle caches first.
constexpr std::size_t NormalReserve = HeapGuard::RecoveryReserve + 2U * 1024 * 1024;
static_assert(NormalReserve <= pool.Reserve);
std::size_t pageReserve()
{ return criticalDepth.load(std::memory_order_relaxed) ? 2U*1024*1024 : NormalReserve; }
// Failed sub-page UI buffers need the same scoped page reserve as larger
// UI/save buffers. Ordinary recovery still preserves its 4 MiB floor.
std::size_t recoveryPageReserve()
{ return criticalDepth.load(std::memory_order_relaxed) ? 2U*1024*1024 : HeapGuard::RecoveryReserve; }
// Small objects share the page buffers' floor: below it only recovery, which says so in the log, goes on.
std::size_t smallReserve()
{
    return (criticalDepth.load(std::memory_order_relaxed) || recoveryDepth.load(std::memory_order_relaxed))
        ? HeapGuard::RecoveryReserve : NormalReserve;
}
constexpr std::size_t LastResortReserve = 2U * 1024 * 1024;
std::atomic<std::uint32_t> libcFallbacks {0}, lastResorts {0};
std::atomic<std::uint64_t> libcFallbackBytes {0};
void snapshot(unsigned reason, std::uint64_t interval);
void failed(const char* kind, std::size_t bytes, const void* caller)
{
    const auto stats = pool.stats();
    OpenMWPS3::Diagnostic::FailureLog::report(
        OpenMWPS3::Diagnostic::FailureLog::Kind::Allocation, kind, bytes,
        reinterpret_cast<std::uintptr_t>(caller), stats.live, stats.idle);
    snapshot(3, 30000000);
}
// libc's heap, as long as it carried the game's small objects, grew down to these floors.
std::size_t libcGameReserve()
{
    return (criticalDepth.load(std::memory_order_relaxed) || recoveryDepth.load(std::memory_order_relaxed))
        ? HeapGuard::RecoveryReserve : HeapGuard::Reserve;
}
constexpr std::size_t LibcOwnReserve = 768U * 1024;
}

// The floor of the sbrk guard. With the size-class heap in place libc's heap is a few hundred KiB that
// newlib allocates for itself (dtoa's big numbers, stdio's FILE blocks and buffers); mprec.c among others
// writes through the result unchecked, so such a request must not be refused while the kernel has memory.
extern "C" std::size_t openmwPs3HeapGrowthReserve()
{ return slab.barren() ? libcGameReserve() : LibcOwnReserve; }

extern "C" void* __real_malloc(std::size_t);
extern "C" void* __real_memalign(std::size_t, std::size_t);
extern "C" void* __real_realloc(void*, std::size_t);
extern "C" void __real_free(void*);
extern "C" void __real__free_r(struct _reent*, void*);
extern "C" void* __real__realloc_r(struct _reent*, void*, std::size_t);
extern "C" std::size_t __real_malloc_usable_size(void*);
extern "C" std::size_t __real__malloc_usable_size_r(struct _reent*, void*);
extern "C" struct mallinfo __real_mallinfo();
extern "C" int __real_malloc_trim(std::size_t);

#ifdef OPENMW_PS3_ALLOC_PROFILE
// Diagnostic builds only: where the bytes go. Bytes taken and returned per engine phase, and bytes
// requested per call site, since the previous dump.
namespace Profile
{
struct Phase
{
    std::atomic<const char*> name {nullptr};
    std::atomic<std::uint64_t> in {0}, out {0};
    std::atomic<std::uint32_t> count {0};
};
struct Site
{
    std::atomic<std::uint32_t> caller {0}, count {0};
    std::atomic<std::uint64_t> bytes {0};
};
constinit Phase phases[64];
constinit Site sites[4096];
std::atomic<std::uint64_t> pending {0};
Phase* phase()
{
    const char* name = OpenMWPS3::Diagnostic::SessionLog::phase.load(std::memory_order_relaxed);
    const auto hash = (static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(name)) >> 2) * 0x9E3779B1U >> 26;
    for (unsigned probe = 0; probe < 64; ++probe)
    {
        auto& slot = phases[(hash + probe) & 63];
        const char* seen = slot.name.load(std::memory_order_relaxed);
        if (seen == name) return &slot;
        if (!seen && (slot.name.compare_exchange_strong(seen, name, std::memory_order_relaxed) || seen == name))
            return &slot;
    }
    return nullptr;
}
void dump(unsigned reason)
{
    using OpenMWPS3::Diagnostic::SessionLog;
    static std::atomic_flag busy = ATOMIC_FLAG_INIT;
    if (busy.test_and_set(std::memory_order_acquire)) return;
    pending.store(0, std::memory_order_relaxed);
    for (auto& slot : phases)
    {
        const char* name = slot.name.load(std::memory_order_relaxed);
        if (!name) continue;
        const auto in = slot.in.exchange(0, std::memory_order_relaxed);
        const auto out = slot.out.exchange(0, std::memory_order_relaxed);
        const auto count = slot.count.exchange(0, std::memory_order_relaxed);
        if (in + out >= 256U * 1024) SessionLog::event("alloc_phase", name, in, out, count, reason);
    }
    struct Top { std::uint32_t caller, count; std::uint64_t bytes; } top[16] {};
    for (auto& slot : sites)
    {
        const auto caller = slot.caller.load(std::memory_order_relaxed);
        if (!caller) continue;
        const auto bytes = slot.bytes.exchange(0, std::memory_order_relaxed);
        const auto count = slot.count.exchange(0, std::memory_order_relaxed);
        unsigned at = 16;
        while (at > 0 && top[at - 1].bytes < bytes) --at;
        if (at >= 16) continue;
        for (unsigned i = 15; i > at; --i) top[i] = top[i - 1];
        top[at] = {caller, count, bytes};
    }
    for (const auto& item : top)
    {
        if (item.bytes < 128U * 1024) break;
        char text[16];
        std::snprintf(text, sizeof(text), "0x%08x", item.caller);
        SessionLog::event("alloc_site", text, item.bytes, item.count, 0, reason);
    }
    busy.clear(std::memory_order_release);
}
void in(std::size_t bytes)
{
    if (auto* slot = phase())
    {
        slot->in.fetch_add(bytes, std::memory_order_relaxed);
        slot->count.fetch_add(1, std::memory_order_relaxed);
    }
    // Loading runs no frames: dump by volume as well.
    if (pending.fetch_add(bytes, std::memory_order_relaxed) + bytes >= 24U * 1024 * 1024) dump(4);
}
void out(std::size_t bytes)
{ if (auto* slot = phase()) slot->out.fetch_add(bytes, std::memory_order_relaxed); }
const void* site(const void* caller, std::size_t bytes)
{
    const auto key = static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(caller));
    const auto hash = (key >> 2) * 0x9E3779B1U >> 20;
    for (unsigned probe = 0; probe < 32; ++probe)
    {
        auto& slot = sites[(hash + probe) & 4095];
        auto seen = slot.caller.load(std::memory_order_relaxed);
        if (seen != key)
        {
            if (seen) continue;
            if (!slot.caller.compare_exchange_strong(seen, key, std::memory_order_relaxed) && seen != key) continue;
        }
        slot.bytes.fetch_add(bytes, std::memory_order_relaxed);
        slot.count.fetch_add(1, std::memory_order_relaxed);
        break;
    }
    return caller;
}

// Who holds the page buffers: every live one with the return addresses above its request.
constexpr unsigned ChainDepth = 12;
struct Large
{
    std::atomic<std::uintptr_t> pointer {0};
    std::uint32_t bytes = 0;
    std::uint32_t chain[ChainDepth] = {};
};
constinit Large larges[4096];
std::atomic<std::uint32_t> untracked {0};
// PPC64 ELF: a frame starts with the address of its caller's frame, and a function saves its return
// address 16 bytes into its caller's frame.
__attribute__((noinline)) void chainOf(std::uint32_t* out)
{
    struct Frame { const Frame* back; std::uint64_t condition; std::uint64_t link; };
    const auto* frame = static_cast<const Frame*>(__builtin_frame_address(0));
    for (unsigned n = 0; n < ChainDepth; ++n)
    {
        const Frame* up = frame->back;
        const auto from = reinterpret_cast<std::uintptr_t>(frame), to = reinterpret_cast<std::uintptr_t>(up);
        if (to <= from || to - from > 512U * 1024 || (to & 15)) break;
        out[n] = static_cast<std::uint32_t>(up->link);
        frame = up;
    }
}
unsigned largeSlot(std::uintptr_t key)
{ return static_cast<std::uint32_t>(key >> 16) * 0x9E3779B1U >> 20; }
void remember(void* pointer, std::size_t bytes)
{
    const auto key = reinterpret_cast<std::uintptr_t>(pointer);
    for (unsigned probe = 0, at = largeSlot(key); probe < 256; ++probe)
    {
        auto& slot = larges[(at + probe) & 4095];
        std::uintptr_t none = 0;
        if (slot.pointer.load(std::memory_order_relaxed)
            || !slot.pointer.compare_exchange_strong(none, key, std::memory_order_relaxed))
            continue;
        slot.bytes = static_cast<std::uint32_t>(bytes);
        std::memset(slot.chain, 0, sizeof(slot.chain));
        chainOf(slot.chain);
        return;
    }
    untracked.fetch_add(1, std::memory_order_relaxed);
}
void forget(void* pointer)
{
    const auto key = reinterpret_cast<std::uintptr_t>(pointer);
    for (unsigned probe = 0, at = largeSlot(key); probe < 256; ++probe)
    {
        auto& slot = larges[(at + probe) & 4095];
        if (slot.pointer.load(std::memory_order_relaxed) != key) continue;
        slot.pointer.store(0, std::memory_order_relaxed);
        return;
    }
}
// Main thread, between frames: live page buffers summed by call chain, the largest holders first.
void owners(unsigned reason)
{
    using OpenMWPS3::Diagnostic::SessionLog;
    struct Group { std::uint32_t chain[ChainDepth]; std::uint64_t bytes; std::uint32_t count; };
    static Group groups[768];
    unsigned used = 0, buffers = 0;
    std::uint64_t total = 0;
    for (auto& slot : larges)
    {
        if (!slot.pointer.load(std::memory_order_relaxed)) continue;
        ++buffers;
        total += slot.bytes;
        unsigned at = 0;
        while (at < used && std::memcmp(groups[at].chain, slot.chain, sizeof(slot.chain)) != 0) ++at;
        if (at == used)
        {
            if (used == 768) continue;
            std::memcpy(groups[at].chain, slot.chain, sizeof(slot.chain));
            groups[at].bytes = 0;
            groups[at].count = 0;
            ++used;
        }
        groups[at].bytes += slot.bytes;
        ++groups[at].count;
    }
    SessionLog::event("large_owners", "bytes,buffers,groups,untracked", total, buffers, used,
        untracked.load(std::memory_order_relaxed));
    for (unsigned rank = 0; rank < 48; ++rank)
    {
        unsigned best = used;
        for (unsigned i = 0; i < used; ++i)
            if (groups[i].count && (best == used || groups[i].bytes > groups[best].bytes)) best = i;
        if (best == used || groups[best].bytes < 128U * 1024) break;
        char text[161];
        int length = 0;
        for (unsigned k = 0; k < ChainDepth && groups[best].chain[k] && length < 140; ++k)
            length += std::snprintf(text + length, sizeof(text) - length, k ? ",0x%08x" : "0x%08x", groups[best].chain[k]);
        SessionLog::event("large_owner", text, groups[best].bytes, groups[best].count, rank, reason);
        groups[best].count = 0;
    }
}

// Who holds the objects of the size classes. One object in thirty-two is followed, and every object of
// 1 KiB or more, picked by its address so that its release finds it again, with the return addresses above
// its request. A dump weighs each followed object by what it stands for.
constexpr unsigned TinyDepth = 8, TinyKey = 5, TinySlots = 65536, TinyRate = 32;
constexpr std::size_t TinyEvery = 1024;
struct Tiny
{
    std::atomic<std::uint32_t> pointer {0};   // user addresses are below 4 GiB
    std::uint32_t bytes = 0;
    std::uint32_t chain[TinyDepth] = {};
};
constinit Tiny tinies[TinySlots];
std::atomic<std::uint32_t> tinyUntracked {0};
std::atomic_flag dumping = ATOMIC_FLAG_INIT;
bool tinyFollowed(const void* pointer, std::size_t bytes)
{
    return bytes >= TinyEvery
        || (static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(pointer) >> 4) * 0x9E3779B1U >> 27) == 0;
}
// Not the multiplier of tinyFollowed: the followed addresses all share the top bits of that product.
unsigned tinySlot(std::uint32_t key)
{ return (key >> 4) * 0x85EBCA6BU >> 16; }
void tinyRemember(void* pointer, std::size_t bytes)
{
    const auto key = static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(pointer));
    std::uint32_t chain[ChainDepth] = {};
    chainOf(chain);
    for (unsigned probe = 0, at = tinySlot(key); probe < 128; ++probe)
    {
        auto& slot = tinies[(at + probe) & (TinySlots - 1)];
        std::uint32_t none = 0;
        if (slot.pointer.load(std::memory_order_relaxed)
            || !slot.pointer.compare_exchange_strong(none, key, std::memory_order_relaxed))
            continue;
        slot.bytes = static_cast<std::uint32_t>(bytes);
        // The first address is this unit's own entry point.
        std::memcpy(slot.chain, chain + 1, sizeof(slot.chain));
        return;
    }
    tinyUntracked.fetch_add(1, std::memory_order_relaxed);
}
void tinyForget(void* pointer)
{
    const auto key = static_cast<std::uint32_t>(reinterpret_cast<std::uintptr_t>(pointer));
    for (unsigned probe = 0, at = tinySlot(key); probe < 128; ++probe)
    {
        auto& slot = tinies[(at + probe) & (TinySlots - 1)];
        if (slot.pointer.load(std::memory_order_relaxed) != key) continue;
        slot.pointer.store(0, std::memory_order_relaxed);
        return;
    }
}
// Main thread, between frames: the followed objects summed by call chain, the largest holders first.
// Objects whose innermost TinyKey return addresses agree are one group; its line shows the first full
// chain met. only: the one object size to count (0: every size).
void tinyOwners(unsigned reason, std::uint32_t only, const char* header, const char* kind, unsigned lines)
{
    using OpenMWPS3::Diagnostic::SessionLog;
    struct Group { std::uint32_t chain[TinyDepth]; std::uint64_t bytes; std::uint32_t objects; };
    constexpr unsigned Groups = 4096, Index = 8192;
    static Group groups[Groups];
    static std::uint16_t index[Index];
    std::memset(index, 0, sizeof(index));
    unsigned used = 0, tracked = 0, ungrouped = 0;
    std::uint64_t total = 0;
    for (auto& slot : tinies)
    {
        if (!slot.pointer.load(std::memory_order_relaxed) || (only && slot.bytes != only)) continue;
        ++tracked;
        const std::uint32_t weight = slot.bytes >= TinyEvery ? 1 : TinyRate;
        std::uint32_t hash = 0;
        for (unsigned k = 0; k < TinyKey; ++k) hash = (hash ^ slot.chain[k]) * 0x9E3779B1U;
        Group* group = nullptr;
        for (unsigned probe = 0, at = hash >> 19; probe < Index; ++probe, at = (at + 1) & (Index - 1))
        {
            if (!index[at])
            {
                if (used < Groups)
                {
                    group = &groups[used];
                    std::memcpy(group->chain, slot.chain, sizeof(slot.chain));
                    group->bytes = 0;
                    group->objects = 0;
                    index[at] = static_cast<std::uint16_t>(++used);
                }
                break;
            }
            Group& candidate = groups[index[at] - 1];
            if (std::memcmp(candidate.chain, slot.chain, TinyKey * sizeof(slot.chain[0])) == 0)
            {
                group = &candidate;
                break;
            }
        }
        if (!group)
        {
            ++ungrouped;
            continue;
        }
        group->bytes += static_cast<std::uint64_t>(slot.bytes) * weight;
        group->objects += weight;
        total += static_cast<std::uint64_t>(slot.bytes) * weight;
    }
    SessionLog::event(header, "bytes,followed,groups,lost", total, tracked, used,
        tinyUntracked.load(std::memory_order_relaxed) + ungrouped);
    for (unsigned rank = 0; rank < lines; ++rank)
    {
        unsigned best = used;
        for (unsigned i = 0; i < used; ++i)
            if (groups[i].objects && (best == used || groups[i].bytes > groups[best].bytes)) best = i;
        if (best == used || groups[best].bytes < 8U * 1024) break;
        char text[161];
        int length = 0;
        for (unsigned k = 0; k < TinyDepth && groups[best].chain[k] && length < 140; ++k)
            length += std::snprintf(text + length, sizeof(text) - length, k ? ",0x%08x" : "0x%08x", groups[best].chain[k]);
        // a: bytes the group stands for; b: objects it stands for.
        SessionLog::event(kind, text, groups[best].bytes, groups[best].objects, rank, reason);
        groups[best].objects = 0;
    }
}
}
#define PROFILE_IN(pointer) do { const std::size_t profiled = sizeOf(pointer); Profile::in(profiled); \
    if (!slab.owns(pointer)) { if (pool.capacity(pointer)) Profile::remember(pointer, pool.capacity(pointer)); } \
    else if (Profile::tinyFollowed(pointer, profiled)) Profile::tinyRemember(pointer, profiled); \
    } while (false)
#define PROFILE_OUT(pointer) do { if (pointer) { const std::size_t profiled = sizeOf(pointer); Profile::out(profiled); \
    if (!slab.owns(pointer)) Profile::forget(pointer); \
    else if (Profile::tinyFollowed(pointer, profiled)) Profile::tinyForget(pointer); \
    } } while (false)
#define PROFILE_SITE(caller, bytes) Profile::site(caller, bytes)
#define PROFILE_DUMP(reason) Profile::dump(reason)
#else
#define PROFILE_IN(pointer) static_cast<void>(0)
#define PROFILE_OUT(pointer) static_cast<void>(0)
#define PROFILE_SITE(caller, bytes) static_cast<void>(0)
#define PROFILE_DUMP(reason) static_cast<void>(0)
#endif


// v4.90 cold store (claude/v490/make_alloc_y.py): the per-thread scope; the store itself is defined at the end of
// this file, after the guarded RSX heap it takes its video memory from.
namespace Cold
{
struct Thread
{
    unsigned mode = 0;   // 0 none, 1 arena, 2 heap
    unsigned busy = 0;   // inside the video heap: its own requests (record table growth) stay in main memory
};
constinit thread_local Thread thread {};
void* allocate(std::size_t bytes, std::size_t alignment) noexcept;
bool release(void* pointer) noexcept;
std::size_t usable(const void* pointer) noexcept;
void report(unsigned calls) noexcept;
}
// v5.04 unwind store, defined at the end of this file (after the guarded RSX heap).
namespace UnwindStore
{
void start() noexcept;
void report(unsigned calls) noexcept;
}

namespace
{
constexpr std::size_t Ordinary = alignof(std::max_align_t);
// Bytes a block occupies, whichever tier owns it.
[[maybe_unused]] std::size_t sizeOf(void* pointer)
{
    if (slab.owns(pointer)) return slab.capacity(pointer);
    const auto size = pool.capacity(pointer);
    return size ? size : __real_malloc_usable_size(pointer);
}
bool small(std::size_t bytes, std::size_t alignment)
{ return bytes < pool.Threshold && alignment <= Slab::MaxBytes && (alignment & (alignment - 1)) == 0; }
// A size-class object for a request below the page threshold. Alignment above 16 takes the class whose
// size is the next power of two.
void* fromSlab(std::size_t bytes, std::size_t alignment, std::size_t reserve)
{
    if (alignment > 16)
    {
        std::size_t size = alignment;
        while (size < bytes) size <<= 1;
        bytes = size;
    }
    return slab.allocate(bytes, reserve);
}
// libc's heap never returns memory. A request of the game goes there only while the kernel is above
// that heap's old floor (or when there is no size-class heap, where libc keeps the floor itself).
void* fromLibc(std::size_t bytes, std::size_t alignment)
{
    if (!slab.barren())
    {
        std::size_t available = 0;
        if (!Pages::available(available) || available < libcGameReserve() + bytes + alignment + HeapGuard::Region)
            return nullptr;
    }
    void* result = alignment > Ordinary ? __real_memalign(alignment, bytes) : __real_malloc(bytes);
    if (result && bytes)
    {
        libcFallbacks.fetch_add(1, std::memory_order_relaxed);
        libcFallbackBytes.fetch_add(bytes, std::memory_order_relaxed);
    }
    return result;
}
// The ordinary attempt. libc is asked last: its heap has the higher floor, so it only helps while it has
// room of its own (or when the size-class heap could not get its address range at all).
void* attempt(std::size_t bytes, std::size_t alignment)
{
    void* result = small(bytes, alignment) ? fromSlab(bytes, alignment, smallReserve())
        : pool.allocate(bytes, alignment, pageReserve());
    return result ? result : fromLibc(bytes, alignment);
}
// Only a real failure borrows the emergency reserve, after idle memory has been returned to the kernel.
void* recover(std::size_t bytes, std::size_t alignment)
{
    snapshot(5, 120000000);
    pool.drain();
    slab.trim();
    RecoveryScope scope;
    void* result = nullptr;
    if (small(bytes, alignment))
    {
        result = fromSlab(bytes, alignment, smallReserve());
        // No new run even at the recovery floor: an object of a larger class that already has room.
        if (!result && alignment <= 16) result = slab.borrow(bytes, 8);
    }
    if (!result) result = pool.allocate(bytes, alignment, recoveryPageReserve(), pool.RecoveryThreshold);
    if (!result) result = fromLibc(bytes, alignment);
    if (result)
        OpenMWPS3::Diagnostic::SessionLog::sample("allocation_recovered", "bytes,alignment", bytes, alignment);
    return result;
}
// Below the recovery floor, for a request that would otherwise fail.
void* lastResort(std::size_t bytes, std::size_t alignment)
{
    const std::size_t reserve = criticalDepth.load(std::memory_order_relaxed) ? LastResortReserve / 2 : LastResortReserve;
    void* result = small(bytes, alignment) ? fromSlab(bytes, alignment, reserve) : nullptr;
    if (!result) result = pool.allocate(bytes, alignment, reserve, pool.RecoveryThreshold);
    if (result)
    {
        lastResorts.fetch_add(1, std::memory_order_relaxed);
        OpenMWPS3::Diagnostic::SessionLog::sample("allocation_last_resort", "bytes,alignment", bytes, alignment);
    }
    return result;
}
void* allocate(std::size_t bytes, std::size_t alignment, const char* kind, const void* caller)
{
    // v4.90: inside a cold scope of this thread, video memory first.
    if (Cold::thread.mode && !Cold::thread.busy)
        if (void* cold = Cold::allocate(bytes, alignment))
            return cold;
    void* result = attempt(bytes, alignment);
    if (!result && bytes) result = recover(bytes, alignment);
    if (!result && bytes) result = lastResort(bytes, alignment);
    if (!result && bytes) failed(kind, bytes, caller);
    PROFILE_SITE(caller, bytes);
    if (result) PROFILE_IN(result);
    return result;
}
// Usable bytes of a block of the two upper tiers; 0 for a libc block.
std::size_t ownedCapacity(void* pointer)
{
    if (slab.owns(pointer)) return slab.capacity(pointer);
    return pool.capacity(pointer);
}
void release(void* pointer)
{ if (!slab.release(pointer)) pool.release(pointer); }
}

#define CALLER __builtin_extract_return_addr(__builtin_return_address(0))
extern "C" void* __wrap_malloc(std::size_t bytes)
{ return allocate(bytes, Ordinary, "malloc", CALLER); }
extern "C" void* __wrap_calloc(std::size_t count, std::size_t size)
{
    if (size && count > std::numeric_limits<std::size_t>::max() / size) { errno = ENOMEM; return nullptr; }
    const auto bytes = count * size;
    void* result = allocate(bytes, Ordinary, "calloc", CALLER);
    if (result) std::memset(result, 0, bytes);
    return result;
}
extern "C" void* __wrap_memalign(std::size_t alignment, std::size_t bytes)
{ return allocate(bytes, alignment ? alignment : Ordinary, "memalign", CALLER); }
// v4.57: RSX local memory as the PPU sees it. The dialogue store keeps the characters of its INFO text there
// (claude/dialtext/store-dialogue-text.patch) inside ordinary std::string objects; such a string can only be
// destroyed at the end of the process, and its block is the store's, not the heap's: a release of a pointer in
// this window is ignored instead of reaching dlmalloc's chunk headers.
namespace
{
constexpr bool inRsxLocal(const void* pointer)
{
    return reinterpret_cast<std::uintptr_t>(pointer) >= 0xC0000000u
        && reinterpret_cast<std::uintptr_t>(pointer) < 0xD0000000u;
}
std::atomic<std::uint32_t> rsxReleasesIgnored {0};
}
extern "C" void __wrap_free(void* pointer)
{
    PROFILE_OUT(pointer);
    if (inRsxLocal(pointer))
    {
        if (!Cold::release(pointer)) rsxReleasesIgnored.fetch_add(1, std::memory_order_relaxed);
        return;
    }
    if (!slab.release(pointer) && !pool.release(pointer)) __real_free(pointer);
}
// Newlib consumers may release a public malloc result through these entry
// points. Never hand a pointer of the upper tiers to dlmalloc's chunk-header code.
extern "C" void __wrap__free_r(struct _reent* reent, void* pointer)
{
    PROFILE_OUT(pointer);
    if (inRsxLocal(pointer))
    {
        if (!Cold::release(pointer)) rsxReleasesIgnored.fetch_add(1, std::memory_order_relaxed);
        return;
    }
    if (!slab.release(pointer) && !pool.release(pointer)) __real__free_r(reent, pointer);
}
extern "C" std::size_t __wrap_malloc_usable_size(void* pointer)
{
    if (inRsxLocal(pointer)) return Cold::usable(pointer);
    if (slab.owns(pointer)) return slab.capacity(pointer);
    const auto size = pool.capacity(pointer);
    return size ? size : __real_malloc_usable_size(pointer);
}
extern "C" std::size_t __wrap__malloc_usable_size_r(struct _reent* reent, void* pointer)
{
    if (inRsxLocal(pointer)) return Cold::usable(pointer);
    if (slab.owns(pointer)) return slab.capacity(pointer);
    const auto size = pool.capacity(pointer);
    return size ? size : __real__malloc_usable_size_r(reent, pointer);
}
namespace
{
// A block of the upper tiers. As with libc, size 0 leaves a (smallest) block; a failure leaves the original.
void* resizeOwned(void* pointer, std::size_t bytes, std::size_t capacity, const void* caller)
{
    if (!bytes) bytes = 1;
    // Stay in place unless the block is too small, or holds well under half of a block worth returning.
    if (bytes <= capacity && (capacity <= 64 || bytes > capacity / 2)) return pointer;
    void* result = attempt(bytes, Ordinary);
    if (!result && bytes > capacity)
    {
        result = recover(bytes, Ordinary);
        if (!result) result = lastResort(bytes, Ordinary);
        if (!result) failed("realloc", bytes, caller);
    }
    if (!result) return bytes <= capacity ? pointer : nullptr;
    PROFILE_SITE(caller, bytes);
    PROFILE_IN(result);
    PROFILE_OUT(pointer);
    std::memcpy(result, pointer, bytes < capacity ? bytes : capacity);
    release(pointer);
    return result;
}
}
namespace
{
// v4.90: a block in video memory. A cold object moves with its contents (wherever the thread's scope sends the new
// one) and its old block is released; any other video address keeps the old behaviour (a new block, nothing copied).
void* coldResize(void* pointer, std::size_t bytes, const void* caller)
{
    const std::size_t old = Cold::usable(pointer);
    void* result = allocate(bytes ? bytes : 1, Ordinary, "realloc", caller);
    if (result && old)
    {
        std::memcpy(result, pointer, old < bytes ? old : bytes);
        Cold::release(pointer);
    }
    return result;
}
}
extern "C" void* __wrap_realloc(void* pointer, std::size_t bytes)
{
    if (!pointer) return allocate(bytes, Ordinary, "realloc", CALLER);
    if (inRsxLocal(pointer)) return coldResize(pointer, bytes, CALLER);
    if (const auto capacity = ownedCapacity(pointer)) return resizeOwned(pointer, bytes, capacity, CALLER);
    // In the size-class range but not a live object: there is nothing to copy from.
    if (slab.owns(pointer)) return allocate(bytes, Ordinary, "realloc", CALLER);
    // A libc block. A growing one moves to the upper tiers, so that libc's heap stays what newlib needs.
    const auto oldBytes = __real_malloc_usable_size(pointer);
    if (bytes > oldBytes)
    {
        void* result = small(bytes, Ordinary) ? slab.allocate(bytes, smallReserve())
            : pool.allocate(bytes, Ordinary, pageReserve());
        if (result)
        {
            std::memcpy(result, pointer, oldBytes);
            __real_free(pointer);
            return result;
        }
    }
    void* result = __real_realloc(pointer, bytes);
    if (!result && bytes)
    {
        // Do not use recover(): the replacement must hold the old contents
        // before the old pointer is released.
        pool.drain();
        slab.trim();
        RecoveryScope scope;
        result = __real_realloc(pointer, bytes);
        if (!result)
        {
            result = small(bytes, Ordinary) ? slab.allocate(bytes, smallReserve()) : nullptr;
            if (!result)
                result = pool.allocate(bytes, Ordinary, recoveryPageReserve(), pool.RecoveryThreshold);
            if (result)
            {
                std::memcpy(result, pointer, oldBytes < bytes ? oldBytes : bytes);
                __real_free(pointer);
            }
        }
        if (result) OpenMWPS3::Diagnostic::SessionLog::sample("allocation_recovered", "realloc", bytes);
    }
    if (!result && bytes) failed("realloc", bytes, CALLER);
    return result;
}
extern "C" void* __wrap__realloc_r(struct _reent* reent, void* pointer, std::size_t bytes)
{
    if (inRsxLocal(pointer)) return coldResize(pointer, bytes, CALLER);
    if (pointer)
    {
        if (const auto capacity = ownedCapacity(pointer)) return resizeOwned(pointer, bytes, capacity, CALLER);
        if (slab.owns(pointer)) return allocate(bytes, Ordinary, "realloc", CALLER);
    }
    // Internal Newlib callers can inspect chunk headers: keep their ordinary
    // pointers in libc, unlike promotion at the public realloc boundary.
    return __real__realloc_r(reent, pointer, bytes);
}

// The mutex attribute objects of OpenThreads (link flag --wrap pthread_mutex_init).
// This port's pthread library (pthreads-embedded, libpthread.a) allocates the object behind a
// pthread_mutexattr_t in pthread_mutexattr_init, and the constructor of OpenThreads::Mutex never destroys the
// one it sets up: every OSG mutex left 16 bytes behind. Each osg::ObserverSet has such a mutex, and the
// renderer watches every piece of UI and world geometry it uploads, so in play that was 60 to 100 objects a
// second: the whole growth of the 16-byte class between two visits of the title screen in the soak, some
// 3 to 4 MiB an hour. pthread_mutex_init copies what it needs from the attribute object, so the object is
// destroyed here as soon as that constructor has used it.
// The constructor is told by the return address: 0xec bytes of code in libOpenThreads.a(PThreadMutex.cpp.obj),
// which calls pthread_mutex_init last and does not read its attribute variable again. Any other caller keeps
// its attribute object, as before.
extern "C" int __real_pthread_mutex_init(void* mutex, void* const* attribute);
extern "C" int destroyMutexAttribute(void** attribute) __asm__("pthread_mutexattr_destroy");
// PPC64 ELF: the function's symbol is its descriptor, whose first doubleword is the address of the code.
extern "C" const std::uint64_t openThreadsMutexConstructor[] __asm__("_ZN11OpenThreads5MutexC2ENS0_9MutexTypeE")
    __attribute__((weak));
namespace
{
constexpr std::uint64_t OpenThreadsMutexConstructorBytes = 0xec;
constinit std::atomic<std::uint32_t> mutexAttributesReturned {0};
}
// Kernel semaphores of pthread mutexes (v4.72; link flags --wrap pthread_mutex_lock, pthread_mutex_timedlock and
// pthread_mutex_unlock besides pthread_mutex_init).
// pthreads-embedded creates a kernel semaphore for every mutex it initialises (sysSemCreate in pthread_mutex_init)
// but uses it only when a thread has to wait for the mutex. Every osg::ObserverSet, OpenThreads::Mutex and
// std::mutex of the game held one, and kernel objects come from the budget that also holds the memory objects of
// the size-class heap (one per 128 KiB chunk) and of libc's heap.
// Here a mutex starts without one. A thread that finds the mutex taken creates it, installs it with a
// compare-and-swap (the mutex keeps the first one) and only then waits through the library's own lock, which marks
// the mutex as waited on (lock_idx -1). The library's unlock posts only to a marked mutex; the unlock below reads
// the semaphore after an acquiring exchange, so it always sees the one the waiter installed.
// When the kernel will not create a semaphore, the waiter polls with short sleeps (the library's lock returned
// EINVAL without taking the mutex in that case).
// A file USRDIR/config/eager-mutex-semaphores (any content) creates every semaphore at initialisation, as before.
namespace
{
struct PteThread { void* p; unsigned int x; };
// struct pthread_mutex_t_ of pthreads-embedded (implement.h); pthread_mutex_t is a pointer to it.
struct PteMutex
{
    sys_sem_t handle;      // 0: none yet
    int lockIndex;         // 0 free, 1 taken, -1 taken and possibly waited on
    int recursiveCount;
    int kind;
    PteThread owner;
};
struct PteMutexAttribute { int pshared; int kind; };
constexpr int MutexNormal = 0, MutexRecursive = 1, MutexErrorCheck = 2;
static_assert(sizeof(sys_sem_t) == 4 && offsetof(PteMutex, lockIndex) == 4 && offsetof(PteMutex, kind) == 12);
// Not a statically initialised mutex (PTHREAD_MUTEX_INITIALIZER and its two other forms are -1, -2 and -3).
bool initialisedMutex(const PteMutex* mx)
{ return mx && reinterpret_cast<std::uintptr_t>(mx) < static_cast<std::uintptr_t>(-3); }
bool sameThread(const PteThread& a, const PteThread& b) { return a.p == b.p && a.x == b.x; }
constinit std::atomic<std::uint32_t> lazyMutexes {0}, mutexSemaphores {0}, mutexSemaphoreFailures {0}, mutexPolls {0};
constinit std::atomic<int> eagerState {-1};
bool eagerSemaphores()
{
    int state = eagerState.load(std::memory_order_relaxed);
    if (state < 0)
    {
        sysFSStat marker {};
        state = sysLv2FsStat("/dev_hdd0/game/OMWP00010/USRDIR/config/eager-mutex-semaphores", &marker) == 0 ? 1 : 0;
        eagerState.store(state, std::memory_order_relaxed);
    }
    return state == 1;
}
sys_sem_t createMutexSemaphore()
{
    // The attributes pte_osSemaphoreCreate gives (protocol 2, process-private, no key), initial count 0.
    sys_sem_attr_t attributes {};
    attributes.attr_protocol = SYS_SEM_ATTR_PROTOCOL;
    attributes.attr_pshared = SYS_SEM_ATTR_PSHARED;
    std::memcpy(attributes.name, "pmutex", 7);
    sys_sem_t handle = 0;
    if (sysSemCreate(&handle, &attributes, 0, 0x7fffffff) != 0 || !handle)
    {
        mutexSemaphoreFailures.fetch_add(1, std::memory_order_relaxed);
        return 0;
    }
    mutexSemaphores.fetch_add(1, std::memory_order_relaxed);
    return handle;
}
// The mutex's semaphore, created now if it has none. 0: the kernel would not create one.
sys_sem_t semaphoreOf(PteMutex* mx)
{
    if (const sys_sem_t handle = __atomic_load_n(&mx->handle, __ATOMIC_ACQUIRE)) return handle;
    const sys_sem_t fresh = createMutexSemaphore();
    if (!fresh) return 0;
    sys_sem_t installed = 0;
    if (!__atomic_compare_exchange_n(&mx->handle, &installed, fresh, false, __ATOMIC_SEQ_CST, __ATOMIC_ACQUIRE))
    {
        sysSemDestroy(fresh);   // another waiter was first
        mutexSemaphores.fetch_sub(1, std::memory_order_relaxed);
        return installed;
    }
    // Visible to every thread before this one marks the mutex as waited on.
    __atomic_thread_fence(__ATOMIC_SEQ_CST);
    return fresh;
}
}
extern "C" int realMutexTrylock(void* mutex) __asm__("pthread_mutex_trylock");
extern "C" PteThread currentPteThread() __asm__("pthread_self");
extern "C" unsigned int pteRelativeMilliseconds(const void* abstime) __asm__("pte_relmillisecs");
extern "C" int __real_pthread_mutex_lock(void* mutex);
extern "C" int __real_pthread_mutex_timedlock(void* mutex, const void* abstime);
namespace
{
// The mutex is taken and has no semaphore: try again after short sleeps. abstime nullptr: no deadline.
int pollMutex(void* mutex, PteMutex* mx, const void* abstime)
{
    for (unsigned round = 0;; ++round)
    {
        const int result = realMutexTrylock(mutex);
        if (result != EBUSY) return result;
        if (mx->kind == MutexErrorCheck && sameThread(mx->owner, currentPteThread())) return EDEADLK;
        if (abstime && pteRelativeMilliseconds(abstime) == 0) return ETIMEDOUT;
        // A semaphore another waiter made, or one the kernel gives now: wait the library's way.
        if (__atomic_load_n(&mx->handle, __ATOMIC_ACQUIRE) || (round % 64 == 63 && semaphoreOf(mx)))
            return abstime ? __real_pthread_mutex_timedlock(mutex, abstime) : __real_pthread_mutex_lock(mutex);
        mutexPolls.fetch_add(1, std::memory_order_relaxed);
        sysUsleep(round < 16 ? 20 : 200);
    }
}
}
extern "C" int __wrap_pthread_mutex_init(void* mutex, void* const* attribute)
{
    const auto from = reinterpret_cast<std::uintptr_t>(CALLER);
    int result = 0;
    if (eagerSemaphores())
        result = __real_pthread_mutex_init(mutex, attribute);
    else if (!mutex)
        result = EINVAL;
    else
    {
        // The library's pthread_mutex_init without its sysSemCreate (and the same calloc, so that its
        // pthread_mutex_destroy frees the object; it destroys semaphore 0 without effect).
        auto* const mx = static_cast<PteMutex*>(std::calloc(1, sizeof(PteMutex)));
        if (mx)
        {
            const auto* const kind = attribute ? static_cast<const PteMutexAttribute*>(*attribute) : nullptr;
            mx->kind = kind ? kind->kind : MutexNormal;
            lazyMutexes.fetch_add(1, std::memory_order_relaxed);
        }
        else
            result = ENOMEM;
        *static_cast<PteMutex**>(mutex) = mx;
    }
    if (attribute && *attribute && openThreadsMutexConstructor
        && from - openThreadsMutexConstructor[0] < OpenThreadsMutexConstructorBytes)
    {
        destroyMutexAttribute(const_cast<void**>(attribute));
        mutexAttributesReturned.fetch_add(1, std::memory_order_relaxed);
    }
    return result;
}
extern "C" int __wrap_pthread_mutex_lock(void* mutex)
{
    if (!mutex || !*static_cast<void**>(mutex)) return EINVAL;
    // Takes a free mutex (and initialises a static one): the path of nearly every lock.
    const int result = realMutexTrylock(mutex);
    if (result != EBUSY) return result;
    auto* const mx = *static_cast<PteMutex**>(mutex);
    if (semaphoreOf(mx)) return __real_pthread_mutex_lock(mutex);
    return pollMutex(mutex, mx, nullptr);
}
extern "C" int __wrap_pthread_mutex_timedlock(void* mutex, const void* abstime)
{
    if (!mutex || !*static_cast<void**>(mutex)) return EINVAL;
    const int result = realMutexTrylock(mutex);
    if (result != EBUSY) return result;
    auto* const mx = *static_cast<PteMutex**>(mutex);
    if (semaphoreOf(mx)) return __real_pthread_mutex_timedlock(mutex, abstime);
    return pollMutex(mutex, mx, abstime);
}
// The library's pthread_mutex_unlock, with an acquiring exchange before the semaphore is read.
extern "C" int __wrap_pthread_mutex_unlock(void* mutex)
{
    auto* const mx = mutex ? *static_cast<PteMutex**>(mutex) : nullptr;
    if (!initialisedMutex(mx)) return EINVAL;
    if (mx->kind != MutexNormal)
    {
        if (!sameThread(mx->owner, currentPteThread())) return EPERM;
        if (mx->kind == MutexRecursive && --mx->recursiveCount != 0) return 0;
        mx->owner.p = nullptr;
    }
    const int index = __atomic_exchange_n(&mx->lockIndex, 0, __ATOMIC_ACQ_REL);
    if (index < 0)
    {
        if (const sys_sem_t handle = __atomic_load_n(&mx->handle, __ATOMIC_ACQUIRE)) sysSemPost(handle, 1);
    }
    else if (index == 0 && mx->kind == MutexNormal)
        return EPERM;   // was not locked
    return 0;
}

// The heap figures every log line and the scene's streaming admission read. Size-class memory counts in
// arena and in used; free is the room the heap can hand out again without asking the kernel.
extern "C" struct mallinfo __wrap_mallinfo()
{
    struct mallinfo info = __real_mallinfo();
    const auto s = slab.stats();
    info.arena += static_cast<int>(s.backedBytes);
    info.uordblks += static_cast<int>(s.liveBytes);
    // Room the heap can hand out without the kernel, which is what the scenery admission rules read here.
    // Spans that no run uses serve any class; the free objects inside runs serve their own class only
    // (scenery that comes in reuses the classes the scenery before it left), so three quarters of that
    // part is counted.
    // The rules were tuned on dlmalloc's free bytes, 6-40 MiB that served any request: they admit ordinary
    // scenery while kernel + min(free, 12 MiB) reaches 12 MiB, down to 6 MiB of kernel memory, and with
    // 4 or 8 MiB free they go on to 4 MiB. Here a menu, a load or a save draws its page buffers and
    // whatever its classes lack from the kernel (opening Options took 3 MiB), so that margin has to stay
    // there, and the kernel level decides what is reported:
    // - AdmissionFloor or more free: all the room (the rules cap it at 12 MiB), so scenery comes in as it
    //   did with a roomy dlmalloc heap, and what it needs comes mostly out of the runs its classes hold.
    // - less: at most LowCredit. Ordinary scenery and the horizon schedule then wait; objects in the
    //   player's way come in down to 7 MiB, objects being touched down to 6 and colliders of resident
    //   objects down to 5; the rules that need 4 MiB or more of reusable heap stay off.
    // Measured at the Balmora test spot (v4.55 early in a session: ~650 objects at 9 MiB): no credit 380
    // objects at 12 MiB with 22 MiB idle in runs; all the room at any level ~650-690 at 6-7 MiB (Options
    // then reached the last resort); 3 MiB at any level ~600 at 10 MiB with 24-39 objects left out.
    // 60-minute soaks (2026-12-06): with the step at 8 MiB play settles at 7.0-7.8 MiB of kernel memory,
    // and a menu or a load then starts from the recovery path. 9 MiB leaves that megabyte to them.
    constexpr std::size_t AdmissionFloor = 9U * 1024 * 1024;
    constexpr std::size_t LowCredit = 3U * 1024 * 1024;
    constexpr std::size_t FullCredit = 12U * 1024 * 1024;
    const std::size_t spans = s.backedBytes > s.spanBytes ? s.backedBytes - s.spanBytes : 0;
    const std::size_t inside = s.spanBytes > s.liveBytes ? s.spanBytes - s.liveBytes : 0;
    const std::size_t room = spans + inside / 4 * 3;
    std::size_t available = 0;
    const std::size_t credit = Pages::available(available) && available >= AdmissionFloor ? FullCredit : LowCredit;
    info.fordblks += static_cast<int>(room < credit ? room : credit);
    return info;
}
extern "C" int __wrap_malloc_trim(std::size_t pad)
{
    const bool released = slab.trim() != 0;
    // Leave libc room for newlib's own small requests.
    constexpr std::size_t LibcPad = 256U * 1024;
    return __real_malloc_trim(pad > LibcPad ? pad : LibcPad) || released;
}

// Deferred log lines.
//
// On the console a line of the session log costs the calling thread 3-5 ms (stat, open, write, fsync,
// close; measured between back-to-back lines), and a line of the hardware log the same. Eight of them
// are written every five seconds from the frame loop - heartbeat, large_buffers, gpu_bytes, gpu_work;
// filter_applied, frame_presented, input_runtime_cost, input_runtime - two to a frame: frames that are
// 7-10 ms late, in every display mode. Streaming, sound and the inventory add their notes to the frames
// that are busiest anyway. In an emulator soak three lines of four were of these kinds (2.3 lines a second).
//
// This unit defines the two functions every unit calls for a line: SessionLog::event (only declared in
// this unit's copy of the header) and Diagnostics::hardwareLog (variadic, so no caller has it inline);
// the definitions here take the place of the inline ones at link time. Both format the line on the spot
// as before, so its sequence number, time and memory figures are those of the call. What changes is who
// appends it to the file:
// - a line of normal play (lists below) is queued, and a low-priority thread appends the queue ten times
//   a second with one open, write, fsync and close;
// - every other kind is on the disk when the call returns, behind everything queued before it: the file
//   keeps its order, and a failure report is written before anything else can happen;
// - without the thread, or with a full queue, the caller writes, as before.
// A game that stops in a loop still gets its last lines written by the thread. A process that dies loses
// at most a tenth of a second of the queued kinds.
//
// The file calls are LV2's own (no libc, no errno, no allocation), so nothing below the file lock can
// come back into the allocator or the log.
namespace
{
namespace DeferredLog
{
using OpenMWPS3::Diagnostic::SessionLog;
// Performance (v4.57): the renderer's five-second row of openmw-ps3-performance.tsv (FrameBudgetTelemetry, inline
// in the renderer unit: fopen "a", fprintf, fclose). __wrap_fopen below hands that row to the queue.
enum : unsigned { Session, Hardware, Performance, Spu, Claude, Logs };   // Claude: v5.08
constexpr std::size_t Capacity = 16U * 1024;       // per log: about fifty lines
constexpr std::uint64_t Period = 100000;           // microseconds between two passes of the thread
constexpr std::uint64_t CallerPatience = 50000;    // how long a caller waits for another writer
constexpr char HardwareCurrent[] = "/dev_hdd0/tmp/openmw-ps3-hardware.log";
constexpr char HardwarePrevious[] = "/dev_hdd0/tmp/openmw-ps3-hardware.log.previous";
constexpr std::uint64_t HardwareLimit = 1024U * 1024U;
struct Queue
{
    char bytes[Capacity];
    std::atomic<std::size_t> used;
};
constinit Queue queues[Logs] {};
constinit char staging[Capacity] {};               // the writer's copy of one queue; the file lock owns it
constinit std::atomic_flag queueLock = ATOMIC_FLAG_INIT;
constinit std::atomic_flag fileLock = ATOMIC_FLAG_INIT;
constinit std::atomic<int> writerState {0};        // 0 not started, 1 being started, 2 running, -1 none
constinit std::atomic<std::uint32_t> deferred[Logs] {}, writes {0}, direct {0}, failures {0}, performanceDirect {0};

// Held for a copy of a few hundred bytes, never across a call.
struct Hold
{
    std::atomic_flag& flag;
    explicit Hold(std::atomic_flag& f) : flag(f)
    {
        // LV2 does not run a preempted lower-priority holder while a waiter spins: sleep (SlabPages::pause).
        for (unsigned spins = 0; flag.test_and_set(std::memory_order_acquire);)
            if (++spins >= 64)
            {
                sysUsleep(50);
                spins = 0;
            }
    }
    ~Hold() { flag.clear(std::memory_order_release); }
};
bool push(unsigned log, const char* line, std::size_t length)
{
    Hold hold(queueLock);
    Queue& queue = queues[log];
    const std::size_t used = queue.used.load(std::memory_order_relaxed);
    if (length > Capacity - used) return false;
    std::memcpy(queue.bytes + used, line, length);
    queue.used.store(used + length, std::memory_order_relaxed);
    return true;
}
// sync: the session log is synced line by line (its last lines matter after a freeze that ends with the
// power switch); the hardware log never was.
bool append(const char* path, bool exists, const char* bytes, std::size_t count, bool sync)
{
    s32 fd = -1;
    if (sysLv2FsOpen(path, SYS_O_WRONLY | SYS_O_CREAT | SYS_O_APPEND, &fd, 0666, nullptr, 0) != 0) return false;
    if (!exists) sysLv2FsChmod(path, 0666);        // as libc's open does for a file it creates
    bool ok = true;
    for (std::size_t offset = 0; ok && offset < count;)
    {
        u64 written = 0;
        if (sysLv2FsWrite(fd, bytes + offset, count - offset, &written) != 0 || written == 0) ok = false;
        offset += written;
    }
    if (ok && sync && sysLv2FsFsync(fd) != 0) ok = false;
    if (sysLv2FsClose(fd) != 0) ok = false;
    return ok;
}
bool sessionPath(char* out, std::size_t size, const char* suffix)
{
    static constexpr char Stem[] = "/openmw-ps3-session", Tail[] = ".log";
    const char* const root = SessionLog::root;
    if (!root) return false;
    const std::size_t a = std::strlen(root), b = sizeof(Stem) - 1, c = std::strlen(suffix);
    if (a + b + c + sizeof(Tail) > size) return false;
    std::memcpy(out, root, a);
    std::memcpy(out + a, Stem, b);
    std::memcpy(out + a + b, suffix, c);
    std::memcpy(out + a + b + c, Tail, sizeof(Tail));
    return true;
}
// The session log's segments as the header keeps them: a full current file becomes the ".part" file.
void writeSession(const char* bytes, std::size_t count)
{
    char current[160], part[160];
    bool ok = sessionPath(current, sizeof(current), "") && sessionPath(part, sizeof(part), ".part");
    if (ok)
    {
        sysFSStat info {};
        bool exists = sysLv2FsStat(current, &info) == 0;
        if (exists && info.st_size >= SessionLog::SegmentBytes)
        {
            // These are bounded diagnostic generations; LV2's rename does not replace.
            sysLv2FsUnlink(part);
            if (sysLv2FsRename(current, part) == 0) exists = false;
            else ++SessionLog::lost;
        }
        ok = append(current, exists, bytes, count, true);
    }
    if (!ok)
    {
        ++SessionLog::lost;
        failures.fetch_add(1, std::memory_order_relaxed);
    }
}
// The hardware log's rotation as its header does it: the current file becomes the previous one, and a
// current file that cannot be moved away is never truncated (false: do not write).
bool rotateHardware()
{
    sysFSStat info {};
    if (sysLv2FsStat(HardwareCurrent, &info) != 0) return true;
    sysLv2FsUnlink(HardwarePrevious);
    return sysLv2FsRename(HardwareCurrent, HardwarePrevious) == 0;
}
// The performance table: the file the renderer opened with "w" for its first row (header), appended to.
constinit char performancePath[128] {};
void writePerformance(const char* bytes, std::size_t count)
{
    sysFSStat info {};
    const bool exists = sysLv2FsStat(performancePath, &info) == 0;
    if (!performancePath[0] || !append(performancePath, exists, bytes, count, false))
        failures.fetch_add(1, std::memory_order_relaxed);
}
void writeHardware(const char* bytes, std::size_t count)
{
    sysFSStat info {};
    bool exists = sysLv2FsStat(HardwareCurrent, &info) == 0;
    bool ok = true;
    if (exists && info.st_size + count > HardwareLimit)
    {
        ok = rotateHardware();
        exists = false;
    }
    if (!ok || !append(HardwareCurrent, exists, bytes, count, false)) failures.fetch_add(1, std::memory_order_relaxed);
}
// v4.85: the SPU service's report (ClaudeSpuService.hpp).
void writeSpu(const char* bytes, std::size_t count)
{
    static constexpr char Path[] = "/dev_hdd0/tmp/openmw-claude-spu.txt";
    sysFSStat info {};
    if (!append(Path, sysLv2FsStat(Path, &info) == 0, bytes, count, false))
        failures.fetch_add(1, std::memory_order_relaxed);
}
// v5.08: the game's periodic diagnostic files (/dev_hdd0/tmp/openmw-claude-*.txt), appended through __wrap_fopen's
// "a" streams. Entries: [u16 path bytes][u32 data bytes][path][data]; consecutive entries of one file share an open.
constinit std::atomic<std::uint32_t> claudeDirect {0}, claudeOverflow {0}, claudeFailures {0};
void writeClaude(const char* bytes, std::size_t count)
{
    std::size_t at = 0;
    while (at + 6 <= count)
    {
        std::uint16_t pathBytes = 0;
        std::uint32_t dataBytes = 0;
        std::memcpy(&pathBytes, bytes + at, 2);
        std::memcpy(&dataBytes, bytes + at + 2, 4);
        if (pathBytes == 0 || pathBytes >= 128 || dataBytes > count || at + 6 + pathBytes + dataBytes > count)
        {
            claudeFailures.fetch_add(1, std::memory_order_relaxed);
            return;
        }
        char path[128];
        std::memcpy(path, bytes + at + 6, pathBytes);
        path[pathBytes] = 0;
        sysFSStat info {};
        const bool exists = sysLv2FsStat(path, &info) == 0;
        s32 fd = -1;
        bool ok = sysLv2FsOpen(path, SYS_O_WRONLY | SYS_O_CREAT | SYS_O_APPEND, &fd, 0666, nullptr, 0) == 0;
        const bool opened = ok;
        if (ok && !exists) sysLv2FsChmod(path, 0666);
        for (;;)
        {
            const char* data = bytes + at + 6 + pathBytes;
            for (std::size_t offset = 0; ok && offset < dataBytes;)
            {
                u64 written = 0;
                if (sysLv2FsWrite(fd, data + offset, dataBytes - offset, &written) != 0 || written == 0) ok = false;
                offset += written;
            }
            at += 6 + pathBytes + dataBytes;
            if (at + 6 > count) break;
            std::uint16_t nextPath = 0;
            std::uint32_t nextData = 0;
            std::memcpy(&nextPath, bytes + at, 2);
            std::memcpy(&nextData, bytes + at + 2, 4);
            if (nextPath != pathBytes || nextData > count || at + 6 + nextPath + nextData > count
                || std::memcmp(bytes + at + 6, path, pathBytes) != 0)
                break;
            dataBytes = nextData;
        }
        if (opened && sysLv2FsClose(fd) != 0) ok = false;
        if (!ok) claudeFailures.fetch_add(1, std::memory_order_relaxed);
    }
}
// Appends what is queued for one log to its file. False: another writer kept the files for longer than
// patience (microseconds); the lines stay queued for the next pass.
bool flush(unsigned log, std::uint64_t patience)
{
    for (std::uint64_t waited = 0; fileLock.test_and_set(std::memory_order_acquire); waited += 200)
    {
        if (waited >= patience) return false;
        sysUsleep(200);
    }
    std::size_t count = 0;
    {
        Hold hold(queueLock);
        Queue& queue = queues[log];
        count = queue.used.load(std::memory_order_relaxed);
        std::memcpy(staging, queue.bytes, count);
        queue.used.store(0, std::memory_order_relaxed);
    }
    if (count)
    {
        if (log == Session) writeSession(staging, count);
        else if (log == Hardware) writeHardware(staging, count);
        else if (log == Performance) writePerformance(staging, count);
        else if (log == Claude) writeClaude(staging, count);
        else writeSpu(staging, count);
        writes.fetch_add(1, std::memory_order_relaxed);
    }
    fileLock.clear(std::memory_order_release);
    return true;
}
void fastCopyStart();   // v4.94, end of this file
void writer(void*)
{
    fastCopyStart();
    for (;;)
    {
        sysUsleep(Period);
        for (unsigned log = 0; log < Logs; ++log)
            if (queues[log].used.load(std::memory_order_relaxed)) flush(log, 2000000);
    }
}
// Started by the first periodic line. Below the main thread (1000) and the game's worker threads (1001).
// A file USRDIR/config/sync-logs (any content) keeps every line on the caller's thread, as before v4.56.
bool running()
{
    int state = writerState.load(std::memory_order_acquire);
    if (state == 0 && writerState.compare_exchange_strong(state, 1, std::memory_order_acq_rel))
    {
        sys_ppu_thread_t id = 0;
        static char name[] = "openmw-ps3-log";
        sysFSStat marker {};
        state = sysLv2FsStat("/dev_hdd0/game/OMWP00010/USRDIR/config/sync-logs", &marker) != 0
            && sysThreadCreate(&id, writer, nullptr, 1500, 32U * 1024, 0, name) == 0 ? 2 : -1;
        writerState.store(state, std::memory_order_release);
    }
    return state == 2;
}
bool listed(const char* kind, const char* const* kinds, std::size_t count)
{
    for (std::size_t index = 0; index < count; ++index)
        if (std::strcmp(kind, kinds[index]) == 0) return true;
    return false;
}
// The lines of normal play: the timers of the frame loop, and the notes that streaming, sound and the
// inventory write in passing (a cell crossing wrote four or five of them into the frames that load the
// cell). Not here, and so on the disk before the call returns: every report of something going wrong, and
// the lines that bracket a load, a save, a scene change or a load screen's picture.
bool periodicSession(const char* kind)
{
    // resource_reject and refused_draw: the renderer's five-second tallies of draws it left out (the hands'
    // second pass in 3D writes one all the time a weapon or spell is out).
    static constexpr const char* kinds[] = {"heartbeat", "large_buffers", "map_capture", "native_cache", "slab_heap",
        "slab_classes", "slab_counters", "slab_fallbacks", "log_writer", "log_rows", "resource_reject", "refused_draw",
        "audio_cache_trim", "kernel_objects", "kernel_objects_lw", "mutex_semaphores", "log_files"};
    static constexpr const char* families[] = {"gpu_", "exterior", "grid_", "audio_pcm_", "audio_voice_", "inventory_",
        "preview_", "cold_", "weather_sound_io"};
    if (listed(kind, kinds, sizeof(kinds) / sizeof(kinds[0]))) return true;
    for (const char* family : families)
        if (std::strncmp(kind, family, std::strlen(family)) == 0) return true;
    return false;
}
bool periodicHardware(const char* kind)
{
    // v4.57: and the lines a menu writes when it opens or closes (triple_buffer enter/leave, move_menu_mode: about
    // 410 an hour in the soak, each a 3-5 ms stall on the console) and the pointer's tallies (usb_mouse_data).
    static constexpr const char* kinds[] = {"filter_applied", "frame_presented", "input_runtime_cost", "input_runtime",
        "triple_buffer", "move_menu_mode", "usb_mouse_data"};
    return listed(kind, kinds, sizeof(kinds) / sizeof(kinds[0]));
}
// A formatted line, queued already or not (no room). False: the line is lost.
bool submit(unsigned log, const char* line, std::size_t length, bool queued, bool periodic)
{
    if (queued && periodic && running())
    {
        deferred[log].fetch_add(1, std::memory_order_relaxed);
        return true;
    }
    direct.fetch_add(1, std::memory_order_relaxed);
    if (!queued)
    {
        // The thread is behind, or absent: write what is queued, then this line.
        flush(log, CallerPatience);
        if (!push(log, line, length)) return false;
    }
    flush(log, CallerPatience);     // on a timeout the line stays queued behind the other writer's
    return true;
}
}
}

void OpenMWPS3::Diagnostic::SessionLog::event(const char* kind, const char* detail, std::uint64_t a, std::uint64_t b,
    std::uint64_t c, std::uint64_t d)
{
    const int saved = errno;
    char line[1024];
    int length = 0;
    bool queued = false;
    {
        // As the inline original: a second caller, or this one coming back in from below, loses its line.
        Guard guard(lock);
        if (!guard.owns || !initialize())
        {
            ++lost;
            errno = saved;
            return;
        }
        struct Memory { std::uint32_t total = 0, available = 0; } memory;
        const int query = queryMemory(&memory);
        const auto heap = mallinfo();
        length = std::snprintf(line, sizeof(line),
            "%s seq=%u us=%llu event=%.48s phase=%.48s detail=%.160s "
            "query=%d kernel=%u arena=%lld used=%lld free=%lld trim=%lld mmap=%lld blocks=%lld "
            "a=%llu b=%llu c=%llu d=%llu lost=%u\n", RuntimeBuildId, ++sequence,
            static_cast<unsigned long long>(now()), kind, phase.load(), detail, query, memory.available,
            static_cast<long long>(heap.arena), static_cast<long long>(heap.uordblks),
            static_cast<long long>(heap.fordblks), static_cast<long long>(heap.keepcost),
            static_cast<long long>(heap.hblkhd), static_cast<long long>(heap.ordblks),
            static_cast<unsigned long long>(a), static_cast<unsigned long long>(b),
            static_cast<unsigned long long>(c), static_cast<unsigned long long>(d), lost.load());
        if (length <= 0 || length >= static_cast<int>(sizeof(line)))
        {
            ++lost;
            errno = saved;
            return;
        }
        // Queued inside the lock: the file has the lines in the order of their sequence numbers.
        queued = DeferredLog::push(DeferredLog::Session, line, length);
    }
    if (!DeferredLog::submit(DeferredLog::Session, line, length, queued, DeferredLog::periodicSession(kind))) ++lost;
    errno = saved;
}

namespace OpenMWPS3::Diagnostics
{
void hardwareLog(const char* event, const char* format, ...) noexcept __attribute__((format(printf, 2, 3)));
}
// platform/ps3/diagnostics/HardwareTestLog.hpp, with the file left to the queue.
void OpenMWPS3::Diagnostics::hardwareLog(const char* event, const char* format, ...) noexcept
{
    static std::atomic_flag busy = ATOMIC_FLAG_INIT;
    static std::atomic<unsigned> dropped {0};
    static bool initialized = false;
    static std::uint64_t sequence = 0, session = 0;
    const int saved = errno;
    if (busy.test_and_set(std::memory_order_acquire))
    {
        dropped.fetch_add(1, std::memory_order_relaxed);
        errno = saved;
        return;
    }
    const auto time = sysGetSystemTime();
    const std::uint64_t now = time >= 0 ? static_cast<std::uint64_t>(time) : 0;
    if (!initialized)
    {
        // Each run starts its own file.
        session = now;
        static_cast<void>(DeferredLog::rotateHardware());
        initialized = true;
    }
    char fields[640] {};
    va_list arguments;
    va_start(arguments, format);
    const int length = std::vsnprintf(fields, sizeof(fields), format, arguments);
    va_end(arguments);
    for (char* p = fields; *p; ++p)
        if (*p == '\r' || *p == '\n') *p = ' ';
    char line[896] {};
    const int bytes = std::snprintf(line, sizeof(line),
        "OPENMW_PS3_HW schema=1 build=wp1636-log0001 session=%llu seq=%llu us=%llu event=%s dropped=%u truncated=%u %s\n",
        static_cast<unsigned long long>(session), static_cast<unsigned long long>(++sequence),
        static_cast<unsigned long long>(now), event, dropped.exchange(0, std::memory_order_relaxed),
        length < 0 || static_cast<unsigned>(length) >= sizeof(fields) ? 1U : 0U, fields);
    const unsigned count = bytes > 0 ? std::min(static_cast<unsigned>(bytes), static_cast<unsigned>(sizeof(line) - 1)) : 0U;
    if (count)
    {
        const bool queued = DeferredLog::push(DeferredLog::Hardware, line, count);
        if (!DeferredLog::submit(DeferredLog::Hardware, line, count, queued, DeferredLog::periodicHardware(event)))
            dropped.fetch_add(1, std::memory_order_relaxed);
    }
    static_cast<void>(std::fwrite(line, 1, count, stdout));
    std::fflush(stdout);
    busy.clear(std::memory_order_release);
    errno = saved;
}

// The performance table's rows (v4.57; link flag --wrap fopen). FrameBudgetTelemetry opens the table with "w" for
// its first row (header and row: on the disk at once, and the file the queue appends to from then on), then
// with "a" every five seconds: fopen, a hundred fprintf, fputc, ferror, fclose, which on the console cost the
// frame loop an open, a write and a close (3-5 ms). An "a" open of that file now gets a stream in memory
// (fopencookie, unbuffered: newlib formats each call on the stack and hands it over, no allocation), and its
// fclose queues the row for the log thread. Any other fopen, a second row open at the same time, a row longer
// than the buffer, sync-logs or no log thread: the real fopen, as before.
extern "C" FILE* __real_fopen(const char*, const char*);
namespace
{
namespace DeferredLog
{
constexpr char PerformanceName[] = "openmw-ps3-performance.tsv";
struct Row
{
    char bytes[4096];
    std::size_t used;
    bool overflow;
};
constinit Row row {};
constinit std::atomic_flag rowBusy = ATOMIC_FLAG_INIT;

bool performanceTable(const char* path)
{
    const std::size_t length = std::strlen(path), name = sizeof(PerformanceName) - 1;
    return length > name && length < sizeof(performancePath) && path[length - name - 1] == '/'
        && std::strcmp(path + length - name, PerformanceName) == 0;
}
ssize_t rowWrite(void*, const char* bytes, size_t count)
{
    if (count > sizeof(row.bytes) - row.used) row.overflow = true;
    else
    {
        std::memcpy(row.bytes + row.used, bytes, count);
        row.used += count;
    }
    return static_cast<ssize_t>(count);
}
int rowClose(void*)
{
    int result = 0;
    if (row.overflow) result = -1;     // FrameBudgetTelemetry counts a failed row and says so on the TTY
    else if (row.used)
    {
        const bool queued = push(Performance, row.bytes, row.used);
        if (!submit(Performance, row.bytes, row.used, queued, true)) result = -1;
    }
    row.used = 0;
    row.overflow = false;
    rowBusy.clear(std::memory_order_release);
    return result;
}
// v5.08: "a" streams of the periodic /dev_hdd0/tmp/openmw-claude-*.txt files (see writeClaude).
constexpr char ClaudePrefix[] = "/dev_hdd0/tmp/openmw-claude-";
// Written in passing every few seconds of play; not the files read after a freeze (watchdog, render trace, weather
// breadcrumb, mic trace, dialogue, probe guard, surface trial), which stay synchronous.
constexpr const char* ClaudePeriodic[] = {"frame.txt", "sink.txt", "blend.txt", "lights.txt", "focus.txt", "ui.txt",
    "luasync.txt", "sweep.txt", "snow.txt", "tooltip.txt", "slowframes.txt", "music.txt"};
constexpr unsigned ClaudeStreams = 3;
struct ClaudeStream
{
    char path[128];
    std::uint16_t pathBytes;
    bool direct, failed;
    std::size_t used;
    char bytes[4096];
};
constinit ClaudeStream claudeStreams[ClaudeStreams] {};
constinit std::atomic_flag claudeBusy[ClaudeStreams] = {ATOMIC_FLAG_INIT, ATOMIC_FLAG_INIT, ATOMIC_FLAG_INIT};

bool claudePeriodic(const char* path)
{
    if (std::strncmp(path, ClaudePrefix, sizeof(ClaudePrefix) - 1) != 0) return false;
    const char* name = path + sizeof(ClaudePrefix) - 1;
    for (const char* periodic : ClaudePeriodic)
        if (std::strcmp(name, periodic) == 0) return true;
    return false;
}
bool claudeAppend(const ClaudeStream& stream, const char* bytes, std::size_t count)
{
    sysFSStat info {};
    return append(stream.path, sysLv2FsStat(stream.path, &info) == 0, bytes, count, false);
}
bool claudePush(const ClaudeStream& stream)
{
    Hold hold(queueLock);
    Queue& queue = queues[Claude];
    const std::size_t used = queue.used.load(std::memory_order_relaxed), need = 6 + stream.pathBytes + stream.used;
    if (need > Capacity - used) return false;
    const std::uint32_t dataBytes = static_cast<std::uint32_t>(stream.used);
    std::memcpy(queue.bytes + used, &stream.pathBytes, 2);
    std::memcpy(queue.bytes + used + 2, &dataBytes, 4);
    std::memcpy(queue.bytes + used + 6, stream.path, stream.pathBytes);
    std::memcpy(queue.bytes + used + 6 + stream.pathBytes, stream.bytes, stream.used);
    queue.used.store(used + need, std::memory_order_relaxed);
    return true;
}
ssize_t claudeWrite(void* cookie, const char* bytes, size_t count)
{
    ClaudeStream& stream = *static_cast<ClaudeStream*>(cookie);
    if (!stream.direct && count <= sizeof(stream.bytes) - stream.used)
    {
        std::memcpy(stream.bytes + stream.used, bytes, count);
        stream.used += count;
        return static_cast<ssize_t>(count);
    }
    if (!stream.direct)
    {
        // Longer than the stream's buffer: what is queued for the files first, then this stream writes itself.
        claudeOverflow.fetch_add(1, std::memory_order_relaxed);
        flush(Claude, CallerPatience);
        stream.direct = true;
        if (stream.used && !claudeAppend(stream, stream.bytes, stream.used)) stream.failed = true;
        stream.used = 0;
    }
    if (!claudeAppend(stream, bytes, count)) stream.failed = true;
    return static_cast<ssize_t>(count);
}
int claudeClose(void* cookie)
{
    ClaudeStream& stream = *static_cast<ClaudeStream*>(cookie);
    int result = stream.failed ? -1 : 0;
    if (!stream.direct && stream.used)
    {
        bool queued = claudePush(stream);
        if (!queued)
        {
            // The thread is behind: write what is queued, then try again; else this one on the caller.
            flush(Claude, CallerPatience);
            queued = claudePush(stream);
        }
        if (queued)
            deferred[Claude].fetch_add(1, std::memory_order_relaxed);
        else
        {
            claudeDirect.fetch_add(1, std::memory_order_relaxed);
            if (!claudeAppend(stream, stream.bytes, stream.used)) result = -1;
        }
    }
    stream.used = 0;
    stream.direct = stream.failed = false;
    claudeBusy[&stream - claudeStreams].clear(std::memory_order_release);
    return result;
}
}
}
extern "C" FILE* __wrap_fopen(const char* path, const char* mode)
{
    using namespace DeferredLog;
    if (path && mode && claudePeriodic(path))
    {
        const std::size_t length = std::strlen(path);
        if (mode[0] == 'w')
        {
            // The file is started again: what is queued for it lands first, as it would have.
            if (queues[Claude].used.load(std::memory_order_relaxed)) flush(Claude, CallerPatience);
        }
        else if (mode[0] == 'a' && length < sizeof(ClaudeStream::path) && running())
        {
            for (unsigned index = 0; index < ClaudeStreams; ++index)
            {
                if (claudeBusy[index].test_and_set(std::memory_order_acquire)) continue;
                ClaudeStream& stream = claudeStreams[index];
                std::memcpy(stream.path, path, length + 1);
                stream.pathBytes = static_cast<std::uint16_t>(length);
                stream.used = 0;
                stream.direct = stream.failed = false;
                const cookie_io_functions_t io {nullptr, claudeWrite, nullptr, claudeClose};
                if (FILE* file = fopencookie(&stream, "w", io))
                {
                    if (std::setvbuf(file, nullptr, _IONBF, 0) == 0) return file;
                    std::fclose(file);   // claudeClose gives the stream back
                    return __real_fopen(path, mode);
                }
                claudeBusy[index].clear(std::memory_order_release);
                break;
            }
            claudeDirect.fetch_add(1, std::memory_order_relaxed);
        }
        return __real_fopen(path, mode);
    }
    if (path && mode && performanceTable(path))
    {
        if (mode[0] == 'w')
        {
            // The first row: written here, and the file the queued rows go to.
            FILE* file = __real_fopen(path, mode);
            if (file)
            {
                Hold hold(queueLock);
                std::memcpy(performancePath, path, std::strlen(path) + 1);
            }
            return file;
        }
        if (mode[0] == 'a' && std::strcmp(path, performancePath) == 0 && running()
            && !rowBusy.test_and_set(std::memory_order_acquire))
        {
            row.used = 0;
            row.overflow = false;
            const cookie_io_functions_t io {nullptr, rowWrite, nullptr, rowClose};
            if (FILE* file = fopencookie(nullptr, "w", io))
            {
                if (std::setvbuf(file, nullptr, _IONBF, 0) == 0) return file;
                // A stream we cannot make unbuffered would allocate: give it back and write as before.
                std::fclose(file);
                return __real_fopen(path, mode);
            }
            rowBusy.clear(std::memory_order_release);
        }
        performanceDirect.fetch_add(1, std::memory_order_relaxed);
    }
    return __real_fopen(path, mode);
}

namespace
{
// Live objects and runs per size class, for leak hunting and class tuning: a handful of log lines.
void census(unsigned reason)
{
    using OpenMWPS3::Diagnostic::SessionLog;
    char detail[161];
    int used = 0;
    unsigned line = 0;
    std::uint64_t liveBytes = 0, runBytes = 0;
    for (unsigned c = 0; c < Slab::ClassCount; ++c)
    {
        const auto stats = slab.classStats(c);
        if (stats.live || stats.runs)
        {
            const int n = std::snprintf(detail + used, sizeof(detail) - used, "%u:%u/%u,", stats.size, stats.live, stats.runs);
            if (n > 0 && n < static_cast<int>(sizeof(detail)) - used) used += n;
            liveBytes += static_cast<std::uint64_t>(stats.live) * stats.size;
            runBytes += static_cast<std::uint64_t>(stats.runs) * Slab::classInfo(c).spans * Slab::SpanBytes;
        }
        if (used && (used > 160 - 22 || c + 1 == Slab::ClassCount))
        {
            detail[used - 1] = 0;
            SessionLog::event("slab_classes", detail, liveBytes, runBytes, line, reason);
            used = 0;
            liveBytes = runBytes = 0;
            ++line;
        }
    }
}
// The heap's state at a moment that matters, at most once per interval (microseconds) and reason:
// 3 a request failed, 5 the first attempt of a request failed (the kernel is at the ordinary floor).
void snapshot(unsigned reason, std::uint64_t interval)
{
    using OpenMWPS3::Diagnostic::SessionLog;
    static std::atomic<std::uint64_t> next[8] {};
    auto& slot = next[reason & 7];
    const auto time = SessionLog::now();
    auto due = slot.load(std::memory_order_relaxed);
    if (time < due || !slot.compare_exchange_strong(due, time + interval, std::memory_order_relaxed)) return;
    const auto s = slab.stats();
    const struct mallinfo libc = __real_mallinfo();
    SessionLog::event("slab_heap", "backed,live,runs,libc_arena", s.backedBytes, s.liveBytes, s.spanBytes,
        static_cast<std::uint64_t>(libc.arena));
    const auto p = pool.stats();
    SessionLog::event("large_buffers", "live,idle,allocations,reuses", p.live, p.idle, p.allocations, p.reuses);
    census(reason);
    PROFILE_DUMP(reason);
    // After a failed request the game may not get any further: these lines do not wait for the thread.
    if (reason == 3 || reason == 5) DeferredLog::flush(DeferredLog::Session, DeferredLog::CallerPatience);
}
// v4.72: live kernel objects of the process by type (sys_process_get_number_of_object, syscall 12).
// 0xffffffff: the kernel did not answer for that type.
std::uint64_t kernelObjects(std::uint32_t type)
{
    std::uint32_t count = 0;
    lv2syscall2(12, type, reinterpret_cast<std::uint64_t>(&count));
    return static_cast<std::int32_t>(p1) == 0 ? count : 0xffffffffULL;
}
void kernelCensus()
{
    using OpenMWPS3::Diagnostic::SessionLog;
    SessionLog::event("kernel_objects", "semaphores,memory,mutexes,conds", kernelObjects(0x96), kernelObjects(0x08),
        kernelObjects(0x85), kernelObjects(0x86));
    SessionLog::event("kernel_objects_lw", "lwmutexes,lwconds,event_queues,files", kernelObjects(0x95),
        kernelObjects(0x97), kernelObjects(0x8d), kernelObjects(0x73));
    SessionLog::event("mutex_semaphores", "lazy_inits,created,create_failures,polls",
        lazyMutexes.load(std::memory_order_relaxed), mutexSemaphores.load(std::memory_order_relaxed),
        mutexSemaphoreFailures.load(std::memory_order_relaxed), mutexPolls.load(std::memory_order_relaxed));
}
// Frame-start bookkeeping (main thread, every 64th frame).
void report()
{
    using OpenMWPS3::Diagnostic::SessionLog;
    static std::size_t lastFaults = 0, lastLive = 0, highest = 0;
    static unsigned calls = 0;
    const auto s = slab.stats();
    // Every log line is a synchronous write of 3-5 ms on the console: every eighth call (about 17 s at
    // 30 frames a second) is enough here, since each line already carries the heap's backed and live bytes.
    if (calls % 8 == 4)
    {
        const struct mallinfo libc = __real_mallinfo();
        SessionLog::event("slab_heap", "backed,live,runs,libc_arena", s.backedBytes, s.liveBytes, s.spanBytes,
            static_cast<std::uint64_t>(libc.arena));
        kernelCensus();
    }
    const std::size_t faults = s.invalidFrees + s.damagedLinks + s.decommitFailures
        + mapperFailures.load(std::memory_order_relaxed);
    if (faults != lastFaults)
    {
        lastFaults = faults;
        SessionLog::event("slab_fault", "invalid_frees,damaged_links,decommit_failures,mapper_failures", s.invalidFrees,
            s.damagedLinks, s.decommitFailures, mapperFailures.load(std::memory_order_relaxed));
    }
    // v4.72: a chunk the kernel refused, with its error and the kernel objects at that moment (at most every 30 s).
    static std::uint32_t lastCommitFailures = 0;
    static std::uint64_t lastCommitReport = 0;
    const std::uint32_t refusedChunks = commitFailures.load(std::memory_order_relaxed);
    if (refusedChunks != lastCommitFailures)
    {
        const std::uint64_t now = sysGetSystemTime();
        if (!lastCommitFailures || now - lastCommitReport >= 30000000)
        {
            std::size_t available = 0;
            Pages::available(available);
            SessionLog::event("slab_commit_failed", "error,available,failures,backed_chunks",
                static_cast<std::uint32_t>(lastCommitError.load(std::memory_order_relaxed)), available, refusedChunks,
                s.backedBytes / Slab::ChunkBytes);
            kernelCensus();
            lastCommitFailures = refusedChunks;
            lastCommitReport = now;
        }
    }
    Cold::report(calls);
    UnwindStore::report(calls);
    // Every few minutes, and right after a large release (return to the title, a load's cleanup).
    const bool dropped = lastLive > s.liveBytes && lastLive - s.liveBytes >= 12U * 1024 * 1024;
    lastLive = s.liveBytes;
    // ... and at each new high-water mark of the memory the heap holds (d=4).
    const bool grown = s.backedBytes >= highest + 8U * 1024 * 1024;
    if (grown) highest = s.backedBytes;
    if (++calls % 128 == 48 || dropped || grown)
    {
        SessionLog::event("slab_counters", "commits,decommits,refusals,borrowed", s.commits, s.decommits, s.refusals, s.borrowed);
        SessionLog::event("slab_fallbacks", "libc_requests,libc_bytes,last_resorts,mutex_attributes",
            libcFallbacks.load(std::memory_order_relaxed), libcFallbackBytes.load(std::memory_order_relaxed),
            lastResorts.load(std::memory_order_relaxed), mutexAttributesReturned.load(std::memory_order_relaxed));
        census(dropped ? 2 : grown ? 4 : 1);   // d=2: right after a large release, d=1: periodic
        SessionLog::event("log_writer", "session_deferred,hardware_deferred,writes,direct",
            DeferredLog::deferred[DeferredLog::Session].load(std::memory_order_relaxed),
            DeferredLog::deferred[DeferredLog::Hardware].load(std::memory_order_relaxed),
            DeferredLog::writes.load(std::memory_order_relaxed), DeferredLog::direct.load(std::memory_order_relaxed));
        SessionLog::event("log_rows", "performance_deferred,performance_direct,write_failures,rsx_releases_ignored",
            DeferredLog::deferred[DeferredLog::Performance].load(std::memory_order_relaxed),
            DeferredLog::performanceDirect.load(std::memory_order_relaxed),
            DeferredLog::failures.load(std::memory_order_relaxed), rsxReleasesIgnored.load(std::memory_order_relaxed));
        SessionLog::event("log_files", "claude_deferred,claude_direct,claude_overflow,claude_failures",
            DeferredLog::deferred[DeferredLog::Claude].load(std::memory_order_relaxed),
            DeferredLog::claudeDirect.load(std::memory_order_relaxed),
            DeferredLog::claudeOverflow.load(std::memory_order_relaxed),
            DeferredLog::claudeFailures.load(std::memory_order_relaxed));
#ifdef CLAUDE_REFID_CHECK
        SessionLog::event("refid_check", "checks,mismatches,same,unused", ClaudeRefId::checks.load(std::memory_order_relaxed),
            ClaudeRefId::mismatches.load(std::memory_order_relaxed), ClaudeRefId::same.load(std::memory_order_relaxed), 0);
#endif
        SessionLog::event("interp_cache", "state,fast_runs,walks,fallbacks",
            ClaudeInterp::state.load(std::memory_order_relaxed), ClaudeInterp::fastRuns.load(std::memory_order_relaxed),
            ClaudeInterp::walks.load(std::memory_order_relaxed), ClaudeInterp::fallbacks.load(std::memory_order_relaxed));
#ifdef CLAUDE_INTERP_CHECK
        SessionLog::event("interp_check", "checks,mismatches,hits,unused", ClaudeInterp::checks.load(std::memory_order_relaxed),
            ClaudeInterp::mismatches.load(std::memory_order_relaxed), ClaudeInterp::hits.load(std::memory_order_relaxed), 0);
#endif
    }
#ifdef OPENMW_PS3_ALLOC_PROFILE
    if (Profile::pending.load(std::memory_order_relaxed) >= 2U * 1024 * 1024) PROFILE_DUMP(1);
    if (calls % 64 == 40 && !Profile::dumping.test_and_set(std::memory_order_acquire))
    {
        Profile::owners(1);
        Profile::tinyOwners(dropped ? 2 : 1, 0, "small_owners", "small_owner", 160);
        // The 16-byte class on its own: its count is the one that keeps growing between two visits of the title.
        Profile::dumping.clear(std::memory_order_release);
    }
#endif
}
}

// PS3 cell parking scan (MWWorld::CellStore); runs at this frame-start safe point.
extern "C" void openmwPs3ParkInactiveCells() noexcept __attribute__((weak));
namespace ClaudeSpuService { void tick(); }
extern "C" void openmwPs3LargeBufferMaintenance()
{
    if (openmwPs3ParkInactiveCells)
        openmwPs3ParkInactiveCells();
    ClaudeSpuService::tick();
    std::size_t available = 0;
    if (!Pages::available(available) || available < pool.Reserve + 2U * 1024 * 1024)
    {
        pool.drain();
        slab.trim();
    }
    else
        slab.tick(3);
    const auto s = pool.stats();
    OpenMWPS3::Diagnostic::SessionLog::sample("large_buffers", "live,idle,allocations,reuses", s.live, s.idle, s.allocations, s.reuses);
    report();
}

#ifdef OPENMW_PS3_ALLOC_PROFILE
// Claude v5.36, measuring builds only: core.ps3Mark(text). Totals, size classes and holders at this moment, on the
// caller's thread (the main thread's own periodic dumps stay away meanwhile).
extern "C" void openmwPs3MemoryMark(const char* text)
{
    using OpenMWPS3::Diagnostic::SessionLog;
    while (Profile::dumping.test_and_set(std::memory_order_acquire)) sysUsleep(500);
    const auto s = slab.stats();
    const auto p = pool.stats();
    const struct mallinfo libc = __real_mallinfo();
    std::size_t available = 0;
    Pages::available(available);
    char name[64];
    std::snprintf(name, sizeof(name), "%s", text ? text : "");
    // a: kernel free, b: arena, c: live objects, d: page buffers (live and idle)
    SessionLog::event("memory_mark", name, available, s.backedBytes, s.liveBytes, p.live + p.idle);
    SessionLog::event("memory_mark_more", name, s.spanBytes, static_cast<std::uint64_t>(libc.arena),
        static_cast<std::uint64_t>(libc.uordblks), p.live);
    census(6);
    Profile::owners(6);
    Profile::tinyOwners(6, 0, "small_owners", "small_owner", 400);
    SessionLog::event("memory_mark_end", name, 0, 0, 0, 0);
    Profile::dumping.clear(std::memory_order_release);
}
#endif

#ifdef OPENMW_PS3_ALLOC_PROFILE
// The operator new wrappers pass CALLER on: their caller is the site that matters.
#undef CALLER
#define CALLER Profile::site(__builtin_extract_return_addr(__builtin_return_address(0)), bytes)
#endif
#include "RecordAllocationWrappers.inc"
#undef CALLER

extern "C" void openmwPs3EnterCriticalBuffers()
{ criticalDepth.fetch_add(1, std::memory_order_relaxed); }
extern "C" void openmwPs3LeaveCriticalBuffers()
{ criticalDepth.fetch_sub(1, std::memory_order_relaxed); }
extern "C" void openmwPs3DrainIdleBuffers()
{
    pool.drain();
    slab.trim();
}
extern "C" void openmwPs3PrimeExceptions()
{
    // v5.04: with the unwind store the tables come from USRDIR/eh-tables.bin (read now, into video memory) and the
    // throw below proves the lookup. Without it (toolchain linker script): libgcc sorts this executable's unwind
    // table on the first exception; do that while pages are available, before an allocation failure needs it.
    UnwindStore::start();
    try { throw 1458; } catch (int) {}
    // Room in libc's heap for newlib's own requests, before the game takes the memory.
    __real_free(__real_malloc(384U * 1024));
    OpenMWPS3::Diagnostic::SessionLog::event("exception_tables_ready");
}

// librsx's rsxFinish, which the world renderer calls to let the graphics processor catch up (before it
// frees graphics memory, when its shader slots are full, every so many shadow casters), queues a
// reference command and then polls the reference register every 30 us: no bound, no trace. A 120-minute
// emulator soak (2026-12-06, mem-v456-f-long) stopped in that loop for good 40 minutes in, on the frame
// after the inventory opened; the same code is in v4.55. This replacement (linked with --wrap) waits the
// same way and adds what was missing:
// - if the processor has consumed every queued command and the reference is still not there, the command
//   was lost: it is queued again (about eight times a second);
// - a wait of two seconds is logged with the registers, so that the next log says which case it was;
// - after ten seconds the wait is given up. The caller then goes on as if the processor had caught up,
//   which can cost a wrong picture for a frame; the alternative was a console that has to be switched off.
extern "C" void __wrap_rsxFinish(gcmContextData* context, u32 reference)
{
    using OpenMWPS3::Diagnostic::SessionLog;
    rsxSetReferenceCommand(context, reference);
    rsxFlushBuffer(context);
    const gcmControlRegister* const control = gcmGetControlRegister();
    std::uint32_t polls = 0, requeued = 0;
    bool logged = false;
    while (control->ref != reference)
    {
        sysUsleep(30);
        if (++polls % 4096 != 0) continue;   // about every 125 ms
        const std::uint32_t put = control->put, get = control->get;
        if (get == put && control->ref != reference && requeued < 64)
        {
            rsxSetReferenceCommand(context, reference);
            rsxFlushBuffer(context);
            ++requeued;
        }
        if (!logged && polls >= 16U * 4096)
        {
            logged = true;
            SessionLog::event("rsx_finish_stall", "reference,put,get,requeued", reference, put, get, requeued);
        }
        if (polls >= 80U * 4096)
        {
            SessionLog::event("rsx_finish_abandoned", "reference,put,get,observed", reference, control->put,
                control->get, control->ref);
            return;
        }
    }
    if (logged) SessionLog::event("rsx_finish_resumed", "reference,polls,requeued", reference, polls, requeued);
}

// Claude v4.73 (build-q): real-time requests (OpenAL Soft's mixer thread) -> an LV2 priority above the main thread.
namespace
{
constexpr int MixerPriority = 950; // main thread 1000, std::thread and pthreads 1001, weather sound I/O 990
constexpr int SchedOther = 0;      // pthreads-embedded sched.h: SCHED_OTHER 0, SCHED_FIFO 1, SCHED_RR 2
}
extern "C" int __real_pthread_setschedparam(PteThread thread, int policy, const void* parameters);
extern "C" int __wrap_pthread_setschedparam(PteThread thread, int policy, const void* parameters)
{
    sysFSStat marker {};
    if (policy == SchedOther
        || sysLv2FsStat("/dev_hdd0/game/OMWP00010/USRDIR/config/no-mixer-priority", &marker) == 0)
        return __real_pthread_setschedparam(thread, policy, parameters);
    // OpenAL passes pthread_self(); the LV2 thread is the caller.
    sys_ppu_thread_t self = 0;
    s32 result = sysThreadGetId(&self);
    if (result == 0) result = sysThreadSetPriority(self, MixerPriority);
    OpenMWPS3::Diagnostic::SessionLog::event("audio_mixer_priority", "thread,priority,result,policy", self, MixerPriority,
        static_cast<std::uint32_t>(result), static_cast<std::uint32_t>(policy));
    return result == 0 ? 0 : EPERM;
}

// Claude 2026-12-09 (v4.78, build-r): a deeper, hardware-paced audio port for OpenAL.
// User report: thunderstorm sounds skip and jump outdoors while scenery loads. The Weather Sounds+ chunk reader
// (2 s margin since v4.73) never ran dry on the console (weather_sound_io gaps=0 in every pulled session) and the
// OpenAL stream queues never underran (openmw-claude-music.txt underruns=0). What is left is the audio port: OpenAL's
// PS3 backend opens 8 blocks of 256 frames (43 ms) and writes one block per port event into a block number it
// counts itself. When the mixer is late by more than ~37 ms the port plays the old blocks again (a stutter), and a
// lost event leaves the counted block out of step with the block being played until the port is closed.
// Here (only for the port that alcOpenDevice opens; voice output and the microphone keep theirs):
// - the port gets 32 blocks (170 ms; 16 if refused); the backend is still shown 8 so its own checks pass;
// - every mixer pass reads the port's read index and keeps `lead` blocks (start 12 = 64 ms) written ahead of the
//   block being played, so a late pass catches up by writing the blocks the port is about to reach;
// - blocks the port has finished are cleared, so a stall longer than the lead plays silence, not old audio;
// - each stall that still reaches the port raises the lead by 4 blocks (21 ms), up to 24 blocks (128 ms).
// Session log: audio_ring open (blocks, lead), audio_ring_stall (stalls, late blocks, lead) at most once a
// minute. USRDIR/config/no-audio-ring (any content) keeps the stock 8-block port.
// Link flags: --wrap alcOpenDevice, audioPortOpen, audioGetPortConfig, audioPortClose and
// _ZN10DeviceBase13renderSamplesEPvjm (DeviceBase::renderSamples(void*, unsigned, size_t)).
namespace
{
constexpr std::uint64_t RingTicksPerBlock = 425600; // timebase 79.8 MHz x 256 frames / 48 kHz
constexpr unsigned RingFirstLead = 12;
constexpr unsigned RingLeadStep = 4;
constexpr std::size_t RingBlockFloats = 2 * AUDIO_BLOCK_SAMPLES; // stereo float

struct AudioRing
{
    volatile bool opening = false; // inside alcOpenDevice (main thread)
    bool pending = false;          // a deep port is open; its configuration is not read yet
    volatile bool active = false;  // the mixer writes the deep port by read index
    bool counted = false;          // the read index looked wrong: write in turn over every block
    u32 port = 0;
    unsigned blocks = 0;
    unsigned lead = RingFirstLead;
    unsigned maxLead = 0;
    float* data = nullptr;
    volatile std::uint64_t* readIndex = nullptr;
    bool started = false;
    std::uint64_t hw = 0;   // absolute number of the block being played
    std::uint64_t next = 0; // absolute number of the next block to write
    std::uint64_t lastRead = 0;
    std::uint64_t lastTicks = 0;
    std::uint64_t windowStart = 0;
    unsigned stalls = 0, windowStalls = 0, windowLate = 0;
};
AudioRing sAudioRing;

inline std::uint64_t ringTicks()
{
    std::uint64_t ticks;
    __asm__ volatile("mftb %0" : "=r"(ticks));
    return ticks;
}

bool ringDisabled()
{
    sysFSStat marker {};
    return sysLv2FsStat("/dev_hdd0/game/OMWP00010/USRDIR/config/no-audio-ring", &marker) == 0;
}
}

extern "C" void* __real_alcOpenDevice(const char* name);
extern "C" void* __wrap_alcOpenDevice(const char* name)
{
    sAudioRing.opening = true;
    void* const device = __real_alcOpenDevice(name);
    sAudioRing.opening = false;
    return device;
}

extern "C" s32 __real_audioPortOpen(audioPortParam* param, u32* port);
extern "C" s32 __wrap_audioPortOpen(audioPortParam* param, u32* port)
{
    if (!sAudioRing.opening || param == nullptr || port == nullptr || param->numBlocks != AUDIO_BLOCK_8
        || ringDisabled())
        return __real_audioPortOpen(param, port);
    for (const u64 blocks : { static_cast<u64>(AUDIO_BLOCK_32), static_cast<u64>(AUDIO_BLOCK_16) })
    {
        audioPortParam deeper = *param;
        deeper.numBlocks = blocks;
        const s32 result = __real_audioPortOpen(&deeper, port);
        if (result == 0)
        {
            sAudioRing.active = false;
            sAudioRing.pending = true;
            sAudioRing.port = *port;
            sAudioRing.blocks = static_cast<unsigned>(blocks);
            return 0;
        }
        OpenMWPS3::Diagnostic::SessionLog::event("audio_ring_refused", "blocks,result", blocks,
            static_cast<std::uint32_t>(result));
    }
    return __real_audioPortOpen(param, port);
}

extern "C" s32 __real_audioGetPortConfig(u32 port, audioPortConfig* config);
extern "C" s32 __wrap_audioGetPortConfig(u32 port, audioPortConfig* config)
{
    const s32 result = __real_audioGetPortConfig(port, config);
    AudioRing& r = sAudioRing;
    if (result != 0 || config == nullptr || !r.pending || port != r.port)
        return result;
    r.pending = false;
    if (config->numBlocks != r.blocks || config->channelCount != AUDIO_PORT_2CH || config->audioDataStart == 0)
    {
        OpenMWPS3::Diagnostic::SessionLog::event("audio_ring_config", "blocks,channels,start", config->numBlocks,
            config->channelCount, config->audioDataStart);
        return result; // the backend refuses anything but 8 stereo blocks, as before
    }
    r.data = reinterpret_cast<float*>(static_cast<std::uintptr_t>(config->audioDataStart));
    r.readIndex = config->readIndex != 0
        ? reinterpret_cast<volatile std::uint64_t*>(static_cast<std::uintptr_t>(config->readIndex)) : nullptr;
    std::memset(r.data, 0, r.blocks * RingBlockFloats * sizeof(float));
    r.maxLead = r.blocks >= 32 ? 24 : r.blocks - 2;
    r.lead = std::min(RingFirstLead, r.maxLead);
    r.counted = r.readIndex == nullptr;
    r.started = false;
    r.stalls = r.windowStalls = r.windowLate = 0;
    config->numBlocks = AUDIO_BLOCK_8; // what the backend checks; the mixer pass below uses every block
    OpenMWPS3::Diagnostic::SessionLog::event("audio_peak_control", "stereo_port", 1);
    r.active = true;
    OpenMWPS3::Diagnostic::SessionLog::event("audio_ring", "blocks,lead,read_index,port", r.blocks, r.lead,
        config->readIndex, port);
    return result;
}

extern "C" s32 __real_audioPortClose(u32 port);
extern "C" s32 __wrap_audioPortClose(u32 port)
{
    if (port == sAudioRing.port && (sAudioRing.active || sAudioRing.pending))
    {
        sAudioRing.active = false;
        sAudioRing.pending = false;
    }
    return __real_audioPortClose(port);
}

extern "C" void __real__ZN10DeviceBase13renderSamplesEPvjm(void* device, void* out, unsigned frames,
    unsigned long step);
#include "/mnt/h/OpenMW PS3/openmw-ps3/platform/ps3/audio/StereoPeak.hpp"
static void renderStereoPort(void* device, void* out, unsigned frames, unsigned long step)
{
    __real__ZN10DeviceBase13renderSamplesEPvjm(device, out, frames, step);
    if (step == 2 && frames == AUDIO_BLOCK_SAMPLES && out != nullptr)
        OpenMWPS3::Audio::limitStereoPeaks(static_cast<float*>(out), frames);
}

extern "C" void __wrap__ZN10DeviceBase13renderSamplesEPvjm(void* device, void* out, unsigned frames,
    unsigned long step)
{
    AudioRing& r = sAudioRing;
    float* const target = static_cast<float*>(out);
    if (!r.active || frames != AUDIO_BLOCK_SAMPLES || step != 2 || target < r.data
        || target >= r.data + AUDIO_BLOCK_8 * RingBlockFloats)
    {
        renderStereoPort(device, out, frames, step);
        return;
    }
    const std::uint64_t now = ringTicks();
    const std::uint64_t index = r.counted ? 0 : *r.readIndex;
    if (!r.counted && index >= r.blocks)
    {
        // Not a block number: write the blocks in turn instead (the backend's own way, over the deep ring).
        r.counted = true;
        OpenMWPS3::Diagnostic::SessionLog::event("audio_ring_counted", "read_index,blocks", index, r.blocks);
    }
    if (r.counted)
    {
        renderStereoPort(device, r.data + (r.next % r.blocks) * RingBlockFloats, frames,
            step);
        ++r.next;
        return;
    }
    if (!r.started)
    {
        r.started = true;
        r.hw = index;
        r.next = index + 1;
        r.lastRead = index;
        r.lastTicks = r.windowStart = now;
    }
    else
    {
        std::uint64_t advance = (index + r.blocks - r.lastRead) % r.blocks;
        // A stall longer than the whole ring leaves the read index where it was: the time base shows the laps.
        const std::uint64_t elapsed = (now - r.lastTicks + RingTicksPerBlock / 2) / RingTicksPerBlock;
        if (elapsed > advance + r.blocks / 2)
            advance += (elapsed - advance + r.blocks / 2) / r.blocks * r.blocks;
        // Clear what the port has played: a later stall then plays silence instead of these blocks again.
        const std::uint64_t played = std::min<std::uint64_t>(advance, r.blocks);
        for (std::uint64_t i = 0; i < played; ++i)
            std::memset(r.data + ((r.hw + i) % r.blocks) * RingBlockFloats, 0, RingBlockFloats * sizeof(float));
        if (advance > 1 && advance > r.windowLate)
            r.windowLate = static_cast<unsigned>(std::min<std::uint64_t>(advance, 0xffffffffu));
        r.hw += advance;
        r.lastRead = index;
        r.lastTicks = now;
        if (r.next <= r.hw)
        {
            // The port reached blocks the mixer had not written: heard as a gap. Keep more written ahead.
            ++r.stalls;
            ++r.windowStalls;
            r.next = r.hw + 1;
            if (r.lead + RingLeadStep <= r.maxLead)
                r.lead += RingLeadStep;
        }
    }
    while (r.next <= r.hw + r.lead)
    {
        renderStereoPort(device, r.data + (r.next % r.blocks) * RingBlockFloats, frames,
            step);
        ++r.next;
    }
    // At most one line a minute, and only after a late pass (more than 4 blocks, 21 ms) or a stall.
    if (now - r.windowStart >= 60ULL * 79800000ULL)
    {
        if (r.windowStalls != 0 || r.windowLate > 4)
            OpenMWPS3::Diagnostic::SessionLog::event("audio_ring_stall", "stalls,late_blocks,lead,total",
                r.windowStalls, r.windowLate, r.lead, r.stalls);
        r.windowStart = now;
        r.windowStalls = r.windowLate = 0;
    }
}

// Claude 2026-12-09 (v4.78, build-s): the RSX local-memory heap with its bookkeeping in main memory.
// Console freeze 20261209-194355Z (inventory open, 3D): the render trace stopped the main thread inside
// uploadWrittenGeometry with the GPU idle (FIFO PUT = GET), no rsxFinish and no RSX wait over 2 s. Besides copying,
// that function allocates and frees RSX memory (rsxMemalign / rsxFree). PSL1GHT's RSX heap (librsx mm.c -> librt
// heap.c, an RTEMS heap) keeps its block headers and its free-list links inside RSX local memory, next to the blocks
// it hands out, and walks that list under a spinlock. One write past the end of a render target or a vertex block
// (GPU or CPU), or one stale free, turns that list into a loop and the next allocation spins for ever. The console
// freezes so far (v4.61, v4.76, this one) all came after an offscreen capture (local map, inventory doll).
// Here rsxMemalign / rsxMalloc / rsxFree hand out the same memory (gcmGetConfiguration: localAddress, localSize less
// the 4 KiB librsx keeps free; the first 4 KiB stay unused so no block sits at offset 0) but every record lives in
// main memory: free ranges sorted by address (first fit, merged on free) and a hash of live blocks. Nothing written
// to RSX memory can corrupt them, and a free of an address that is not a live block is refused and logged.
// Each block gets 16 bytes of slack with a canary in its first 8 bytes; a canary found changed (checked when the
// block is freed, and 256 live blocks every 2 s) is logged once per block as rsx_heap_overrun with the block's
// size and the code address that allocated it (map with the EBOOT's symbols), which names the writer to fix.
// Session log: rsx_heap (base, size, guarded) once, rsx_heap_fail (size, alignment, largest free, live) for the
// first 16 failed requests, rsx_heap_bad_free, rsx_heap_overrun (offset, size, caller, found; 16 at most),
// rsx_heap_stats (used, live, ranges, largest) every 5 minutes. USRDIR/config/no-rsx-heap-guard keeps librsx's heap.
// Link flags: --wrap rsxMemalign, rsxMalloc, rsxFree.
namespace RsxHeapGuard
{
constexpr std::uint32_t Granule = 16;
constexpr std::uint32_t Reserved = 4096;
constexpr unsigned FirstLiveBits = 13;                // 8192 records to start with (96 KiB); doubles when 3/4 full
constexpr unsigned FreeCapacity = 4096;               // free ranges (32 KiB)
constexpr std::uint32_t Empty = 0xffffffffU;
constexpr std::uint64_t Canary = 0x5afe5afec0dec0deULL;

struct Range { std::uint32_t begin, size; };
struct Live { std::uint32_t begin, size, caller; };   // size includes the 16 bytes of slack

Live firstLive[1U << FirstLiveBits];

struct Heap
{
    int state = 0;            // 0 unknown, 1 guarded, 2 librsx (marker or no configuration)
    std::uintptr_t base = 0;
    std::uint32_t size = 0;
    Range ranges[FreeCapacity];
    unsigned rangeCount = 0;
    Live* live = firstLive;
    unsigned liveBits = FirstLiveBits;
    unsigned liveCount = 0;
    std::uint64_t usedBytes = 0;
    unsigned failures = 0, badFrees = 0, overruns = 0, lostRanges = 0, sweepSlot = 0;
    std::uint64_t statsTicks = 0, sweepTicks = 0;
};
Heap heap;
std::atomic_flag lock = ATOMIC_FLAG_INIT;

struct Hold
{
    Hold()
    {
        for (unsigned spins = 0; lock.test_and_set(std::memory_order_acquire); ++spins)
            if (spins > 64) sysThreadYield();
    }
    ~Hold() { lock.clear(std::memory_order_release); }
};

inline unsigned capacity() { return 1U << heap.liveBits; }
inline unsigned mask() { return capacity() - 1; }
inline unsigned slotOf(std::uint32_t begin) { return ((begin / Granule) * 2654435761U) >> (32 - heap.liveBits); }

inline unsigned findLive(std::uint32_t begin)
{
    for (unsigned i = slotOf(begin); heap.live[i].begin != Empty; i = (i + 1) & mask())
        if (heap.live[i].begin == begin) return i;
    return Empty;
}

inline void placeLive(Live entry)
{
    unsigned i = slotOf(entry.begin);
    while (heap.live[i].begin != Empty) i = (i + 1) & mask();
    heap.live[i] = entry;
}

// Twice the records, from the main heap; the first table is static. False leaves the table as it was.
bool growLive()
{
    const unsigned bits = heap.liveBits + 1;
    Live* const table = static_cast<Live*>(std::malloc((std::size_t(1) << bits) * sizeof(Live)));
    if (!table) return false;
    for (unsigned i = 0; i < (1U << bits); ++i) table[i].begin = Empty;
    Live* const old = heap.live;
    const unsigned oldCapacity = capacity();
    heap.live = table;
    heap.liveBits = bits;
    for (unsigned i = 0; i < oldCapacity; ++i)
        if (old[i].begin != Empty) placeLive(old[i]);
    if (old != firstLive) std::free(old);
    OpenMWPS3::Diagnostic::SessionLog::event("rsx_heap_grow", "records,live", capacity(), heap.liveCount);
    return true;
}

// Linear probing with backward-shift deletion: no tombstones.
inline void removeLive(unsigned hole)
{
    heap.live[hole].begin = Empty;
    --heap.liveCount;
    for (unsigned i = (hole + 1) & mask(); heap.live[i].begin != Empty; i = (i + 1) & mask())
    {
        const unsigned home = slotOf(heap.live[i].begin);
        // Entry i may move into the hole unless its home slot lies in (hole, i], cyclically.
        const bool stays = hole <= i ? (home > hole && home <= i) : (home > hole || home <= i);
        if (!stays)
        {
            heap.live[hole] = heap.live[i];
            heap.live[i].begin = Empty;
            hole = i;
        }
    }
}

inline void insertRange(unsigned at, Range range)
{
    std::memmove(&heap.ranges[at + 1], &heap.ranges[at], (heap.rangeCount - at) * sizeof(Range));
    heap.ranges[at] = range;
    ++heap.rangeCount;
}

inline void eraseRange(unsigned at)
{
    std::memmove(&heap.ranges[at], &heap.ranges[at + 1], (heap.rangeCount - at - 1) * sizeof(Range));
    --heap.rangeCount;
}

std::uint32_t largestFree()
{
    std::uint32_t largest = 0;
    for (unsigned i = 0; i < heap.rangeCount; ++i) largest = std::max(largest, heap.ranges[i].size);
    return largest;
}

inline volatile std::uint64_t* canaryOf(const Live& block)
{
    return reinterpret_cast<volatile std::uint64_t*>(heap.base + block.begin + block.size - Granule);
}

// True when the block's canary is intact; otherwise logs it (16 lines a session) and writes it again.
bool checkCanary(const Live& block)
{
    volatile std::uint64_t* const canary = canaryOf(block);
    const std::uint64_t found = *canary;
    if (found == Canary) return true;
    if (heap.overruns++ < 16)
        OpenMWPS3::Diagnostic::SessionLog::event("rsx_heap_overrun", "offset,size,caller,found", block.begin,
            block.size - Granule, block.caller, found);
    *canary = Canary;
    return false;
}

bool ready()
{
    if (heap.state != 0) return heap.state == 1;
    sysFSStat marker {};
    gcmConfiguration config {};
    gcmGetConfiguration(&config);
    // localAddress is a 32-bit (PRX) pointer: a cast to a 64-bit integer sign-extends it (0xc0000000 becomes
    // 0xffffffffc0000000), which is not the address. Take the low 32 bits, as a pointer conversion would.
    const std::uintptr_t start = reinterpret_cast<std::uintptr_t>(config.localAddress) & 0xffffffffULL;
    if (sysLv2FsStat("/dev_hdd0/game/OMWP00010/USRDIR/config/no-rsx-heap-guard", &marker) == 0 || start == 0
        || config.localSize <= 2 * Reserved + 64 * Granule)
    {
        heap.state = 2;
        OpenMWPS3::Diagnostic::SessionLog::event("rsx_heap", "base,size,guarded", start, config.localSize, 0);
        return false;
    }
    heap.base = (start + Granule - 1) & ~std::uintptr_t(Granule - 1);
    heap.size = static_cast<std::uint32_t>((start + config.localSize - Reserved - heap.base)
        & ~std::uintptr_t(Granule - 1));
    for (auto& entry : firstLive) entry.begin = Empty;
    heap.ranges[0] = { Reserved, heap.size - Reserved };
    heap.rangeCount = 1;
    heap.state = 1;
    heap.statsTicks = heap.sweepTicks = ringTicks();
    OpenMWPS3::Diagnostic::SessionLog::event("rsx_heap", "base,size,guarded", heap.base, heap.size, 1);
    return true;
}

void* allocate(std::uint32_t alignment, std::uint32_t bytes, std::uint32_t caller)
{
    if (alignment < Granule) alignment = Granule;
    if ((alignment & (alignment - 1)) != 0) return nullptr;
    if (bytes > 0xffffffffU - 2 * Granule) return nullptr;
    const std::uint32_t size = ((bytes + Granule - 1) & ~(Granule - 1)) + Granule;
    Hold hold;
    if (heap.liveCount + 1 > capacity() / 4 * 3 && !growLive())
    {
        if (heap.failures++ < 16)
            OpenMWPS3::Diagnostic::SessionLog::event("rsx_heap_fail", "size,alignment,largest,live", bytes,
                alignment, largestFree(), heap.liveCount);
        return nullptr;
    }
    for (unsigned i = 0; i < heap.rangeCount; ++i)
    {
        const Range range = heap.ranges[i];
        const std::uintptr_t aligned = (heap.base + range.begin + alignment - 1) & ~std::uintptr_t(alignment - 1);
        const std::uintptr_t skip = aligned - (heap.base + range.begin);
        if (skip > range.size || range.size - skip < size) continue;
        const std::uint32_t begin = range.begin + static_cast<std::uint32_t>(skip);
        const Range before { range.begin, begin - range.begin };
        const Range after { begin + size, range.begin + range.size - (begin + size) };
        if (before.size && after.size && heap.rangeCount == FreeCapacity) continue; // no record for the split
        if (before.size)
        {
            heap.ranges[i] = before;
            if (after.size) insertRange(i + 1, after);
        }
        else if (after.size)
            heap.ranges[i] = after;
        else
            eraseRange(i);
        const Live block { begin, size, caller };
        placeLive(block);
        ++heap.liveCount;
        heap.usedBytes += size;
        *canaryOf(block) = Canary;
        return reinterpret_cast<void*>(aligned);
    }
    if (heap.failures++ < 16)
        OpenMWPS3::Diagnostic::SessionLog::event("rsx_heap_fail", "size,alignment,largest,live", bytes, alignment,
            largestFree(), heap.liveCount);
    return nullptr;
}

void release(void* pointer)
{
    const std::uintptr_t address = reinterpret_cast<std::uintptr_t>(pointer);
    Hold hold;
    const unsigned slot = address >= heap.base + Reserved && address < heap.base + heap.size
        ? findLive(static_cast<std::uint32_t>(address - heap.base)) : Empty;
    if (slot == Empty)
    {
        if (heap.badFrees++ < 16)
            OpenMWPS3::Diagnostic::SessionLog::event("rsx_heap_bad_free", "address,base,count", address, heap.base,
                heap.badFrees);
        return;
    }
    const Live block = heap.live[slot];
    checkCanary(block);
    removeLive(slot);
    heap.usedBytes -= block.size;
    // The first free range at or after the block.
    unsigned lo = 0, hi = heap.rangeCount;
    while (lo < hi)
    {
        const unsigned mid = (lo + hi) / 2;
        if (heap.ranges[mid].begin < block.begin) lo = mid + 1; else hi = mid;
    }
    const bool joinBefore = lo > 0 && heap.ranges[lo - 1].begin + heap.ranges[lo - 1].size == block.begin;
    const bool joinAfter = lo < heap.rangeCount && block.begin + block.size == heap.ranges[lo].begin;
    if (joinBefore && joinAfter)
    {
        heap.ranges[lo - 1].size += block.size + heap.ranges[lo].size;
        eraseRange(lo);
    }
    else if (joinBefore)
        heap.ranges[lo - 1].size += block.size;
    else if (joinAfter)
    {
        heap.ranges[lo].begin = block.begin;
        heap.ranges[lo].size += block.size;
    }
    else if (heap.rangeCount < FreeCapacity)
        insertRange(lo, { block.begin, block.size });
    else
    {
        // No record left for another free range: the block stays out of use rather than be lost track of.
        heap.usedBytes += block.size;
        if (heap.lostRanges++ < 4)
            OpenMWPS3::Diagnostic::SessionLog::event("rsx_heap_lost", "offset,size,count", block.begin, block.size,
                heap.lostRanges);
    }
}

// Called on allocation: 256 live canaries every 2 s (CPU reads of RSX memory are slow), stats every 5 minutes.
void periodic()
{
    const std::uint64_t now = ringTicks();
    if (now - heap.sweepTicks < 2ULL * 79800000ULL) return;
    Hold hold;
    if (now - heap.sweepTicks < 2ULL * 79800000ULL) return;
    heap.sweepTicks = now;
    for (unsigned n = 0; n < 256 && n < capacity(); ++n)
    {
        heap.sweepSlot = (heap.sweepSlot + 1) & mask();
        if (heap.live[heap.sweepSlot].begin != Empty) checkCanary(heap.live[heap.sweepSlot]);
    }
    if (now - heap.statsTicks < 300ULL * 79800000ULL) return;
    heap.statsTicks = now;
    OpenMWPS3::Diagnostic::SessionLog::event("rsx_heap_stats", "used,live,ranges,largest", heap.usedBytes,
        heap.liveCount, heap.rangeCount, largestFree());
}
}

extern "C" void* __real_rsxMemalign(u32 alignment, u32 size);
extern "C" void* __real_rsxMalloc(u32 size);
extern "C" void __real_rsxFree(void* pointer);

extern "C" void* __wrap_rsxMemalign(u32 alignment, u32 size)
{
    if (!RsxHeapGuard::ready()) return __real_rsxMemalign(alignment, size);
    const auto caller = reinterpret_cast<std::uintptr_t>(__builtin_extract_return_addr(__builtin_return_address(0)));
    void* const pointer = RsxHeapGuard::allocate(alignment, size, static_cast<std::uint32_t>(caller));
    RsxHeapGuard::periodic();
    return pointer;
}

extern "C" void* __wrap_rsxMalloc(u32 size)
{
    if (!RsxHeapGuard::ready()) return __real_rsxMalloc(size);
    const auto caller = reinterpret_cast<std::uintptr_t>(__builtin_extract_return_addr(__builtin_return_address(0)));
    return RsxHeapGuard::allocate(RsxHeapGuard::Granule, size, static_cast<std::uint32_t>(caller));
}

extern "C" void __wrap_rsxFree(void* pointer)
{
    if (pointer == nullptr) return;
    if (!RsxHeapGuard::ready())
    {
        __real_rsxFree(pointer);
        return;
    }
    RsxHeapGuard::release(pointer);
}

// ---- v4.90 cold store (claude/v490/make_alloc_y.py, claude/v490/alloc/ColdStore.hpp) ----------------------------
namespace Cold
{
using OpenMWPS3::Diagnostic::SessionLog;
// Video memory as the cold store sees it: blocks of the guarded RSX heap, tagged through the record's caller field.
struct Video
{
    // Video memory left to the renderer: no cold block is taken below it (console in play: 99-122 MiB free).
    static constexpr std::uint64_t Reserve = 48ULL * 1024 * 1024;
    static void* take(std::size_t bytes, std::uint32_t tag)
    {
        if (RsxHeapGuard::heap.state != 1 || bytes > 0x7fffffffU)
            return nullptr;
        if (RsxHeapGuard::heap.usedBytes + bytes + Reserve > RsxHeapGuard::heap.size)
            return nullptr;
        ++thread.busy;
        void* const block = RsxHeapGuard::allocate(RsxHeapGuard::Granule, static_cast<std::uint32_t>(bytes), tag);
        --thread.busy;
        return block;
    }
    static void give(void* block)
    {
        ++thread.busy;
        RsxHeapGuard::release(block);
        --thread.busy;
    }
    static bool tagged(const void* block, std::uint32_t tag)
    {
        const auto address = reinterpret_cast<std::uintptr_t>(block);
        if (RsxHeapGuard::heap.state != 1)
            return false;
        RsxHeapGuard::Hold hold;
        if (address < RsxHeapGuard::heap.base + RsxHeapGuard::Reserved
            || address >= RsxHeapGuard::heap.base + RsxHeapGuard::heap.size)
            return false;
        const unsigned slot = RsxHeapGuard::findLive(static_cast<std::uint32_t>(address - RsxHeapGuard::heap.base));
        return slot != RsxHeapGuard::Empty && RsxHeapGuard::heap.live[slot].caller == tag;
    }
    static bool contains(const void* pointer) { return inRsxLocal(pointer); }
    static void pause() { sysThreadYield(); }
};
using Store = OpenMWPS3::Memory::ColdStore<Video>;
constinit Store store;
// 0: not decided yet (the RSX heap is not set up yet), 1 on, 2 off (switch file or no guarded RSX heap).
std::atomic<int> state {0};
std::atomic<std::uint32_t> scopes {0};

bool ready() noexcept
{
    const int s = state.load(std::memory_order_relaxed);
    if (s)
        return s == 1;
    if (RsxHeapGuard::heap.state == 0)
        return false;   // ask again later
    sysFSStat marker {};
    const bool off = RsxHeapGuard::heap.state != 1
        || sysLv2FsStat("/dev_hdd0/game/OMWP00010/USRDIR/config/cold-store-off", &marker) == 0;
    int expected = 0;
    if (state.compare_exchange_strong(expected, off ? 2 : 1, std::memory_order_relaxed))
        SessionLog::event("cold_store_ready", "on,reserve,guarded", off ? 0 : 1, Video::Reserve,
            RsxHeapGuard::heap.state == 1 ? 1 : 0);
    return state.load(std::memory_order_relaxed) == 1;
}

void* allocate(std::size_t bytes, std::size_t alignment) noexcept
{
    return store.allocate(thread.mode, bytes, alignment);
}
bool release(void* pointer) noexcept
{
    if (state.load(std::memory_order_relaxed) != 1)
        return false;
    return store.release(pointer);
}
std::size_t usable(const void* pointer) noexcept
{
    if (state.load(std::memory_order_relaxed) != 1)
        return 0;
    return store.usable(pointer);
}

void report(unsigned calls) noexcept
{
    static Store::Stats last {};
    if (calls % 32 != 24 || state.load(std::memory_order_relaxed) != 1)
        return;
    const Store::Stats c = store.stats();
    const bool changed = c.arenaBytes != last.arenaBytes || c.heapBytes != last.heapBytes
        || c.heapTaken != last.heapTaken || c.refusals != last.refusals || c.arenaReleases != last.arenaReleases;
    if (!changed && calls % 128 != 24)
        return;
    last = c;
    SessionLog::event("cold_store", "arena_bytes,heap_bytes,heap_blocks,refusals", c.arenaBytes, c.heapBytes,
        c.heapBlocks, c.refusals);
    SessionLog::event("cold_store_more", "arena_video,arena_objects,arena_releases,heap_taken", c.arenaVideo,
        c.arenaObjects, c.arenaReleases, c.heapTaken);
}
}

// The calling thread's cold scope. mode 1 arena, 2 heap, 0 none. Returns the previous mode, for claudeColdLeave.
// Without the cold store (switch file, no guarded RSX heap) the scope stays closed and allocations are ordinary.
extern "C" unsigned claudeColdEnter(unsigned mode)
{
    const unsigned previous = Cold::thread.mode;
    Cold::thread.mode = (mode == 1 || mode == 2) && Cold::ready() ? mode : 0;
    if (Cold::thread.mode)
        Cold::scopes.fetch_add(1, std::memory_order_relaxed);
    return previous;
}
extern "C" void claudeColdLeave(unsigned previous)
{
    Cold::thread.mode = previous;
}
extern "C" int claudeColdReady()
{
    return Cold::ready() ? 1 : 0;
}
// arena_bytes, arena_video, arena_objects, arena_releases, heap_bytes, heap_blocks, heap_taken, refusals
extern "C" void claudeColdStats(std::uint64_t* out)
{
    const Cold::Store::Stats c = Cold::store.stats();
    const std::uint64_t values[8] = { c.arenaBytes, c.arenaVideo, c.arenaObjects, c.arenaReleases, c.heapBytes,
        c.heapBlocks, c.heapTaken, c.refusals };
    for (unsigned i = 0; i < 8; ++i)
        out[i] = values[i];
}

// v4.90: SDL_SetWindowIcon (link flag --wrap SDL_SetWindowIcon). The PS3 video driver of this SDL has no
// SetWindowIcon, so the call only made SDL keep an ARGB copy of the icon surface (0.31 MiB) until the window is
// destroyed. USRDIR/config/window-icon-keep calls it as before.
extern "C" void __real_SDL_SetWindowIcon(void* window, void* icon);
extern "C" void __wrap_SDL_SetWindowIcon(void* window, void* icon)
{
    sysFSStat marker {};
    const bool keep = sysLv2FsStat("/dev_hdd0/game/OMWP00010/USRDIR/config/window-icon-keep", &marker) == 0;
    OpenMWPS3::Diagnostic::SessionLog::event("window_icon", "kept", keep ? 1 : 0);
    if (keep)
        __real_SDL_SetWindowIcon(window, icon);
}

// v4.94: memcmp, memcpy and memmove by words (claude/v494/alloc/FastCopy.hpp).
extern "C" int __real_memcmp(const void* a, const void* b, std::size_t n);
extern "C" void* __real_memcpy(void* to, const void* from, std::size_t n);
extern "C" void* __real_memmove(void* to, const void* from, std::size_t n);
namespace
{
constinit bool fastCopyOff = false;
}
extern "C" int __wrap_memcmp(const void* a, const void* b, std::size_t n)
{
    if (FastCopy::special(reinterpret_cast<std::uintptr_t>(a)) || FastCopy::special(reinterpret_cast<std::uintptr_t>(b))
        || fastCopyOff)
        return __real_memcmp(a, b, n);
    return FastCopy::compare(static_cast<const FastCopy::Byte*>(a), static_cast<const FastCopy::Byte*>(b), n);
}
extern "C" void* __wrap_memcpy(void* to, const void* from, std::size_t n)
{
    const auto t = reinterpret_cast<std::uintptr_t>(to), f = reinterpret_cast<std::uintptr_t>(from);
    // Aligned copies of 32 bytes and more: newlib's loop is the same and unrolled.
    if ((n >= 32 && ((t | f) & 7U) == 0) || FastCopy::special(t) || FastCopy::special(f) || fastCopyOff)
        return __real_memcpy(to, from, n);
    FastCopy::copy(static_cast<FastCopy::Byte*>(to), static_cast<const FastCopy::Byte*>(from), n);
    return to;
}
extern "C" void* __wrap_memmove(void* to, const void* from, std::size_t n)
{
    const auto t = reinterpret_cast<std::uintptr_t>(to), f = reinterpret_cast<std::uintptr_t>(from);
    // Copies towards higher addresses that overlap go backwards: newlib's.
    if ((t > f && t < f + n) || FastCopy::special(t) || FastCopy::special(f) || fastCopyOff)
        return __real_memmove(to, from, n);
    FastCopy::copy(static_cast<FastCopy::Byte*>(to), static_cast<const FastCopy::Byte*>(from), n);
    return to;
}
namespace
{
namespace DeferredLog
{
// Both routines against newlib's on random data, sizes and alignments.
void fastCopyCheck()
{
    alignas(16) static unsigned char a[1024], b[1024], c[1024];
    std::uint32_t random = 12345;
    const auto next = [&random] { return random = random * 1664525U + 1013904223U, random >> 8; };
    unsigned cases = 0, failures = 0;
    for (unsigned round = 0; round < 60000; ++round)
    {
        const std::size_t n = next() % (round % 4 ? 80U : 700U);
        const unsigned x = next() % 32U, y = next() % 32U;
        for (std::size_t i = 0; i < n; ++i) b[y + i] = a[x + i] = static_cast<unsigned char>(next());
        if (FastCopy::compare(a + x, b + y, n) != 0) ++failures;
        if (n)
        {
            b[y + next() % n] ^= static_cast<unsigned char>(1U << (next() & 7U));
            b[y + next() % n] ^= static_cast<unsigned char>(1U << (next() & 7U));
            const int fast = FastCopy::compare(a + x, b + y, n), slow = __real_memcmp(a + x, b + y, n);
            if ((fast > 0) != (slow > 0) || (fast < 0) != (slow < 0)) ++failures;
        }
        for (std::size_t i = 0; i < n + 48 && i < sizeof(b); ++i) c[i] = b[i] = static_cast<unsigned char>(next());
        FastCopy::copy(b + y, a + x, n);
        for (std::size_t i = 0; i < n; ++i) c[y + i] = a[x + i];
        if (__real_memcmp(b, c, sizeof(b) < n + 48 ? sizeof(b) : n + 48) != 0) ++failures;
        for (std::size_t i = 0; i < n + 48 && i < sizeof(b); ++i) b[i] = c[i];
        const unsigned low = x < y ? x : y, high = x < y ? y : x;
        if (low != high)
        {
            __real_memmove(c + low, c + high, n);
            FastCopy::copy(b + low, b + high, n);
            if (__real_memcmp(b, c, sizeof(b)) != 0) ++failures;
        }
        cases += 4;
    }
    // 640 bytes of floats, four bytes off, as the light tables lie: newlib against this.
    for (unsigned i = 0; i < 1024; ++i) a[i] = b[i] = static_cast<unsigned char>(i);
    const auto time = [] { return static_cast<std::uint64_t>(sysGetSystemTime()); };
    const std::uint64_t begin = time();
    int sum = 0;
    for (unsigned i = 0; i < 2000; ++i) sum += __real_memcmp(a + 4, b + 4, 640 - (i & 3U));
    const std::uint64_t middle = time();
    for (unsigned i = 0; i < 2000; ++i) sum += FastCopy::compare(a + 4, b + 4, 640 - (i & 3U));
    const std::uint64_t end = time();
    SessionLog::event("fast_copy_check", "cases,failures,newlib_us,fast_us", cases, failures + (sum != 0), middle - begin,
        end - middle);
}
void fastCopyStart()
{
    sysFSStat marker {};
    fastCopyOff = sysLv2FsStat("/dev_hdd0/game/OMWP00010/USRDIR/config/fast-copy-off", &marker) == 0;
    if (sysLv2FsStat("/dev_hdd0/game/OMWP00010/USRDIR/config/fast-copy-check", &marker) == 0) fastCopyCheck();
}
}
}

#include "/mnt/h/OpenMW PS3/claude/v486/spu/ClaudeSpuService.hpp"

// ---- v5.04 unwind store (claude/v504/eh, claude/v504/build_alloc.py) -------------------------------------------
// Linked with --wrap _Unwind_Find_FDE, __register_frame_info, __deregister_frame_info. With claude/v504/eh/lv2-eh.ld
// the link defines __claude_eh_start/__claude_eh_end around the unwind tables and the release cuts them out of the
// text segment; the game reads them from USRDIR/eh-tables.bin. With the toolchain's lv2.ld both symbols are absent
// (weak: 0) and every call goes to libgcc as before. USRDIR/config/eh-video-off keeps the tables in kernel pages
// (main memory) instead of video memory (diagnostic).
extern "C" char __claude_eh_start[] __attribute__((weak));
extern "C" char __claude_eh_end[] __attribute__((weak));
namespace UnwindStore
{
using OpenMWPS3::Diagnostic::SessionLog;
constexpr std::uint32_t VideoTag = 0xC1EAB1E5U;
s32 fd = -1;
int videoSwitch = 0;   // 0 not looked yet, 1 video memory allowed, 2 eh-video-off
struct Env
{
    static std::uintptr_t removedStart() { return reinterpret_cast<std::uintptr_t>(__claude_eh_start); }
    static std::uintptr_t removedEnd() { return reinterpret_cast<std::uintptr_t>(__claude_eh_end); }
    static bool open()
    {
        s32 handle = -1;
        if (sysLv2FsOpen("/dev_hdd0/game/OMWP00010/USRDIR/eh-tables.bin", SYS_O_RDONLY, &handle, 0, nullptr, 0) != 0)
            return false;
        fd = handle;
        return true;
    }
    static bool read(std::uint64_t offset, void* buffer, std::size_t bytes)
    {
        u64 position = 0;
        if (sysLv2FsLSeek64(fd, static_cast<s64>(offset), 0, &position) != 0 || position != offset)
            return false;
        auto* at = static_cast<char*>(buffer);
        while (bytes)
        {
            u64 got = 0;
            if (sysLv2FsRead(fd, at, bytes, &got) != 0 || got == 0 || got > bytes)
                return false;
            at += got;
            bytes -= got;
        }
        return true;
    }
    static void close()
    {
        if (fd >= 0)
            sysLv2FsClose(fd);
        fd = -1;
    }
    static bool videoReady()
    {
        if (RsxHeapGuard::heap.state != 1)
            return false;
        if (videoSwitch == 0)
        {
            sysFSStat marker {};
            videoSwitch = sysLv2FsStat("/dev_hdd0/game/OMWP00010/USRDIR/config/eh-video-off", &marker) == 0 ? 2 : 1;
        }
        return videoSwitch == 1;
    }
    static void* takeVideo(std::size_t bytes) { return Cold::Video::take(bytes, VideoTag); }
    static void* takePages(std::size_t bytes) { return Pages::allocate(bytes); }
    static void givePages(void* pointer, std::size_t) { Pages::release(pointer); }
    // Video memory: naturally aligned doubleword loads and stores only.
    static void fromVideo(void* dst, const void* src, std::size_t bytes)
    {
        auto* d = static_cast<std::uint64_t*>(dst);
        auto* s = static_cast<const volatile std::uint64_t*>(src);
        for (std::size_t i = 0; i < bytes / 8; ++i)
            d[i] = s[i];
    }
    static void toVideo(void* dst, const void* src, std::size_t bytes)
    {
        auto* d = static_cast<volatile std::uint64_t*>(dst);
        auto* s = static_cast<const std::uint64_t*>(src);
        for (std::size_t i = 0; i < bytes / 8; ++i)
            d[i] = s[i];
    }
    static std::uint32_t codeWord(std::uint32_t address)
    {
        return *reinterpret_cast<const volatile std::uint32_t*>(static_cast<std::uintptr_t>(address));
    }
    static void yield() { sysThreadYield(); }
    static void event(const char* kind, const char* detail, std::uint64_t a, std::uint64_t b, std::uint64_t c,
        std::uint64_t d)
    {
        SessionLog::event(kind, detail, a, b, c, d);
    }
};
constinit OpenMWPS3::Unwind::Store<Env> store;

void start() noexcept
{
    store.start();
}

// Main thread, every 64th frame (the allocator's report).
void report(unsigned calls) noexcept
{
    store.tick();
    static OpenMWPS3::Unwind::Store<Env>::Stats last {};
    if (calls % 32 != 8 || store.state() == OpenMWPS3::Unwind::Store<Env>::Untried)
        return;
    const auto s = store.stats();
    if (s.lookups == last.lookups && s.outside == last.outside && calls % 256 != 8)
        return;
    last = s;
    SessionLog::event("eh_lookups", "lookups,pc_hits,slot_hits,loads", s.lookups, s.pcHits, s.slotHits, s.loads);
    SessionLog::event("eh_lookups_more", "kept_bytes,pages,ring,not_found", s.keptBytes, s.pages, s.ringUses,
        s.notFound);
}
}

extern "C" void __real___register_frame_info(const void* begin, void* object);
extern "C" void __wrap___register_frame_info(const void* begin, void* object)
{
    if (UnwindStore::store.removed(begin))
        return;   // crtbegin's registration of .eh_frame: those bytes are not loaded any more
    __real___register_frame_info(begin, object);
}
extern "C" void* __real___deregister_frame_info(const void* begin);
extern "C" void* __wrap___deregister_frame_info(const void* begin)
{
    if (UnwindStore::store.removed(begin))
        return nullptr;
    return __real___deregister_frame_info(begin);
}
extern "C" const void* __real__Unwind_Find_FDE(void* pc, OpenMWPS3::Unwind::Bases* bases);
extern "C" const void* __wrap__Unwind_Find_FDE(void* pc, OpenMWPS3::Unwind::Bases* bases)
{
    bool handled = false;
    const void* fde = UnwindStore::store.find(pc, bases, handled);
    if (handled)
        return fde;
    return __real__Unwind_Find_FDE(pc, bases);
}

// Claude 2026-12-20 (v5.15 candidate, claude/v515/refid/build_alloc_refid.py): ESM::StringRefId::operator< through
// -Wl,--wrap. StringRefId holds one pointer to its interned string (ESM::StringRefId::operator== compares the
// pointers), passed by value in a register like this struct. The original is Misc::StringUtils::ciLess: tolowermap
// lower-cases A-Z only, bytes compare unsigned, a prefix sorts first.
#include <string>
namespace ClaudeRefId
{
struct Value
{
    const std::string* text;
};
std::atomic<unsigned long long> checks {0}, mismatches {0}, same {0};
inline bool less(const std::string* left, const std::string* right)
{
    if (left == right)
        return false;
    const auto* a = reinterpret_cast<const unsigned char*>(left->data());
    const auto* b = reinterpret_cast<const unsigned char*>(right->data());
    const std::size_t na = left->size(), nb = right->size(), n = na < nb ? na : nb;
    for (std::size_t i = 0; i < n; ++i)
    {
        unsigned x = a[i], y = b[i];
        if (x == y)
            continue;
        if (x - 'A' < 26U)
            x += 32U;
        if (y - 'A' < 26U)
            y += 32U;
        if (x != y)
            return x < y;
    }
    return na < nb;
}
}
extern "C" bool __real__ZNK3ESM11StringRefIdltES0_(const ClaudeRefId::Value* self, ClaudeRefId::Value rhs);
extern "C" bool __wrap__ZNK3ESM11StringRefIdltES0_(const ClaudeRefId::Value* self, ClaudeRefId::Value rhs)
{
#ifdef CLAUDE_REFID_CHECK
    const bool original = __real__ZNK3ESM11StringRefIdltES0_(self, rhs);
    const bool fast = ClaudeRefId::less(self->text, rhs.text);
    ClaudeRefId::checks.fetch_add(1, std::memory_order_relaxed);
    if (self->text == rhs.text)
        ClaudeRefId::same.fetch_add(1, std::memory_order_relaxed);
    if (fast != original)
        ClaudeRefId::mismatches.fetch_add(1, std::memory_order_relaxed);
    return original;
#else
    return ClaudeRefId::less(self->text, rhs.text);
#endif
}

// Claude 2026-12-20 (v5.15 candidate, claude/v515/interp/build_alloc_interp.py): MWScript instructions dispatched
// through a direct-mapped cache instead of a std::map walk per instruction.
// Upstream components/interpreter/interpreter.cpp: run() configures the runtime and calls execute() for each
// instruction; execute() decodes the segment and finds the Opcode in std::map<int, unique_ptr<Opcode>>. The wrapper
// repeats run() for one long-lived interpreter, caching each opcode's Opcode pointer.
// Layout of the linked interpreter.cpp.obj (disassembly of run/execute, link psreal-balmora-delivery-v513-lh1):
// mRunning (bool) +80, mRuntime +88 (Runtime::mPC, int, +104), the _Rb_tree header nodes of mSegment0/2/3/5 at
// +144/+192/+240/+288 (root +8, leftmost +16, rightmost +24, node count +32 from the header); a node keeps
// left +16, right +24, the opcode number (int) +32, the Opcode pointer +40. Program::mInstructions begin +0, end +8.
// Opcode0/Opcode1::execute is the first virtual function of each.
// Cached: only the first interpreter that is not on the calling thread's stack (MWScript::ScriptManager's, which
// lives as long as the engine and whose maps never change after installOpcodes). Dialogue and console run stack
// temporaries: they keep the original, as do nested runs (mRunning already set). A second heap interpreter turns
// the cache off for the rest of the session. USRDIR/config/interp-cache-off (any content) keeps the original.
namespace ClaudeInterp
{
struct Node
{
    int color;
    Node* parent;
    Node* left;
    Node* right;
    int key;
    void* value;
};
static_assert(sizeof(void*) == 8 && __builtin_offsetof(Node, left) == 16 && __builtin_offsetof(Node, key) == 32
        && __builtin_offsetof(Node, value) == 40,
    "red-black tree node layout");
struct Op1
{
    virtual void execute(void* runtime, unsigned int arg) = 0;
};
struct Op0
{
    virtual void execute(void* runtime) = 0;
};
struct Entry
{
    unsigned int key;
    void* op;
};
constexpr std::size_t runningOffset = 80, runtimeOffset = 88, pcOffset = 104;
constexpr std::size_t headerOffsets[4] = {144, 192, 240, 288};
char* pinned = nullptr;
Entry cache[512];
std::atomic<unsigned long long> state {0}, fastRuns {0}, walks {0}, fallbacks {0}, checks {0}, mismatches {0}, hits {0};

// Main thread only (scripts run there); a plain load and store, read by the log thread.
inline void bump(std::atomic<unsigned long long>& counter)
{
    counter.store(counter.load(std::memory_order_relaxed) + 1, std::memory_order_relaxed);
}

inline Node* header(char* self, int segment)
{
    return reinterpret_cast<Node*>(self + headerOffsets[segment]);
}

// std::map::find: lower_bound with the signed int compare, then the equality test.
void* walk(char* self, int segment, int opcode)
{
    Node* end = header(self, segment);
    Node* found = end;
    for (Node* node = end->parent; node != nullptr;)
    {
        if (!(node->key < opcode))
        {
            found = node;
            node = node->left;
        }
        else
            node = node->right;
    }
    if (found == end || opcode < found->key)
        return nullptr;
    return found->value;
}

bool layoutLooksRight(char* self)
{
    if (*reinterpret_cast<unsigned char*>(self + runningOffset) > 1)
        return false;
    std::size_t total = 0;
    for (int segment = 0; segment < 4; ++segment)
    {
        Node* end = header(self, segment);
        Node* root = end->parent;
        const std::size_t count = *reinterpret_cast<std::size_t*>(self + headerOffsets[segment] + 32);
        if (count > 100000)
            return false;
        if (count == 0)
        {
            // An empty libstdc++ tree: no root, leftmost and rightmost point back at the header (upstream installs
            // nothing in segment 2, so that map is always empty; build a refused it).
            if (root != nullptr || end->left != end || end->right != end)
                return false;
            continue;
        }
        if (root == nullptr || root->parent != end || end->left == nullptr || end->right == nullptr)
            return false;
        total += count;
    }
    return total != 0;
}

inline bool onStack(const void* self)
{
    const auto a = reinterpret_cast<std::uintptr_t>(self);
    const auto b = reinterpret_cast<std::uintptr_t>(__builtin_frame_address(0));
    return (a > b ? a - b : b - a) < (std::uintptr_t {8} << 20);
}

bool usable(char* self)
{
    if (self == pinned)
        return true;
    const auto current = state.load(std::memory_order_relaxed);
    if (current >= 2 || onStack(self))
        return false;
    if (current == 1)
    {
        pinned = nullptr;
        state.store(4, std::memory_order_relaxed);
        return false;
    }
    sysFSStat marker {};
    if (sysLv2FsStat("/dev_hdd0/game/OMWP00010/USRDIR/config/interp-cache-off", &marker) == 0)
    {
        state.store(2, std::memory_order_relaxed);
        return false;
    }
    if (!layoutLooksRight(self))
    {
        state.store(3, std::memory_order_relaxed);
        return false;
    }
    pinned = self;
    state.store(1, std::memory_order_relaxed);
    return true;
}

// Interpreter::execute's decode, segment by segment (index 0..3 = segments 0, 2, 3, 5).
inline bool decode(unsigned int code, int& segment, int& opcode, unsigned int& arg)
{
    switch (code >> 30)
    {
        case 0:
            segment = 0;
            opcode = static_cast<int>(code >> 24);
            arg = code & 0xffffff;
            return true;
        case 2:
            segment = 1;
            opcode = static_cast<int>((code >> 20) & 0x3ff);
            arg = code & 0xfffff;
            return true;
    }
    switch (code >> 26)
    {
        case 0x30:
            segment = 2;
            opcode = static_cast<int>((code >> 8) & 0x3ffff);
            arg = code & 0xff;
            return true;
        case 0x32:
            segment = 3;
            opcode = static_cast<int>(code & 0x3ffffff);
            arg = 0;
            return true;
    }
    return false;
}
}

extern "C" void __real__ZN11Interpreter11Interpreter3runERKNS_7ProgramERNS_7ContextE(
    char* self, const void* program, void* context);
extern "C" void _ZN11Interpreter7Runtime9configureERKNS_7ProgramERNS_7ContextE(
    char* runtime, const void* program, void* context);
extern "C" void _ZN11Interpreter11Interpreter3endEv(char* self);
extern "C" void _ZN11Interpreter11Interpreter7executeEj(char* self, unsigned int code);

namespace ClaudeInterp
{
inline void dispatch(char* self, unsigned int code)
{
    int segment = 0, opcode = 0;
    unsigned int arg = 0;
    if (!decode(code, segment, opcode, arg))
    {
        _ZN11Interpreter11Interpreter7executeEj(self, code);   // the original's error
        return;
    }
    const unsigned int key = (static_cast<unsigned int>(segment) << 28) | static_cast<unsigned int>(opcode);
    Entry& entry = cache[(key * 2654435761U) >> 23];
    void* op = entry.op;
#ifdef CLAUDE_INTERP_CHECK
    void* walked = walk(self, segment, opcode);
    bump(checks);
    if (op != nullptr && entry.key == key)
    {
        bump(hits);
        if (op != walked)
            bump(mismatches);
    }
    if (walked == nullptr)
    {
        _ZN11Interpreter11Interpreter7executeEj(self, code);
        return;
    }
    entry.key = key;
    entry.op = walked;
    op = walked;
#else
    if (op == nullptr || entry.key != key)
    {
        op = walk(self, segment, opcode);
        bump(walks);
        if (op == nullptr)
        {
            _ZN11Interpreter11Interpreter7executeEj(self, code);   // unknown opcode: the original's error
            return;
        }
        entry.key = key;
        entry.op = op;
    }
#endif
    void* runtime = self + runtimeOffset;
    if (segment == 3)
        static_cast<Op0*>(op)->execute(runtime);
    else
        static_cast<Op1*>(op)->execute(runtime, arg);
}
}

extern "C" void __wrap__ZN11Interpreter11Interpreter3runERKNS_7ProgramERNS_7ContextE(
    char* self, const void* program, void* context)
{
    using namespace ClaudeInterp;
    unsigned char* running = reinterpret_cast<unsigned char*>(self + runningOffset);
    if (*running != 0 || !usable(self))
    {
        bump(fallbacks);
        __real__ZN11Interpreter11Interpreter3runERKNS_7ProgramERNS_7ContextE(self, program, context);
        return;
    }
    bump(fastRuns);
    *running = 1;   // begin(): not nested
    try
    {
        _ZN11Interpreter7Runtime9configureERKNS_7ProgramERNS_7ContextE(self + runtimeOffset, program, context);
        const unsigned int* const* instructions = static_cast<const unsigned int* const*>(program);
        int* pc = reinterpret_cast<int*>(self + pcOffset);
        while (*pc >= 0 && static_cast<std::size_t>(*pc) < static_cast<std::size_t>(instructions[1] - instructions[0]))
        {
            const unsigned int code = instructions[0][*pc];
            *pc = *pc + 1;
            dispatch(self, code);
        }
    }
    catch (...)
    {
        _ZN11Interpreter11Interpreter3endEv(self);
        throw;
    }
    _ZN11Interpreter11Interpreter3endEv(self);
}
