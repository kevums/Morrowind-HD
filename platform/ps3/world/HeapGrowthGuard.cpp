#include "HeapGrowthGuard.hpp"

#include <sys/reent.h>
#include <sys/errno.h>
#include <sys/types.h>
#include <ppu-lv2.h>

extern "C" caddr_t __real___librt_sbrk_r(struct _reent*, ptrdiff_t);

namespace
{
    struct MemoryInfo { std::uint32_t total, available; };
    s32 queryMemory(MemoryInfo* memory)
    {
        lv2syscall1(352, reinterpret_cast<std::uint64_t>(memory));
        return_to_user_prog(s32);
    }
}

extern "C" caddr_t __wrap___librt_sbrk_r(struct _reent* reent, ptrdiff_t increment)
{
    if (increment > 0)
    {
        MemoryInfo memory{};
        const int query = queryMemory(&memory);
        if (!OpenMWPS3::World::HeapGrowthGuard::allow(query, memory.available, increment))
        {
            reent->_errno = ENOMEM;
            return reinterpret_cast<caddr_t>(-1);
        }
    }
    return __real___librt_sbrk_r(reent, increment);
}
