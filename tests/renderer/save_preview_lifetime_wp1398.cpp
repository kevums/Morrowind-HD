// Actual capture and StateManager bodies; modeled kernel/GPU, real OSG/JPEG.
#include "platform/ps3/renderer/SavePreview.hpp"
#include "platform/ps3/renderer/SavePreviewMemory.hpp"
#include "platform/ps3/osg/SavePreviewJpeg.hpp"
#include <osg/Image>
#include <osgDB/Registry>
#include <array>
#include <cassert>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <new>
#include <sstream>
#include <vector>

USE_OSGPLUGIN(jpeg)

namespace Allocations
{
    struct Entry { void* pointer = nullptr; std::size_t bytes = 0; };
    Entry entries[8192];
    bool enabled = false, failNextNew = false;
    std::size_t live = 0, peak = 0, calls = 0;
    void add(void* p, std::size_t n)
    {
        if (!enabled || !p) return;
        for (auto& e : entries) if (!e.pointer)
        {
            e = {p, n}; live += n; peak = std::max(peak, live); ++calls; return;
        }
        std::abort();
    }
    void remove(void* p)
    {
        if (!p) return;
        for (auto& e : entries) if (e.pointer == p)
        { live -= e.bytes; e = {}; return; }
    }
    void begin() { assert(live == 0); peak = calls = 0; enabled = true; }
}
extern "C" void* __real_malloc(std::size_t);
extern "C" void __real_free(void*);
extern "C" void* __real_calloc(std::size_t, std::size_t);
extern "C" void* __real_realloc(void*, std::size_t);
extern "C" void* __wrap_malloc(std::size_t n)
{ void* p = __real_malloc(n); Allocations::add(p, n); return p; }
extern "C" void __wrap_free(void* p) { Allocations::remove(p); __real_free(p); }
extern "C" void* __wrap_calloc(std::size_t n, std::size_t s)
{ void* p = __real_calloc(n, s); Allocations::add(p, n*s); return p; }
extern "C" void* __wrap_realloc(void* p, std::size_t n)
{
    void* result = __real_realloc(p, n);
    if (result || n == 0) { Allocations::remove(p); Allocations::add(result, n); }
    return result;
}
void* operator new(std::size_t n)
{
    if (Allocations::failNextNew) { Allocations::failNextNew = false; throw std::bad_alloc(); }
    if (void* p = __wrap_malloc(n ? n : 1)) return p;
    throw std::bad_alloc();
}
void* operator new[](std::size_t n) { return ::operator new(n); }
void* operator new(std::size_t n, const std::nothrow_t&) noexcept
{ try { return ::operator new(n); } catch (...) { return nullptr; } }
void* operator new[](std::size_t n, const std::nothrow_t&) noexcept
{ try { return ::operator new(n); } catch (...) { return nullptr; } }
void operator delete(void* p) noexcept { __wrap_free(p); }
void operator delete[](void* p) noexcept { __wrap_free(p); }
void operator delete(void* p, std::size_t) noexcept { __wrap_free(p); }
void operator delete[](void* p, std::size_t) noexcept { __wrap_free(p); }
void operator delete(void* p, const std::nothrow_t&) noexcept { __wrap_free(p); }
void operator delete[](void* p, const std::nothrow_t&) noexcept { __wrap_free(p); }

