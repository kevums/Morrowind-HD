#pragma once

// This opt-in census observes the real sink result. It never drops a draw.
#include <algorithm>
#include <array>
#include <cstdio>
#include <cstring>

#include <osg/Camera>
#include <osg/FrameStamp>
#include <osg/PrimitiveSet>
#include <osg/RenderInfo>
#include <osg/View>
#include <osgUtil/RenderStage>
#include <sys/systime.h>

#include "OsgNativeResourceSink.hpp"
#include "OsgNearbyRejectDiagnostic.hpp"
#include "../renderer/NearbyRenderDiagnostic.hpp"
#include "../renderer/LaterSceneDiagnostic.hpp"

namespace OpenMWPS3::OSG
{
    class NearbyRenderCensus final : public ResolvedDrawSink
    {
    public:
        NearbyRenderCensus(FiniteShaderDrawSink& next, OsgNativeResourceSink& resources,
            osgUtil::RenderBin& bin, osg::RenderInfo& info, std::uint32_t laterOrdinal = 0)
            : mNext(next), mResources(resources), mState(*info.getState()),
              mMainScene(isMainScene(bin, info)), mBefore(resources.stats()), mStarted(sysGetSystemTime()),
              mLaterOrdinal(laterOrdinal)
        {
        }

        bool emit(const ResolvedDraw& draw) override
        {
            const auto before = mResources.stats().drawsSubmitted;
            const auto visitedBefore = mResources.stats().drawsVisited;
            const auto skippedBefore = mResources.stats().drawsSkipped;
            const bool accepted = mNext.emit(draw);
            const auto submitted = mResources.stats().drawsSubmitted - before;
            if (mLaterOrdinal == 0 && mMainScene && draw.texCoords == nullptr
                && draw.environmentRoute == EnvironmentRouteCategory::None
                && Renderer::nearbyRenderDiagnostic.active.load()
                && Renderer::nearbyRenderDiagnostic.mainTerrainFrames.load() != 0)
            {
                static std::atomic<std::uint32_t> samples { 0 };
                const auto ordinal = Renderer::NearbyRenderDiagnostic::reserve(samples, 4);
                if (ordinal != 0)
                {
                    const auto& mapping = mNext.lastProgramMapping();
                    const auto name = nearbyDiagnosticName(draw.geometry->getName().c_str());
                    std::printf("OPENMW_PS3_WP1322_UNTEXTURED_RESULT schema=1 ordinal=%u "
                        "frame=%u drawable=%p name=%s status=%u sha=%.64s accepted=%u "
                        "submitted=%u resource_skips=%u vertices=%u indices=%u uv=0\n",
                        ordinal, mState.getFrameStamp() != nullptr ? mState.getFrameStamp()->getFrameNumber() : 0U,
                        static_cast<const void*>(draw.geometry), name.data(),
                        static_cast<unsigned>(mapping.status), mapping.openmwPermutationSha256.data(),
                        accepted ? 1U : 0U, static_cast<unsigned>(submitted),
                        mResources.stats().drawsSkipped - skippedBefore,
                        draw.positions != nullptr ? static_cast<unsigned>(draw.positions->size()) : 0U, draw.count);
                    std::fflush(stdout);
                }
            }
            if (mLaterOrdinal == 0)
                traceParticleResult(draw, accepted, submitted, visitedBefore, skippedBefore);
            ++mEmitted;
            if (submitted == 0)
            {
                ++mSkipped;
                if (mSkipped == 1 && mMainScene)
                {
                    // Copy the first failure while its resolved state is live.
                    // Report only if this turns out to be the first main pass
                    // with submitted terrain; cabin/map failures cannot spend
                    // the exterior record before that pass exists.
                    const auto geometryName = nearbyDiagnosticName(
                        draw.geometry != nullptr ? draw.geometry->getName().c_str() : nullptr);
                    const auto* image = draw.baseTexture != nullptr ? draw.baseTexture->getImage() : nullptr;
                    const auto textureName = nearbyDiagnosticName(image != nullptr ? image->getFileName().c_str() : nullptr);
                    const auto& mapping = mNext.lastProgramMapping();
                    const auto programName = nearbyDiagnosticName(
                        draw.program != nullptr ? draw.program->getName().c_str() : nullptr);
                    const auto visited = mResources.stats().drawsVisited - visitedBefore;
                    const int size = std::snprintf(mFirstSkip.data(), mFirstSkip.size(),
                        "ordinal=%u sequence=%llu accepted=%u resource_visited=%u resource_skipped=%u "
                        "resource_status=%u backend_last_reason=%u mapping_status=%u program_sha=%.64s "
                        "route=%u simple_water=%u bin=%d count=%u vertices=%u indexed=%u "
                        "active_units=0x%016llx shadows=%u depth_test=%u depth_write=%u depth_compare=%u "
                        "blend=%u alpha_test=%u alpha_ref=%.6f geometry_name=%s texture_name=%s program_name=%s "
                        "texture_width=%d texture_height=%d fog_start=%.6f fog_scale=%.9f",
                        mEmitted, static_cast<unsigned long long>(draw.sequence), accepted ? 1U : 0U,
                        visited, mResources.stats().drawsSkipped - skippedBefore,
                        visited != 0 ? static_cast<unsigned int>(mResources.lastResourceStatus()) : 255U,
                        visited != 0 ? static_cast<unsigned int>(mResources.lastBackendRejectReason()) : 255U,
                        static_cast<unsigned int>(mapping.status), mapping.openmwPermutationSha256.data(),
                        static_cast<unsigned int>(draw.environmentRoute), draw.simpleWater ? 1U : 0U,
                        draw.binNumber, draw.count,
                        draw.positions != nullptr ? static_cast<unsigned int>(draw.positions->size()) : 0U,
                        draw.indexed ? 1U : 0U, static_cast<unsigned long long>(draw.activeTextureUnitMask),
                        draw.shadowBindingCount, draw.depthTest ? 1U : 0U, draw.depthWrite ? 1U : 0U,
                        static_cast<unsigned int>(draw.depthCompare), static_cast<unsigned int>(draw.blendMode),
                        draw.alphaTest ? 1U : 0U, draw.alphaRef, geometryName.data(), textureName.data(), programName.data(),
                        image != nullptr ? image->s() : 0, image != nullptr ? image->t() : 0,
                        draw.frameState.fogStart, draw.frameState.fogScale);
                    mFirstSkipComplete = size >= 0 && static_cast<std::size_t>(size) < mFirstSkip.size();
                }
                return accepted;
            }
            mSubmitted += submitted;
            if (draw.singleTraversal)
                mSingleTraversalSubmitted += submitted;
            if (draw.particle)
                mParticleSubmitted += submitted;
            mElements += static_cast<std::uint64_t>(draw.count) * submitted;
            const auto mode = draw.primitives != nullptr ? draw.primitives->getMode() : 0U;
            if (mode == 0x0004U)
                mSourceTriangles += static_cast<std::uint64_t>(draw.count / 3) * submitted;
            else if (mode == 0x0005U || mode == 0x0006U)
                mSourceTriangles += static_cast<std::uint64_t>(draw.count > 2 ? draw.count - 2 : 0) * submitted;
            else
                mUnclassifiedElements += draw.count;
            if (draw.simpleWater)
                mWater += submitted;
            else if (draw.environmentRoute == EnvironmentRouteCategory::TerrainBase)
            {
                mTerrainBase += submitted;
                if (draw.blendMode == Renderer::NativeBlendMode::WeightedReplace)
                    mTerrainWeightedBase += submitted;
            }
            else if (draw.environmentRoute == EnvironmentRouteCategory::TerrainBlend)
                mTerrainBlend += submitted;
            else if (draw.environmentRoute == EnvironmentRouteCategory::Sky)
                mSky += submitted;
            else
                mOther += submitted;
            mFogStart = draw.frameState.fogStart;
            mFogScale = draw.frameState.fogScale;
            // Fingerprints flag candidates for investigation, not a license to
            // remove duplicates: shared meshes and material passes are valid.
            std::uint64_t key = 14695981039346656037ULL;
            auto append = [&key](const auto& value) {
                const auto* bytes = reinterpret_cast<const unsigned char*>(&value);
                for (std::size_t i = 0; i < sizeof(value); ++i)
                    key = (key ^ bytes[i]) * 1099511628211ULL;
            };
            append(draw.meshIdentity); append(draw.materialIdentity);
            append(draw.textureIdentity); append(draw.blendTextureIdentity);
            append(draw.programIdentity); append(draw.primitiveSet);
            append(draw.first); append(draw.count); append(draw.modelView);
            append(draw.projection); append(draw.textureMatrix); append(draw.blendTextureMatrix);
            append(draw.binNumber); append(draw.depthTest); append(draw.depthWrite);
            append(draw.depthCompare); append(draw.blendMode); append(draw.environmentRoute);
            append(draw.alphaTest); append(draw.alphaRef); append(draw.cullMode); append(draw.colorWriteMask);
            if (std::find(mKeys.begin(), mKeys.begin() + mKeyCount, key) != mKeys.begin() + mKeyCount)
                ++mRepeatFingerprints;
            else if (mKeyCount < mKeys.size())
                mKeys[mKeyCount++] = key;
            else
                ++mKeyOverflow;
            return accepted;
        }

