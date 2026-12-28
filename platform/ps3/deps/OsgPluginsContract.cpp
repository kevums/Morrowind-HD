#include "OsgPluginsContract.hpp"
#include "OsgFrontendGlShim.hpp"

#include <osg/Group>
#include <osg/Image>
#include <osgDB/ReaderWriter>
#include <osgDB/Registry>

#include <cstdint>
#include <cstdio>
#include <sstream>
#include <string>

USE_OSGPLUGIN(bmp)
USE_OSGPLUGIN(dds)
USE_OSGPLUGIN(freetype)
USE_OSGPLUGIN(jpeg)
USE_OSGPLUGIN(osg)
USE_OSGPLUGIN(png)
USE_OSGPLUGIN(tga)
USE_SERIALIZER_WRAPPER_LIBRARY(osg)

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

    osg::ref_ptr<osg::Image> makeImage()
    {
        osg::ref_ptr<osg::Image> image = new osg::Image;
        image->allocateImage(4, 4, 1, GL_RGB, GL_UNSIGNED_BYTE);
        for (int y = 0; y < image->t(); ++y)
        {
            for (int x = 0; x < image->s(); ++x)
            {
                unsigned char* pixel = image->data(x, y);
                pixel[0] = static_cast<unsigned char>(x * 53 + y * 7);
                pixel[1] = static_cast<unsigned char>(x * 11 + y * 61);
                pixel[2] = static_cast<unsigned char>(x * 37 + y * 19);
            }
        }
        return image;
    }

    bool imageRoundTrip(const char* extension, const osg::Image& source,
        std::uint64_t& encodedBytes)
    {
        osgDB::ReaderWriter* readerWriter
            = osgDB::Registry::instance()->getReaderWriterForExtension(extension);
        if (readerWriter == nullptr)
            return false;

        std::ostringstream output(std::ios::out | std::ios::binary);
        const osgDB::ReaderWriter::WriteResult writeResult
            = readerWriter->writeImage(source, output, nullptr);
        if (!writeResult.success())
            return false;
        const std::string encoded = output.str();
        if (encoded.empty())
            return false;
        encodedBytes += encoded.size();

        std::istringstream input(encoded, std::ios::in | std::ios::binary);
        osgDB::ReaderWriter::ReadResult readResult
            = readerWriter->readImage(input, nullptr);
        osg::Image* decoded = readResult.getImage();
        return readResult.success() && decoded != nullptr
            && decoded->s() == source.s() && decoded->t() == source.t()
            && decoded->r() == source.r() && decoded->data() != nullptr;
    }

    bool lowMemoryTgaFixtureRead()
    {
        static constexpr unsigned char fixture[] = {
            0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0,
            1, 0, 1, 0, 24, 0, 16, 16, 16,
            0, 0, 0, 0, 0, 0, 0, 0,
            'T', 'R', 'U', 'E', 'V', 'I', 'S', 'I', 'O', 'N', '-',
            'X', 'F', 'I', 'L', 'E', '.', 0,
        };
        static_assert(sizeof(fixture) == 47);

        osgDB::ReaderWriter* readerWriter
            = osgDB::Registry::instance()->getReaderWriterForExtension("tga");
        if (readerWriter == nullptr)
            return false;
        const std::string encoded(
            reinterpret_cast<const char*>(fixture), sizeof(fixture));
        std::istringstream input(encoded, std::ios::in | std::ios::binary);
        osgDB::ReaderWriter::ReadResult readResult
            = readerWriter->readImage(input, nullptr);
        osg::Image* decoded = readResult.getImage();
        return readResult.success() && decoded != nullptr
            && decoded->s() == 1 && decoded->t() == 1 && decoded->r() == 1
            && decoded->data() != nullptr && decoded->data()[0] == 16
            && decoded->data()[1] == 16 && decoded->data()[2] == 16;
    }

    bool osgRoundTrip()
    {
        osgDB::ReaderWriter* readerWriter
            = osgDB::Registry::instance()->getReaderWriterForExtension("osgt");
        if (readerWriter == nullptr)
            return false;
        osg::ref_ptr<osg::Group> source = new osg::Group;
        source->setName("wp430-root");
        osg::ref_ptr<osg::Group> child = new osg::Group;
        child->setName("wp430-child");
        source->addChild(child.get());

        std::ostringstream output(std::ios::out | std::ios::binary);
        const osgDB::ReaderWriter::WriteResult writeResult
            = readerWriter->writeNode(*source, output, nullptr);
        if (!writeResult.success() || output.str().empty())
            return false;
        std::istringstream input(output.str(), std::ios::in | std::ios::binary);
        osgDB::ReaderWriter::ReadResult readResult
            = readerWriter->readNode(input, nullptr);
        osg::Node* node = readResult.getNode();
        osg::Group* group = node != nullptr ? node->asGroup() : nullptr;
        return readResult.success() && group != nullptr
            && group->getName() == "wp430-root" && group->getNumChildren() == 1
            && group->getChild(0)->getName() == "wp430-child";
    }

    void writeResult(const OpenMWPS3OsgPluginsContractResult& result)
    {
#ifdef __PSL1GHT__
        std::FILE* file = std::fopen(
            "/dev_hdd0/tmp/openmw_ps3_wp430_osg_plugins.txt", "wb");
        if (file == nullptr)
            return;
        std::fprintf(file,
            "osg_plugins passed=%u bmp=%u dds=%u freetype=%u jpeg=%u "
            "osg=%u png=%u serializers_osg=%u tga=%u registered=%u "
            "roundtrips=%u encoded_bytes=%llu gl_calls=%u api_errors=%u "
            "hash=%016llx\n",
            result.passed, result.bmpPassed, result.ddsPassed,
            result.freetypePassed, result.jpegPassed, result.osgPassed,
            result.pngPassed, result.serializersOsgPassed, result.tgaPassed,
            result.registeredPlugins, result.imageRoundTrips,
            static_cast<unsigned long long>(result.encodedBytes),
            result.glCalls, result.apiErrors,
            static_cast<unsigned long long>(result.semanticHash));
        std::fprintf(file, "OPENMW_PS3_WP430_OSG_PLUGINS_END failures=%u\n",
            result.passed != 0 ? 0U : 1U);
        std::fclose(file);
#else
        (void)result;
#endif
    }
}