namespace Model
{
    constexpr std::uint32_t MiB = 1024*1024, ObservedFree = 11116544;
    struct Query { std::string_view phase; int result; unsigned available, additional; bool admitted; };
    std::array<Query, 8> queries;
    unsigned queryCount = 0, freeBytes = ObservedFree, encodeFree = ObservedFree;
    int queryResult = 0, encodeQueryResult = 0;
    bool trackEncoder = false, failEncoder = false;
    void reset()
    {
        queryCount = 0; freeBytes = encodeFree = ObservedFree;
        queryResult = encodeQueryResult = 0; trackEncoder = failEncoder = false;
    }
}
namespace OpenMWPS3::Renderer
{
    bool canAllocateSavePreview(const char* phase, std::uint32_t additional)
    {
        const bool ok = admitSavePreviewMemory(Model::queryResult, Model::freeBytes, additional);
        assert(Model::queryCount < Model::queries.size());
        Model::queries[Model::queryCount++] = {phase, Model::queryResult, Model::freeBytes, additional, ok};
        return ok;
    }
}
namespace OpenMWPS3::Rsx
{
    constexpr unsigned IoMappingAlignment = Model::MiB;
    struct Target { unsigned colorOffset = 99, colorPitch = 40, width = 8, height = 8; };
    struct Frame { unsigned offset = 11; };
    struct RsxRenderDevice
    {
        bool mInitialized = true, mGameFrameActive = true, mGameShadowCascadeActive = false;
        void* mContext = this;
        std::uint32_t* mReadbackBuffer = nullptr;
        std::vector<std::uint32_t> tile;
        unsigned mReadbackBytes = 0, mReadbackPitch = 0;
        bool mStereoActive = false;
        Target mEyeTargets[2]; Frame mFrameBuffers[2];
        unsigned mRenderIndex = 0, mColorPitch = 40, mWidth = 8, mHeight = 8;
        bool allocationFails = false, mapFails = false, releaseFails = false, pending = false, noisy = false;
        std::vector<std::string> events;
        std::vector<unsigned> offsets;
        bool initializeReadback(bool bounded)
        {
            assert(bounded);
            if (mReadbackBuffer) return true;
            events.push_back("allocate");
            if (allocationFails) return false;
            assert(Model::freeBytes >= IoMappingAlignment);
            Model::freeBytes -= IoMappingAlignment;
            assert(Model::freeBytes >= Renderer::SavePreviewReserve);
            tile.resize(IoMappingAlignment / 4);
            mReadbackBuffer = tile.data();
            mReadbackBytes = noisy ? IoMappingAlignment : 120;
            mReadbackPitch = noisy ? mColorPitch+128 : 40;
            return !mapFails;
        }
        bool releaseReadback()
        {
            assert(!pending); events.push_back("release");
            if (mReadbackBuffer && !releaseFails) Model::freeBytes += IoMappingAlignment;
            mReadbackBuffer = nullptr;
            std::vector<std::uint32_t>().swap(tile);
            return !releaseFails;
        }
        void transferSurfaceToReadback(unsigned offset, unsigned pitch, unsigned width, unsigned rows, unsigned y)
        {
            assert(!pending && pitch == mColorPitch && width == mWidth && rows <= mReadbackBytes/mReadbackPitch);
            offsets.push_back(offset); events.push_back("copy"); pending = true;
            for (unsigned row = 0; row < rows; ++row)
                for (unsigned x = 0; x < width; ++x)
                {
                    std::uint32_t value = ((y+row)*width+x+1)*2654435761U;
                    value ^= value >> 13; value *= 2246822519U; value ^= value >> 16;
                    tile[row*(mReadbackPitch/4)+x] = noisy ? 0xff000000U | (value & 0xffffffU)
                        : (y+row < 4 ? 0xffff0000 : 0xff0000ff);
                }
        }
        void waitForIdle() { assert(pending); events.push_back("fence"); pending = false; }
        void flushReadbackCache() { assert(!pending); events.push_back("invalidate"); }
        bool captureSavePreview(std::span<unsigned char>, std::uint32_t, std::uint32_t);
    };
#include WP1398_CAPTURE_BODY
}