        void reject(const Rejection& rejection) override
        {
            const auto reason = static_cast<std::size_t>(rejection.reason);
            if (reason < mRejections.size())
                ++mRejections[reason];
            ++mRejected;
            if (mLaterOrdinal == 0)
                traceNearbyRejection(rejection, mState, mMainScene);
            mNext.reject(rejection);
        }

        void finish(osgUtil::RenderBin& bin, osg::RenderInfo& info,
            const ExtractionStats& extraction, bool finished)
        {
            auto& diagnostic = Renderer::nearbyRenderDiagnostic;
            const auto* stage = bin.getStage();
            const auto* camera = stage != nullptr && stage->getCamera() != nullptr
                ? stage->getCamera() : info.getCurrentCamera();
            double fov = 0, aspect = 0, nearPlane = 0, farPlane = 0;
            const bool perspective = camera != nullptr
                && camera->getProjectionMatrixAsPerspective(fov, aspect, nearPlane, farPlane);
            if (mLaterOrdinal == 0 && diagnostic.takeFirstTerrainSkipRequest(mMainScene && perspective,
                    mTerrainBase + mTerrainBlend, mSkipped))
            {
                std::printf("OPENMW_PS3_WP1304_FIRST_TERRAIN_SKIP schema=1 frame=%u "
                    "main_scene=1 main_terrain_frames_before=0 skipped_total=%u complete=%u %s\n",
                    diagnostic.frame.load(), mSkipped, mFirstSkipComplete ? 1U : 0U, mFirstSkip.data());
                std::fflush(stdout);
            }
            if (mLaterOrdinal == 0 && finished)
                diagnostic.observeTerrain(perspective, mMainScene, mTerrainBase + mTerrainBlend);
            const bool environment = mTerrainBase + mTerrainBlend + mSky + mWater != 0;
            if (mLaterOrdinal == 0 && ((!environment && diagnostic.mainTerrainFrames.load() == 0)
                || diagnostic.mainTerrainFrames.load() > 16))
                return;
            if (mLaterOrdinal != 0)
                Renderer::laterSceneDiagnostic.finishPass(diagnostic.frame.load(), mLaterOrdinal,
                    finished && perspective && mMainScene && mTerrainBase + mTerrainBlend != 0);
            const auto sample = mLaterOrdinal != 0 ? mLaterOrdinal : diagnostic.reserve(diagnostic.passSamples, 96);
            if (sample == 0)
                return;
            const auto& after = mResources.stats();
            const auto* viewport = stage != nullptr ? stage->getViewport() : nullptr;
            const auto* stamp = info.getState()->getFrameStamp();
            char name[81] = "none";
            if (camera != nullptr && !camera->getName().empty())
            {
                std::snprintf(name, sizeof(name), "%s", camera->getName().c_str());
                for (char& c : name)
                    if (c != '\0' && (static_cast<unsigned char>(c) <= 32 || c == '='))
                        c = '_';
            }
            std::printf("%s schema=2 sample=%u frame=%u osg_frame=%u "
                "active=%u camera=%p camera_name=%s main_scene=%u stage=%p bin=%d perspective=%u target=%d "
                "render_order=%d order_number=%d viewport=%d,%d,%d,%d near=%.3f far=%.3f "
                "bins=%u leaves=%u rejected=%u emitted=%u submitted=%u skipped=%u "
                "source_elements=%llu source_triangles=%llu unclassified_elements=%llu "
                "terrain_base=%u terrain_blend=%u terrain_weighted_base=%u water=%u sky=%u other=%u "
                "left=%u right=%u untagged=%u unique_fingerprints=%u repeat_fingerprints=%u key_overflow=%u "
                "geometry_uploads=%u texture_uploads=%u fog_start=%.3f fog_scale=%.9f "
                "callback_us=%llu main_terrain_frames=%u finish_ok=%u "
                "single_traversal_bins=%u single_traversal_leaves=%u single_traversal_submitted=%u "
                "particle_systems=%u particle_empty=%u particle_submitted=%u\n",
                mLaterOrdinal != 0 ? "OPENMW_PS3_WP1324_LATE_RENDER_PASS" : "OPENMW_PS3_WP1298_RENDER_PASS",
                sample, diagnostic.frame.load(), stamp != nullptr ? stamp->getFrameNumber() : 0,
                diagnostic.active.load() ? 1U : 0U, static_cast<const void*>(camera), name,
                mMainScene ? 1U : 0U,
                static_cast<const void*>(stage), bin.getBinNum(), perspective ? 1U : 0U,
                camera != nullptr ? static_cast<int>(camera->getRenderTargetImplementation()) : -1,
                camera != nullptr ? static_cast<int>(camera->getRenderOrder()) : -1,
                camera != nullptr ? camera->getRenderOrderNum() : 0,
                viewport != nullptr ? static_cast<int>(viewport->x()) : 0,
                viewport != nullptr ? static_cast<int>(viewport->y()) : 0,
                viewport != nullptr ? static_cast<int>(viewport->width()) : 0,
                viewport != nullptr ? static_cast<int>(viewport->height()) : 0, nearPlane, farPlane,
                extraction.binsVisited, extraction.leavesVisited, mRejected, mEmitted, mSubmitted, mSkipped,
                static_cast<unsigned long long>(mElements), static_cast<unsigned long long>(mSourceTriangles),
                static_cast<unsigned long long>(mUnclassifiedElements), mTerrainBase, mTerrainBlend,
                mTerrainWeightedBase, mWater, mSky, mOther, extraction.stereoLeftDrawsEmitted, extraction.stereoRightDrawsEmitted,
                extraction.untaggedDrawsEmitted, mKeyCount, mRepeatFingerprints, mKeyOverflow,
                after.geometryUploads - mBefore.geometryUploads, after.textureUploads - mBefore.textureUploads,
                static_cast<double>(mFogStart), static_cast<double>(mFogScale),
                static_cast<unsigned long long>(std::max<std::int64_t>(0, sysGetSystemTime() - mStarted)),
                diagnostic.mainTerrainFrames.load(), finished ? 1U : 0U,
                extraction.singleTraversalBins, extraction.singleTraversalLeaves, mSingleTraversalSubmitted,
                extraction.particleSystems, extraction.emptyParticleSystems, mParticleSubmitted);
            // Reuse the bounded scene samples and existing counters. Capacity
            // eviction is also counted as invalidation; subtract it to isolate
            // uploads caused by an image's modified count changing.
            const auto textureEvictions = after.textureCapacityEvictions - mBefore.textureCapacityEvictions;
            const auto textureInvalidations = after.textureInvalidations - mBefore.textureInvalidations;
            std::printf("OPENMW_PS3_WP1333_RESOURCE_PASS schema=1 sample=%u frame=%u main_scene=%u later=%u "
                "geometry_uploads=%u geometry_hits=%u geometry_invalidations=%u geometry_evictions=%u "
                "geometry_residents=%u geometry_bytes=%llu vertex_staging_bytes=%llu "
                "texture_uploads=%u texture_hits=%u texture_invalidations=%u texture_evictions=%u "
                "texture_image_changes=%u texture_residents=%u texture_bytes=%llu texture_staging_bytes=%llu "
                "texture_fallback_attempts=%u texture_fallbacks=%u\n",
                sample, diagnostic.frame.load(), mMainScene ? 1U : 0U, mLaterOrdinal != 0 ? 1U : 0U,
                after.geometryUploads - mBefore.geometryUploads, after.geometryHits - mBefore.geometryHits,
                after.geometryInvalidations - mBefore.geometryInvalidations,
                after.geometryCapacityEvictions - mBefore.geometryCapacityEvictions, after.geometryResidents,
                static_cast<unsigned long long>(after.residentGeometryBytes),
                static_cast<unsigned long long>(after.stagedVertexBytes - mBefore.stagedVertexBytes),
                after.textureUploads - mBefore.textureUploads, after.textureHits - mBefore.textureHits,
                textureInvalidations, textureEvictions, textureInvalidations - textureEvictions,
                after.textureResidents, static_cast<unsigned long long>(after.residentTextureBytes),
                static_cast<unsigned long long>(after.stagedTextureBytes - mBefore.stagedTextureBytes),
                after.compressedTextureFallbackAttempts - mBefore.compressedTextureFallbackAttempts,
                after.compressedTextureFallbacks - mBefore.compressedTextureFallbacks);
            for (std::size_t reason = 0; reason < mRejections.size(); ++reason)
                if (mRejections[reason] != 0)
                    std::printf("%s schema=1 sample=%u reason=%u count=%u\n",
                        mLaterOrdinal != 0 ? "OPENMW_PS3_WP1324_LATE_RENDER_REJECTION" : "OPENMW_PS3_WP1298_RENDER_REJECTION",
                        sample, static_cast<unsigned int>(reason), mRejections[reason]);
            std::fflush(stdout);
        }

