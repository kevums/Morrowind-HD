#include "platform/ps3/osg/OsgCursorImage.hpp"
#include <cassert>
#include <cstring>

using namespace OpenMWPS3;

int main()
{
    osg::ref_ptr<osg::Image> rgba = new osg::Image;
    rgba->allocateImage(1, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE);
    const unsigned char gold[] = {0xd6, 0xb5, 0x73, 0x80};
    std::memcpy(rgba->data(), gold, 4);
    assert(OSG::registerCursorImage("rgba", rgba, 1, 1, 0, 0, 0));
    assert(Renderer::nativeUiCursorImages().at("rgba").pixels[0] == 0x80d6b573);
    // DDS BC1 stores little-endian RGB565 endpoints, including on a big-endian PPU.
    // Index 0 selects gold, index 3 is transparent (endpoint0 <= endpoint1).
    const unsigned char bc1[] = {0xae, 0xcd, 0xff, 0xff, 0x0c, 0, 0, 0};
    auto* bytes = new unsigned char[8];
    std::memcpy(bytes, bc1, 8);
    osg::ref_ptr<osg::Image> compressed = new osg::Image;
    compressed->setImage(4, 4, 1, GL_COMPRESSED_RGBA_S3TC_DXT1_EXT,
        GL_COMPRESSED_RGBA_S3TC_DXT1_EXT, GL_UNSIGNED_BYTE, bytes, osg::Image::USE_NEW_DELETE);
    assert(OSG::registerCursorImage("bc1", compressed, 4, 4, 1, 2, 0));
    const auto& decoded = Renderer::nativeUiCursorImages().at("bc1");
    assert(decoded.pixels[0] == 0xffceb673);
    assert(decoded.pixels[1] == 0);
    assert(decoded.hotspotX == 1 && decoded.hotspotY == 2);
    assert(!OSG::registerCursorImage("missing", nullptr, 4, 4, 0, 0, 0));
}
