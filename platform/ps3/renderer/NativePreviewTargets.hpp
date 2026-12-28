#pragma once

#include "NativeWorldBackend.hpp"
#include <memory>

namespace OpenMWPS3::Renderer
{
    // A texture and its camera share this identity. The device retains only a
    // weak reference, so an expired preview can be reclaimed on the render
    // thread after its GPU users finish, without destructor-time RSX calls.
    struct NativePreviewOwner final
    {
        NativePreviewOwner(std::uint64_t identity, std::uint16_t w, std::uint16_t h)
            : textureIdentity(identity), width(w), height(h) {}
        NativePreviewOwner(const NativePreviewOwner&) = delete;
        NativePreviewOwner& operator=(const NativePreviewOwner&) = delete;
        const std::uint64_t textureIdentity;
        const std::uint16_t width;
        const std::uint16_t height;
    };

    using NativePreviewLease = std::shared_ptr<const NativePreviewOwner>;

    constexpr bool validPreviewDimensions(unsigned width, unsigned height)
    { return width != 0 && height != 0 && width <= 1024 && height <= 1024; }

    class NativePreviewTargets
    {
    public:
        virtual ~NativePreviewTargets() = default;
        virtual bool beginPreview(const NativePreviewLease& owner, std::uint32_t clearDepthStencil) = 0;
        virtual bool previewActive(const NativePreviewLease& owner) const = 0;
        // A matching end restores the main surface even if publish is false.
        virtual bool endPreview(const NativePreviewLease& owner, bool publish) = 0;
        // Borrowed for this frame only; callers must not cache or release it.
        // Incomplete, expired or foreign owners must resolve to InvalidNativeResource.
        virtual NativeResourceHandle resolvePreviewTexture(const NativePreviewLease& owner) = 0;
    };
}
