#include "platform/ps3/osg/OsgRgbaImageCopy.hpp"
#include "native_large_alloc_trace_wp1341.cpp"

#include <osg/ref_ptr>

#include <cassert>
#include <vector>

namespace
{
    struct BufferImage
    {
        std::vector<unsigned char> bytes;
        osg::ref_ptr<osg::Image> image = new osg::Image;
        BufferImage(int width, int height, unsigned packing, int extraRowPixels, unsigned seed)
        {
            const auto stride = osg::Image::computeRowWidthInBytes(width + extraRowPixels, GL_RGBA, GL_UNSIGNED_BYTE, packing);
            bytes.resize(stride * static_cast<unsigned>(height));
            for (std::size_t i = 0; i < bytes.size(); ++i)
                bytes[i] = static_cast<unsigned char>((i * 37 + seed) ^ (i >> 8));
            image->setImage(width, height, 1, GL_RGBA, GL_RGBA, GL_UNSIGNED_BYTE, bytes.data(),
                osg::Image::NO_DELETE, packing, extraRowPixels == 0 ? 0 : width + extraRowPixels);
        }
    };
}

int main()
{
    using OpenMWPS3::OSG::copyRgbaImageRectangle;
    unsigned cases = 0;
    for (const int width : { 1, 3, 17 })
        for (const unsigned srcPacking : { 1U, 2U, 4U, 8U })
            for (const unsigned dstPacking : { 1U, 2U, 4U, 8U })
                for (const int srcExtra : { 0, 7 })
                    for (const int dstExtra : { 0, 9 })
                        for (const int offset : { 0, 2 })
                        {
                            BufferImage source(width, 5, srcPacking, srcExtra, 13);
                            BufferImage reference(width + 4, 9, dstPacking, dstExtra, 29);
                            BufferImage candidate(width + 4, 9, dstPacking, dstExtra, 29);
                            const auto sourceBefore = source.bytes;
                            const auto modifiedBefore = candidate.image->getModifiedCount();
                            reference.image->copySubImage(offset, offset, 0, source.image);
                            assert(copyRgbaImageRectangle(*candidate.image, offset, offset, *source.image));
                            assert(reference.bytes == candidate.bytes && source.bytes == sourceBefore);
                            assert(candidate.image->getModifiedCount() == modifiedBefore);
                            ++cases;
                        }
    BufferImage source(756, 846, 4, 0, 113);
    BufferImage reference(756, 846, 4, 0, 29);
    BufferImage candidate(756, 846, 4, 0, 29);
    using namespace OpenMWPS3::Renderer;
    nearbyRenderDiagnostic.mainTerrainFrames = 1;
    nearbyRenderDiagnostic.enabled = true;
    reference.image->copySubImage(0, 0, 0, source.image);
    nearbyRenderDiagnostic.enabled = false;
    assert(largeAllocationRecords == 2);
    const auto previous = largeAllocationRecords.load();
    nearbyRenderDiagnostic.enabled = true;
    assert(copyRgbaImageRectangle(*candidate.image, 0, 0, *source.image));
    nearbyRenderDiagnostic.enabled = false;
    assert(largeAllocationRecords == previous && candidate.bytes == reference.bytes);

    BufferImage small(3, 3, 4, 0, 7);
    BufferImage separate(3, 3, 4, 0, 7);
    const auto unchanged = small.bytes;
    for (const auto& xy : { std::pair { -1, 0 }, std::pair { 0, -1 }, std::pair { 1, 0 },
             std::pair { 0, 1 }, std::pair { 3, 0 }, std::pair { 0, 3 } })
        assert(!copyRgbaImageRectangle(*small.image, xy.first, xy.second, *separate.image));
    assert(!copyRgbaImageRectangle(*small.image, 0, 0, *small.image));
    assert(small.bytes == unchanged);
    osg::ref_ptr<osg::Image> empty = new osg::Image;
    assert(!copyRgbaImageRectangle(*small.image, 0, 0, *empty));
    assert(!copyRgbaImageRectangle(*empty, 0, 0, *small.image));
    osg::ref_ptr<osg::Image> alias = new osg::Image;
    alias->setImage(3, 3, 1, GL_RGBA, GL_RGBA, GL_UNSIGNED_BYTE, small.bytes.data(), osg::Image::NO_DELETE, 4);
    assert(!copyRgbaImageRectangle(*small.image, 0, 0, *alias));
    osg::ref_ptr<osg::Image> invalid = new osg::Image;
    invalid->setImage(3, 3, 2, GL_RGBA, GL_RGBA, GL_UNSIGNED_BYTE, separate.bytes.data(), osg::Image::NO_DELETE, 4);
    assert(!copyRgbaImageRectangle(*small.image, 0, 0, *invalid));
    invalid->setImage(3, 3, 1, GL_RGBA, GL_RGBA, GL_UNSIGNED_BYTE, separate.bytes.data(), osg::Image::NO_DELETE, 3);
    assert(!copyRgbaImageRectangle(*small.image, 0, 0, *invalid));
    invalid->setImage(std::numeric_limits<int>::max(), std::numeric_limits<int>::max(), 1,
        GL_RGBA, GL_RGBA, GL_UNSIGNED_BYTE, separate.bytes.data(), osg::Image::NO_DELETE, 4);
    assert(!copyRgbaImageRectangle(*small.image, 0, 0, *invalid));
    separate.image->setRowLength(2);
    assert(!copyRgbaImageRectangle(*small.image, 0, 0, *separate.image));
    separate.image->setRowLength(0);
    separate.image->setMipmapLevels({ 4 });
    assert(!copyRgbaImageRectangle(*small.image, 0, 0, *separate.image));
    separate.image->setMipmapLevels({});
    separate.image->setPixelFormat(GL_RGB);
    assert(!copyRgbaImageRectangle(*small.image, 0, 0, *separate.image));
    separate.image->setPixelFormat(GL_RGBA);
    invalid->setImage(3, 3, 1, GL_RGBA, GL_RGBA, GL_FLOAT, separate.bytes.data(), osg::Image::NO_DELETE, 4);
    assert(!copyRgbaImageRectangle(*small.image, 0, 0, *invalid));
    assert(small.bytes == unchanged);

    // Real conversion fallback: the fast path declines it, and OSG still
    // converts the source into exactly the same destination bytes.
    osg::ref_ptr<osg::Image> ushort = new osg::Image;
    ushort->allocateImage(3, 3, 1, GL_RGBA, GL_UNSIGNED_SHORT);
    std::memset(ushort->data(), 0xd2, ushort->getTotalSizeInBytes());
    BufferImage convertReference(3, 3, 4, 0, 13), convertCandidate(3, 3, 4, 0, 13);
    convertReference.image->copySubImage(0, 0, 0, ushort);
    const bool copied = copyRgbaImageRectangle(*convertCandidate.image, 0, 0, *ushort);
    assert(!copied);
    if (!copied) convertCandidate.image->copySubImage(0, 0, 0, ushort);
    assert(convertReference.bytes == convertCandidate.bytes);
    std::printf("WP1342_RGBA_COPY_HOST_PASS layouts=%u large_bytes=2558304 old_large_allocations=2 "
        "new_large_allocations=0 unchanged_source=1 padding_preserved=1 fallback_conversion=1\n", cases);
}
