#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <cstring>

#include <dlfcn.h>

#include <osg/Node>
#include <osg/StateSet>
#include <osg/Uniform>

#include "OsgLiveCullCapture.hpp"

namespace
{
    using GetOrCreateStateSet = osg::StateSet* (*)(osg::Node*);
    using AddUniform = void (*)(osg::StateSet*, osg::Uniform*, unsigned int);

    GetOrCreateStateSet resolveOriginal()
    {
        void* symbol = dlsym(RTLD_NEXT, "_ZN3osg4Node19getOrCreateStateSetEv");
        GetOrCreateStateSet function = nullptr;
        static_assert(sizeof(function) == sizeof(symbol));
        std::memcpy(&function, &symbol, sizeof(function));
        return function;
    }

    AddUniform resolveOriginalAddUniform()
    {
        void* symbol = dlsym(RTLD_NEXT, "_ZN3osg8StateSet10addUniformEPNS_7UniformEj");
        AddUniform function = nullptr;
        static_assert(sizeof(function) == sizeof(symbol));
        std::memcpy(&function, &symbol, sizeof(function));
        return function;
    }

    std::atomic<bool> sInstalled = false;
    // Intentionally process-lifetime: OSG's global prototype registry also
    // retains the object until shutdown, and preload unload order is undefined.
    osg::ref_ptr<osgUtil::RenderBin>* sPrototype = nullptr;
}

extern "C" __attribute__((visibility("default"))) osg::StateSet* openmwPs3GetOrCreateStateSet(
    osg::Node* node) asm("_ZN3osg4Node19getOrCreateStateSetEv");

extern "C" osg::StateSet* openmwPs3GetOrCreateStateSet(osg::Node* node)
{
    static GetOrCreateStateSet original = resolveOriginal();
    if (original == nullptr)
    {
        std::fputs("OPENMW_PS3_LIVE_CULL_ERROR missing OSG getOrCreateStateSet symbol\n", stderr);
        std::_Exit(126);
    }

    osg::StateSet* result = original(node);
    const char* output = std::getenv("OPENMW_PS3_CULL_CAPTURE");
    const char* fixtureOutput = std::getenv("OPENMW_PS3_CULL_FIXTURE");
    const char* invocationOutput = std::getenv("OPENMW_PS3_CULL_INVOCATIONS");
    const char* shadowFixturePrefix = std::getenv("OPENMW_PS3_CULL_SHADOW_PREFIX");
    if (node == nullptr || output == nullptr || output[0] == '\0'
        || node->getName() != "Scene Root")
        return result;

    bool expected = false;
    if (!sInstalled.compare_exchange_strong(expected, true))
        return result;

    try
    {
        OpenMWPS3::OSG::LiveCullCaptureConfig config;
        config.outputPath = output;
        if (fixtureOutput != nullptr)
            config.fixtureOutputPath = fixtureOutput;
        if (invocationOutput != nullptr)
            config.invocationOutputPath = invocationOutput;
        if (shadowFixturePrefix != nullptr)
            config.shadowFixturePrefix = shadowFixturePrefix;
        sPrototype = new osg::ref_ptr<osgUtil::RenderBin>(
            OpenMWPS3::OSG::installLiveCullCapture(*node, config));
        std::fprintf(stderr, "OPENMW_PS3_LIVE_CULL_INSTALLED output=%s\n", output);
    }
    catch (...)
    {
        std::fputs("OPENMW_PS3_LIVE_CULL_ERROR installation failed\n", stderr);
        sInstalled.store(false);
    }
    return result;
}

extern "C" __attribute__((visibility("default"))) void openmwPs3AddUniform(
    osg::StateSet* stateSet, osg::Uniform* uniform, unsigned int value)
    asm("_ZN3osg8StateSet10addUniformEPNS_7UniformEj");

extern "C" void openmwPs3AddUniform(
    osg::StateSet* stateSet, osg::Uniform* uniform, unsigned int value)
{
    static AddUniform original = resolveOriginalAddUniform();
    if (original == nullptr)
    {
        std::fputs("OPENMW_PS3_LIVE_CULL_ERROR missing OSG addUniform symbol\n", stderr);
        std::_Exit(126);
    }
    original(stateSet, uniform, value);
    if (uniform != nullptr)
        OpenMWPS3::OSG::publishLiveCullShadowUniform(*uniform);
}
