#pragma once
#include <platform/ps3/diagnostics/SessionLog.hpp>

#include "../renderer/NativeLocalMapTargets.hpp"
#include "../renderer/NativeWorldBackendBinding.hpp"
#include "OsgLocalMapPublicationState.hpp"
#include <osg/Camera>
#include <osg/Image>
#include <osg/Texture2D>
#include <atomic>
#include <cstdio>
#include <new>

namespace OpenMWPS3::OSG
{
    class LocalMapCapture final : public osg::Referenced
    {
    public:
        explicit LocalMapCapture(osg::Texture2D& texture, double clearDepth)
            : mTexture(&texture), mPublication(beginLocalMapPublication(texture))
        {
            const auto width = texture.getTextureWidth();
            const auto height = texture.getTextureHeight();
            if (width > 0 && height > 0 && Renderer::localMapLayout(width, height).valid)
                mRequest = {reinterpret_cast<std::uintptr_t>(&texture),
                    static_cast<std::uint16_t>(width), static_cast<std::uint16_t>(height),
                    clearDepth == 0.0 ? 0U : 0xffffff00U};
        }

        bool finished() const { return mFinished.load(std::memory_order_acquire); }
        bool published() const { return mPublished.load(std::memory_order_acquire); }
        bool drawing() const
        {
            const auto binding = Renderer::nativeWorldBackendBinding();
            return mDrawing && mTargets
                && dynamic_cast<Renderer::NativeLocalMapTargets*>(binding.frameGraph) == mTargets
                && mTargets->localMapActive(mRequest);
        }
        void record(bool complete) { mComplete = mComplete && complete; }

        void begin()
        {
            if (finished() || drawing()) return;
            if (localMapPublicationState(*mTexture) != mPublication.get())
            {
                mPublication->finish(false);
                mFinished.store(true, std::memory_order_release);
                return;
            }
            // The device may have cancelled a camera whose post callback was
            // interrupted. Never reuse its old target or write to the scene.
            mDrawing = false;
            mImage = nullptr;
            mComplete = false;
            ++mAttempts;
            const auto binding = Renderer::nativeWorldBackendBinding();
            mTargets = dynamic_cast<Renderer::NativeLocalMapTargets*>(binding.frameGraph);
            if (mTargets && mRequest.textureIdentity != 0)
            {
                try
                {
                    mImage = new osg::Image;
                    mImage->allocateImage(mRequest.width, mRequest.height, 1, GL_RGBA, GL_UNSIGNED_BYTE, 1);
                    if (mImage->data())
                        mDrawing = mTargets->beginLocalMap(mRequest);
                }
                catch (const std::bad_alloc&)
                {
                    mImage = nullptr;
                    mTargets = nullptr;
                    // Hand an allocation failure to the update-thread backoff immediately.
                    OpenMWPS3::Diagnostic::SessionLog::sample("map_capture", "published,attempt,width,height",
                        0, mAttempts, mRequest.width, mRequest.height);
                    completeCapture(false);
                    return;
                }
            }
            mComplete = mDrawing;
        }

        void finish()
        {
            if (finished()) return;
            bool ready = false;
            if (drawing())
            {
                ready = mTargets->endLocalMap(mRequest,
                    {mImage->data(), mImage->getTotalSizeInBytes()},
                    mComplete && localMapPublicationState(*mTexture) == mPublication.get());
            }
            OpenMWPS3::Diagnostic::SessionLog::sample("map_capture", "published,attempt,width,height",
                ready, mAttempts, mRequest.width, mRequest.height);
            mDrawing = false;
            if (ready)
            {
                mImage->dirty();
                mTexture->setUnRefImageDataAfterApply(false);
                mTexture->setImage(mImage);
                mTexture->setTextureSize(mRequest.width, mRequest.height);
                mPublished.store(true, std::memory_order_release);
            }
            mImage = nullptr;
            mTargets = nullptr;
            if (ready || mAttempts >= 3)
                completeCapture(ready);
        }

    private:
        void completeCapture(bool ready)
        {
            std::printf("OPENMW_PS3_LOCAL_MAP_CAPTURE schema=1 width=%u height=%u attempts=%u published=%u\n",
                unsigned(mRequest.width), unsigned(mRequest.height), mAttempts, ready ? 1U : 0U);
            mPublication->finish(ready);
            mFinished.store(true, std::memory_order_release);
        }

        ~LocalMapCapture() override
        { if (!finished()) mPublication->finish(false); }
        osg::ref_ptr<osg::Texture2D> mTexture;
        osg::ref_ptr<LocalMapPublicationState> mPublication;
        osg::ref_ptr<osg::Image> mImage;
        Renderer::NativeLocalMapRequest mRequest;
        Renderer::NativeLocalMapTargets* mTargets = nullptr;
        std::atomic<bool> mFinished {false};
        std::atomic<bool> mPublished {false};
        unsigned mAttempts = 0;
        bool mDrawing = false;
        bool mComplete = false;
    };

    class LocalMapBegin final : public osg::Camera::DrawCallback
    {
    public:
        explicit LocalMapBegin(LocalMapCapture& capture) : mCapture(&capture) {}
        void operator()(osg::RenderInfo&) const override { mCapture->begin(); }
        LocalMapCapture* capture() const { return mCapture; }
    private:
        osg::ref_ptr<LocalMapCapture> mCapture;
    };

    class LocalMapEnd final : public osg::Camera::DrawCallback
    {
    public:
        explicit LocalMapEnd(LocalMapCapture& capture) : mCapture(&capture) {}
        void operator()(osg::RenderInfo&) const override { mCapture->finish(); }
    private:
        osg::ref_ptr<LocalMapCapture> mCapture;
    };

    inline LocalMapCapture* localMapCapture(const osg::Camera* camera)
    {
        const auto* begin = camera ? dynamic_cast<const LocalMapBegin*>(camera->getPreDrawCallback()) : nullptr;
        return begin ? begin->capture() : nullptr;
    }

    inline osg::ref_ptr<LocalMapCapture> installLocalMapCapture(osg::Camera& camera, osg::Texture2D& texture)
    {
        if (camera.getPreDrawCallback() || camera.getPostDrawCallback()) return {};
        osg::ref_ptr<LocalMapCapture> capture = new LocalMapCapture(texture, camera.getClearDepth());
        camera.setPreDrawCallback(new LocalMapBegin(*capture));
        camera.setPostDrawCallback(new LocalMapEnd(*capture));
        // Native callbacks own the target, clear and publication. Prevent the
        // legacy RTT fallback from copying the main framebuffer or losing the
        // CPU image. The RTT node retains the actual color texture separately.
        camera.detach(osg::Camera::COLOR_BUFFER);
        camera.detach(osg::Camera::PACKED_DEPTH_STENCIL_BUFFER);
        camera.setRenderTargetImplementation(osg::Camera::FRAME_BUFFER);
        camera.setClearMask(0);
        return capture;
    }
}