    private:
        void traceParticleResult(const ResolvedDraw& draw, bool accepted, std::uint32_t submitted,
            std::uint32_t visitedBefore, std::uint32_t skippedBefore) const
        {
            auto& diagnostic = Renderer::nearbyRenderDiagnostic;
            if (!draw.particle || !mMainScene || !diagnostic.enabled.load() || !diagnostic.active.load()
                || diagnostic.mainTerrainFrames.load() >= 16)
                return;
            // Process-bounded, opt-in observations. Unlike the original first-
            // terrain skip record, this also sees particles that stream in later.
            static std::atomic<std::uint32_t> samples { 0 };
            const auto sample = Renderer::NearbyRenderDiagnostic::reserve(samples, 32);
            if (sample == 0)
                return;
            const auto visited = mResources.stats().drawsVisited - visitedBefore;
            const auto& mapping = mNext.lastProgramMapping();
            const auto* texture = draw.baseTexture;
            const auto* image = texture != nullptr ? texture->getImage() : nullptr;
            const auto textureName = nearbyDiagnosticName(image != nullptr ? image->getFileName().c_str() : nullptr);
            std::printf("OPENMW_PS3_WP1317_PARTICLE_SUBMISSION schema=1 sample=%u frame=%u "
                "main_terrain_frames_before=%u sequence=%llu geometry=%p accepted=%u submitted=%u "
                "resource_visited=%u resource_skipped=%u resource_status=%u backend_reason=%u "
                "mapping_status=%u program=%u program_sha=%.64s shaders=%u "
                "bin=%d count=%u vertices=%u colors=%u color_binding=%u normals=%u normal_binding=%u "
                "indexed=%u active_units=0x%016llx route=%u blend=%u depth_test=%u depth_write=%u "
                "depth_compare=%u alpha_test=%u alpha_ref=%.6f texture_name=%s "
                "texture_width=%d texture_height=%d pixel_format=%u data_type=%u min_filter=%u mag_filter=%u "
                "wrap_s=%u wrap_t=%u\n",
                sample, diagnostic.frame.load(), diagnostic.mainTerrainFrames.load(),
                static_cast<unsigned long long>(draw.sequence), static_cast<const void*>(draw.geometry),
                accepted ? 1U : 0U, submitted, visited, mResources.stats().drawsSkipped - skippedBefore,
                visited != 0 ? static_cast<unsigned int>(mResources.lastResourceStatus()) : 255U,
                visited != 0 ? static_cast<unsigned int>(mResources.lastBackendRejectReason()) : 255U,
                static_cast<unsigned int>(mapping.status),
                mapping.permutation != nullptr ? static_cast<unsigned int>(mapping.permutation->id) : 255U,
                mapping.openmwPermutationSha256.data(), mapping.attachedShaders, draw.binNumber, draw.count,
                draw.positions != nullptr ? static_cast<unsigned int>(draw.positions->size()) : 0U,
                draw.colors != nullptr ? draw.colors->getNumElements() : 0U,
                draw.colors != nullptr ? static_cast<unsigned int>(draw.colors->getBinding()) : 255U,
                draw.normals != nullptr ? static_cast<unsigned int>(draw.normals->size()) : 0U,
                draw.normals != nullptr ? static_cast<unsigned int>(draw.normals->getBinding()) : 255U,
                draw.indexed ? 1U : 0U, static_cast<unsigned long long>(draw.activeTextureUnitMask),
                static_cast<unsigned int>(draw.environmentRoute), static_cast<unsigned int>(draw.blendMode),
                draw.depthTest ? 1U : 0U, draw.depthWrite ? 1U : 0U,
                static_cast<unsigned int>(draw.depthCompare), draw.alphaTest ? 1U : 0U, draw.alphaRef, textureName.data(),
                image != nullptr ? image->s() : 0, image != nullptr ? image->t() : 0,
                image != nullptr ? image->getPixelFormat() : 0U, image != nullptr ? image->getDataType() : 0U,
                texture != nullptr ? static_cast<unsigned int>(texture->getFilter(osg::Texture::MIN_FILTER)) : 0U,
                texture != nullptr ? static_cast<unsigned int>(texture->getFilter(osg::Texture::MAG_FILTER)) : 0U,
                texture != nullptr ? static_cast<unsigned int>(texture->getWrap(osg::Texture::WRAP_S)) : 0U,
                texture != nullptr ? static_cast<unsigned int>(texture->getWrap(osg::Texture::WRAP_T)) : 0U);
            std::fflush(stdout);
        }

