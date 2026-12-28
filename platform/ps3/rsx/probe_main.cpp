#include "RsxRenderDevice.hpp"
#include "LegacyGlRsxCommandSink.hpp"

#include "../renderer/FrontendComparison.hpp"
#include "../shader_pack/ShaderPackRegistry.hpp"

#include <cstdio>
#include <sys/systime.h>

namespace
{
    std::uint64_t microsecondClock()
    {
        return static_cast<std::uint64_t>(sysGetSystemTime());
    }
}

int main()
{
#ifdef OPENMW_PS3_COMPRESSED_TEXTURE_PROBE
    std::printf("OPENMW_PS3_RSX_COMPRESSED_PROBE_BEGIN schema=1\n");
    OpenMWPS3::Rsx::RsxRenderDevice compressedDevice;
    if (!compressedDevice.initialize())
    {
        std::printf("OPENMW_PS3_RSX_COMPRESSED_PROBE_FAIL stage=initialize\n");
        return 1;
    }
    OpenMWPS3::Rsx::CompressedTextureProbeResult compressedOnly;
    const bool compressedOnlyPassed
        = compressedDevice.runCompressedTextureProbe(compressedOnly);
    std::printf(
        "OPENMW_PS3_RSX_COMPRESSED_TEXTURE_RESULT passed=%u frames=%u shader=%u "
        "indexed=%u dxt1=%u dxt23=%u dxt45=%u mip=%u "
        "dxt1_pixels=0x%08x,0x%08x,0x%08x "
        "dxt23_pixels=0x%08x,0x%08x,0x%08x "
        "dxt45_pixels=0x%08x,0x%08x,0x%08x hash=0x%016llx\n",
        compressedOnlyPassed ? 1U : 0U,
        compressedOnly.framesPresented,
        compressedOnly.texturedShadersLoaded ? 1U : 0U,
        compressedOnly.indexedDrawSubmitted ? 1U : 0U,
        compressedOnly.dxt1ByteOrderPassed ? 1U : 0U,
        compressedOnly.dxt23ByteOrderPassed ? 1U : 0U,
        compressedOnly.dxt45ByteOrderPassed ? 1U : 0U,
        compressedOnly.mipSamplingPassed ? 1U : 0U,
        compressedOnly.mipPixels[0],
        compressedOnly.mipPixels[1],
        compressedOnly.mipPixels[2],
        compressedOnly.dxt23MipPixels[0],
        compressedOnly.dxt23MipPixels[1],
        compressedOnly.dxt23MipPixels[2],
        compressedOnly.dxt45MipPixels[0],
        compressedOnly.dxt45MipPixels[1],
        compressedOnly.dxt45MipPixels[2],
        static_cast<unsigned long long>(compressedOnly.textureSampleHash));
    compressedDevice.shutdown();
    if (!compressedOnlyPassed)
    {
        std::printf("OPENMW_PS3_RSX_COMPRESSED_PROBE_FAIL stage=compressed_mipmap\n");
        return 2;
    }
    std::printf("OPENMW_PS3_RSX_COMPRESSED_PROBE_END failures=0\n");
    return 0;
#endif

    std::printf("OPENMW_PS3_RSX_PROBE_BEGIN schema=12 stage=frontend_comparison\n");

    OpenMWPS3::ShaderPack::ValidationResult shaderPack;
    const bool shaderPackPassed = OpenMWPS3::ShaderPack::validateEmbeddedPack(shaderPack);
    std::printf(
        "OPENMW_PS3_SHADER_PACK_RESULT passed=%u programs=%u artifacts=%u bytes=%u "
        "vertex_ucode=%u fragment_ucode=%u vertex_constants=%u fragment_constants=%u "
        "vertex_attributes=%u fragment_samplers=%u unknown_rejected=%u hash=0x%016llx\n",
        shaderPackPassed ? 1U : 0U,
        shaderPack.programs,
        shaderPack.artifacts,
        shaderPack.embeddedBytes,
        shaderPack.vertexUCodeBytes,
        shaderPack.fragmentUCodeBytes,
        shaderPack.vertexConstants,
        shaderPack.fragmentConstants,
        shaderPack.vertexAttributes,
        shaderPack.fragmentSamplers,
        shaderPack.unknownPermutationRejected ? 1U : 0U,
        static_cast<unsigned long long>(shaderPack.fnv1a64));
    if (!shaderPackPassed)
    {
        std::printf("OPENMW_PS3_RSX_PROBE_FAIL stage=offline_shader_pack\n");
        return 6;
    }

    OpenMWPS3::Renderer::ComparisonResult frontends;
    const bool frontendsPassed
        = OpenMWPS3::Renderer::runFrontendComparison(&microsecondClock, 128, frontends);
    std::printf(
        "OPENMW_PS3_FRONTEND_RESULT passed=%u iterations=%u compatibility_bytes=%u direct_bytes=%u "
        "event_bytes=%u record_bytes=%u "
        "invalid_compatibility_rejected=%u invalid_direct_rejected=%u guard=0x%016llx\n",
        frontendsPassed ? 1U : 0U,
        frontends.iterations,
        frontends.compatibilityObjectBytes,
        frontends.directObjectBytes,
        frontends.compatibilityEventBytes,
        frontends.directRecordBytes,
        frontends.invalidCompatibilityRejected ? 1U : 0U,
        frontends.invalidDirectRecordRejected ? 1U : 0U,
        static_cast<unsigned long long>(frontends.benchmarkGuard));
    for (const OpenMWPS3::Renderer::WorkloadComparison& workload : frontends.workloads)
    {
        std::printf(
            "OPENMW_PS3_FRONTEND_WORKLOAD name=%s passed=%u draws=%u mapped=%u events=%u records=%u "
            "event_data_bytes=%u record_data_bytes=%u redundant=%u hash=0x%016llx "
            "compatibility_us=%llu direct_us=%llu\n",
            workload.name,
            workload.passed ? 1U : 0U,
            workload.draws,
            workload.mappedDraws,
            workload.compatibilityEvents,
            workload.directRecords,
            workload.compatibilityInputBytes,
            workload.directInputBytes,
            workload.redundantAssignments,
            static_cast<unsigned long long>(workload.commandHash),
            static_cast<unsigned long long>(workload.compatibilityMicroseconds),
            static_cast<unsigned long long>(workload.directMicroseconds));
    }
    if (!frontendsPassed)
    {
        std::printf("OPENMW_PS3_RSX_PROBE_FAIL stage=frontend_comparison\n");
        return 7;
    }

    OpenMWPS3::Rsx::RsxRenderDevice device;
    if (!device.initialize())
    {
        std::printf("OPENMW_PS3_RSX_PROBE_FAIL stage=initialize\n");
        return 1;
    }
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE initialized=1\n");

    OpenMWPS3::Rsx::LegacyGlRsxCommandSink legacySink(device);
    OpenMWPS3::Rsx::LegacyGlRsxProbeResult legacy;
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE legacy_gl_sink_begin=1\n");
    const bool legacyPassed = legacySink.runContractProbe(legacy);
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE legacy_gl_sink_end=1\n");
    std::printf(
        "OPENMW_PS3_LEGACY_GL_RSX_RESULT passed=%u installed=%u coordinates=%u "
        "packing=%u readback=%u invalid_rejected=%u no_flip=%u gl_error=0x%04x "
        "forwarded=%u boundary_rejected=%u viewport=%u,%u,%u,%u "
        "scissor=%u,%u,%u,%u clear=0x%08x depth_stencil=0x%08x mask=0x%08x "
        "background=0x%08x expected_background=0x%08x scissor_pixel=0x%08x "
        "expected_scissor=0x%08x flushes=%u finishes=%u sink_rejected=%u\n",
        legacyPassed ? 1U : 0U,
        legacy.installed ? 1U : 0U,
        legacy.coordinateConversionPassed ? 1U : 0U,
        legacy.clearPackingPassed ? 1U : 0U,
        legacy.readbackPassed ? 1U : 0U,
        legacy.invalidCommandsRejected ? 1U : 0U,
        legacy.noFlipSubmitted ? 1U : 0U,
        legacy.glError,
        legacy.boundary.forwardedCommands,
        legacy.boundary.rejectedCommands,
        legacy.sink.viewportX, legacy.sink.viewportY,
        legacy.sink.viewportWidth, legacy.sink.viewportHeight,
        legacy.sink.scissorX, legacy.sink.scissorY,
        legacy.sink.scissorWidth, legacy.sink.scissorHeight,
        legacy.sink.clearColor, legacy.sink.clearDepthStencil,
        legacy.sink.clearMask,
        legacy.backgroundPixel, legacy.expectedBackground,
        legacy.scissorPixel, legacy.expectedScissor,
        legacy.sink.flushCommands, legacy.sink.finishCommands,
        legacy.sink.rejectedCommands);
    if (!legacyPassed)
    {
        device.shutdown();
        std::printf("OPENMW_PS3_RSX_PROBE_FAIL stage=legacy_gl_sink\n");
        return 13;
    }

#ifdef OPENMW_PS3_FRAME_PACKED_PROBE
    OpenMWPS3::Rsx::FramePackedStereoProbeResult stereo;
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE frame_packed_begin=1\n");
    const bool stereoPassed = device.runFramePackedStereoProbe(stereo);
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE frame_packed_end=1\n");
    std::printf(
        "OPENMW_PS3_FRAME_PACKED_RESULT passed=%u requested=%u available=%u "
        "baseline_720=%u configured=%u layout=%u pass_order=%u zero_two_passes=%u "
        "depth_policy=%u eye_identity=%u isolation=%u one_flip=%u image_dumped=%u result_file=%u "
        "availability_code=%d configure_result=%d baseline_resolution=0x%02x "
        "configured_resolution=0x%02x surface=%ux%u eye=%ux%u "
        "blanking=%u+%u eye_y=%u,%u eye_passes=%u pairs=%u flips=%u "
        "left_clear=0x%08x left_draw=0x%08x right_clear=0x%08x right_draw=0x%08x "
        "blanking_pixels=0x%08x,0x%08x,0x%08x hash=0x%016llx dump_bytes=%llu "
        "zero_offsets=%.6f,%.6f depth_default=%.3f depth_max=%.3f\n",
        stereoPassed ? 1U : 0U,
        stereo.requested ? 1U : 0U,
        stereo.modeAvailable ? 1U : 0U,
        stereo.baseline720 ? 1U : 0U,
        stereo.modeConfigured ? 1U : 0U,
        stereo.layoutMatched ? 1U : 0U,
        stereo.passOrderCorrect ? 1U : 0U,
        stereo.zeroDepthKeepsTwoPasses ? 1U : 0U,
        stereo.depthPolicyPassed ? 1U : 0U,
        stereo.eyeIdentityPassed ? 1U : 0U,
        stereo.viewportScissorIsolationPassed ? 1U : 0U,
        stereo.oneFlipPerPair ? 1U : 0U,
        stereo.imageDumped ? 1U : 0U,
        stereo.textResultWritten ? 1U : 0U,
        static_cast<int>(stereo.availabilityCode),
        static_cast<int>(stereo.configureResult),
        stereo.baselineResolution,
        stereo.configuredResolution,
        stereo.surfaceWidth,
        stereo.surfaceHeight,
        stereo.eyeWidth,
        stereo.eyeHeight,
        stereo.blankingY,
        stereo.blankingHeight,
        stereo.leftEyeY,
        stereo.rightEyeY,
        stereo.eyePasses,
        stereo.stereoPairsPresented,
        stereo.flipsSubmitted,
        stereo.leftEyeClearPixel,
        stereo.leftEyeDrawPixel,
        stereo.rightEyeClearPixel,
        stereo.rightEyeDrawPixel,
        stereo.blankingPixels[0],
        stereo.blankingPixels[1],
        stereo.blankingPixels[2],
        static_cast<unsigned long long>(stereo.sampleHash),
        static_cast<unsigned long long>(stereo.dumpBytes),
        static_cast<double>(stereo.zeroDepthLeftOffset),
        static_cast<double>(stereo.zeroDepthRightOffset),
        static_cast<double>(stereo.defaultDepthScale),
        static_cast<double>(stereo.maximumDepthScale));
    device.shutdown();
    if (!stereo.modeAvailable)
    {
        std::printf(
            "OPENMW_PS3_RSX_PROBE_END failures=0 limitation=frame_packed_mode_unavailable\n");
        return 0;
    }
    if (!stereo.baseline720)
    {
        std::printf(
            "OPENMW_PS3_RSX_PROBE_END failures=0 limitation=requires_720p_baseline_for_safe_restore\n");
        return 0;
    }
    if (!stereoPassed)
    {
        std::printf("OPENMW_PS3_RSX_PROBE_FAIL stage=frame_packed_stereo\n");
        return 12;
    }
    std::printf("OPENMW_PS3_RSX_PROBE_END failures=0 frame_packed=1\n");
    return 0;
#endif

    OpenMWPS3::Rsx::ProbeResult result;
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE render_begin=1\n");
    const bool clearPassed = device.runClearTriangleProbe(16, result);
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE render_end=1\n");
    std::printf(
        "OPENMW_PS3_RSX_PROBE_RESULT passed=%u width=%u height=%u frames=%u "
        "shader=%u triangle=%u samples=%u non_clear=%u clear=0x%08x hash=0x%016llx\n",
        clearPassed ? 1U : 0U,
        result.width,
        result.height,
        result.framesPresented,
        result.shaderLoaded ? 1U : 0U,
        result.triangleSubmitted ? 1U : 0U,
        result.sampledPixels,
        result.nonClearSamples,
        result.observedClearPixel,
        static_cast<unsigned long long>(result.sampleHash));
    if (!clearPassed)
    {
        device.shutdown();
        std::printf("OPENMW_PS3_RSX_PROBE_FAIL stage=readback\n");
        return 2;
    }

    OpenMWPS3::Rsx::TextureStateProbeResult extended;
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE texture_state_begin=1\n");
    const bool extendedPassed = device.runTextureStateProbe(extended);
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE texture_state_end=1\n");
    std::printf(
        "OPENMW_PS3_RSX_TEXTURE_RESULT passed=%u frames=%u shader=%u indexed=%u mip=%u "
        "mip0=0x%08x mip1=0x%08x mip2=0x%08x hash=0x%016llx\n",
        extendedPassed ? 1U : 0U,
        extended.framesPresented,
        extended.texturedShadersLoaded ? 1U : 0U,
        extended.indexedDrawSubmitted ? 1U : 0U,
        extended.mipSamplingPassed ? 1U : 0U,
        extended.mipPixels[0],
        extended.mipPixels[1],
        extended.mipPixels[2],
        static_cast<unsigned long long>(extended.textureSampleHash));
    std::printf(
        "OPENMW_PS3_RSX_STATE_RESULT passed=%u scissor=%u blend=%u depth=%u cull=%u viewport=%u alpha=%u "
        "scissor_in=0x%08x scissor_out=0x%08x blend_px=0x%08x depth_px=0x%08x "
        "cull_in=0x%08x cull_out=0x%08x viewport_in=0x%08x viewport_out=0x%08x "
        "alpha_reject=0x%08x alpha_pass=0x%08x "
        "hash=0x%016llx\n",
        extendedPassed ? 1U : 0U,
        extended.scissorPassed ? 1U : 0U,
        extended.blendPassed ? 1U : 0U,
        extended.depthPassed ? 1U : 0U,
        extended.cullPassed ? 1U : 0U,
        extended.viewportPassed ? 1U : 0U,
        extended.alphaTestPassed ? 1U : 0U,
        extended.scissorInsidePixel,
        extended.scissorOutsidePixel,
        extended.blendPixel,
        extended.depthPixel,
        extended.cullVisiblePixel,
        extended.cullRejectedPixel,
        extended.viewportInsidePixel,
        extended.viewportOutsidePixel,
        extended.alphaRejectedPixel,
        extended.alphaPassedPixel,
        static_cast<unsigned long long>(extended.stateSampleHash));
    if (!extendedPassed)
    {
        device.shutdown();
        std::printf("OPENMW_PS3_RSX_PROBE_FAIL stage=texture_index_state\n");
        return 3;
    }

    OpenMWPS3::Rsx::CompressedTextureProbeResult compressed;
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE compressed_texture_begin=1\n");
    const bool compressedPassed = device.runCompressedTextureProbe(compressed);
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE compressed_texture_end=1\n");
    std::printf(
        "OPENMW_PS3_RSX_COMPRESSED_TEXTURE_RESULT passed=%u frames=%u shader=%u "
        "indexed=%u dxt1=%u dxt23=%u dxt45=%u mip=%u "
        "dxt1_pixels=0x%08x,0x%08x,0x%08x "
        "dxt23_pixels=0x%08x,0x%08x,0x%08x "
        "dxt45_pixels=0x%08x,0x%08x,0x%08x hash=0x%016llx\n",
        compressedPassed ? 1U : 0U,
        compressed.framesPresented,
        compressed.texturedShadersLoaded ? 1U : 0U,
        compressed.indexedDrawSubmitted ? 1U : 0U,
        compressed.dxt1ByteOrderPassed ? 1U : 0U,
        compressed.dxt23ByteOrderPassed ? 1U : 0U,
        compressed.dxt45ByteOrderPassed ? 1U : 0U,
        compressed.mipSamplingPassed ? 1U : 0U,
        compressed.mipPixels[0],
        compressed.mipPixels[1],
        compressed.mipPixels[2],
        compressed.dxt23MipPixels[0],
        compressed.dxt23MipPixels[1],
        compressed.dxt23MipPixels[2],
        compressed.dxt45MipPixels[0],
        compressed.dxt45MipPixels[1],
        compressed.dxt45MipPixels[2],
        static_cast<unsigned long long>(compressed.textureSampleHash));
    if (!compressedPassed)
    {
        device.shutdown();
        std::printf("OPENMW_PS3_RSX_PROBE_FAIL stage=compressed_texture\n");
        return 14;
    }

    OpenMWPS3::Rsx::NativeWorldBackendProbeResult nativeWorld;
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE native_world_begin=1\n");
    const bool nativeWorldPassed = device.runNativeWorldBackendProbe(nativeWorld);
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE native_world_end=1\n");
    std::printf(
        "OPENMW_PS3_NATIVE_WORLD_RESULT passed=%u initialized=%u geometry=%u texture=%u "
        "frame_textures=%u frame_state=%u late_state_rejected=%u valid_draw=%u "
        "invalid_rejected=%u stale_rejected=%u image=%u "
        "width=%u height=%u clear=0x%08x center=0x%08x geometry_uploads=%u texture_uploads=%u "
        "frame_registrations=%u frame_lookups=%u frame_hits=%u frame_misses=%u "
        "draws=%u rejected=%u retirements=%u retirement_fences=%u retirement_reclaims=%u "
        "retirement_stalls=%u geometry_before=%llu texture_before=%llu "
        "geometry_after=%llu texture_after=%llu allocated_geometry_before=%llu "
        "allocated_texture_before=%llu allocated_geometry_after=%llu "
        "allocated_texture_after=%llu\n",
        nativeWorldPassed ? 1U : 0U,
        nativeWorld.backendInitialized ? 1U : 0U,
        nativeWorld.geometryUploaded ? 1U : 0U,
        nativeWorld.textureUploaded ? 1U : 0U,
        nativeWorld.frameTexturesResolved ? 1U : 0U,
        nativeWorld.frameStateUpdated ? 1U : 0U,
        nativeWorld.lateFrameStateRejected ? 1U : 0U,
        nativeWorld.validPacketSubmitted ? 1U : 0U,
        nativeWorld.invalidPacketRejected ? 1U : 0U,
        nativeWorld.staleHandlesRejected ? 1U : 0U,
        nativeWorld.imagePassed ? 1U : 0U,
        nativeWorld.width,
        nativeWorld.height,
        nativeWorld.clearPixel,
        nativeWorld.centerPixel,
        nativeWorld.geometryUploads,
        nativeWorld.textureUploads,
        nativeWorld.frameTextureRegistrations,
        nativeWorld.frameTextureLookups,
        nativeWorld.frameTextureHits,
        nativeWorld.frameTextureMisses,
        nativeWorld.drawsSubmitted,
        nativeWorld.drawsRejected,
        nativeWorld.resourceRetirements,
        nativeWorld.retirementFences,
        nativeWorld.retirementReclaims,
        nativeWorld.retirementStalls,
        static_cast<unsigned long long>(nativeWorld.residentGeometryBytesBeforeRelease),
        static_cast<unsigned long long>(nativeWorld.residentTextureBytesBeforeRelease),
        static_cast<unsigned long long>(nativeWorld.residentGeometryBytesAfterRelease),
        static_cast<unsigned long long>(nativeWorld.residentTextureBytesAfterRelease),
        static_cast<unsigned long long>(nativeWorld.allocatedGeometryBytesBeforeReclaim),
        static_cast<unsigned long long>(nativeWorld.allocatedTextureBytesBeforeReclaim),
        static_cast<unsigned long long>(nativeWorld.allocatedGeometryBytesAfterReclaim),
        static_cast<unsigned long long>(nativeWorld.allocatedTextureBytesAfterReclaim));
    if (!nativeWorldPassed)
    {
        device.shutdown();
        std::printf("OPENMW_PS3_RSX_PROBE_FAIL stage=native_world_backend\n");
        return 9;
    }

    OpenMWPS3::Rsx::NativeUiBackendProbeResult nativeUi;
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE native_ui_begin=1\n");
    const bool nativeUiPassed = device.runNativeUiBackendProbe(nativeUi);
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE native_ui_end=1\n");
    std::printf(
        "OPENMW_PS3_NATIVE_UI_RESULT passed=%u binding=%u lifecycle=%u frame_begin=%u "
        "duplicate_begin=%u presented=%u inactive_present_rejected=%u one_flip=%u "
        "geometry=%u texture=%u invalid_rejected=%u valid_draw=%u scissor=%u image=%u size=%ux%u "
        "clear=0x%08x center=0x%08x outside=0x%08x geometry_uploads=%u "
        "texture_uploads=%u ui_draws=%u rejected=%u\n",
        nativeUiPassed ? 1U : 0U,
        nativeUi.bindingInstalled ? 1U : 0U,
        nativeUi.frameLifecycleInstalled ? 1U : 0U,
        nativeUi.frameBegun ? 1U : 0U,
        nativeUi.duplicateBeginIdempotent ? 1U : 0U,
        nativeUi.framePresented ? 1U : 0U,
        nativeUi.inactivePresentRejected ? 1U : 0U,
        nativeUi.exactlyOneFlip ? 1U : 0U,
        nativeUi.geometryUploaded ? 1U : 0U,
        nativeUi.textureUploaded ? 1U : 0U,
        nativeUi.invalidPacketRejected ? 1U : 0U,
        nativeUi.validPacketSubmitted ? 1U : 0U,
        nativeUi.scissorPassed ? 1U : 0U,
        nativeUi.imagePassed ? 1U : 0U,
        nativeUi.width,
        nativeUi.height,
        nativeUi.clearPixel,
        nativeUi.centerPixel,
        nativeUi.outsidePixel,
        nativeUi.geometryUploads,
        nativeUi.textureUploads,
        nativeUi.uiDrawsSubmitted,
        nativeUi.drawsRejected);
    if (!nativeUiPassed)
    {
        device.shutdown();
        std::printf("OPENMW_PS3_RSX_PROBE_FAIL stage=native_ui_backend\n");
        return 13;
    }

    OpenMWPS3::Rsx::NativeShadowCascadeProbeResult shadowCascades;
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE shadow_cascades_begin=1\n");
    const bool shadowCascadesPassed
        = device.runNativeShadowCascadeProbe(shadowCascades);
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE shadow_cascades_end=1\n");
    std::printf(
        "OPENMW_PS3_SHADOW_CASCADE_RESULT passed=%u targets=%u frame_textures=%u frame_graph=%u neutral=%u "
        "shader=%u alpha=%u distinct_depth=%u size=%ux%u passes=%u draws=%u rejected=%u "
        "registrations=%u offsets=0x%08x,0x%08x,0x%08x "
        "transparent=0x%08x,0x%08x,0x%08x opaque=0x%08x,0x%08x,0x%08x "
        "hashes=0x%016llx,0x%016llx,0x%016llx\n",
        shadowCascadesPassed ? 1U : 0U,
        shadowCascades.targetsDistinct ? 1U : 0U,
        shadowCascades.frameTexturesResolved ? 1U : 0U,
        shadowCascades.frameGraphHandoffPassed ? 1U : 0U,
        shadowCascades.neutralFallbackPassed ? 1U : 0U,
        shadowCascades.shadowShaderSubmitted ? 1U : 0U,
        shadowCascades.alphaCutoutPassed ? 1U : 0U,
        shadowCascades.cascadeDepthsDistinct ? 1U : 0U,
        shadowCascades.width,
        shadowCascades.height,
        shadowCascades.cascadePasses,
        shadowCascades.casterDraws,
        shadowCascades.drawsRejected,
        shadowCascades.frameTextureRegistrations,
        shadowCascades.mapOffsets[0],
        shadowCascades.mapOffsets[1],
        shadowCascades.mapOffsets[2],
        shadowCascades.transparentSamples[0],
        shadowCascades.transparentSamples[1],
        shadowCascades.transparentSamples[2],
        shadowCascades.opaqueSamples[0],
        shadowCascades.opaqueSamples[1],
        shadowCascades.opaqueSamples[2],
        static_cast<unsigned long long>(shadowCascades.mapHashes[0]),
        static_cast<unsigned long long>(shadowCascades.mapHashes[1]),
        static_cast<unsigned long long>(shadowCascades.mapHashes[2]));
    if (!shadowCascadesPassed)
    {
        device.shutdown();
        std::printf("OPENMW_PS3_RSX_PROBE_FAIL stage=shadow_cascades\n");
        return 11;
    }

#ifdef OPENMW_PS3_HAVE_LIVE_WORLD_FIXTURE
    OpenMWPS3::Rsx::LiveWorldCaptureProbeResult liveWorld;
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE live_world_begin=1\n");
    const bool liveWorldPassed = device.runLiveWorldCaptureProbe(liveWorld);
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE live_world_end=1\n");
    std::printf(
        "OPENMW_PS3_LIVE_WORLD_RESULT passed=%u fixture=%u shadow_fixture=%u "
        "shadow_replay=%u shadow_maps=%u shadow_maps_distinct=%u frame_textures=%u replay=%u "
        "image=%u dumped=%u width=%u height=%u geometry=%u textures=%u packets=%u "
        "triangles=%u shadow_geometry=%u shadow_textures=%u shadow_packets_per_pass=%u "
        "shadow_triangles_per_pass=%u shadow_passes=%u shadow_draws=%u world_draws=%u "
        "shadow_pass_changed=%u,%u shadow_pass_hashes=0x%016llx,0x%016llx "
        "shadow_nonwhite=%u,%u,%u shadow_hashes=0x%016llx,0x%016llx,0x%016llx "
        "samples=%u non_clear=%u clear=0x%08x center=0x%08x "
        "geometry_uploads=%u texture_uploads=%u draws=%u rejected=%u submission_flushes=%u "
        "submission_stalls=%u packet_rotations=%u "
        "frame_registrations=%u retirements=%u reclaims=%u stalls=%u "
        "fixture_bytes=%llu replay_bytes=%llu shadow_fixture_bytes=%llu "
        "shadow_replay_bytes=%llu sample_hash=0x%016llx "
        "image_hash=0x%016llx dump_bytes=%llu resident_geometry_after=%llu "
        "resident_texture_after=%llu allocated_geometry_after=%llu "
        "allocated_texture_after=%llu\n",
        liveWorldPassed ? 1U : 0U,
        liveWorld.fixtureValid ? 1U : 0U,
        liveWorld.shadowFixtureValid ? 1U : 0U,
        liveWorld.shadowReplayPassed ? 1U : 0U,
        liveWorld.shadowMapsPopulated ? 1U : 0U,
        liveWorld.shadowMapsDistinct ? 1U : 0U,
        liveWorld.frameTexturesResolved ? 1U : 0U,
        liveWorld.replayPassed ? 1U : 0U,
        liveWorld.imagePassed ? 1U : 0U,
        liveWorld.imageDumped ? 1U : 0U,
        liveWorld.width,
        liveWorld.height,
        liveWorld.geometry,
        liveWorld.textures,
        liveWorld.packets,
        liveWorld.triangles,
        liveWorld.shadowGeometry,
        liveWorld.shadowTextures,
        liveWorld.shadowPacketsPerPass,
        liveWorld.shadowTrianglesPerPass,
        liveWorld.shadowCascadePasses,
        liveWorld.shadowCasterDraws,
        liveWorld.worldDrawsSubmitted,
        liveWorld.shadowPassChangedPixels[0],
        liveWorld.shadowPassChangedPixels[1],
        static_cast<unsigned long long>(liveWorld.shadowPassHashes[0]),
        static_cast<unsigned long long>(liveWorld.shadowPassHashes[1]),
        liveWorld.shadowNonWhitePixels[0],
        liveWorld.shadowNonWhitePixels[1],
        liveWorld.shadowNonWhitePixels[2],
        static_cast<unsigned long long>(liveWorld.shadowMapHashes[0]),
        static_cast<unsigned long long>(liveWorld.shadowMapHashes[1]),
        static_cast<unsigned long long>(liveWorld.shadowMapHashes[2]),
        liveWorld.sampledPixels,
        liveWorld.nonClearSamples,
        liveWorld.clearPixel,
        liveWorld.centerPixel,
        liveWorld.geometryUploads,
        liveWorld.textureUploads,
        liveWorld.drawsSubmitted,
        liveWorld.drawsRejected,
        liveWorld.submissionFlushes,
        liveWorld.submissionStalls,
        liveWorld.packetBoundaryRotations,
        liveWorld.frameTextureRegistrations,
        liveWorld.resourceRetirements,
        liveWorld.retirementReclaims,
        liveWorld.retirementStalls,
        static_cast<unsigned long long>(liveWorld.fixtureBytes),
        static_cast<unsigned long long>(liveWorld.replayBytes),
        static_cast<unsigned long long>(liveWorld.shadowFixtureBytes),
        static_cast<unsigned long long>(liveWorld.shadowReplayBytes),
        static_cast<unsigned long long>(liveWorld.sampleHash),
        static_cast<unsigned long long>(liveWorld.imageHash),
        static_cast<unsigned long long>(liveWorld.dumpBytes),
        static_cast<unsigned long long>(liveWorld.residentGeometryAfter),
        static_cast<unsigned long long>(liveWorld.residentTextureAfter),
        static_cast<unsigned long long>(liveWorld.allocatedGeometryAfter),
        static_cast<unsigned long long>(liveWorld.allocatedTextureAfter));
    if (!liveWorldPassed)
    {
        device.shutdown();
        std::printf("OPENMW_PS3_RSX_PROBE_FAIL stage=live_world\n");
        return 10;
    }
#endif

#ifdef OPENMW_PS3_HAVE_NIF_SCENE_FIXTURE
    // Run the active work-package gate before the older render-target stress
    // sequence so RPCS3-specific offscreen-copy flakiness cannot erase its
    // guest-memory image evidence.
    OpenMWPS3::Rsx::NifSceneProbeResult nifScene;
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE nif_scene_begin=1\n");
    const bool nifScenePassed = device.runNifSceneProbe(nifScene);
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE nif_scene_end=1\n");
    std::printf(
        "OPENMW_PS3_NIF_SCENE_RESULT passed=%u fixture=%u shader=%u extracted=%u replayed=%u "
        "image=%u dumped=%u width=%u height=%u source_shapes=%u rendered_shapes=%u excluded_shapes=%u "
        "vertices=%u indices=%u triangles=%u textures=%u draws=%u rsx_batches=%u samples=%u non_clear=%u "
        "clear=0x%08x center=0x%08x extraction_iterations=%u extraction_us=%llu "
        "replay_iterations=%u replay_us=%llu record_hash=0x%016llx replay_hash=0x%016llx "
        "sample_hash=0x%016llx image_hash=0x%016llx vertex_bytes=%llu index_bytes=%llu "
        "texture_bytes=%llu dump_bytes=%llu\n",
        nifScenePassed ? 1U : 0U,
        nifScene.fixtureValid ? 1U : 0U,
        nifScene.shaderLoaded ? 1U : 0U,
        nifScene.recordsExtracted ? 1U : 0U,
        nifScene.recordsReplayed ? 1U : 0U,
        nifScene.imagePassed ? 1U : 0U,
        nifScene.imageDumped ? 1U : 0U,
        nifScene.width,
        nifScene.height,
        nifScene.sourceShapes,
        nifScene.renderedShapes,
        nifScene.excludedShapes,
        nifScene.vertices,
        nifScene.indices,
        nifScene.triangles,
        nifScene.textures,
        nifScene.draws,
        nifScene.rsxBatches,
        nifScene.sampledPixels,
        nifScene.nonClearSamples,
        nifScene.clearPixel,
        nifScene.centerPixel,
        nifScene.extractionIterations,
        static_cast<unsigned long long>(nifScene.extractionMicroseconds),
        nifScene.replayIterations,
        static_cast<unsigned long long>(nifScene.replayMicroseconds),
        static_cast<unsigned long long>(nifScene.recordHash),
        static_cast<unsigned long long>(nifScene.replayHash),
        static_cast<unsigned long long>(nifScene.sampleHash),
        static_cast<unsigned long long>(nifScene.imageHash),
        static_cast<unsigned long long>(nifScene.vertexBytes),
        static_cast<unsigned long long>(nifScene.indexBytes),
        static_cast<unsigned long long>(nifScene.textureBytes),
        static_cast<unsigned long long>(nifScene.dumpBytes));
    if (!nifScenePassed)
    {
        device.shutdown();
        std::printf("OPENMW_PS3_RSX_PROBE_FAIL stage=nif_scene\n");
        return 8;
    }
#endif

    OpenMWPS3::Rsx::RenderTargetProbeResult targets;
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE render_targets_begin=1\n");
    const bool targetsPassed = device.runRenderTargetProbe(targets);
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE render_targets_end=1\n");
    std::printf(
        "OPENMW_PS3_RSX_TARGET_RESULT passed=%u frames=%u allocated=%u rtt=%u depth_write=%u "
        "depth_sample=%u eyes=%u offscreen=%ux%u eye_bytes=%llu "
        "rtt_clear=0x%08x rtt_draw=0x%08x depth_near=0x%08x depth_far=0x%08x "
        "depth_clear=0x%08x shadow_near=0x%08x shadow_far=0x%08x "
        "left_clear=0x%08x left_draw=0x%08x right_clear=0x%08x right_draw=0x%08x "
        "rtt_hash=0x%016llx shadow_hash=0x%016llx eye_hash=0x%016llx\n",
        targetsPassed ? 1U : 0U,
        targets.framesPresented,
        targets.targetsAllocated ? 1U : 0U,
        targets.colorRenderToTexturePassed ? 1U : 0U,
        targets.shadowDepthWritePassed ? 1U : 0U,
        targets.shadowDepthSamplePassed ? 1U : 0U,
        targets.eyeTargetsPassed ? 1U : 0U,
        targets.offscreenWidth,
        targets.offscreenHeight,
        static_cast<unsigned long long>(targets.eyeTargetBytes),
        targets.colorTargetClearPixel,
        targets.colorTargetDrawPixel,
        targets.shadowDepthRaw[0],
        targets.shadowDepthRaw[1],
        targets.shadowDepthRaw[2],
        targets.shadowNearPixel,
        targets.shadowFarPixel,
        targets.leftEyeClearPixel,
        targets.leftEyeDrawPixel,
        targets.rightEyeClearPixel,
        targets.rightEyeDrawPixel,
        static_cast<unsigned long long>(targets.colorTargetHash),
        static_cast<unsigned long long>(targets.shadowTargetHash),
        static_cast<unsigned long long>(targets.eyeCompositeHash));
    if (!targetsPassed)
    {
        device.shutdown();
        std::printf("OPENMW_PS3_RSX_PROBE_FAIL stage=render_targets\n");
        return 4;
    }

    OpenMWPS3::Rsx::UploadEpochProbeResult uploads;
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE upload_epochs_begin=1\n");
    const bool uploadsPassed = device.runUploadEpochProbe(uploads);
    std::printf("OPENMW_PS3_RSX_PROBE_STAGE upload_epochs_end=1\n");
    std::printf(
        "OPENMW_PS3_RSX_UPLOAD_RESULT passed=%u frames=%u segments=%u segment_bytes=%u "
        "arena_bytes=%u allocations=%u bytes=%u high_water=%u transitions=%u wraps=%u fences=%u "
        "stalls=%u finishes=%u prevented=%u violations=%u pending_before_finish=%u "
        "retired=%u mono=%u stereo=%u "
        "vertex=%u/%u index=%u/%u constant=%u/%u "
        "label_expected=%u,%u,%u label_observed=%u,%u,%u "
        "mono_pixels=0x%08x,0x%08x,0x%08x,0x%08x "
        "stereo_pixels=0x%08x,0x%08x,0x%08x,0x%08x,0x%08x,0x%08x,0x%08x,0x%08x "
        "mono_hash=0x%016llx stereo_hash=0x%016llx\n",
        uploadsPassed ? 1U : 0U,
        uploads.framesPresented,
        uploads.segmentCount,
        uploads.segmentBytes,
        uploads.arenaBytes,
        uploads.allocations,
        uploads.bytesUploaded,
        uploads.highWaterBytes,
        uploads.segmentTransitions,
        uploads.wraps,
        uploads.fencesSubmitted,
        uploads.cpuStalls,
        uploads.explicitFinishes,
        uploads.preventedUnretiredReuses,
        uploads.unretiredReuseViolations,
        uploads.pendingFenceObservedBeforeFinish ? 1U : 0U,
        uploads.allFencesRetired ? 1U : 0U,
        uploads.monoPressurePassed ? 1U : 0U,
        uploads.stereoPressurePassed ? 1U : 0U,
        uploads.allocationsByKind[0], uploads.bytesByKind[0],
        uploads.allocationsByKind[1], uploads.bytesByKind[1],
        uploads.allocationsByKind[2], uploads.bytesByKind[2],
        uploads.expectedLabels[0], uploads.expectedLabels[1], uploads.expectedLabels[2],
        uploads.observedLabels[0], uploads.observedLabels[1], uploads.observedLabels[2],
        uploads.monoPixels[0], uploads.monoPixels[1],
        uploads.monoPixels[2], uploads.monoPixels[3],
        uploads.stereoPixels[0], uploads.stereoPixels[1],
        uploads.stereoPixels[2], uploads.stereoPixels[3],
        uploads.stereoPixels[4], uploads.stereoPixels[5],
        uploads.stereoPixels[6], uploads.stereoPixels[7],
        static_cast<unsigned long long>(uploads.monoSampleHash),
        static_cast<unsigned long long>(uploads.stereoSampleHash));
    if (!uploadsPassed)
    {
        device.shutdown();
        std::printf("OPENMW_PS3_RSX_PROBE_FAIL stage=upload_epochs\n");
        return 5;
    }

    device.shutdown();
    std::printf("OPENMW_PS3_RSX_PROBE_END failures=0\n");
    return 0;
}
