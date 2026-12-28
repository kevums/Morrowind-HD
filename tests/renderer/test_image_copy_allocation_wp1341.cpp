// Reproduce the suspected equal-size RGBA copy using the pinned real OSG library.
#include "native_large_alloc_trace_wp1341.cpp"

#include <osg/Image>
#include <osg/ref_ptr>

#include <cassert>
#include <cstring>

int main()
{
    using namespace OpenMWPS3::Renderer;
    osg::ref_ptr<osg::Image> source = new osg::Image;
    osg::ref_ptr<osg::Image> destination = new osg::Image;
    source->allocateImage(756, 846, 1, GL_RGBA, GL_UNSIGNED_BYTE, 4);
    destination->allocateImage(756, 846, 1, GL_RGBA, GL_UNSIGNED_BYTE, 4);
    const auto bytes = source->getTotalSizeInBytes();
    assert(bytes == 2558304 && destination->getTotalSizeInBytes() == bytes);
    for (unsigned i = 0; i < bytes; ++i) source->data()[i] = static_cast<unsigned char>(i);
    std::memset(destination->data(), 0xa5, bytes);
    nearbyRenderDiagnostic.mainTerrainFrames = 1;
    nearbyRenderDiagnostic.enabled = true;
    destination->copySubImage(0, 0, 0, source);
    nearbyRenderDiagnostic.enabled = false;
    assert(largeAllocationRecords == 2);
    assert(std::memcmp(source->data(), destination->data(), bytes) == 0);
    std::puts("WP1341_OSG_RGBA_COPY_REPRODUCED width=756 height=846 pixel_bytes=2558304 "
        "large_allocations=2 expected_each_bytes=5116608 identical_output=1");
}
