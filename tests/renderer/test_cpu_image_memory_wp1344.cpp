#include <platform/ps3/osg/CpuImageMemoryCensus.hpp>

#include <osg/ref_ptr>

#include <cassert>
#include <cstdio>
#include <string>

int main()
{
    using OpenMWPS3::OSG::CpuImageMemoryCensus;
    static_assert(sizeof(CpuImageMemoryCensus<>) < 32768);
    osg::ref_ptr<osg::Image> rgba = new osg::Image;
    rgba->allocateImage(17, 5, 1, GL_RGBA, GL_UNSIGNED_BYTE, 8);
    const auto rgbaBytes = rgba->getTotalSizeInBytesIncludingMipmaps();
    osg::ref_ptr<osg::Image> rgb = new osg::Image;
    rgb->allocateImage(3, 7, 1, GL_RGB, GL_UNSIGNED_BYTE, 4);
    const auto rgbBytes = rgb->getTotalSizeInBytesIncludingMipmaps();
    osg::ref_ptr<osg::Image> external = rgb;
    osg::ref_ptr<osg::Image> empty = new osg::Image;
    const auto modified = rgba->getModifiedCount();
    const int refs = rgba->referenceCount();
    CpuImageMemoryCensus<> census;
    census.add("rgba", rgba);
    census.add("duplicate-key", rgba);
    census.add("rgb", rgb);
    census.add("empty", empty);
    census.add("not-an-image", nullptr);
    assert(census.complete() && census.entries == 5 && census.imageCount == 3);
    assert(census.duplicateImages == 1 && census.nonImages == 1 && census.emptyImages == 1);
    assert(census.logicalBytes == rgbaBytes + rgbBytes && census.uniqueSpanBytes == census.logicalBytes);
    assert(census.oneReferenceImages == 2 && census.multipleReferenceImages == 1);
    assert(census.largest[0].bytes == rgbaBytes && std::string(census.largest[0].name.data()) == "rgba");
    assert(rgba->getModifiedCount() == modified && rgba->referenceCount() == refs);
    assert(census.largest[0].width == 17 && census.largest[0].height == 5);

    // Two independent images can view the same or overlapping pixel storage.
    std::array<unsigned char, 256> data {};
    osg::ref_ptr<osg::Image> a = new osg::Image;
    osg::ref_ptr<osg::Image> b = new osg::Image;
    osg::ref_ptr<osg::Image> c = new osg::Image;
    a->setImage(16, 1, 1, GL_RGBA, GL_RGBA, GL_UNSIGNED_BYTE, data.data(), osg::Image::NO_DELETE, 1);
    b->setImage(16, 1, 1, GL_RGBA, GL_RGBA, GL_UNSIGNED_BYTE, data.data() + 32, osg::Image::NO_DELETE, 1);
    c->setImage(16, 1, 1, GL_RGBA, GL_RGBA, GL_UNSIGNED_BYTE, data.data(), osg::Image::NO_DELETE, 1);
    CpuImageMemoryCensus<> aliases;
    aliases.add("a", a);
    aliases.add("b", b);
    aliases.add("c", c);
    assert(aliases.complete() && aliases.imageCount == 3 && aliases.overlappingImages == 2);
    assert(aliases.logicalBytes == 192 && aliases.uniqueSpanBytes == 96 && aliases.spanCount == 1);
    // Bridge two previously disjoint intervals; insertion order must not matter.
    b->setImage(16, 1, 1, GL_RGBA, GL_RGBA, GL_UNSIGNED_BYTE, data.data() + 96, osg::Image::NO_DELETE, 1);
    c->setImage(32, 1, 1, GL_RGBA, GL_RGBA, GL_UNSIGNED_BYTE, data.data() + 32, osg::Image::NO_DELETE, 1);
    CpuImageMemoryCensus<> bridge;
    bridge.add("a", a); bridge.add("b", b); bridge.add("c", c);
    assert(bridge.complete() && bridge.spanCount == 1 && bridge.uniqueSpanBytes == 160);

    // Real OSG mip metadata contributes to the retained logical pixel span.
    osg::ref_ptr<osg::Image> mip = new osg::Image;
    mip->setImage(4, 4, 1, GL_RGBA, GL_RGBA, GL_UNSIGNED_BYTE, data.data(), osg::Image::NO_DELETE, 1);
    mip->setMipmapLevels({64, 80});
    CpuImageMemoryCensus<> mips;
    mips.add(std::string(200, 'x').c_str(), mip);
    assert(mips.uniqueSpanBytes == 84 && mips.largest[0].mipmaps == 3);
    assert(std::strlen(mips.largest[0].name.data()) == 127);

    CpuImageMemoryCensus<1> bounded;
    bounded.add("rgba", rgba); bounded.add("rgb", rgb); bounded.add("rgba-again", rgba);
    assert(!bounded.complete() && bounded.truncatedImages == 1 && bounded.imageCount == 1);
    assert(bounded.duplicateImages == 1 && bounded.uniqueSpanBytes == rgbaBytes);
    osg::ref_ptr<osg::Image> invalid = new osg::Image;
    invalid->setImage(16, 1, 1, GL_RGBA, GL_RGBA, GL_UNSIGNED_BYTE,
        reinterpret_cast<unsigned char*>(std::numeric_limits<std::uintptr_t>::max() - 16), osg::Image::NO_DELETE, 1);
    CpuImageMemoryCensus<> invalidCensus;
    invalidCensus.add("overflow", invalid);
    assert(!invalidCensus.complete() && invalidCensus.invalidSpans == 1 && invalidCensus.uniqueSpanBytes == 0);
    std::puts("WP1344_CPU_IMAGE_HOST_PASS ownership=1 aliases=1 bridge=1 mipmaps=1 bounds=1 immutable=1");
}
