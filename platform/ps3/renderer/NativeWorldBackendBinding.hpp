#pragma once

#include <cstdint>

#include "NativeWorldBackend.hpp"

namespace OpenMWPS3::Renderer
{
    struct NativeWorldBackendBinding
    {
        NativeResourceBackend* backend = nullptr;
        NativeWorldFrameGraph* frameGraph = nullptr;
        std::uint32_t generation = 0;
    };

    inline NativeWorldBackendBinding& nativeWorldBackendStorage()
    {
        static NativeWorldBackendBinding binding;
        return binding;
    }

    inline NativeWorldBackendBinding nativeWorldBackendBinding()
    {
        return nativeWorldBackendStorage();
    }

    inline void installNativeWorldBackend(
        NativeResourceBackend* backend, NativeWorldFrameGraph* frameGraph = nullptr)
    {
        NativeWorldBackendBinding& binding = nativeWorldBackendStorage();
        if (binding.backend == backend && binding.frameGraph == frameGraph)
            return;
        binding.backend = backend;
        binding.frameGraph = frameGraph;
        if (++binding.generation == 0)
            ++binding.generation;
    }
}
