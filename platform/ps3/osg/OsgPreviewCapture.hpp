#pragma once

#include "OsgPreviewTexture.hpp"
#include "../renderer/NativeWorldBackendBinding.hpp"
#include <osg/Camera>
#include <atomic>
#include <cstdio>

namespace OpenMWPS3::OSG
{
    class PreviewCapture final : public osg::Referenced
    {
    public:
        PreviewCapture(osg::Texture2D& texture, PreviewTexture& tag, double clearDepth)
            : mTexture(&texture), mTag(&tag), mClearDepth(clearDepth == 0.0 ? 0U : 0xffffff00U) {}

        const Renderer::NativePreviewLease& owner() const { return mTag->owner; }
        bool needsRedraw() const
        {
            return Renderer::nativeWorldBackendBinding().generation != mGeneration.load()
                || (!mPublished.load() && mAttempts.load() < 3);
        }
        void requestRedraw() { mPublished = false; mAttempts = 0; }
        bool drawing() const
        {
            const auto binding = Renderer::nativeWorldBackendBinding();
            return mStarted && mTargets && binding.generation == mGeneration.load()
                && dynamic_cast<Renderer::NativePreviewTargets*>(binding.frameGraph) == mTargets
                && mTargets->previewActive(owner());
        }
        void record(bool complete) { mComplete = mComplete && complete; }
        void begin()
        {
            if (drawing()) return;
            const auto binding = Renderer::nativeWorldBackendBinding();
            if (mGeneration.exchange(binding.generation) != binding.generation) mAttempts = 0;
            ++mAttempts;
            mAttemptOpen = true;
            mPublished = false;
            mStarted = false;
            mTargets = dynamic_cast<Renderer::NativePreviewTargets*>(binding.frameGraph);
            mComplete = previewTexture(mTexture) == mTag
                && previewTextureMatches(*mTag, *mTexture) && mTargets;
            if (mComplete) mStarted = mTargets->beginPreview(owner(), mClearDepth);
            mComplete = mComplete && mStarted;
        }
        void finish()
        {
            if (!mAttemptOpen) return;
            mAttemptOpen = false;
            const bool ready = drawing() && mTargets->endPreview(owner(), mComplete);
            mStarted = false;
            mTargets = nullptr;
            mPublished = ready;
            if (mReports++ < 32)
                std::printf("OPENMW_PS3_PREVIEW_CAPTURE schema=1 width=%u height=%u attempt=%u published=%u\n",
                    unsigned(owner()->width), unsigned(owner()->height), mAttempts.load(), ready ? 1U : 0U);
        }

    private:
        osg::ref_ptr<osg::Texture2D> mTexture;
        osg::ref_ptr<PreviewTexture> mTag;
        Renderer::NativePreviewTargets* mTargets = nullptr;
        std::atomic<unsigned> mAttempts {0};
        std::atomic<std::uint32_t> mGeneration {0};
        std::atomic<bool> mPublished {false};
        std::uint32_t mClearDepth;
        unsigned mReports = 0;
        bool mStarted = false;
        bool mAttemptOpen = false;
        bool mComplete = false;
    };

    class PreviewBegin final : public osg::Camera::DrawCallback
    {
    public:
        explicit PreviewBegin(PreviewCapture& capture) : mCapture(&capture) {}
        void operator()(osg::RenderInfo&) const override { mCapture->begin(); }
        PreviewCapture* capture() const { return mCapture; }
    private:
        osg::ref_ptr<PreviewCapture> mCapture;
    };

    class PreviewEnd final : public osg::Camera::DrawCallback
    {
    public:
        explicit PreviewEnd(PreviewCapture& capture) : mCapture(&capture) {}
        void operator()(osg::RenderInfo&) const override { mCapture->finish(); }
    private:
        osg::ref_ptr<PreviewCapture> mCapture;
    };

    inline PreviewCapture* previewCapture(const osg::Camera* camera)
    {
        const auto* callback = camera ? dynamic_cast<const PreviewBegin*>(camera->getPreDrawCallback()) : nullptr;
        return callback ? callback->capture() : nullptr;
    }

    inline osg::ref_ptr<PreviewCapture> installPreviewCapture(osg::Camera& camera, osg::Texture2D& texture)
    {
        if (camera.getPreDrawCallback() || camera.getPostDrawCallback()) return {};
        auto tag = installPreviewTexture(texture);
        if (!tag) return {};
        osg::ref_ptr<PreviewCapture> capture = new PreviewCapture(texture, *tag, camera.getClearDepth());
        camera.setPreDrawCallback(new PreviewBegin(*capture));
        camera.setPostDrawCallback(new PreviewEnd(*capture));
        camera.detach(osg::Camera::COLOR_BUFFER);
        camera.detach(osg::Camera::PACKED_DEPTH_STENCIL_BUFFER);
        camera.setRenderTargetImplementation(osg::Camera::FRAME_BUFFER);
        camera.setClearMask(0);
        return capture;
    }
}
