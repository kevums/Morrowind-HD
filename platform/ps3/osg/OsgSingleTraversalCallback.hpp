#pragma once

#include <osgUtil/RenderBin>

namespace OpenMWPS3::OSG
{
    // A callback whose complete draw behavior is exactly one ordinary bin walk.
    // The native extractor may perform that walk itself. Keep this method final:
    // depth clears, FBO work and additional passes need a different contract.
    class SingleTraversalCallback : public osgUtil::RenderBin::DrawCallback
    {
    public:
        void drawImplementation(osgUtil::RenderBin* bin, osg::RenderInfo& info,
            osgUtil::RenderLeaf*& previous) final
        {
            bin->drawImplementation(info, previous);
        }

    protected:
        ~SingleTraversalCallback() override = default;
    };
}
