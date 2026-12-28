#!/usr/bin/env python3
"""Prepare a bounded native character-preview producer over the delivered WP1366 image."""
import argparse
import hashlib
import json
from pathlib import Path

from prepare_preview_consumer_wp1367 import ROOT, BASE, BASE_SHA, replace, header as ui_header, source as ui_source

ENGINE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')


def native_header(text):
    text = replace(text, '        WeightedReplace,\n    };', '''        WeightedReplace,
        // Character RTT: RGB uses SRC_ALPHA, while alpha tracks coverage.
        PreviewAlpha,
        PreviewAdditive,
    };''')
    return replace(text, '        ShadowCascade,\n    };', '        ShadowCascade,\n        Preview,\n    };')


def backend_source(text):
    text = replace(text, '''        if (!mInitialized || request.role != Renderer::NativeFrameTextureRole::ShadowCascade
            || request.textureIdentity == 0 || request.sourceTextureUnit == 0
            || request.sourceTextureUnit >= 64 || request.roleIndex >= 3
            || surface.pitch == 0 || surface.width == 0 || surface.height == 0)''', '''        const bool preview = request.role == Renderer::NativeFrameTextureRole::Preview;
        const bool validRole = preview
            ? mFrameActive && request.sourceTextureUnit == 0 && request.roleIndex == 0 && !surface.depth
                && surface.pitch >= unsigned(surface.width) * 4U
            : request.role == Renderer::NativeFrameTextureRole::ShadowCascade
                && request.sourceTextureUnit != 0 && request.sourceTextureUnit < 64 && request.roleIndex < 3;
        if (!mInitialized || !validRole || request.textureIdentity == 0
            || surface.pitch == 0 || surface.width == 0 || surface.height == 0)''')
    text = replace(text, '''        resource.depth = surface.depth;
        resource.owned = false;''', '''        resource.depth = surface.depth;
        resource.resourceClass = preview ? Renderer::NativeResourceClass::FixedUi : Renderer::NativeResourceClass::World;
        resource.owned = false;''')
    text = replace(text, '''                && packet.blendMode != Renderer::NativeBlendMode::Additive)''', '''                && packet.blendMode != Renderer::NativeBlendMode::Additive
                && !(mLocalMapSurfaceActive && (packet.blendMode == Renderer::NativeBlendMode::PreviewAlpha
                    || packet.blendMode == Renderer::NativeBlendMode::PreviewAdditive)))''')
    old = '''        if (packet.blendMode == Renderer::NativeBlendMode::Alpha
            || packet.blendMode == Renderer::NativeBlendMode::Additive)
        {
            const auto destination = packet.blendMode == Renderer::NativeBlendMode::Additive
                ? GCM_ONE : GCM_ONE_MINUS_SRC_ALPHA;
            rsxSetBlendEquation(mContext, GCM_FUNC_ADD, GCM_FUNC_ADD);
            rsxSetBlendFunc(mContext, GCM_SRC_ALPHA, destination, GCM_SRC_ALPHA, destination);'''
    return replace(text, old, '''        if (packet.blendMode == Renderer::NativeBlendMode::Alpha
            || packet.blendMode == Renderer::NativeBlendMode::Additive
            || packet.blendMode == Renderer::NativeBlendMode::PreviewAlpha
            || packet.blendMode == Renderer::NativeBlendMode::PreviewAdditive)
        {
            const bool additive = packet.blendMode == Renderer::NativeBlendMode::Additive
                || packet.blendMode == Renderer::NativeBlendMode::PreviewAdditive;
            const auto destination = additive ? GCM_ONE : GCM_ONE_MINUS_SRC_ALPHA;
            const auto alphaSource = packet.blendMode == Renderer::NativeBlendMode::PreviewAlpha ? GCM_ONE
                : packet.blendMode == Renderer::NativeBlendMode::PreviewAdditive ? GCM_ZERO : GCM_SRC_ALPHA;
            rsxSetBlendEquation(mContext, GCM_FUNC_ADD, GCM_FUNC_ADD);
            rsxSetBlendFunc(mContext, GCM_SRC_ALPHA, destination, alphaSource, destination);''')


