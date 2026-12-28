#pragma once

#include <cstddef>
#include <cstdint>

namespace osg
{
    class Node;
}

namespace OpenMWPS3::OSG
{
    struct ResolvedDraw;

    struct NativeWorldResourceCacheClear
    {
        bool sinkPresent = false;
        std::uint32_t geometryResidents = 0;
        std::uint32_t textureResidents = 0;
        std::size_t geometryNativeBytes = 0;
        std::size_t textureNativeBytes = 0;
        std::size_t transientReadbackBytes = 0;
        bool transientReadbackReleased = false;
    };

    // Replaces only the transform, viewport, and shader-wide visibility
    // constants for an opt-in diagnostic while preserving source geometry,
    // topology, and per-vertex attributes.
    [[nodiscard]] bool applySinglePlayerWorldDiagnosticBounds(
        ResolvedDraw& draw) noexcept;

    // Installs the bounded native draw/resource and shadow producer/consumer
    // bridge on OpenMW's named scene root.
    bool installNativeWorldBridge(osg::Node& sceneRoot);
    void shutdownNativeWorldBridge();
    NativeWorldResourceCacheClear clearNativeWorldResourceCache();
    [[nodiscard]] bool nativeWorldBridgeInstalled();
}
