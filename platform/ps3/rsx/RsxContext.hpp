#ifndef OPENMW_PS3_PLATFORM_PS3_RSX_RSX_CONTEXT_HPP
#define OPENMW_PS3_PLATFORM_PS3_RSX_RSX_CONTEXT_HPP

#include <array>
#include <cstdint>

#include <rsx/rsx.h>
#include <sys/memory.h>

namespace OpenMWPS3::Rsx
{
    inline constexpr std::uint32_t ContextCommandBufferBytes
        = 1024U * 1024U;
    inline constexpr std::uint32_t ContextHostMemoryBytes
        = 2U * 1024U * 1024U;
    static_assert(ContextCommandBufferBytes < ContextHostMemoryBytes);

    inline void* allocateContextHostMemory() noexcept
    {
        sys_mem_addr_t address = 0;
        if (sysMemoryAllocate(ContextHostMemoryBytes,
                SYS_MEMORY_PAGE_SIZE_1M, &address)
            != 0)
            return nullptr;
        return reinterpret_cast<void*>(static_cast<std::uintptr_t>(address));
    }

    inline void releaseContextHostMemory(void* memory) noexcept
    {
        if (memory == nullptr)
            return;
        sysMemoryFree(static_cast<sys_mem_addr_t>(
            reinterpret_cast<std::uintptr_t>(memory)));
    }

    struct RsxDisplayBufferHandle
    {
        void* address = nullptr;
        std::uint32_t offset = 0;
        std::uint32_t pitch = 0;
        std::uint16_t width = 0;
        std::uint16_t height = 0;

        [[nodiscard]] bool ready() const noexcept
        {
            return address != nullptr && width != 0 && height != 0
                && pitch >= static_cast<std::uint32_t>(width)
                    * sizeof(std::uint32_t);
        }
    };

    struct RsxContextHandle
    {
        gcmContextData* context = nullptr;
        void* hostMemory = nullptr;
        std::uint32_t commandBufferBytes = 0;
        std::uint32_t hostMemoryBytes = 0;
        std::array<RsxDisplayBufferHandle, 2> displayBuffers {};

        [[nodiscard]] bool displayBuffersReady() const noexcept
        {
            return displayBuffers[0].ready() && displayBuffers[1].ready();
        }

        [[nodiscard]] bool displayBufferStateValid() const noexcept
        {
            const bool any = displayBuffers[0].address != nullptr
                || displayBuffers[1].address != nullptr;
            return !any || displayBuffersReady();
        }

        [[nodiscard]] bool ready() const noexcept
        {
            return context != nullptr && hostMemory != nullptr
                && commandBufferBytes == ContextCommandBufferBytes
                && hostMemoryBytes == ContextHostMemoryBytes
                && displayBufferStateValid();
        }
    };
}

#endif
