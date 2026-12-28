#pragma once

#include <cmath>
#include <cstdint>

#include <osg/Camera>
#include <osg/ColorMask>
#include <osg/FrameStamp>
#include <osg/RenderInfo>
#include <osg/State>
#include <osg/View>
#include <osgUtil/CullVisitor>
#include <osgUtil/RenderStage>

#include "../renderer/MainSceneClear.hpp"

namespace OpenMWPS3::OsgBridge
{
    class MainSceneClearCallback final : public osgUtil::RenderBin::DrawCallback
    {
    public:
        void setView(const osg::Camera* camera, std::uint8_t eye, std::uint32_t frame)
        {
            mCamera = camera;
            mEye = eye;
            mFrame = frame;
        }

        void drawImplementation(osgUtil::RenderBin* bin, osg::RenderInfo& info,
            osgUtil::RenderLeaf*& previous) override
        {
            auto* stage = dynamic_cast<osgUtil::RenderStage*>(bin);
            if (stage == nullptr) return;
            const auto* viewport = stage->getViewport();
            const auto* stamp = info.getState() ? info.getState()->getFrameStamp() : nullptr;
            const bool owned = mEye < 2 && mCamera != nullptr && stage->getCamera() == mCamera
                && info.getView() != nullptr && info.getView()->getCamera() == mCamera
                && stamp != nullptr && stamp->getFrameNumber() == mFrame && viewport != nullptr;
            Renderer::MainSceneClearRequest request;
            if (owned && rectangle(*viewport, request))
            {
                request.camera = mCamera;
                request.frameNumber = mFrame;
                request.eye = mEye;
                request.mask = stage->getClearMask();
                if (const auto* mask = stage->getColorMask())
                    request.colorMask = Renderer::colorWriteMask(mask->getRedMask(), mask->getGreenMask(),
                        mask->getBlueMask(), mask->getAlphaMask());
                const Renderer::MainSceneClearScope scope(request);
                stage->drawImplementation(info, previous);
            }
            else
            {
                // An inactive scope also prevents an enclosing stage from
                // accidentally claiming a clear made by this foreign camera.
                const Renderer::MainSceneClearScope scope(request);
                stage->drawImplementation(info, previous);
            }
        }

    private:
        static bool rectangle(const osg::Viewport& viewport, Renderer::MainSceneClearRequest& request)
        {
            const double values[] = {viewport.x(), viewport.y(), viewport.width(), viewport.height()};
            for (double value : values)
                if (!std::isfinite(value) || value < 0 || value > 65535 || std::floor(value) != value)
                    return false;
            if (values[2] == 0 || values[3] == 0) return false;
            request.sourceX = static_cast<std::uint16_t>(values[0]);
            request.sourceY = static_cast<std::uint16_t>(values[1]);
            request.sourceWidth = static_cast<std::uint16_t>(values[2]);
            request.sourceHeight = static_cast<std::uint16_t>(values[3]);
            return true;
        }
        const osg::Camera* mCamera = nullptr;
        std::uint32_t mFrame = 0;
        std::uint8_t mEye = 255;
    };

    inline bool installMainSceneClear(osgUtil::CullVisitor& visitor, std::uint8_t eye)
    {
        auto* stage = visitor.getCurrentRenderStage();
        const auto* stamp = visitor.getFrameStamp();
        if (eye >= 2 || stage == nullptr || stage->getCamera() == nullptr || stamp == nullptr) return false;
        auto* callback = dynamic_cast<MainSceneClearCallback*>(stage->getDrawCallback());
        if (callback == nullptr)
        {
            // Preserve any existing stage callback; its clear ordering is not
            // the standard RenderStage implementation this scope describes.
            if (stage->getDrawCallback() != nullptr) return false;
            callback = new MainSceneClearCallback;
            stage->setDrawCallback(callback);
        }
        callback->setView(stage->getCamera(), eye, stamp->getFrameNumber());
        return true;
    }
}
