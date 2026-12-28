#pragma once

#include <cstdint>
#include <optional>

#include "NativeColorWriteMask.hpp"

namespace OpenMWPS3::Renderer
{
    // Authored by the explicitly identified main camera's per-eye RenderStage.
    // It applies only to that stage's first glClear, never subsequent child bins.
    struct MainSceneClearRequest
    {
        const void* camera = nullptr;
        std::uint32_t frameNumber = 0;
        std::uint32_t mask = 0;
        std::uint16_t sourceX = 0, sourceY = 0, sourceWidth = 0, sourceHeight = 0;
        std::uint8_t eye = 0;
        std::uint8_t colorMask = ColorWriteAll;
    };

    struct MainSceneClearContext
    {
        MainSceneClearRequest request;
        bool pending = false;
    };

    // Like the GL command sink binding, this belongs to the serial PS3 render
    // traversal. The scope restores an enclosing context during unwinding.
    inline MainSceneClearContext*& mainSceneClearContext()
    {
        static MainSceneClearContext* context = nullptr;
        return context;
    }

    class MainSceneClearScope
    {
    public:
        explicit MainSceneClearScope(const MainSceneClearRequest& request)
            : mContext {request, request.mask != 0}, mPrevious(mainSceneClearContext())
        {
            mainSceneClearContext() = &mContext;
        }
        ~MainSceneClearScope() { mainSceneClearContext() = mPrevious; }
        MainSceneClearScope(const MainSceneClearScope&) = delete;
        MainSceneClearScope& operator=(const MainSceneClearScope&) = delete;

    private:
        MainSceneClearContext mContext;
        MainSceneClearContext* mPrevious;
    };

    inline std::optional<MainSceneClearRequest> consumeMainSceneClear()
    {
        auto* context = mainSceneClearContext();
        if (context == nullptr || !context->pending) return std::nullopt;
        context->pending = false;
        return context->request;
    }
}
