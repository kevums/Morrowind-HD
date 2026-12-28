// Real decoder and JPEG library; modeled kernel admission, tracked heap requests.
#include "platform/ps3/osg/SavePreviewJpeg.hpp"
#include "platform/ps3/renderer/SavePreviewMemory.hpp"
#include <cassert>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <iterator>
#include <vector>
#include WP1422_ALLOCATIONS

using namespace OpenMWPS3;

int main(int argc, char** argv)
{
    assert(argc == 4);
    std::ifstream input(argv[1], std::ios::binary);
    assert(input);
    const std::vector<char> jpeg(std::istreambuf_iterator<char>(input), {});
    std::vector<unsigned char> pixels(Renderer::SavePreviewDisplayWidth * Renderer::SavePreviewDisplayHeight * 3);
    Allocations::begin();
#if WP1422_CANDIDATE
    OSG::SavePreviewJpegStats stats;
    const bool decoded = OSG::decodeSavePreviewJpeg(jpeg, pixels, &stats);
#else
    const bool decoded = OSG::decodeSavePreviewJpeg(jpeg, pixels);
#endif
    Allocations::enabled = false;
    assert(decoded && Allocations::live == 0);
    const auto peak = Allocations::peak;
    std::ofstream output(argv[2], std::ios::binary);
    output.write(reinterpret_cast<const char*>(pixels.data()), pixels.size());
    output.close();
#if WP1422_CANDIDATE
    assert(!stats.arenaExhausted && stats.arenaHighWater <= OSG::SavePreviewJpegDetail::Memory::ArenaBytes);
    assert(peak >= stats.workspaceBytes && peak - stats.workspaceBytes < 16 * 1024);
    assert(peak + pixels.size() + 16 * 1024 <= OSG::SavePreviewDecodeAdmissionBytes);
    // Reject a zero arena, one byte short of this actual decode's requirement,
    // and allocation failure. Every attempt must permit a subsequent decode.
    for (auto capacity : {std::size_t(0), stats.arenaHighWater - 1})
    {
        OSG::SavePreviewJpegStats rejected;
        Allocations::begin();
        assert(!OSG::decodeSavePreviewJpeg(jpeg, pixels, &rejected, capacity));
        Allocations::enabled = false;
        assert(Allocations::live == 0 && rejected.arenaExhausted && rejected.arenaHighWater <= capacity);
    }
    Allocations::failNextNew = true;
    assert(!OSG::decodeSavePreviewJpeg(jpeg, pixels, &stats));
    assert(stats.workspaceBytes == 0);
    assert(OSG::decodeSavePreviewJpeg(jpeg, pixels, &stats));
    assert(OSG::decodeSavePreviewJpeg(jpeg, pixels, nullptr, stats.arenaHighWater));
    constexpr unsigned ObservedFree = 8757248;
    assert(!Renderer::admitSavePreviewMemory(0, ObservedFree, 1024 * 1024));
    assert(Renderer::admitSavePreviewMemory(0, ObservedFree, OSG::SavePreviewDecodeAdmissionBytes));
    constexpr auto boundary = Renderer::SavePreviewReserve + OSG::SavePreviewDecodeAdmissionBytes;
    assert(Renderer::admitSavePreviewMemory(0, boundary, OSG::SavePreviewDecodeAdmissionBytes));
    assert(!Renderer::admitSavePreviewMemory(0, boundary - 1, OSG::SavePreviewDecodeAdmissionBytes));
    assert(!Renderer::admitSavePreviewMemory(-1, boundary, OSG::SavePreviewDecodeAdmissionBytes));
    std::cout << "WP1422_DECODE_PASS fixture=" << argv[3] << " workspace=" << stats.workspaceBytes
              << " arena_peak=" << stats.arenaHighWater << " heap_peak=" << peak << '\n';
#else
    std::cout << "WP1422_CONTROL_PASS fixture=" << argv[3] << " heap_peak=" << peak << '\n';
#endif
}
