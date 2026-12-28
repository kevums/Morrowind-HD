#pragma once

#include <cstddef>
#include <cstdint>

namespace OpenMWPS3::Renderer
{
    enum class FirstPersonView : std::uint8_t { Mono, LeftEye, RightEye };
    enum class FirstPersonPhase : std::uint8_t { Idle, Color, OpaqueDepth };

    struct FirstPersonViewRequest
    {
        FirstPersonView view = FirstPersonView::Mono;
        std::uint16_t width = 0;
        std::uint16_t height = 0;
        std::uint64_t cameraIdentity = 0;
        std::uint32_t frameNumber = 0;

        bool operator==(const FirstPersonViewRequest&) const = default;
    };

    struct FirstPersonDepthLayout
    {
        std::uint32_t pitch = 0;
        std::size_t surfaceBytes = 0;
        std::size_t totalBytes = 0;
        std::uint8_t opaqueSurfaces = 0;
        bool valid = false;
    };

    // Color is shared with the scene. Ordered eye traversals can reuse one
    // first-person depth surface; opaque depth must survive separately per eye.
    constexpr FirstPersonDepthLayout firstPersonDepthLayout(
        std::uint16_t width, std::uint16_t height, bool stereo)
    {
        if (width == 0 || height == 0 || width > 4096 || height > 4096)
            return {};
        const std::uint32_t pitch = (std::uint32_t(width) * 4U + 63U) & ~63U;
        const std::size_t bytes = std::size_t(pitch) * height;
        const std::uint8_t opaque = stereo ? 2 : 1;
        const std::size_t total = bytes * (opaque + 1U);
        constexpr std::size_t Budget = 32U * 1024U * 1024U;
        return { pitch, bytes, total, opaque, total <= Budget };
    }

    // The caller identifies the actual culled view. Snapshot before transparent
    // draws, then color and depth traversals, then unconditional restoration.
    // No method changes the leaf's projection, alpha test, blend or depth test.
    class NativeFirstPersonTargets
    {
    public:
        virtual ~NativeFirstPersonTargets() = default;
        // Resolve physical attachment dimensions, not the logical OSG viewport
        // (frame-packed 720p expands each logical half-width eye).
        virtual bool describeFirstPersonView(FirstPersonView view,
            std::uint64_t cameraIdentity, std::uint32_t frameNumber,
            FirstPersonViewRequest& request) const = 0;
        virtual bool captureOpaqueDepth(const FirstPersonViewRequest& request) = 0;
        virtual bool beginFirstPersonColor(const FirstPersonViewRequest& request,
            std::uint32_t clearDepthStencil) = 0;
        virtual bool beginFirstPersonDepth() = 0;
        virtual bool endFirstPersonPasses() = 0;
    };
}
