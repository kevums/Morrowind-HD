#include "platform/ps3/renderer/SavePreview.hpp"
#include <array>
#include <cassert>
#include <cstdio>
#include <string>
#include <vector>

namespace OpenMWPS3::Renderer
{
    bool admitted = true;
    std::uint32_t admittedBytes = 0;
    bool canAllocateSavePreview(const char*, std::uint32_t bytes)
    {
        admittedBytes = bytes;
        return admitted;
    }
}

namespace OpenMWPS3::Rsx
{
    constexpr unsigned IoMappingAlignment = 1024 * 1024;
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
        Target mEyeTargets[2];
        Frame mFrameBuffers[2];
        unsigned mRenderIndex = 0, mColorPitch = 40, mWidth = 8, mHeight = 8;
        bool initFails = false, pending = false;
        std::vector<std::string> events;
        std::vector<unsigned> sourceOffsets;
        bool initializeReadback(bool bounded)
        {
            assert(bounded);
            if (mReadbackBuffer)
                return true;
            events.push_back("allocate");
            tile.resize(30);
            mReadbackBuffer = tile.data(); mReadbackBytes = 120; mReadbackPitch = 40;
            return !initFails;
        }
        bool releaseReadback()
        {
            assert(!pending);
            events.push_back("release"); mReadbackBuffer = nullptr;
            return true;
        }
        void transferSurfaceToReadback(unsigned offset, unsigned pitch, unsigned width,
            unsigned rows, unsigned y)
        {
            assert(!pending && pitch == 40 && width == 8 && rows <= 3);
            sourceOffsets.push_back(offset); events.push_back("copy"); pending = true;
            for (unsigned row = 0; row < rows; ++row)
                for (unsigned x = 0; x < width; ++x)
                    tile[row * 10 + x] = (y + row < 4) ? 0xffff0000 : 0xff0000ff;
        }
        void waitForIdle() { assert(pending); events.push_back("fence"); pending = false; }
        void flushReadbackCache() { assert(!pending); events.push_back("invalidate"); }
        bool captureSavePreview(std::span<unsigned char>, std::uint32_t, std::uint32_t);
    };

#include WP1391_CAPTURE_BODY
}

int main()
{
    using namespace OpenMWPS3;
    std::array<unsigned char, 24> output {};
    Rsx::RsxRenderDevice device;
    assert(device.captureSavePreview(output, 4, 2));
    assert((device.events == std::vector<std::string>{"allocate","copy","fence","invalidate",
        "copy","fence","invalidate","copy","fence","invalidate","release"}));
    assert(device.mReadbackBuffer == nullptr && Renderer::admittedBytes == 3 * 1024 * 1024);
    assert(output[0] == 0 && output[2] == 255 && output[12] == 255 && output[14] == 0);
    assert((device.sourceOffsets == std::vector<unsigned>{11,11,11}));
    device = {}; device.mStereoActive = true;
    assert(device.captureSavePreview(output, 4, 2));
    assert((device.sourceOffsets == std::vector<unsigned>{99,99,99}));
    device = {}; assert(device.initializeReadback(true)); device.events.clear();
    assert(device.captureSavePreview(output, 4, 2));
    assert(device.mReadbackBuffer && device.events.back() == "invalidate");
    assert(Renderer::admittedBytes == 2 * 1024 * 1024);
    device = {}; device.initFails = true;
    assert(!device.captureSavePreview(output, 4, 2));
    assert((device.events == std::vector<std::string>{"allocate","release"}));
    device = {}; Renderer::admitted = false;
    assert(!device.captureSavePreview(output, 4, 2) && device.events.empty());
    Renderer::admitted = true;
    device.mGameFrameActive = false;
    assert(!device.captureSavePreview(output, 4, 2) && device.events.empty());
    device.mGameFrameActive = true; device.mGameShadowCascadeActive = true;
    assert(!device.captureSavePreview(output, 4, 2) && device.events.empty());
    device = {}; device.mWidth = 0;
    assert(!device.captureSavePreview(output, 4, 2));
    assert((device.events == std::vector<std::string>{"allocate","release"}));
    std::puts("WP1391_ACTUAL_CAPTURE_BODY_PASS tile_fence_cache_release_mono_left_eye_failure_paths");
}
