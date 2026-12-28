#!/usr/bin/env python3
"""Prepare native local-map camera targets without changing protected sources."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')


def replace(text, old, new):
    assert text.count(old) == 1, old[:140]
    return text.replace(old, new)


def shader_catalog(text):
    text = replace(text, 'std::array<PermutationAlias, 5>', 'std::array<PermutationAlias, 6>')
    return replace(text, '        // WP-974 proves', '''        // WP1364 captured all four local-map terrain stages. Changing only
        // writeNormals=1 to 0 reproduces the certified TerrainBase hash.
        // forceOpaque=1 disables that MRT branch in both. COLOR0 and all
        // active code are identical. Raster/input checks remain unchanged.
        { ProgramId::TerrainBase, "terrain_base_local_map",
            "63a2a99ba71a91f6ae5cfce41456a21389c8191123199f1b7d13c3b0dd7c5d2f" },
        // WP-974 proves''')


def backend_header(text):
    text = replace(text, '        void endDepthSurfaceOverride();', '''        void endDepthSurfaceOverride();
        bool beginLocalMapSurface(const RsxDrawSurface& surface);
        void endLocalMapSurface();''')
    return replace(text, '        bool mDepthOverrideActive = false;', '''        bool mDepthOverrideActive = false;
        bool mLocalMapSurfaceActive = false;
        Renderer::NativeWorldFrameState mLocalMapSavedWorldState {};
        void resetLocalMapShaderState();''')


def backend_source(text):
    text = replace(text, '''        if (mStereoRoutingEnabled && !mShadowCascadeActive)
        {''', '''        if (mLocalMapSurfaceActive
            && packet.program != ShaderPack::ProgramId::WorldLit
            && packet.program != ShaderPack::ProgramId::TerrainBase
            && packet.program != ShaderPack::ProgramId::TerrainBlend)
        {
            mLastRejectReason = Renderer::NativeBackendRejectReason::InvalidRequest;
            rejectDraw();
            return false;
        }
        if (mStereoRoutingEnabled && !mShadowCascadeActive && !mLocalMapSurfaceActive)
        {''')
    text = replace(text, '''            || (mDepthOverrideActive && view != mDepthOverrideView)''', '''            || mLocalMapSurfaceActive
            || (mDepthOverrideActive && view != mDepthOverrideView)''')
    text = replace(text, '''            || cascadeIndex >= 3 || width == 0 || height == 0)''', '''            || mLocalMapSurfaceActive
            || cascadeIndex >= 3 || width == 0 || height == 0)''')
    text = replace(text, '''        if (!mFrameActive || mShadowCascadeActive)
            return;
        flushDeferredStereoUi();''', '''        if (!mFrameActive || mShadowCascadeActive || mLocalMapSurfaceActive)
            return;
        flushDeferredStereoUi();''')
    text = replace(text, '''    bool RsxNativeWorldBackend::beginDepthSurfaceOverride(''', '''    void RsxNativeWorldBackend::resetLocalMapShaderState()
    {
        // The device has fenced all prior GPU users before either transition.
        // Frame constants are embedded in these mutable fragment programs.
        mWorldFragmentVariantCount = 0;
        mBoundWorldFragmentVariant = MaxWorldFragmentVariants;
        for (auto& variant : mWorldFragmentVariants[mActiveWorldFragmentEpoch])
        {
            variant.key = {};
            variant.prepared = false;
        }
        mTerrainFragmentEpochs[mActiveWorldFragmentEpoch].prepared = false;
        mTerrainBlendFragmentEpochs[mActiveWorldFragmentEpoch].prepared = false;
        mLastConstantState = {};
        mHaveConstantState = false;
    }

    bool RsxNativeWorldBackend::beginLocalMapSurface(const RsxDrawSurface& surface)
    {
        if (!mInitialized || !mFrameActive || mShadowCascadeActive
            || mDepthOverrideActive || mLocalMapSurfaceActive || !isValid(surface))
            return false;
        if (!bindSurface(surface, true)) return false;
        mLocalMapSavedWorldState = mWorldFrameState;
        resetLocalMapShaderState();
        mLocalMapSurfaceActive = true;
        mFrameWidth = surface.width;
        mFrameHeight = surface.height;
        invalidateDrawSurfaceBinding();
        return true;
    }

    void RsxNativeWorldBackend::endLocalMapSurface()
    {
        if (!mLocalMapSurfaceActive) return;
        mWorldFrameState = mLocalMapSavedWorldState;
        resetLocalMapShaderState();
        mLocalMapSurfaceActive = false;
        mFrameWidth = mWorldFrameWidth;
        mFrameHeight = mWorldFrameHeight;
        invalidateDrawSurfaceBinding();
    }

    bool RsxNativeWorldBackend::beginDepthSurfaceOverride(''')
    return text


def device_header(text):
    text = replace(text, '#include "../renderer/NativeFirstPersonTargets.hpp"',
        '#include "../renderer/NativeFirstPersonTargets.hpp"\n#include "../renderer/NativeLocalMapTargets.hpp"')
    text = replace(text, '                                  public Renderer::NativeFirstPersonTargets',
        '                                  public Renderer::NativeFirstPersonTargets,\n                                  public Renderer::NativeLocalMapTargets')
    text = replace(text, '        bool endFirstPersonPasses() override;', '''        bool endFirstPersonPasses() override;
        bool beginLocalMap(const Renderer::NativeLocalMapRequest& request) override;
        bool endLocalMap(const Renderer::NativeLocalMapRequest& request,
            std::span<std::uint8_t> rgba, bool publish) override;
        bool localMapActive(const Renderer::NativeLocalMapRequest& request) const override
        { return mLocalMapActive && request == mLocalMapRequest; }''')
    text = replace(text, '        RenderTarget mColorTarget {};', '''        RenderTarget mColorTarget {};
        RenderTarget mLocalMapTarget {};
        Renderer::NativeLocalMapRequest mLocalMapRequest {};
        std::uint32_t* mLocalMapReadback = nullptr;
        std::uint32_t mLocalMapReadbackOffset = 0;
        std::uint32_t mLocalMapRejectBaseline = 0;
        std::uint32_t mLocalMapWorldDrawBaseline = 0;
        bool mLocalMapReadbackMapped = false;
        bool mLocalMapActive = false;''')
    return replace(text, '        void freeRenderTarget(RenderTarget& target);',
        '        void freeRenderTarget(RenderTarget& target);\n        bool freeLocalMapTarget();')


DEVICE_METHODS = '''    bool RsxRenderDevice::freeLocalMapTarget()
    {
        if (mLocalMapReadback != nullptr)
        {
            if (mLocalMapReadbackMapped && gcmUnmapEaIoAddress(mLocalMapReadback) != 0)
                return false;
            mLocalMapReadbackMapped = false;
            if (sysMemoryFree(static_cast<sys_mem_addr_t>(reinterpret_cast<std::uintptr_t>(mLocalMapReadback))) != 0)
                return false;
        }
        mLocalMapReadback = nullptr;
        mLocalMapReadbackOffset = 0;
        mLocalMapReadbackMapped = false;
        freeRenderTarget(mLocalMapTarget);
        return true;
    }

    bool RsxRenderDevice::beginLocalMap(const Renderer::NativeLocalMapRequest& request)
    {
        const auto layout = Renderer::localMapLayout(request.width, request.height);
        if (!mInitialized || !mGameFrameActive || mGameShadowCascadeActive || mLocalMapActive
            || mFirstPersonPhase != Renderer::FirstPersonPhase::Idle
            || request.textureIdentity == 0 || !layout.valid)
            return false;
        if (!freeLocalMapTarget()) return false;
        if (!allocateRenderTarget(mLocalMapTarget, request.width, request.height))
        {
            freeLocalMapTarget();
            return false;
        }
        sys_mem_addr_t address = 0;
        if (sysMemoryAllocate(IoMappingAlignment, SYS_MEMORY_PAGE_SIZE_1M, &address) != 0)
        {
            freeLocalMapTarget();
            return false;
        }
        mLocalMapReadback = reinterpret_cast<std::uint32_t*>(static_cast<std::uintptr_t>(address));
        // Return all cache lines to memory before the GPU writes transfer bands.
        std::memset(mLocalMapReadback, 0, IoMappingAlignment);
        auto* bytes = reinterpret_cast<unsigned char*>(mLocalMapReadback);
        for (std::size_t i = 0; i < IoMappingAlignment; i += 128)
            __asm__ volatile("dcbf 0,%0" : : "r"(bytes + i) : "memory");
        __asm__ volatile("sync" : : : "memory");
        if (gcmMapMainMemory(mLocalMapReadback, IoMappingAlignment, &mLocalMapReadbackOffset) != 0)
        {
            freeLocalMapTarget();
            return false;
        }
        mLocalMapReadbackMapped = true;
        const RsxDrawSurface surface {mLocalMapTarget.colorOffset, mLocalMapTarget.colorPitch,
            mLocalMapTarget.depthOffset, mLocalMapTarget.depthPitch, request.width, request.height};
        // Shader frame constants are patched in place. Finish previous camera
        // users before invalidating/reusing their fragment program slots.
        waitForIdle();
        if (!mNativeWorld.beginLocalMapSurface(surface))
        {
            freeLocalMapTarget();
            return false;
        }
        setDrawState(request.width, request.height);
        rsxSetDepthWriteEnable(mContext, GCM_TRUE);
        rsxSetClearColor(mContext, 0xff000000U);
        rsxSetClearDepthStencil(mContext, request.clearDepthStencil);
        rsxClearSurface(mContext, GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A | GCM_CLEAR_S | GCM_CLEAR_Z);
        mLocalMapRequest = request;
        mLocalMapRejectBaseline = mNativeWorld.stats().drawsRejected;
        mLocalMapWorldDrawBaseline = mNativeWorld.stats().worldDrawsSubmitted;
        mLocalMapActive = true;
        return true;
    }

    bool RsxRenderDevice::endLocalMap(const Renderer::NativeLocalMapRequest& request,
        std::span<std::uint8_t> rgba, bool publish)
    {
        if (!mLocalMapActive || !(request == mLocalMapRequest)) return false;
        const auto layout = Renderer::localMapLayout(request.width, request.height);
        bool ready = publish && layout.valid && rgba.size() == layout.rgbaBytes
            && mNativeWorld.stats().drawsRejected == mLocalMapRejectBaseline;
        // Finish scene writes before transferring raw surface storage, and
        // finish transfers before CPU publication or freeing either allocation.
        waitForIdle();
        const auto pitch = mLocalMapTarget.colorPitch;
        const auto rowsPerBand = IoMappingAlignment / pitch;
        for (std::uint32_t row = 0; ready && row < request.height;)
        {
            const auto rows = std::min<std::uint32_t>(rowsPerBand, request.height - row);
            openmw_ps3_copy_readback_surface(mContext, mLocalMapReadbackOffset, pitch,
                mLocalMapTarget.colorOffset, pitch, request.width, rows, row);
            waitForIdle();
            auto* bytes = reinterpret_cast<unsigned char*>(mLocalMapReadback);
            for (std::size_t i = 0; i < std::size_t(pitch) * rows; i += 128)
                __asm__ volatile("dcbf 0,%0" : : "r"(bytes + i) : "memory");
            __asm__ volatile("sync" : : : "memory");
            ready = Renderer::copyLocalMapBand({mLocalMapReadback, std::size_t(pitch / 4U) * rows},
                pitch / 4U, row, rows, request.width, request.height, rgba);
            row += rows;
        }
        mNativeWorld.endLocalMapSurface();
        // Offscreen geometry must not suppress the main camera's own clear.
        mGameFrameWorldDrawBaseline += mNativeWorld.stats().worldDrawsSubmitted - mLocalMapWorldDrawBaseline;
        setSurface(mRenderIndex);
        setDrawState();
        mNativeWorld.invalidateDrawSurfaceBinding();
        mLocalMapActive = false;
        mLocalMapRequest = {};
        return freeLocalMapTarget() && ready;
    }

'''


def device_source(text):
    text = replace(text, '    bool RsxRenderDevice::shouldRenderShadowCascade(',
        DEVICE_METHODS + '    bool RsxRenderDevice::shouldRenderShadowCascade(')
    text = replace(text, '    void RsxRenderDevice::shutdown()\n    {', '''    void RsxRenderDevice::shutdown()
    {
        if (mLocalMapActive)
            static_cast<void>(endLocalMap(mLocalMapRequest, {}, false));
        freeLocalMapTarget();''')
    # Catch a missing post-draw callback before presentation, while a matching
    # cancellation can still complete GPU work and restore the frame surface.
    text = replace(text, '    bool RsxRenderDevice::presentFrame()\n    {', '''    bool RsxRenderDevice::presentFrame()
    {
        if (mLocalMapActive)
            static_cast<void>(endLocalMap(mLocalMapRequest, {}, false));''')
    return text


def world_source(text):
    text = replace(text, '#include "OsgNativeWorldBridge.hpp"',
        '#include "OsgNativeWorldBridge.hpp"\n#include "OsgLocalMapCapture.hpp"\n#include <osg/Shader>')
    text = replace(text, '''                const bool synchronized = synchronizeBackend();''', '''                auto* mapCapture = localMapCapture(bin->getStage() ? bin->getStage()->getCamera() : nullptr);
                if (mapCapture && !mapCapture->drawing())
                {
                    // Preserve OSG dynamic-leaf completion even when target
                    // allocation failed. Never submit this camera to the scene.
                    struct Discard final : ResolvedDrawSink
                    {
                        bool emit(const ResolvedDraw&) override { return true; }
                        void reject(const Rejection&) override {}
                    } discard;
                    static_cast<void>(extractRenderBin(*bin, *renderInfo.getState(), previous, discard, this));
                    return;
                }
                const bool synchronized = synchronizeBackend();
                if (mapCapture && !synchronized) mapCapture->record(false);''')
    text = replace(text, '''                const bool finishSucceeded
                    = downstream.finish(mLastExtraction, finiteStats);''', '''                const bool finishSucceeded
                    = downstream.finish(mLastExtraction, finiteStats);
                if (mapCapture)
                    mapCapture->record(finishSucceeded && mLastExtraction.passed
                        && !mLastExtraction.aborted && mLastExtraction.leavesRejected == 0
                        && finiteStats.drawsSkipped == 0 && finiteStats.downstreamRejected == 0);''')
    text = replace(text, '            RejectReason mLastBridgeReason = RejectReason::None;',
        '            RejectReason mLastBridgeReason = RejectReason::None;\n            bool mLocalMapPass = false;')
    text = replace(text, '            void rejectProgram(\n',
        '            void setLocalMapPass(bool value) { mLocalMapPass = value; }\n\n            void rejectProgram(\n')
    text = replace(text, '                FiniteShaderDrawSink shaderSink(',
        '                downstream.setLocalMapPass(mapCapture != nullptr);\n                FiniteShaderDrawSink shaderSink(')
    text = replace(text, '                mResourceSink.rejectProgram(draw, mapping);', '''                if (mLocalMapPass)
                {
                    static unsigned reports = 0;
                    if (reports++ < 32)
                    {
                        std::printf("OPENMW_PS3_LOCAL_MAP_SHADER_REJECT schema=1 status=%u sha=%.64s "
                            "geometry=%s program=%s simple_water=%u shaders=%u\\n",
                            static_cast<unsigned>(mapping.status), mapping.openmwPermutationSha256.data(),
                            draw.geometry ? draw.geometry->getName().c_str() : "none",
                            draw.program ? draw.program->getName().c_str() : "none",
                            draw.simpleWater ? 1U : 0U, mapping.attachedShaders);
                    }
#if defined(__PSL1GHT__)
                    // Capture actual rejected definitions only in the existing
                    // nearby diagnostic. Bound both identities and total output.
                    static std::array<Hash::Sha256Hex, 8> captured {};
                    static unsigned capturedCount = 0;
                    static std::size_t remainingBytes = 1024 * 1024;
                    if (Renderer::nearbyRenderDiagnostic.enabled.load() && draw.program
                        && capturedCount < captured.size()
                        && std::find(captured.begin(), captured.begin() + capturedCount,
                            mapping.openmwPermutationSha256) == captured.begin() + capturedCount)
                    {
                        captured[capturedCount++] = mapping.openmwPermutationSha256;
                        for (unsigned i = 0; i < draw.program->getNumShaders() && remainingBytes; ++i)
                        {
                            const auto* shader = draw.program->getShader(i);
                            if (!shader) continue;
                            const auto& source = shader->getShaderSource();
                            const auto bytes = std::min(source.size(), remainingBytes);
                            std::printf("OPENMW_PS3_LOCAL_MAP_SHADER_SOURCE_BEGIN sha=%.64s index=%u "
                                "type=%u bytes=%u complete=%u\\n", mapping.openmwPermutationSha256.data(),
                                i, static_cast<unsigned>(shader->getType()), static_cast<unsigned>(bytes),
                                bytes == source.size() ? 1U : 0U);
                            std::fwrite(source.data(), 1, bytes, stdout);
                            std::printf("\\nOPENMW_PS3_LOCAL_MAP_SHADER_SOURCE_END\\n");
                            remainingBytes -= bytes;
                        }
                    }
#endif
                }
                mResourceSink.rejectProgram(draw, mapping);''')
    return text


def water_source(text):
    return replace(text, '''        createSimpleWaterStateSet(geom2, Fallback::Map::getFloat("Water_Map_Alpha"));''', '''        createSimpleWaterStateSet(geom2, Fallback::Map::getFloat("Water_Map_Alpha"));
#if defined(__PSL1GHT__)
        // Admit the existing water material while retaining its after-terrain
        // render bin. The main-view water route changes bin order separately.
        geom2->getOrCreateStateSet()->setName("OpenMWPS3WaterEnvironment");
#endif''')


def localmap_source(text):
    text = replace(text, '#include "localmap.hpp"', '''#include "localmap.hpp"
#if defined(__PSL1GHT__)
#include <platform/ps3/osg/OsgLocalMapCapture.hpp>
#include <platform/ps3/osg/OsgLocalMapFog.hpp>
#endif''')
    text = replace(text, '        bool mActive;', '''        bool mActive;
#if defined(__PSL1GHT__)
        osg::ref_ptr<OpenMWPS3::OSG::LocalMapCapture> mNativeMapCapture;
#endif''')
    old = '        segment.mMapTexture = static_cast<osg::Texture2D*>(mLocalMapRTTs.back()->getColorTexture(nullptr));'
    text = replace(text, old, old + '''
#if defined(__PSL1GHT__)
        auto& rtt = *mLocalMapRTTs.back();
        rtt.mNativeMapCapture = OpenMWPS3::OSG::installLocalMapCapture(*rtt.getCamera(nullptr), *segment.mMapTexture);
        if (!rtt.mNativeMapCapture)
            throw std::runtime_error("Failed to install native local-map capture");
#endif''')
    text = replace(text, '''        : RTTNode(res, res, 0, false, 0, StereoAwareness::Unaware_MultiViewShaders, shouldAddMSAAIntermediateTarget())''', '''#if defined(__PSL1GHT__)
        : RTTNode(res, res, 0, false, 0, StereoAwareness::Unaware, false)
#else
        : RTTNode(res, res, 0, false, 0, StereoAwareness::Unaware_MultiViewShaders, shouldAddMSAAIntermediateTarget())
#endif''')
    text = replace(text, '''        if (!node->mActive)
            node->setNodeMask(0);

        node->mActive = false;''', '''#if defined(__PSL1GHT__)
        node->mActive = node->mNativeMapCapture && !node->mNativeMapCapture->finished();
        if (!node->mActive) node->setNodeMask(0);
#else
        if (!node->mActive)
            node->setNodeMask(0);
        node->mActive = false;
#endif''')
    old = '''        std::vector<uint32_t> data;
        data.resize(sFogOfWarResolution * sFogOfWarResolution, 0xff000000);

        memcpy(mFogOfWarImage->data(), data.data(), data.size() * 4);'''
    text = replace(text, old, '''#if defined(__PSL1GHT__)
        if (!OpenMWPS3::OSG::initializeLocalMapFog(*mFogOfWarImage))
            throw std::runtime_error("Invalid native local-map fog image");
#else
''' + old + '\n#endif')
    # Transform the exploration loop as bytes on both endian architectures;
    # the surrounding PS3-only helper remains out of the desktop path.
    old = '                std::uint32_t* data = reinterpret_cast<std::uint32_t*>(segment.mFogOfWarImage->data());'
    text = replace(text, old, '''#if defined(__PSL1GHT__)
                unsigned char* data = segment.mFogOfWarImage->data();
#else
''' + old + '\n#endif')
    text = replace(text, 'std::min<std::uint8_t>(*data >> 24,', '''std::min<std::uint8_t>(
#if defined(__PSL1GHT__)
                            OpenMWPS3::OSG::localMapFogAlpha(data),
#else
                            *data >> 24,
#endif''')
    old = '''                        std::uint32_t val = static_cast<std::uint32_t>(alpha << 24);
                        if (*data != val)
                        {
                            *data = val;
                            changed = true;
                        }

                        ++data;'''
    text = replace(text, old, '''#if defined(__PSL1GHT__)
                        changed = OpenMWPS3::OSG::revealLocalMapFog(data, alpha) || changed;
                        data += 4;
#else
''' + old + '\n#endif')
    old = '''        const std::uint32_t clr
            = reinterpret_cast<const uint32_t*>(segment.mFogOfWarImage->data())[texV * sFogOfWarResolution + texU];
        uint8_t alpha = (clr >> 24);'''
    return replace(text, old, '''#if defined(__PSL1GHT__)
        const auto alpha = OpenMWPS3::OSG::localMapFogAlpha(segment.mFogOfWarImage->data(texU, texV));
#else
''' + old + '\n#endif')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--refresh-unbuilt', action='store_true')
    args = parser.parse_args()
    out = args.output_root.resolve()
    if out.exists():
        assert args.refresh_unbuilt and out.is_relative_to(ROOT/'artifacts/diagnostics')
        old = json.loads((out/'source-manifest.json').read_bytes())
        assert old['work_package'] == 'WP-1364' and not old['native_built'] and not old['runtime_tested']
        for row in old['files']:
            for role in ('original','control','candidate'):
                assert hashlib.sha256(Path(row[role]).read_bytes()).hexdigest() == row[role+'_sha256']
    capacity = ROOT/'artifacts/diagnostics/wp1359-ui-capacity-source-v1/candidate/platform/ps3/rsx/RsxNativeWorldBackend.hpp'
    sources = [
        ('platform/ps3/shader_pack/ShaderPermutationCatalog.hpp', ROOT/'platform/ps3/shader_pack/ShaderPermutationCatalog.hpp', shader_catalog),
        ('platform/ps3/rsx/RsxNativeWorldBackend.hpp', capacity, backend_header),
        ('platform/ps3/rsx/RsxNativeWorldBackend.cpp', ROOT/'platform/ps3/rsx/RsxNativeWorldBackend.cpp', backend_source),
        ('platform/ps3/rsx/RsxRenderDevice.hpp', ROOT/'platform/ps3/rsx/RsxRenderDevice.hpp', device_header),
        ('platform/ps3/rsx/RsxRenderDevice.cpp', ROOT/'platform/ps3/rsx/RsxRenderDevice.cpp', device_source),
        ('platform/ps3/osg/OsgNativeWorldBridge.cpp', ROOT/'platform/ps3/osg/OsgNativeWorldBridge.cpp', world_source),
        ('apps/openmw/mwrender/localmap.cpp', ENGINE/'apps/openmw/mwrender/localmap.cpp', localmap_source),
        ('apps/openmw/mwrender/water.cpp', ENGINE/'apps/openmw/mwrender/water.cpp', water_source),
    ]
    out.mkdir(parents=True, exist_ok=args.refresh_unbuilt)
    files = []
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    for name, original, transform in sources:
        before = out/'control'/name
        after = out/'candidate'/name
        before.parent.mkdir(parents=True, exist_ok=True)
        after.parent.mkdir(parents=True, exist_ok=True)
        before.write_bytes(original.read_bytes())
        after.write_text(transform(before.read_text()), encoding='utf-8')
        files.append(dict(relative=name,original=str(original),original_sha256=sha(original),
            control=str(before),control_sha256=sha(before),candidate=str(after),candidate_sha256=sha(after)))
    helpers = {}
    for name in ('NativeLocalMapTargets.hpp', 'OsgLocalMapCapture.hpp', 'OsgLocalMapFog.hpp'):
        prefix = 'renderer' if name.startswith('Native') else 'osg'
        source = ROOT/'platform/ps3'/prefix/name
        destination = out/'candidate/platform/ps3'/prefix/name
        destination.parent.mkdir(parents=True,exist_ok=True)
        destination.write_bytes(source.read_bytes())
        helpers[str(source)] = dict(candidate=str(destination),sha256=sha(source))
    report = dict(work_package='WP-1364', files=files, helpers=helpers, native_built=False, runtime_tested=False,
        production_baseline_promoted=False, hardware_package_promoted=False)
    (out/'source-manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    print('WP1364_SOURCE_PREPARED files='+str(len(files)))


if __name__ == '__main__': main()
