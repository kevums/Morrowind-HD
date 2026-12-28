#include "SpuLz4Runtime.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <vector>

namespace
{
    std::vector<std::uint8_t> repeatedNavmeshBlock()
    {
        std::vector<std::uint8_t> block;
        block.reserve(141);
        block.push_back(0x4fU);
        block.insert(block.end(), {'N', 'A', 'V', 'M'});
        block.push_back(4U);
        block.push_back(0U);
        for (std::uint32_t index = 0; index < 128; ++index)
            block.push_back(255U);
        block.push_back(101U);
        block.push_back(0x40U);
        block.insert(block.end(), {'N', 'A', 'V', 'M'});
        return block;
    }

    bool outputMatches(const std::vector<std::uint8_t>& output)
    {
        constexpr std::array<std::uint8_t, 4> Pattern {'N', 'A', 'V', 'M'};
        for (std::size_t index = 0; index < output.size(); ++index)
        {
            if (output[index] != Pattern[index % Pattern.size()])
                return false;
        }
        return true;
    }
}

int main()
{
    using namespace OpenMWPS3::Spu;
    constexpr std::size_t OutputBytes = 32U * 1024U;
    constexpr std::uint32_t Iterations = 64;
    std::printf(
        "OPENMW_PS3_SPU_LZ4_PROBE_BEGIN schema=1 iterations=%u output=%u\n",
        static_cast<unsigned int>(Iterations),
        static_cast<unsigned int>(OutputBytes));

    std::uint32_t failures = 0;
    const std::vector<std::uint8_t> block = repeatedNavmeshBlock();
    std::vector<std::uint8_t> output(OutputBytes, 0);
    for (std::uint32_t iteration = 0; iteration < Iterations; ++iteration)
    {
        std::size_t decoded = 0;
        const SpuLz4Result result = trySpuLz4Decompress(block.data(),
            block.size(), output.data(), output.size(), decoded);
        if (result != SpuLz4Result::Decoded || decoded != output.size()
            || !outputMatches(output))
            ++failures;
    }

    const std::array<std::uint8_t, 3> invalid {0U, 0U, 0U};
    std::size_t invalidBytes = 0;
    if (trySpuLz4Decompress(invalid.data(), invalid.size(), output.data(),
            output.size(), invalidBytes) != SpuLz4Result::DecodeFailed)
        ++failures;
    std::size_t rejectedBytes = 0;
    if (trySpuLz4Decompress(block.data(), SpuLz4MaximumInputBytes + 1U,
            output.data(), output.size(), rejectedBytes)
        != SpuLz4Result::Rejected)
        ++failures;

    const SpuLz4Stats beforeShutdown = spuLz4Stats();
    const bool countersPassed
        = beforeShutdown.initialized && beforeShutdown.healthy
        && beforeShutdown.workerStarts == 1
        && beforeShutdown.requests == Iterations + 2U
        && beforeShutdown.completed == Iterations
        && beforeShutdown.decodeFailures == 1
        && beforeShutdown.rejected == 1
        && beforeShutdown.timeouts == 0
        && beforeShutdown.protocolFailures == 0
        && beforeShutdown.inputBytes == block.size() * Iterations
        && beforeShutdown.outputBytes == OutputBytes * Iterations;
    if (!countersPassed)
        ++failures;

    shutdownSpuLz4Runtime();
    const SpuLz4Stats afterShutdown = spuLz4Stats();
    const bool shutdownPassed = !afterShutdown.initialized
        && !afterShutdown.healthy && afterShutdown.workerStops == 1;
    if (!shutdownPassed)
        ++failures;

    std::printf(
        "OPENMW_PS3_SPU_LZ4_PROBE_RESULT passed=%u starts=%u stops=%u "
        "requests=%llu completed=%llu decode_failures=%u rejected=%u "
        "input_bytes=%llu output_bytes=%llu worker_us=%llu\n",
        failures == 0 ? 1U : 0U,
        afterShutdown.workerStarts,
        afterShutdown.workerStops,
        static_cast<unsigned long long>(afterShutdown.requests),
        static_cast<unsigned long long>(afterShutdown.completed),
        afterShutdown.decodeFailures,
        afterShutdown.rejected,
        static_cast<unsigned long long>(afterShutdown.inputBytes),
        static_cast<unsigned long long>(afterShutdown.outputBytes),
        static_cast<unsigned long long>(afterShutdown.workerUsecs));
    std::printf("OPENMW_PS3_SPU_LZ4_PROBE_END failures=%u\n", failures);
    return failures == 0 ? 0 : 1;
}
