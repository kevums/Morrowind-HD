#include "OsgComponentsContract.hpp"
#include "OsgFrontendGlShim.hpp"

#include <osg/Group>
#include <osg/Matrix>
#include <osg/Vec4>
#include <osgAnimation/Bone>
#include <osgDB/DynamicLibrary>
#include <osgDB/FileNameUtils>
#include <osgFX/Scribe>
#include <osgGA/EventQueue>
#include <osgGA/GUIEventAdapter>
#include <osgParticle/Particle>
#include <osgShadow/ShadowedScene>
#include <osgSim/MultiSwitch>
#include <osgText/String>
#include <osgViewer/View>

#include <cmath>
#include <cstdint>
#include <cstdio>
#include <string>

namespace
{
    constexpr std::uint64_t sFnvOffset = UINT64_C(14695981039346656037);
    constexpr std::uint64_t sFnvPrime = UINT64_C(1099511628211);

    void hashU32(std::uint64_t& hash, std::uint32_t value)
    {
        for (unsigned int byte = 0; byte < 4; ++byte)
        {
            hash ^= static_cast<std::uint8_t>(value >> (byte * 8));
            hash *= sFnvPrime;
        }
    }

    void hashI64(std::uint64_t& hash, std::int64_t value)
    {
        const auto bits = static_cast<std::uint64_t>(value);
        for (unsigned int byte = 0; byte < 8; ++byte)
        {
            hash ^= static_cast<std::uint8_t>(bits >> (byte * 8));
            hash *= sFnvPrime;
        }
    }

    std::int64_t quantize(double value)
    {
        const double scaled = value * 1000.0;
        return static_cast<std::int64_t>(
            scaled >= 0.0 ? scaled + 0.5 : scaled - 0.5);
    }

    bool near(float actual, float expected)
    {
        return std::fabs(actual - expected) < 0.0001f;
    }

    void writeResult(const OpenMWPS3OsgComponentsContractResult& result)
    {
#ifdef __PSL1GHT__
        std::FILE* file = std::fopen(
            "/dev_hdd0/tmp/openmw_ps3_wp425_osg_components.txt", "wb");
        if (file == nullptr)
            return;
        std::fprintf(file,
            "osg_components passed=%u animation=%u database=%u event=%u "
            "effects=%u particle=%u text=%u shadow=%u simulation=%u "
            "viewer=%u static_loader=%u events=%u codepoints=%u bytes=%u "
            "particle_q3=%lld,%lld,%lld gl_calls=%u api_errors=%u "
            "hash=%016llx\n",
            result.passed, result.animationPassed, result.databasePassed,
            result.eventPassed, result.effectsPassed, result.particlePassed,
            result.textPassed, result.shadowPassed, result.simulationPassed,
            result.viewerPassed, result.staticLoaderPassed, result.eventCount,
            result.textCodepoints, result.textBytes,
            static_cast<long long>(result.particleXQ3),
            static_cast<long long>(result.particleYQ3),
            static_cast<long long>(result.particleZQ3), result.glCalls,
            result.apiErrors,
            static_cast<unsigned long long>(result.semanticHash));
        std::fprintf(file,
            "OPENMW_PS3_WP425_OSG_COMPONENTS_END failures=%u\n",
            result.passed != 0 ? 0U : 1U);
        std::fclose(file);
#else
        (void)result;
#endif
    }
}

