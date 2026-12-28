#include "platform/ps3/renderer/WorldFragmentState.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>

namespace
{
    void require(bool condition, const char* message)
    {
        if (!condition)
        {
            std::fprintf(stderr, "FAIL: %s\n", message);
            std::exit(1);
        }
    }

    bool near(float a, float b) { return std::abs(a - b) < 0.000001f; }
}

int main()
{
    using namespace OpenMWPS3::Renderer;
    NativeWorldFrameState frame;
    frame.fogColor = { 0.65f, 0.4f, 0.2f, 0.8f };
    frame.fogStart = 1200.f;
    frame.fogScale = 1.f / (4096.f - frame.fogStart);
    const auto originalFrame = frame;
    NativeDrawPacket smoke;
    smoke.blendMode = NativeBlendMode::Alpha;
    NativeDrawPacket fire = smoke;
    fire.blendMode = NativeBlendMode::Additive;
    const auto smokeKey = worldFragmentKey(smoke), fireKey = worldFragmentKey(fire);
    require(smokeKey != fireKey, "alpha smoke and additive fire need distinct immutable shader entries");
    require(worldFragmentFogColor(smokeKey, frame) == frame.fogColor, "smoke keeps weather fog");
    const auto blackFog = worldFragmentFogColor(fireKey, frame);
    require(blackFog == std::array<float, 4> { 0.f, 0.f, 0.f, frame.fogColor[3] },
        "additive fog has a black RGB endpoint");
    require(frame == originalFrame, "selecting additive fog cannot alter shared frame state");

    NativeDrawPacket opaque = smoke;
    opaque.blendMode = NativeBlendMode::Disabled;
    require(worldFragmentKey(opaque) == smokeKey, "ordinary blend differences can reuse unchanged fog constants");
    NativeDrawPacket cutout = fire;
    cutout.alphaTest = true;
    require(worldFragmentKey(cutout) != fireKey, "additive key retains alpha-test distinction");
    cutout.alphaRef = 0.5f;
    auto otherCutout = cutout;
    otherCutout.alphaRef = 0.25f;
    require(worldFragmentKey(cutout) != worldFragmentKey(otherCutout), "alpha thresholds retain separate entries");

    // Replay normal -> additive -> normal selection using immutable keyed
    // entries: selecting fire must not replace an in-flight normal constant.
    const std::array<WorldFragmentKey, 2> keys { smokeKey, fireKey };
    const std::array<std::array<float, 4>, 2> constants {
        worldFragmentFogColor(smokeKey, frame), worldFragmentFogColor(fireKey, frame) };
    for (const auto& packet : { smoke, fire, smoke })
    {
        const auto key = worldFragmentKey(packet);
        const auto found = std::find(keys.begin(), keys.end(), key);
        require(found != keys.end(), "both existing entries remain reusable");
        const auto& fog = constants[static_cast<std::size_t>(found - keys.begin())];
        for (const float z : { 0.f, -1200.f, -2000.f, 2000.f, -4096.f, -8192.f })
        {
            const float factor = std::clamp((std::abs(z) - frame.fogStart) * frame.fogScale, 0.f, 1.f);
            const std::array<float, 4> source { 0.9f, 0.55f, 0.15f, 0.35f };
            auto nativeColor = source;
            for (std::size_t channel = 0; channel < 3; ++channel)
            {
                nativeColor[channel] = source[channel] + (fog[channel] - source[channel]) * factor;
                const float capturedReference = packet.blendMode == NativeBlendMode::Additive
                    ? source[channel] * (1.f - factor)
                    : source[channel] * (1.f - factor) + frame.fogColor[channel] * factor;
                require(near(nativeColor[channel], capturedReference),
                    "selected native constants match captured GLSL before, inside and beyond fog");
            }
            require(nativeColor[3] == source[3], "fog preserves source alpha for hardware blending");
        }
    }
    std::puts("WP1319_WORLD_FRAGMENT_STATE_PASS");
}