def leaf_source(text):
    text = replace(text, '#include "OsgParticleGeometryProvider.hpp"', '''#include "OsgParticleGeometryProvider.hpp"
#include "OsgPreviewCapture.hpp"
#include "OsgPreviewBlend.hpp"''')
    old = '''                    if (!blendingEnabled || blend == nullptr
                        || blend->getSourceRGB() != osg::BlendFunc::SRC_ALPHA
                        || blend->getDestinationRGB() != destination
                        || blend->getSourceAlpha()
                            != osg::BlendFunc::SRC_ALPHA
                        || blend->getDestinationAlpha() != destination)'''
    text = replace(text, old, '''                    PreviewBlend previewKind = PreviewBlend::Unsupported;
                    // Ordinary world draws take the existing path. Only the
                    // separate-alpha factors need a preview ownership lookup.
                    if (ordinaryAlpha && blend && blend->getSourceAlpha() != GL_SRC_ALPHA)
                    {
                        const auto* preview = previewCapture(bin.getStage() ? bin.getStage()->getCamera() : nullptr);
                        if (preview && preview->drawing())
                            previewKind = previewBlend(blend, resolvedAttributeAs<osg::BlendEquation>(
                                mState.getAttributeMap(), osg::StateAttribute::BLENDEQUATION));
                    }
                    if (previewKind == PreviewBlend::Unsupported && (!blendingEnabled || blend == nullptr
                        || blend->getSourceRGB() != osg::BlendFunc::SRC_ALPHA
                        || blend->getDestinationRGB() != destination
                        || blend->getSourceAlpha()
                            != osg::BlendFunc::SRC_ALPHA
                        || blend->getDestinationAlpha() != destination))''')
    return replace(text, '                    blendMode = particleAdditive ? Renderer::NativeBlendMode::Additive : Renderer::NativeBlendMode::Alpha;', '''                    blendMode = previewKind == PreviewBlend::Alpha ? Renderer::NativeBlendMode::PreviewAlpha
                        : previewKind == PreviewBlend::Additive ? Renderer::NativeBlendMode::PreviewAdditive
                        : particleAdditive ? Renderer::NativeBlendMode::Additive : Renderer::NativeBlendMode::Alpha;''')


def device_header(text):
    text = replace(text, '#include "../renderer/NativeLocalMapTargets.hpp"',
        '#include "../renderer/NativeLocalMapTargets.hpp"\n#include "../renderer/NativePreviewPool.hpp"')
    text = replace(text, '                                  public Renderer::NativeLocalMapTargets',
        '                                  public Renderer::NativeLocalMapTargets,\n                                  public Renderer::NativePreviewTargets')
    text = replace(text, '        bool beginLocalMap(const Renderer::NativeLocalMapRequest& request) override;', '''        bool beginPreview(const Renderer::NativePreviewLease& owner, std::uint32_t clearDepthStencil) override;
        bool previewActive(const Renderer::NativePreviewLease& owner) const override;
        bool endPreview(const Renderer::NativePreviewLease& owner, bool publish) override;
        Renderer::NativeResourceHandle resolvePreviewTexture(const Renderer::NativePreviewLease& owner) override;
        bool beginLocalMap(const Renderer::NativeLocalMapRequest& request) override;''')
    return replace(text, '        RenderTarget mColorTarget {};', '''        RenderTarget mColorTarget {};
        Renderer::NativePreviewPool<RenderTarget> mPreviewPool;
        Renderer::NativePreviewPool<RenderTarget>::Entry* mActivePreview = nullptr;
        std::uint32_t mPreviewRejectBaseline = 0;
        std::uint32_t mPreviewWorldDrawBaseline = 0;''')


