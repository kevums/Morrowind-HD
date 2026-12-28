#pragma once

#include <cstddef>
#include <cstdint>

namespace OpenMWPS3::Renderer
{
    struct NativeFrameSurface
    {
        std::uint16_t width = 0;
        std::uint16_t height = 0;
        std::uint8_t colorBits = 0;
        std::uint8_t depthBits = 0;
        std::uint8_t stencilBits = 0;
        bool doubleBuffered = false;
    };

    class NativeFrameLifecycle
    {
    public:
        virtual ~NativeFrameLifecycle() = default;

        [[nodiscard]] virtual bool beginFrame() = 0;
        [[nodiscard]] virtual bool presentFrame() = 0;
        [[nodiscard]] virtual NativeFrameSurface frameSurface() const = 0;
        [[nodiscard]] virtual bool frameActive() const = 0;

        // Diagnostic framebuffer readback is backed by an explicitly mapped
        // main-memory reservation. Streaming callers may release that
        // transient reservation at a clean loading boundary; a later capture
        // recreates it on demand. Other lifecycle implementations do not own
        // such a reservation and keep the no-op default.
        [[nodiscard]] virtual std::size_t releaseTransientReadback()
        {
            return 0;
        }
    };

    struct NativeFrameLifecycleBinding
    {
        NativeFrameLifecycle* lifecycle = nullptr;
        std::uint32_t generation = 0;
    };

    inline NativeFrameLifecycleBinding& nativeFrameLifecycleStorage()
    {
        static NativeFrameLifecycleBinding binding;
        return binding;
    }

    inline NativeFrameLifecycleBinding nativeFrameLifecycleBinding()
    {
        return nativeFrameLifecycleStorage();
    }

    inline void installNativeFrameLifecycle(NativeFrameLifecycle* lifecycle)
    {
        NativeFrameLifecycleBinding& binding = nativeFrameLifecycleStorage();
        if (binding.lifecycle == lifecycle)
            return;
        binding.lifecycle = lifecycle;
        if (++binding.generation == 0)
            ++binding.generation;
    }
}
