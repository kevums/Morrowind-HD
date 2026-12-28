#pragma once

#include <cstddef>
#include <string>

#include <osgUtil/RenderBin>

namespace osg
{
    class Node;
    class Uniform;
}

namespace OpenMWPS3::OSG
{
    struct LiveCullCaptureConfig
    {
        std::string outputPath;
        std::string fixtureOutputPath;
        std::string invocationOutputPath;
        std::string shadowFixturePrefix;
        std::size_t geometryBudgetBytes = 256U * 1024U * 1024U;
        std::size_t textureBudgetBytes = 256U * 1024U * 1024U;
    };

    // Installs the same named world-bin route used by the native renderer, but
    // connects it to a bounded host recorder. The recorder atomically replaces
    // its JSON snapshot whenever a more complete cull is observed.
    osg::ref_ptr<osgUtil::RenderBin> installLiveCullCapture(
        osg::Node& sceneRoot, const LiveCullCaptureConfig& config);

    // OpenMW's shadow technique mutates a previously culled StateSet after
    // OSG has cached its State uniform stack. The application overlay publishes
    // those late per-view uniforms through this narrow synchronization seam.
    void publishLiveCullShadowUniform(const osg::Uniform& uniform);
}