namespace MWBase
{
    struct World
    {
        OpenMWPS3::Rsx::RsxRenderDevice* device = nullptr;
        void screenshot(osg::Image* image, int width, int height)
        {
            image->allocateImage(width, height, 1, GL_RGB, GL_UNSIGNED_BYTE, 1);
            const bool captured = device->captureSavePreview({image->data(), image->getTotalSizeInBytes()}, width, height);
            if (!captured)
                image->setImage(0, 0, 0, GL_RGB, GL_RGB, GL_UNSIGNED_BYTE, nullptr, osg::Image::NO_DELETE, 1);
            else
            {
                // Kernel free value is already measured after the RGB allocation.
                Model::freeBytes = Model::encodeFree;
                Model::queryResult = Model::encodeQueryResult;
                if (Model::trackEncoder) Allocations::begin();
                if (Model::failEncoder) Allocations::failNextNew = true;
            }
        }
    };
    struct Environment
    {
        World world;
        static Environment& get() { static Environment e; return e; }
        World* getWorld() { return &world; }
    };
}
namespace Debug { enum Level { Error }; }
std::ostream& Log(Debug::Level) { return std::cerr; }
namespace MWState { struct StateManager { void writeScreenshot(std::vector<char>&) const; }; }
#define __PSL1GHT__ 1
#include WP1398_WRITE_BODY

