#pragma once

#include <osg/Depth>
#include <osg/StateSet>
#include <osgUtil/RenderBin>

#include "../renderer/NativeFirstPersonTargets.hpp"

namespace OpenMWPS3::OSG
{
    enum class FirstPersonBinOperation { Unsupported, Ordinary, OpaqueSnapshot, Hands };

    struct FirstPersonBinPlan
    {
        FirstPersonBinOperation operation = FirstPersonBinOperation::Unsupported;
        const osg::StateSet* depthStateSet = nullptr;
        const osg::Depth* initialDepth = nullptr;
        std::uint32_t clearDepthStencil = 0xffffff00U;
    };

    // Direct OSG invocation and recursive native extraction use the same sink.
    // Never fall back to an ordinary GL walk for an attachment-changing callback.
    void drawNativeFirstPersonBin(osgUtil::RenderBin* bin, osg::RenderInfo& info,
        osgUtil::RenderLeaf*& previous);

    class FirstPersonBinCallback : public osgUtil::RenderBin::DrawCallback
    {
    public:
        virtual FirstPersonBinPlan firstPersonPlan(
            const osgUtil::RenderBin& bin, osg::RenderInfo& info) const = 0;

        void drawImplementation(osgUtil::RenderBin* bin, osg::RenderInfo& info,
            osgUtil::RenderLeaf*& previous) final
        {
            drawNativeFirstPersonBin(bin, info, previous);
        }

    protected:
        ~FirstPersonBinCallback() override = default;
    };

    struct FirstPersonExtractionContext
    {
        osg::RenderInfo* renderInfo = nullptr;
        Renderer::NativeFirstPersonTargets* targets = nullptr;
    };
}
