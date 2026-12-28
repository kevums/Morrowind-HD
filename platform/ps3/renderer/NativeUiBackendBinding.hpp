#pragma once

#include <cstdint>

#include "NativeWorldBackend.hpp"

namespace OpenMWPS3::Renderer
{
    struct NativeUiBackendBinding
    {
        NativeResourceBackend* backend = nullptr;
        std::uint32_t generation = 0;
    };

    inline NativeUiBackendBinding& nativeUiBackendStorage()
    {
        static NativeUiBackendBinding binding;
        return binding;
    }

    inline NativeUiBackendBinding nativeUiBackendBinding()
    {
        return nativeUiBackendStorage();
    }

    inline void installNativeUiBackend(NativeResourceBackend* backend)
    {
        NativeUiBackendBinding& binding = nativeUiBackendStorage();
        if (binding.backend == backend)
            return;
        binding.backend = backend;
        if (++binding.generation == 0)
            ++binding.generation;
    }
}