DEVICE_METHODS = '''    bool RsxRenderDevice::beginPreview(const Renderer::NativePreviewLease& owner,
        std::uint32_t clearDepthStencil)
    {
        if (!mInitialized || !mGameFrameActive || mGameShadowCascadeActive || mLocalMapActive || mActivePreview
            || mFirstPersonPhase != Renderer::FirstPersonPhase::Idle)
            return false;
        auto* entry = mPreviewPool.acquire(owner,
            [this](auto& surface, auto width, auto height) { return allocateRenderTarget(surface, width, height); },
            [this](auto& surface) { freeRenderTarget(surface); }, [this] { waitForIdle(); });
        if (!entry) return false;
        const auto& target = entry->surface;
        const RsxDrawSurface surface {target.colorOffset, target.colorPitch, target.depthOffset, target.depthPitch,
            static_cast<std::uint16_t>(target.width), static_cast<std::uint16_t>(target.height)};
        // The existing offscreen scope disables stereo routing and fences mutable
        // fragment constants at both transitions. Preview storage stays GPU-local.
        waitForIdle();
        if (!mNativeWorld.beginLocalMapSurface(surface)) return false;
        setDrawState(target.width, target.height);
        rsxSetDepthWriteEnable(mContext, GCM_TRUE);
        rsxSetClearColor(mContext, 0x00000000U);
        rsxSetClearDepthStencil(mContext, clearDepthStencil);
        rsxClearSurface(mContext, GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A | GCM_CLEAR_S | GCM_CLEAR_Z);
        mPreviewRejectBaseline = mNativeWorld.stats().drawsRejected;
        mPreviewWorldDrawBaseline = mNativeWorld.stats().worldDrawsSubmitted;
        mActivePreview = entry;
        return true;
    }

    bool RsxRenderDevice::previewActive(const Renderer::NativePreviewLease& owner) const
    {
        return owner && mActivePreview && mActivePreview->frameOwner == owner;
    }

    bool RsxRenderDevice::endPreview(const Renderer::NativePreviewLease& owner, bool publish)
    {
        if (!previewActive(owner)) return false;
        const auto draws = mNativeWorld.stats().worldDrawsSubmitted - mPreviewWorldDrawBaseline;
        const bool ready = publish && draws != 0 && mNativeWorld.stats().drawsRejected == mPreviewRejectBaseline;
        waitForIdle();
        mNativeWorld.endLocalMapSurface();
        mGameFrameWorldDrawBaseline += draws;
        setSurface(mRenderIndex);
        setDrawState();
        mNativeWorld.invalidateDrawSurfaceBinding();
        mActivePreview->ready = ready;
        mActivePreview = nullptr;
        return ready;
    }

    Renderer::NativeResourceHandle RsxRenderDevice::resolvePreviewTexture(const Renderer::NativePreviewLease& owner)
    {
        if (!mInitialized || !mGameFrameActive || mActivePreview || mLocalMapActive || mGameShadowCascadeActive)
            return Renderer::InvalidNativeResource;
        auto* entry = mPreviewPool.published(owner);
        if (!entry) return Renderer::InvalidNativeResource;
        const Renderer::NativeFrameTextureRequest request {Renderer::NativeFrameTextureRole::Preview,
            owner->textureIdentity, 0, 0};
        auto handle = mNativeWorld.resolveFrameTexture(request);
        if (handle != Renderer::InvalidNativeResource) return handle;
        const auto& target = entry->surface;
        if (!mNativeWorld.registerFrameTexture(request, {target.colorOffset, target.colorPitch,
                static_cast<std::uint16_t>(target.width), static_cast<std::uint16_t>(target.height), false}))
            return Renderer::InvalidNativeResource;
        return mNativeWorld.resolveFrameTexture(request);
    }

'''


