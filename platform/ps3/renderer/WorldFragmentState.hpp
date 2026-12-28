#pragma once

#include "NativeWorldBackend.hpp"

namespace OpenMWPS3::Renderer
{
    struct WorldFragmentKey
    {
        float alphaRef = 0.f;
        bool alphaTest = false;
        bool additiveFog = false;

        bool operator==(const WorldFragmentKey&) const = default;
    };

    [[nodiscard]] constexpr WorldFragmentKey worldFragmentKey(const NativeDrawPacket& packet)
    {
        return { packet.alphaRef, packet.alphaTest, packet.blendMode == NativeBlendMode::Additive };
    }

    [[nodiscard]] constexpr std::array<float, 4> worldFragmentFogColor(
        const WorldFragmentKey& key, const NativeWorldFrameState& frame)
    {
        // The captured additive GLSL multiplies RGB by (1 - linearFog).
        // WorldLit's existing RGB lerp expresses that with a black endpoint.
        // Fog never changes the particle's alpha or the shared weather state.
        if (key.additiveFog)
            return { 0.f, 0.f, 0.f, frame.fogColor[3] };
        return frame.fogColor;
    }
}
