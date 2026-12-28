#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <mutex>

#include <osg/Matrix>

#include "OsgRenderLeafBridge.hpp"

namespace osg
{
    class Texture2D;
    class Uniform;
}

namespace OpenMWPS3::OSG
{
    struct NativeShadowHandoffStats
    {
        std::uint32_t publications = 0;
        std::uint32_t matricesPublished = 0;
        std::uint32_t cascadesPublished = 0;
        std::uint32_t cascadeMatches = 0;
        std::uint32_t cascadeMatchMisses = 0;
        std::uint32_t worldDrawsPrepared = 0;
        std::uint32_t worldDrawFailures = 0;
        std::uint32_t matricesApplied = 0;
        std::uint32_t cascadeEnsures = 0;
    };

    class NativeShadowHandoffRegistry
    {
    public:
        static constexpr std::size_t MaxPublishedViews = 4;

        void beginPublication(std::uint32_t traversalNumber);
        bool publishMatrix(std::uint32_t traversalNumber, std::uint8_t cascade,
            const std::array<float, 16>& matrix);
        bool publishCascade(std::uint32_t traversalNumber,
            const Renderer::NativeShadowCascadeRequest& request,
            const std::array<float, 16>& projection);

        [[nodiscard]] bool matchCascade(const std::array<float, 16>& projection,
            Renderer::NativeShadowCascadeRequest& request,
            bool updateStatistics = true) const;
        bool prepareWorldDraw(
            ResolvedDraw& draw, Renderer::NativeWorldFrameGraph& frameGraph);

        void clear();
        [[nodiscard]] NativeShadowHandoffStats stats() const;

    private:
        struct PublishedView
        {
            std::uint32_t traversalNumber = 0;
            std::uint64_t serial = 0;
            std::array<std::array<float, 16>, 3> matrices {};
            std::array<Renderer::NativeShadowCascadeRequest, 3> cascades {};
            std::array<std::array<float, 16>, 3> projections {};
            std::uint8_t matrixMask = 0;
            std::uint8_t cascadeMask = 0;
            bool valid = false;
        };

        PublishedView* findPublication(std::uint32_t traversalNumber);
        const PublishedView* selectWorldPublication(const ResolvedDraw& draw) const;

        mutable std::mutex mMutex;
        std::array<PublishedView, MaxPublishedViews> mViews {};
        std::uint64_t mNextSerial = 1;
        mutable NativeShadowHandoffStats mStats {};
    };

    NativeShadowHandoffRegistry& nativeShadowHandoffRegistry();

    // Called by the OpenMW shadow-technique overlay while its per-view state is
    // still authoritative. The production draw callback consumes only bounded
    // value snapshots; it never retains application-owned cameras or textures.
    void beginNativeShadowPublication(std::uint32_t traversalNumber);
    void publishNativeShadowUniform(
        std::uint32_t traversalNumber, const osg::Uniform& uniform);
    void publishNativeShadowCascade(std::uint32_t traversalNumber,
        std::uint32_t sourceTextureUnit, std::uint8_t cascade,
        const osg::Texture2D& texture, const osg::Matrixd& projection);
}