OpenMWPS3OsgComponentsContractResult openmwPs3RunOsgComponentsContract()
{
    OpenMWPS3OsgComponentsContractResult result;
    openmwPs3ResetOsgFrontendGlCallCount();

    osg::ref_ptr<osgAnimation::Bone> bone
        = new osgAnimation::Bone("move-hand");
    bone->setMatrix(osg::Matrixd::translate(1.0, 2.0, 3.0));
    const osg::Vec3d boneTranslation = bone->getMatrix().getTrans();
    result.animationPassed = bone->getName() == "move-hand"
            && boneTranslation == osg::Vec3d(1.0, 2.0, 3.0)
        ? 1U
        : 0U;

    const std::string converted
        = osgDB::convertFileNameToUnixStyle("Textures\\blade.DDS");
    const std::string extension = osgDB::getLowerCaseFileExtension(converted);
    osg::ref_ptr<osgDB::DynamicLibrary> impossibleLibrary
        = osgDB::DynamicLibrary::loadLibrary(
            "openmw-ps3-wp425-intentionally-absent-library");
    result.staticLoaderPassed = impossibleLibrary == nullptr ? 1U : 0U;
    result.databasePassed = converted == "Textures/blade.DDS"
            && extension == "dds" && result.staticLoaderPassed != 0
        ? 1U
        : 0U;

    osg::ref_ptr<osgGA::EventQueue> queue = new osgGA::EventQueue;
    queue->keyPress('m', 1.25, 'm');
    queue->keyRelease('m', 1.50, 'm');
    osgGA::EventQueue::Events events;
    const bool tookEvents = queue->takeEvents(events);
    result.eventCount = static_cast<std::uint32_t>(events.size());
    bool eventContentsPassed = tookEvents && events.size() == 2;
    if (eventContentsPassed)
    {
        auto event = events.begin();
        const auto* pressed
            = dynamic_cast<const osgGA::GUIEventAdapter*>(event->get());
        ++event;
        const auto* released
            = dynamic_cast<const osgGA::GUIEventAdapter*>(event->get());
        eventContentsPassed = pressed != nullptr && released != nullptr
            && pressed->getEventType() == osgGA::GUIEventAdapter::KEYDOWN
            && released->getEventType() == osgGA::GUIEventAdapter::KEYUP
            && pressed->getKey() == 'm' && released->getKey() == 'm'
            && near(static_cast<float>(pressed->getTime()), 1.25f)
            && near(static_cast<float>(released->getTime()), 1.50f);
    }
    result.eventPassed = eventContentsPassed ? 1U : 0U;

    osg::ref_ptr<osgFX::Scribe> scribe = new osgFX::Scribe;
    scribe->setWireframeColor(osg::Vec4(0.25f, 0.5f, 0.75f, 1.0f));
    scribe->setWireframeLineWidth(2.0f);
    const osg::Vec4 color = scribe->getWireframeColor();
    result.effectsPassed = near(color.r(), 0.25f) && near(color.g(), 0.5f)
            && near(color.b(), 0.75f) && near(color.a(), 1.0f)
            && near(scribe->getWireframeLineWidth(), 2.0f)
        ? 1U
        : 0U;

    osgParticle::Particle particle;
    particle.setLifeTime(2.0);
    particle.setMass(4.0f);
    particle.setPosition(osg::Vec3(1.0f, 2.0f, 3.0f));
    particle.setVelocity(osg::Vec3(4.0f, -2.0f, 0.5f));
    const bool particleAlive = particle.update(0.5, false);
    const osg::Vec3 particlePosition = particle.getPosition();
    result.particleXQ3 = quantize(particlePosition.x());
    result.particleYQ3 = quantize(particlePosition.y());
    result.particleZQ3 = quantize(particlePosition.z());
    result.particlePassed = particleAlive && near(particle.getMass(), 4.0f)
            && near(static_cast<float>(particle.getLifeTime()), 2.0f)
            && result.particleXQ3 == 3000 && result.particleYQ3 == 1000
            && result.particleZQ3 == 3250
        ? 1U
        : 0U;

    const std::string utf8("Move \xE2\x9C\x93");
    osgText::String text(utf8, osgText::String::ENCODING_UTF8);
    const std::string encoded = text.createUTF8EncodedString();
    result.textCodepoints = static_cast<std::uint32_t>(text.size());
    result.textBytes = static_cast<std::uint32_t>(encoded.size());
    result.textPassed = result.textCodepoints == 6 && result.textBytes == 8
            && encoded == utf8
        ? 1U
        : 0U;

    osg::ref_ptr<osgShadow::ShadowedScene> shadowed
        = new osgShadow::ShadowedScene;
    shadowed->setReceivesShadowTraversalMask(0x1234U);
    shadowed->setCastsShadowTraversalMask(0x5678U);
    result.shadowPassed = shadowed->getShadowSettings() != nullptr
            && shadowed->getReceivesShadowTraversalMask() == 0x1234U
            && shadowed->getCastsShadowTraversalMask() == 0x5678U
        ? 1U
        : 0U;

    osg::ref_ptr<osgSim::MultiSwitch> multiSwitch = new osgSim::MultiSwitch;
    multiSwitch->addChild(new osg::Group);
    multiSwitch->addChild(new osg::Group);
    multiSwitch->setValue(0, 0, true);
    multiSwitch->setValue(0, 1, false);
    multiSwitch->setValueName(0, "gameplay");
    result.simulationPassed = multiSwitch->getNumChildren() == 2
            && multiSwitch->getValue(0, 0) && !multiSwitch->getValue(0, 1)
            && multiSwitch->getValueName(0) == "gameplay"
        ? 1U
        : 0U;

    osg::ref_ptr<osgViewer::View> view = new osgViewer::View;
    result.viewerPassed = view->getCamera() != nullptr
            && view->getEventQueue() != nullptr && view->getScene() != nullptr
        ? 1U
        : 0U;

    result.glCalls = openmwPs3OsgFrontendGlCallCount();
    result.passed = result.animationPassed != 0 && result.databasePassed != 0
            && result.eventPassed != 0 && result.effectsPassed != 0
            && result.particlePassed != 0 && result.textPassed != 0
            && result.shadowPassed != 0 && result.simulationPassed != 0
            && result.viewerPassed != 0 && result.staticLoaderPassed != 0
            && result.glCalls == 0 && result.apiErrors == 0
        ? 1U
        : 0U;

    result.semanticHash = sFnvOffset;
    hashU32(result.semanticHash, result.passed);
    hashU32(result.semanticHash, result.animationPassed);
    hashU32(result.semanticHash, result.databasePassed);
    hashU32(result.semanticHash, result.eventPassed);
    hashU32(result.semanticHash, result.effectsPassed);
    hashU32(result.semanticHash, result.particlePassed);
    hashU32(result.semanticHash, result.textPassed);
    hashU32(result.semanticHash, result.shadowPassed);
    hashU32(result.semanticHash, result.simulationPassed);
    hashU32(result.semanticHash, result.viewerPassed);
    hashU32(result.semanticHash, result.staticLoaderPassed);
    hashU32(result.semanticHash, result.eventCount);
    hashU32(result.semanticHash, result.textCodepoints);
    hashU32(result.semanticHash, result.textBytes);
    hashU32(result.semanticHash, result.glCalls);
    hashU32(result.semanticHash, result.apiErrors);
    hashI64(result.semanticHash, result.particleXQ3);
    hashI64(result.semanticHash, result.particleYQ3);
    hashI64(result.semanticHash, result.particleZQ3);
    return result;
}

