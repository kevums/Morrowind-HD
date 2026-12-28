#pragma once

// Diagnostic-only observer injected into an isolated UI bridge snapshot.
// The production bridge does not include this file.
#include "OsgMyGuiBridge.hpp"
#include "../renderer/NearbyRenderDiagnostic.hpp"
#include "../renderer/RenderWorkTiming.hpp"
#include <MyGUI_VertexData.h>
#include <osg/Array>
#include <osg/Image>
#include <osg/Texture2D>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>

namespace OpenMWPS3::OSG
{
    class UiObservation
    {
    public:
        enum class Invalidation { Expired, Modified, Capacity };

        static bool enabled()
        {
            return Renderer::RenderWorkTiming::enabled.load()
                && Renderer::nearbyRenderDiagnostic.enabled.load();
        }

        static UiObservation& local()
        {
            static thread_local UiObservation value;
            return value;
        }

        static void invalidate(Invalidation reason)
        {
            if (enabled())
                ++local().mInvalidations[static_cast<unsigned>(reason)];
        }

        static void begin(const OsgMyGuiBridge* bridge, const NativeUiBridgeStats& stats,
            const MyGUI::Vertex* vertices, std::size_t count, const osg::Array* array,
            const osg::Texture2D* texture)
        {
            if (enabled())
                local().observe(bridge, stats, vertices, count, array, texture);
        }

    private:
        struct TextureIdentity
        {
            const osg::Texture2D* texture = nullptr;
            const osg::Image* image = nullptr;
            unsigned modified = 0;
            bool operator==(const TextureIdentity&) const = default;
        };
        struct QuadIdentity
        {
            const osg::Array* array = nullptr;
            const osg::Texture2D* texture = nullptr;
            bool operator==(const QuadIdentity&) const = default;
        };
        const OsgMyGuiBridge* mBridge = nullptr;
        unsigned mFrame = 0;
        unsigned mReports = 0;
        NativeUiBridgeStats mBefore;
        std::array<unsigned, 3> mInvalidations {};
        std::array<TextureIdentity, 64> mTextures {};
        std::array<QuadIdentity, 64> mQuads {};
        unsigned mTextureCount = 0;
        unsigned mQuadCount = 0;

        void observe(const OsgMyGuiBridge* bridge, const NativeUiBridgeStats& stats,
            const MyGUI::Vertex* vertices, std::size_t count, const osg::Array* array,
            const osg::Texture2D* texture)
        {
            const auto frame = Renderer::nearbyRenderDiagnostic.frame.load();
            if (frame == 0)
                return;
            if (mBridge != bridge || mFrame != frame)
            {
                if (mBridge == bridge && mFrame != 0 && mReports < 256)
                {
                    const bool valid = stats.batchesVisited >= mBefore.batchesVisited
                        && stats.geometryUploads >= mBefore.geometryUploads
                        && stats.geometryHits >= mBefore.geometryHits
                        && stats.geometryInvalidations >= mBefore.geometryInvalidations
                        && stats.textureUploads >= mBefore.textureUploads
                        && stats.textureHits >= mBefore.textureHits
                        && stats.stagedVertexBytes >= mBefore.stagedVertexBytes
                        && stats.stagedTextureBytes >= mBefore.stagedTextureBytes;
                    std::printf("OPENMW_PS3_WP1357_UI_CACHE schema=1 frame=%u bridge=%p valid=%u "
                        "batches=%u geometry_uploads=%u geometry_hits=%u geometry_invalidations=%u "
                        "expired=%u modified=%u capacity=%u texture_uploads=%u texture_hits=%u "
                        "vertex_bytes=%zu texture_bytes=%zu\n",
                        mFrame, static_cast<const void*>(bridge), valid ? 1U : 0U,
                        stats.batchesVisited - mBefore.batchesVisited,
                        stats.geometryUploads - mBefore.geometryUploads,
                        stats.geometryHits - mBefore.geometryHits,
                        stats.geometryInvalidations - mBefore.geometryInvalidations,
                        mInvalidations[0], mInvalidations[1], mInvalidations[2],
                        stats.textureUploads - mBefore.textureUploads,
                        stats.textureHits - mBefore.textureHits,
                        stats.stagedVertexBytes - mBefore.stagedVertexBytes,
                        stats.stagedTextureBytes - mBefore.stagedTextureBytes);
                    ++mReports;
                }
                mBridge = bridge;
                mFrame = frame;
                mBefore = stats;
                mInvalidations = {};
            }
            const osg::Image* image = texture ? texture->getImage() : nullptr;
            const TextureIdentity key { texture, image, image ? image->getModifiedCount() : 0 };
            const bool mapShape = !image || (image->s() >= 128 && image->t() >= 128);
            if (mapShape && mTextureCount < mTextures.size()
                && std::find(mTextures.begin(), mTextures.begin() + mTextureCount, key) == mTextures.begin() + mTextureCount)
            {
                mTextures[mTextureCount++] = key;
                const auto bytes = image ? image->getTotalSizeInBytes() : 0;
                const auto* data = image ? image->data() : nullptr;
                std::uint32_t first = 0;
                if (data && bytes >= 4)
                    for (unsigned i = 0; i < 4; ++i) first = (first << 8) | data[i];
                std::printf("OPENMW_PS3_WP1357_UI_TEXTURE schema=1 frame=%u texture=%p "
                    "declared=%dx%d image=%p image_size=%dx%d format=%u type=%u modified=%u bytes=%u first4=%08x\n",
                    frame, static_cast<const void*>(texture), texture ? texture->getTextureWidth() : 0,
                    texture ? texture->getTextureHeight() : 0, static_cast<const void*>(image),
                    image ? image->s() : 0, image ? image->t() : 0,
                    image ? image->getPixelFormat() : 0, image ? image->getDataType() : 0,
                    key.modified, static_cast<unsigned>(bytes), first);
            }
            if (vertices && array && count == 6 && array->getDataPointer() == vertices
                && array->getTotalDataSize() >= count * sizeof(MyGUI::Vertex) && mQuadCount < mQuads.size())
            {
                const QuadIdentity quad { array, texture };
                if (std::find(mQuads.begin(), mQuads.begin() + mQuadCount, quad) != mQuads.begin() + mQuadCount)
                    return;
                float left = vertices[0].x, right = left, top = vertices[0].y, bottom = top;
                bool finite = true;
                for (unsigned i = 0; i < 6; ++i)
                {
                    left = std::min(left, vertices[i].x); right = std::max(right, vertices[i].x);
                    top = std::min(top, vertices[i].y); bottom = std::max(bottom, vertices[i].y);
                    finite = finite && std::isfinite(vertices[i].x) && std::isfinite(vertices[i].y)
                        && std::isfinite(vertices[i].u) && std::isfinite(vertices[i].v);
                }
                if (finite && (right - left < .25f || bottom - top < .25f))
                    return;
                mQuads[mQuadCount++] = quad;
                std::printf("OPENMW_PS3_WP1357_UI_QUAD schema=1 frame=%u array=%p texture=%p finite=%u "
                    "bounds=%.4f,%.4f,%.4f,%.4f uv0=%.4f,%.4f color=%08x\n", frame,
                    static_cast<const void*>(array), static_cast<const void*>(texture), finite ? 1U : 0U,
                    left, top, right, bottom, vertices[0].u, vertices[0].v, vertices[0].colour);
            }
        }
    };
}