    public:
        static bool isMainScene(osgUtil::RenderBin& bin, osg::RenderInfo& info)
        {
            const auto* stage = bin.getStage();
            const auto* camera = stage != nullptr && stage->getCamera() != nullptr
                ? stage->getCamera() : info.getCurrentCamera();
            double fov = 0, aspect = 0, nearPlane = 0, farPlane = 0;
            return camera != nullptr && Renderer::NearbyRenderDiagnostic::isMainSceneCamera(
                camera->getProjectionMatrixAsPerspective(fov, aspect, nearPlane, farPlane),
                info.getView() != nullptr && camera == info.getView()->getCamera(), camera->getName());
        }

    private:
        FiniteShaderDrawSink& mNext;
        OsgNativeResourceSink& mResources;
        osg::State& mState;
        bool mMainScene;
        NativeResourceSinkStats mBefore;
        std::int64_t mStarted;
        std::uint32_t mLaterOrdinal;
        std::array<std::uint64_t, 1024> mKeys {};
        std::array<std::uint32_t, 64> mRejections {};
        std::uint32_t mKeyCount = 0, mRepeatFingerprints = 0, mKeyOverflow = 0;
        std::uint32_t mRejected = 0, mEmitted = 0, mSubmitted = 0, mSkipped = 0;
        std::uint32_t mTerrainBase = 0, mTerrainBlend = 0, mWater = 0, mSky = 0, mOther = 0;
        std::uint32_t mTerrainWeightedBase = 0;
        std::uint32_t mSingleTraversalSubmitted = 0;
        std::uint32_t mParticleSubmitted = 0;
        std::uint64_t mElements = 0, mSourceTriangles = 0, mUnclassifiedElements = 0;
        float mFogStart = 0, mFogScale = 0;
        std::array<char, 1536> mFirstSkip {};
        bool mFirstSkipComplete = false;
    };
}
