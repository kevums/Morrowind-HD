#ifndef OPENMW_PS3_PLATFORM_PS3_DEPS_LZ4_CONTRACT_HPP
#define OPENMW_PS3_PLATFORM_PS3_DEPS_LZ4_CONTRACT_HPP

#include <cstdint>

namespace OpenMWPS3::Dependencies
{
    struct Lz4ContractResult
    {
        std::uint32_t version = 0;
        std::uint32_t sourceBytes = 0;
        std::uint32_t blockBytes = 0;
        std::uint32_t highCompressionBytes = 0;
        std::uint32_t frameBytes = 0;
        std::uint64_t sourceHash = 0;
        std::uint64_t blockEncodedHash = 0;
        std::uint64_t highCompressionEncodedHash = 0;
        std::uint64_t frameEncodedHash = 0;
        std::uint64_t semanticHash = 0;
        bool blockRoundTrip = false;
        bool highCompressionRoundTrip = false;
        bool frameRoundTrip = false;
        bool goldenBlockDecoded = false;
        bool goldenFrameDecoded = false;
        bool boundedFailure = false;
        bool malformedInputRejected = false;
        bool passed = false;
    };

    Lz4ContractResult runLz4Contract();
    bool verifyLz4ExternalStreams(const char* blockPath, const char* framePath);
}

#endif