def device_source(text):
    text = replace(text, '    bool RsxRenderDevice::freeLocalMapTarget()', DEVICE_METHODS + '    bool RsxRenderDevice::freeLocalMapTarget()')
    text = replace(text, 'if (!mInitialized || !mGameFrameActive || mGameShadowCascadeActive || mLocalMapActive\n',
        'if (!mInitialized || !mGameFrameActive || mGameShadowCascadeActive || mLocalMapActive || mActivePreview\n')
    # Reject nested shadow/hand paths before they can bind or clear a scene surface.
    text = replace(text, '''        ++mFrameLifecycleStats.shadowBeginRequests;
        const Renderer::NativeFrameTextureRequest& texture = request.texture;''', '''        ++mFrameLifecycleStats.shadowBeginRequests;
        if (mActivePreview || mLocalMapActive) return false;
        const Renderer::NativeFrameTextureRequest& texture = request.texture;''')
    text = replace(text, '''            || cameraIdentity == 0 || mFirstPersonPhase != Renderer::FirstPersonPhase::Idle)''',
        '''            || mActivePreview || mLocalMapActive
            || cameraIdentity == 0 || mFirstPersonPhase != Renderer::FirstPersonPhase::Idle)''')
    text = replace(text, '''        Renderer::RenderWorkScope wp1336Scope(Renderer::RenderWorkKind::HandTargets);
        RsxDrawSurface scene;
        std::size_t index = 0;
        if (mFirstPersonPhase != Renderer::FirstPersonPhase::Idle
            || !firstPersonSceneSurface(request, scene, index)
            || ((mOpaqueDepthReadyMask''', '''        Renderer::RenderWorkScope wp1336Scope(Renderer::RenderWorkKind::HandTargets);
        RsxDrawSurface scene;
        std::size_t index = 0;
        if (mActivePreview || mLocalMapActive || mFirstPersonPhase != Renderer::FirstPersonPhase::Idle
            || !firstPersonSceneSurface(request, scene, index)
            || ((mOpaqueDepthReadyMask''')
    text = replace(text, '''        if (mFirstPersonPhase != Renderer::FirstPersonPhase::Idle
            || !firstPersonSceneSurface(request, scene, index)
            || (mOpaqueDepthReadyMask''', '''        if (mActivePreview || mLocalMapActive || mFirstPersonPhase != Renderer::FirstPersonPhase::Idle
            || !firstPersonSceneSurface(request, scene, index)
            || (mOpaqueDepthReadyMask''')
    for method in ('bool RsxRenderDevice::presentFrame()', 'void RsxRenderDevice::shutdown()'):
        text = replace(text, '    ' + method + '\n    {\n', '    ' + method + '''
    {
        if (mActivePreview)
            static_cast<void>(endPreview(mActivePreview->frameOwner, false));
''')
    text = replace(text, '''        const std::int64_t presentBeginUsecs = sysGetSystemTime();
        mNativeWorld.endWorldFrame();''', '''        const std::int64_t presentBeginUsecs = sysGetSystemTime();
        mNativeWorld.endWorldFrame();
        mPreviewPool.endFrame();''')
    text = replace(text, '''        if (mPresentationCadenceStats.planRequests != 0)
        {''', '''        mPreviewPool.shutdown([this](auto& surface) { freeRenderTarget(surface); },
            [this] { if (mContext) waitForIdle(); });
        if (mPresentationCadenceStats.planRequests != 0)
        {''')
    return text


