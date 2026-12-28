// Executes extracted native method bodies with real OSG image/PNG ownership.
#include "platform/ps3/osg/OsgGlobalMapImageRevision.hpp"
#include <osg/Image>
#include <osg/Texture2D>
#include <osg/NodeCallback>
#include <osgDB/Registry>
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <iterator>
#include <new>
#include <sstream>
#include <vector>

USE_OSGPLUGIN(png)

namespace {
    bool trackArrays = false;
    std::size_t watchedBytes = 0, fullImageArrays = 0;
}
void* operator new[](std::size_t size)
{
    if (trackArrays && size >= watchedBytes) ++fullImageArrays;
    if (auto* result = std::malloc(size)) return result;
    throw std::bad_alloc();
}
void operator delete[](void* pointer) noexcept { std::free(pointer); }
void operator delete[](void* pointer, std::size_t) noexcept { std::free(pointer); }

namespace Debug { enum Level { Error, Warning }; }
std::ostream& Log(Debug::Level) { return std::cerr; }

// Publication scheduling and the work queue are modeled. Image storage, deep
// copying, revision checks, the extracted save bodies and PNG codec are real.
struct Ps3GlobalMapUpdate : osg::NodeCallback
{
    osg::ref_ptr<osg::Image> image;
    bool pending = false;
    unsigned calls = 0;
    explicit Ps3GlobalMapUpdate(osg::Image* value) : image(value) {}
    void publishReady()
    {
        ++calls;
        if (pending) {
            const unsigned char value[4] = {19, 43, 71, 211};
            std::memcpy(image->data(7, 9), value, 4);
            image->dirty(); pending = false;
        }
    }
};
namespace ESM {
    struct GlobalMap {
        struct Bounds { int mMinX, mMaxX, mMinY, mMaxY; } mBounds {};
        std::vector<char> mImageData;
    };
}
namespace SceneUtil {
    struct WorkItem : osg::Referenced {
        bool done = false;
        virtual void doWork() = 0;
        void waitTillDone() { if (!done) { doWork(); done = true; } }
    };
    struct WorkQueue {
        unsigned queued = 0;
        void addWorkItem(WorkItem*, bool front) { assert(front); ++queued; }
    };
}

#include WP1395_PNG_BODY

namespace MWRender {
    struct GlobalMap {
        struct WritePng;
        osg::ref_ptr<osg::Image> mOverlayImage;
        osg::ref_ptr<osg::NodeCallback> mNativePublicationCallback;
        osg::ref_ptr<WritePng> mWritePng;
        SceneUtil::WorkQueue queue;
        SceneUtil::WorkQueue* mWorkQueue = &queue;
        int mMinX = -27, mMaxX = 25, mMinY = -38, mMaxY = 9;
        void ensureLoaded() {}
        void asyncWritePng();
        void write(ESM::GlobalMap&);
    };
#include WP1395_WORK_BODY
#include WP1395_PREPARE_BODY
#include WP1395_WRITE_BODY
}

void verifyPng(const std::vector<char>& data, const osg::Image& expected, const std::string& path)
{
    assert(!data.empty());
    std::ofstream(path, std::ios::binary).write(data.data(), data.size());
    auto* codec = osgDB::Registry::instance()->getReaderWriterForExtension("png");
    assert(codec);
    std::istringstream stream(std::string(data.begin(), data.end()));
    auto result = codec->readImage(stream);
    assert(result.success());
    auto* image = result.getImage();
    assert(image->s() == expected.s() && image->t() == expected.t());
    assert(image->getPixelFormat() == GL_RGBA && image->getDataType() == GL_UNSIGNED_BYTE);
    for (int row = 0; row < expected.t(); ++row)
        assert(std::memcmp(image->data(0, row), expected.data(0, row), expected.s()*4) == 0);
}

int main(int argc, char** argv)
{
    assert(argc == 4);
    const bool candidate = std::string(argv[1]) == "candidate";
    assert(candidate || std::string(argv[1]) == "control");
    std::ifstream input(argv[2], std::ios::binary);
    std::vector<unsigned char> pixels((std::istreambuf_iterator<char>(input)), {});
    assert(pixels.size() == 954*864*4);
    watchedBytes = pixels.size();
    assert(osgDB::Registry::instance()->getReaderWriterForExtension("png"));
    const std::string output = argv[3];
    MWRender::GlobalMap empty;
    empty.asyncWritePng(); assert(empty.queue.queued == 0);

    MWRender::GlobalMap map;
    map.mOverlayImage = new osg::Image;
    map.mOverlayImage->allocateImage(954, 864, 1, GL_RGBA, GL_UNSIGNED_BYTE, 1);
    std::memcpy(map.mOverlayImage->data(), pixels.data(), pixels.size());
    osg::ref_ptr<Ps3GlobalMapUpdate> publication = new Ps3GlobalMapUpdate(map.mOverlayImage);
    map.mNativePublicationCallback = publication;
    const auto prepare = [&] {
        const auto before = fullImageArrays;
        const auto references = map.mOverlayImage->referenceCount();
        const auto revision = map.mOverlayImage->getModifiedCount();
        trackArrays = true; map.asyncWritePng(); trackArrays = false;
        assert(fullImageArrays-before == (candidate ? 0 : 1));
        assert(map.mOverlayImage->referenceCount() == references);
        assert(map.mOverlayImage->getModifiedCount() == revision);
    };
    ESM::GlobalMap save;
    prepare();
    assert(map.queue.queued == (candidate ? 0U : 1U));
    map.write(save);
    assert(save.mBounds.mMinX == -27 && save.mBounds.mMaxX == 25);
    assert(save.mBounds.mMinY == -38 && save.mBounds.mMaxY == 9);
    verifyPng(save.mImageData, *map.mOverlayImage, output+"/roundtrip.png");
    assert(std::memcmp(map.mOverlayImage->data(), pixels.data(), pixels.size()) == 0);
    assert(!map.mWritePng);

    // A publication after preparation must be included, never the stale copy.
    prepare(); publication->pending = true;
    map.write(save);
    assert(!publication->pending && map.mOverlayImage->data(7,9)[0] == 19);
    verifyPng(save.mImageData, *map.mOverlayImage, output+"/published.png");

    // Clearing after preparation must not resurrect an older explored map.
    prepare();
    std::memset(map.mOverlayImage->data(), 0, pixels.size()); map.mOverlayImage->dirty();
    map.write(save);
    verifyPng(save.mImageData, *map.mOverlayImage, output+"/cleared.png");

    // Repeated preparation and the no-preparation synchronous fallback.
    prepare(); prepare(); map.write(save);
    verifyPng(save.mImageData, *map.mOverlayImage, output+"/repeated.png");
    std::memcpy(map.mOverlayImage->data(), pixels.data(), pixels.size()); map.mOverlayImage->dirty();
    map.write(save);
    verifyPng(save.mImageData, *map.mOverlayImage, output+"/fallback.png");
    assert(map.queue.queued == (candidate ? 0U : 5U));
    assert(publication->calls == (candidate ? 10U : 14U));
    std::cout << "WP1395_MAP_SAVE_HOST_PASS variant=" << argv[1]
              << " prepare_full_image_arrays=" << fullImageArrays
              << " source_bytes=" << watchedBytes << " real_osg_png=1\n";
}
