#pragma once

#include <osg/FrameBufferObject>
#include <osgUtil/RenderStage>

namespace OpenMWPS3::OSG
{
    // Match OpenMW's concrete primary attachments. Names, perspective matrices
    // and a null FBO are not sufficient to identify a main-scene depth source.
    inline bool firstPersonPrimaryStage(const osgUtil::RenderBin& bin,
        const osg::FrameBufferObject* primary, const osg::FrameBufferObject* multisample)
    {
        const auto* stage = bin.getStage();
        if (stage == nullptr || primary == nullptr) return false;
        return stage->getMultisampleResolveFramebufferObject() == primary
            || (stage->getFrameBufferObject() != nullptr
                && (stage->getFrameBufferObject() == primary
                    || stage->getFrameBufferObject() == multisample));
    }
}