def world_source(text):
    text = replace(text, '#include "OsgLocalMapCapture.hpp"', '''#include "OsgLocalMapCapture.hpp"
#include "OsgPreviewCapture.hpp"
#include "../renderer/NativePreviewRaster.hpp"''')
    text = replace(text, '            void setLocalMapPass(bool value) { mLocalMapPass = value; }', '''            void setLocalMapPass(bool value) { mLocalMapPass = value; }
            void setPreviewPass(bool value) { mPreviewPass = value; }''')
    text = replace(text, '            bool mLocalMapPass = false;',
        '            bool mLocalMapPass = false;\n            bool mPreviewPass = false;')
    text = replace(text, '                if (mLocalMapPass)\n', '                if (mLocalMapPass || mPreviewPass)\n')
    # Retain local-map diagnostic spelling; previews get their own bounded label.
    text = text.replace('"OPENMW_PS3_LOCAL_MAP_SHADER_REJECT schema=1 status=%u sha=%.64s "',
        '"OPENMW_PS3_%s_SHADER_REJECT schema=1 status=%u sha=%.64s "')
    text = replace(text, '                            static_cast<unsigned>(mapping.status), mapping.openmwPermutationSha256.data(),',
        '                            mPreviewPass ? "PREVIEW" : "LOCAL_MAP", static_cast<unsigned>(mapping.status), mapping.openmwPermutationSha256.data(),')
    text = replace(text, '''                auto* mapCapture = localMapCapture(bin->getStage() ? bin->getStage()->getCamera() : nullptr);
                if (mapCapture && !mapCapture->drawing())''', '''                const auto* camera = bin->getStage() ? bin->getStage()->getCamera() : nullptr;
                auto* mapCapture = localMapCapture(camera);
                auto* preview = previewCapture(camera);
                if ((mapCapture && !mapCapture->drawing()) || (preview && !preview->drawing()))''')
    text = replace(text, '                if (mapCapture && !synchronized) mapCapture->record(false);',
        '                if (mapCapture && !synchronized) mapCapture->record(false);\n                if (preview && !synchronized) preview->record(false);')
    text = replace(text, '                downstream.setLocalMapPass(mapCapture != nullptr);',
        '                downstream.setLocalMapPass(mapCapture != nullptr);\n                downstream.setPreviewPass(preview != nullptr);')
    text = replace(text, '''                const FirstPersonExtractionContext firstPerson { &renderInfo,
                    dynamic_cast<Renderer::NativeFirstPersonTargets*>(mFrameGraph) };''', '''                struct PreviewRasterSink final : ResolvedDrawSink
                {
                    ResolvedDrawSink& downstream;
                    PreviewCapture* capture;
                    PreviewRasterSink(ResolvedDrawSink& sink, PreviewCapture* preview) : downstream(sink), capture(preview) {}
                    bool emit(const ResolvedDraw& draw) override
                    {
                        if (!Renderer::validPreviewRaster(*capture->owner(), draw.viewport, draw.scissor)) return false;
                        return downstream.emit(draw);
                    }
                    void reject(const Rejection& rejection) override { downstream.reject(rejection); }
                } previewRasterSink(extractionSink, preview);
                ResolvedDrawSink& cameraSink = preview ? static_cast<ResolvedDrawSink&>(previewRasterSink) : extractionSink;
                const FirstPersonExtractionContext firstPerson { &renderInfo,
                    preview ? nullptr : dynamic_cast<Renderer::NativeFirstPersonTargets*>(mFrameGraph) };''')
    text = replace(text, '*bin, *renderInfo.getState(), previous, extractionSink, mPrimitiveValidation, this, &firstPerson, timedLeaves);',
        '*bin, *renderInfo.getState(), previous, cameraSink, mPrimitiveValidation, this, &firstPerson, timedLeaves);')
    anchor = '''                if (mapCapture)
                    mapCapture->record(finishSucceeded && mLastExtraction.passed
                        && !mLastExtraction.aborted && mLastExtraction.leavesRejected == 0
                        && finiteStats.drawsSkipped == 0 && finiteStats.downstreamRejected == 0);'''
    return replace(text, anchor, anchor + '''
                if (preview)
                    preview->record(finishSucceeded && mLastExtraction.passed
                        && !mLastExtraction.aborted && mLastExtraction.leavesRejected == 0
                        && finiteStats.drawsSkipped == 0 && finiteStats.downstreamRejected == 0);''')