OpenMWPS3OsgPluginsContractResult openmwPs3RunOsgPluginsContract()
{
    OpenMWPS3OsgPluginsContractResult result;
    openmwPs3ResetOsgFrontendGlCallCount();
    const osg::ref_ptr<osg::Image> image = makeImage();

    result.bmpPassed = imageRoundTrip("bmp", *image, result.encodedBytes) ? 1U : 0U;
    result.ddsPassed = imageRoundTrip("dds", *image, result.encodedBytes) ? 1U : 0U;
    result.jpegPassed = imageRoundTrip("jpg", *image, result.encodedBytes) ? 1U : 0U;
    result.pngPassed = imageRoundTrip("png", *image, result.encodedBytes) ? 1U : 0U;
    result.tgaPassed = imageRoundTrip("tga", *image, result.encodedBytes)
            && lowMemoryTgaFixtureRead()
        ? 1U
        : 0U;
    result.imageRoundTrips = result.bmpPassed + result.ddsPassed
        + result.jpegPassed + result.pngPassed + result.tgaPassed;

    osgDB::ReaderWriter* freetype
        = osgDB::Registry::instance()->getReaderWriterForExtension("ttf");
    result.freetypePassed = freetype != nullptr
            && freetype->acceptsExtension("ttf")
        ? 1U
        : 0U;
    result.osgPassed = osgRoundTrip() ? 1U : 0U;
    result.serializersOsgPassed = result.osgPassed;
    result.registeredPlugins = result.bmpPassed + result.ddsPassed
        + result.freetypePassed + result.jpegPassed + result.osgPassed
        + result.pngPassed + result.serializersOsgPassed + result.tgaPassed;
    result.glCalls = openmwPs3OsgFrontendGlCallCount();
    result.passed = result.registeredPlugins == 8
            && result.imageRoundTrips == 5 && result.glCalls == 0
            && result.apiErrors == 0
        ? 1U
        : 0U;

    result.semanticHash = sFnvOffset;
    hashU32(result.semanticHash, result.passed);
    hashU32(result.semanticHash, result.bmpPassed);
    hashU32(result.semanticHash, result.ddsPassed);
    hashU32(result.semanticHash, result.freetypePassed);
    hashU32(result.semanticHash, result.jpegPassed);
    hashU32(result.semanticHash, result.osgPassed);
    hashU32(result.semanticHash, result.pngPassed);
    hashU32(result.semanticHash, result.serializersOsgPassed);
    hashU32(result.semanticHash, result.tgaPassed);
    hashU32(result.semanticHash, result.registeredPlugins);
    hashU32(result.semanticHash, result.imageRoundTrips);
    hashU32(result.semanticHash, result.glCalls);
    hashU32(result.semanticHash, result.apiErrors);
    return result;
}

int main()
{
    const OpenMWPS3OsgPluginsContractResult result
        = openmwPs3RunOsgPluginsContract();
    std::printf("OPENMW_PS3_WP430_OSG_PLUGINS schema=1\n");
    std::printf(
        "osg_plugins passed=%u bmp=%u dds=%u freetype=%u jpeg=%u "
        "osg=%u png=%u serializers_osg=%u tga=%u registered=%u "
        "roundtrips=%u encoded_bytes=%llu gl_calls=%u api_errors=%u "
        "hash=%016llx\n",
        result.passed, result.bmpPassed, result.ddsPassed,
        result.freetypePassed, result.jpegPassed, result.osgPassed,
        result.pngPassed, result.serializersOsgPassed, result.tgaPassed,
        result.registeredPlugins, result.imageRoundTrips,
        static_cast<unsigned long long>(result.encodedBytes), result.glCalls,
        result.apiErrors,
        static_cast<unsigned long long>(result.semanticHash));
    writeResult(result);
    std::printf("OPENMW_PS3_WP430_OSG_PLUGINS_END failures=%u\n",
        result.passed != 0 ? 0U : 1U);
    return result.passed != 0 ? 0 : 1;
}