int main(int argc, char** argv)
{
    assert(argc == 3);
    const bool candidate = std::string_view(argv[1]) == "candidate";
    assert(osgDB::Registry::instance()->getReaderWriterForExtension("jpg"));
    using namespace OpenMWPS3;
    using Model::MiB;
    std::size_t encoderPeak = 0;
    // The exact free-memory condition from WP1397, without a diagnostic tile.
    for (bool existing : {false, true}) for (bool stereo : {false, true})
    {
        Model::reset(); Rsx::RsxRenderDevice device; device.mStereoActive = stereo;
        if (existing) { assert(device.initializeReadback(true)); Model::freeBytes = Model::ObservedFree; device.events.clear(); }
        MWBase::Environment::get().world.device = &device; Model::trackEncoder = true;
        std::vector<char> encoded;
        MWState::StateManager().writeScreenshot(encoded);
        Allocations::enabled = false;
        if (!candidate && !existing)
        {
            assert(encoded.empty() && device.events.empty() && Model::queryCount == 1);
            assert(Model::queries[0].additional == 3*MiB && !Model::queries[0].admitted);
        }
        else
        {
            assert(!encoded.empty()); encoderPeak = std::max(encoderPeak, Allocations::peak);
            assert(Allocations::peak < 2*MiB && Allocations::calls > 10);
            assert(device.offsets == std::vector<unsigned>(3, stereo ? 99 : 11));
            std::vector<std::string> expected {"copy","fence","invalidate","copy","fence","invalidate","copy","fence","invalidate"};
            if (!existing) { expected.insert(expected.begin(), "allocate"); expected.push_back("release"); }
            assert(device.events == expected && !device.pending);
            assert((device.mReadbackBuffer != nullptr) == existing);
            if (candidate)
            {
                assert(Model::queryCount == 2 && Model::queries[0].additional == (existing ? 0U : MiB));
                assert(Model::queries[1].phase == "encode" && Model::queries[1].additional == 2*MiB);
                assert(Model::queries[1].available == Model::ObservedFree && Model::queries[1].admitted);
            }
            std::vector<unsigned char> decoded(Renderer::SavePreviewDisplayWidth*Renderer::SavePreviewDisplayHeight*3);
            assert(OSG::decodeSavePreviewJpeg(encoded, decoded));
            assert(decoded[2] > 240 && decoded[0] < 10); // bottom-up blue below red
            const auto top = decoded.size()-Renderer::SavePreviewDisplayWidth*3;
            assert(decoded[top] > 240 && decoded[top+2] < 10);
            if (!existing && !stereo) std::ofstream(argv[2], std::ios::binary).write(encoded.data(), encoded.size());
        }
        std::vector<char>().swap(encoded);
        assert(Allocations::live == 0);
    }
    if (candidate)
    {
        Model::reset(); Rsx::RsxRenderDevice device;
        device.noisy = true; device.mWidth = 1280; device.mHeight = 720; device.mColorPitch = 1280*4;
        MWBase::Environment::get().world.device = &device; Model::trackEncoder = true;
        std::vector<char> encoded;
        MWState::StateManager().writeScreenshot(encoded);
        Allocations::enabled = false;
        assert(encoded.size() > 50000 && !device.mReadbackBuffer && device.offsets.size() == 4);
        assert(Allocations::peak < 2*MiB && Allocations::calls > 10);
        encoderPeak = std::max(encoderPeak, Allocations::peak);
        jpeg_decompress_struct jpeg {}; jpeg_error_mgr error {};
        jpeg.err = jpeg_std_error(&error); jpeg_create_decompress(&jpeg);
        jpeg_mem_src(&jpeg, reinterpret_cast<const unsigned char*>(encoded.data()), encoded.size());
        assert(jpeg_read_header(&jpeg, TRUE) == JPEG_HEADER_OK);
        assert(jpeg.image_width == 518 && jpeg.image_height == 266 && jpeg.num_components == 3);
        jpeg_destroy_decompress(&jpeg);
        std::vector<unsigned char> decoded(Renderer::SavePreviewDisplayWidth*Renderer::SavePreviewDisplayHeight*3);
        assert(OSG::decodeSavePreviewJpeg(encoded, decoded));
        std::ofstream(std::string(argv[2])+".noise.jpg", std::ios::binary).write(encoded.data(), encoded.size());
        std::cout << "WP1398_NOISE_ENCODER bytes=" << encoded.size() << " tracked_peak=" << Allocations::peak << '\n';
        std::vector<char>().swap(encoded); assert(Allocations::live == 0);
    }
    // Admission boundaries and query failures retain the 8 MiB reserve.
    for (unsigned additional : {0U, MiB, 2*MiB, 3*MiB})
    {
        assert(Renderer::admitSavePreviewMemory(0, Renderer::SavePreviewReserve+additional, additional));
        assert(!Renderer::admitSavePreviewMemory(0, Renderer::SavePreviewReserve+additional-1, additional));
        assert(!Renderer::admitSavePreviewMemory(-1, 0xffffffff, additional));
    }
    for (int failure = 0; failure < 8; ++failure)
    {
        Model::reset(); Model::freeBytes = Model::encodeFree = 20*MiB;
        Rsx::RsxRenderDevice device; MWBase::Environment::get().world.device = &device;
        if (failure == 0) device.allocationFails = true;
        if (failure == 1) device.mapFails = true;
        if (failure == 2) device.releaseFails = true;
        if (failure == 3) Model::queryResult = -1;
        if (failure == 4) device.mGameFrameActive = false;
        if (failure == 5) device.mGameShadowCascadeActive = true;
        if (failure == 6) device.mWidth = 0;
        if (failure == 7) Model::freeBytes = Renderer::SavePreviewReserve;
        std::vector<char> encoded {'s','t','a','l','e'};
        MWState::StateManager().writeScreenshot(encoded);
        assert(encoded.empty() && !device.pending && !device.mReadbackBuffer);
        assert(Model::queryCount <= 1);
    }
    if (candidate) for (int failure = 0; failure < 3; ++failure)
    {
        Model::reset(); Rsx::RsxRenderDevice device; MWBase::Environment::get().world.device = &device;
        if (failure == 0) Model::encodeFree = Renderer::SavePreviewReserve+2*MiB-1;
        if (failure == 1) Model::encodeQueryResult = -1;
        if (failure == 2) Model::failEncoder = true;
        std::vector<char> encoded {'s','t','a','l','e'};
        MWState::StateManager().writeScreenshot(encoded);
        assert(encoded.empty() && !device.mReadbackBuffer && !device.pending);
        assert(Model::queryCount == 2 && Model::queries[0].admitted);
        assert(Model::queries[1].admitted == (failure == 2));
    }
    std::cout << "WP1398_LIFETIME_HOST_PASS variant=" << argv[1]
        << " encoder_tracked_peak=" << encoderPeak << " reserve=" << Renderer::SavePreviewReserve
        << " without_diagnostic_tile=" << candidate << '\n';
}