def character_source(text):
    text = replace(text, '#include <ppu-lv2.h>', '#include <ppu-lv2.h>\n#include <platform/ps3/osg/OsgPreviewCapture.hpp>')
    text = replace(text, '''        void operator()(osg::Node* node, osg::NodeVisitor* nv)
        {
            if (!mRendered)''', '''        void operator()(osg::Node* node, osg::NodeVisitor* nv)
        {
#if defined(__PSL1GHT__)
            if (mNativeCapture && mNativeCapture->needsRedraw()) mRendered = false;
#endif
            if (!mRendered)''')
    text = replace(text, '        void redrawNextFrame() { mRendered = false; }', '''        void redrawNextFrame()
        {
            mRendered = false;
#if defined(__PSL1GHT__)
            if (mNativeCapture) mNativeCapture->requestRedraw();
#endif
        }
#if defined(__PSL1GHT__)
        osg::ref_ptr<OpenMWPS3::OSG::PreviewCapture> mNativeCapture;
#endif''')
    text = replace(text, '''            : RTTNode(sizeX, sizeY, Settings::video().mAntialiasing, false, 0,
                StereoAwareness::Unaware_MultiViewShaders, shouldAddMSAAIntermediateTarget())''', '''#if defined(__PSL1GHT__)
            : RTTNode(sizeX, sizeY, 0, false, 0, StereoAwareness::Unaware, false)
#else
            : RTTNode(sizeX, sizeY, Settings::video().mAntialiasing, false, 0,
                StereoAwareness::Unaware_MultiViewShaders, shouldAddMSAAIntermediateTarget())
#endif''')
    text = replace(text, '''            setDepthBufferInternalFormat(GL_DEPTH24_STENCIL8);
        }''', '''            setDepthBufferInternalFormat(GL_DEPTH24_STENCIL8);
#if defined(__PSL1GHT__)
            auto* texture = dynamic_cast<osg::Texture2D*>(getColorTexture(nullptr));
            if (texture) mNativeCapture = OpenMWPS3::OSG::installPreviewCapture(*getCamera(nullptr), *texture);
#endif
        }''')
    text = replace(text, '        float mAspectRatio;\n', '''        float mAspectRatio;
#if defined(__PSL1GHT__)
        osg::ref_ptr<OpenMWPS3::OSG::PreviewCapture> mNativeCapture;
#endif
''')
    return replace(text, '        mDrawOnceCallback = new DrawOnceCallback(mRTTNode->mGroup);', '''        mDrawOnceCallback = new DrawOnceCallback(mRTTNode->mGroup);
#if defined(__PSL1GHT__)
        mDrawOnceCallback->mNativeCapture = mRTTNode->mNativeCapture;
#endif''')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    assert sha(BASE) == BASE_SHA
    base = json.loads(BASE.read_bytes())
    out = args.output_root.resolve(); assert not out.exists(); out.mkdir(parents=True)
    sources = []
    for rel, transform in (
        ('platform/ps3/rsx/RsxNativeWorldBackend.cpp', backend_source),
        ('platform/ps3/rsx/RsxRenderDevice.hpp', device_header),
        ('platform/ps3/rsx/RsxRenderDevice.cpp', device_source),
        ('platform/ps3/osg/OsgNativeWorldBridge.cpp', world_source),
    ):
        row = base['retained_root_controls'][str(ROOT/rel)]
        original = Path(row['path']); assert sha(original) == row['sha256']
        sources.append((rel, original, transform))
    ui_manifest = json.loads((ROOT/'artifacts/diagnostics/wp1367-preview-consumer-source-v1/source-manifest.json').read_bytes())
    for row in ui_manifest['files']:
        original = Path(row['original']); assert sha(original) == row['original_sha256']
        sources.append((row['relative'], original, ui_header if row['relative'].endswith('.hpp') else ui_source))
    sources += [
        ('platform/ps3/osg/OsgRenderLeafBridge.cpp', ROOT/'platform/ps3/osg/OsgRenderLeafBridge.cpp', leaf_source),
        ('platform/ps3/renderer/NativeWorldBackend.hpp', ROOT/'platform/ps3/renderer/NativeWorldBackend.hpp', native_header),
        ('apps/openmw/mwrender/characterpreview.cpp', ENGINE/'apps/openmw/mwrender/characterpreview.cpp', character_source),
    ]
    files = []
    for rel, original, transform in sources:
        control = out/'control'/rel; candidate = out/'candidate'/rel
        control.parent.mkdir(parents=True, exist_ok=True); candidate.parent.mkdir(parents=True, exist_ok=True)
        control.write_bytes(original.read_bytes()); candidate.write_text(transform(control.read_text()))
        files.append(dict(relative=rel, original=str(original), original_sha256=sha(original),
            control=str(control), control_sha256=sha(control), candidate=str(candidate), candidate_sha256=sha(candidate)))
    helpers = {}
    for rel in ('renderer/NativePreviewTargets.hpp', 'renderer/NativePreviewPool.hpp', 'renderer/NativePreviewRaster.hpp',
                'osg/OsgPreviewTexture.hpp', 'osg/OsgPreviewCapture.hpp', 'osg/OsgPreviewBlend.hpp'):
        original = ROOT/'platform/ps3'/rel; candidate = out/'candidate/platform/ps3'/rel
        candidate.parent.mkdir(parents=True, exist_ok=True); candidate.write_bytes(original.read_bytes())
        helpers[str(original)] = dict(candidate=str(candidate), sha256=sha(original))
    for role in ('control', 'candidate'):
        observation = Path(ui_manifest['retained_observation'])
        (out/role/'platform/ps3/osg/OsgUiObservation.hpp').write_bytes(observation.read_bytes())
    result = dict(work_package='WP-1367', baseline=str(BASE), baseline_sha256=BASE_SHA,
        files=files, helpers=helpers, preparer=str(Path(__file__).resolve()), preparer_sha256=sha(Path(__file__)),
        gpu_producer_implemented=True, native_built=False, runtime_tested=False, production_baseline_promoted=False)
    (out/'source-manifest.json').write_text(json.dumps(result, indent=2)+'\n')
    print('WP1367_PREVIEW_NATIVE_PREPARED files='+str(len(files))+' native_built=0')


if __name__ == '__main__': main()