int main()
{
    const OpenMWPS3OsgComponentsContractResult result
        = openmwPs3RunOsgComponentsContract();
    std::printf("OPENMW_PS3_WP425_OSG_COMPONENTS schema=1\n");
    std::printf(
        "osg_components passed=%u animation=%u database=%u event=%u "
        "effects=%u particle=%u text=%u shadow=%u simulation=%u "
        "viewer=%u static_loader=%u events=%u codepoints=%u bytes=%u "
        "particle_q3=%lld,%lld,%lld gl_calls=%u api_errors=%u "
        "hash=%016llx\n",
        result.passed, result.animationPassed, result.databasePassed,
        result.eventPassed, result.effectsPassed, result.particlePassed,
        result.textPassed, result.shadowPassed, result.simulationPassed,
        result.viewerPassed, result.staticLoaderPassed, result.eventCount,
        result.textCodepoints, result.textBytes,
        static_cast<long long>(result.particleXQ3),
        static_cast<long long>(result.particleYQ3),
        static_cast<long long>(result.particleZQ3), result.glCalls,
        result.apiErrors,
        static_cast<unsigned long long>(result.semanticHash));
    writeResult(result);
    std::printf("OPENMW_PS3_WP425_OSG_COMPONENTS_END failures=%u\n",
        result.passed != 0 ? 0U : 1U);
    return result.passed != 0 ? 0 : 1;
}
