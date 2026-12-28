#include "Lz4Contract.hpp"

#include <lz4.h>
#include <lz4frame.h>
#include <lz4hc.h>

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <cstdio>

namespace OpenMWPS3::Dependencies
{
    namespace
    {
        constexpr std::size_t SourceSize = 32U * 1024U;
        constexpr std::size_t FrameCapacity = SourceSize + 1024U;
        constexpr std::uint64_t FnvOffset = 1469598103934665603ULL;
        constexpr std::uint64_t FnvPrime = 1099511628211ULL;
        constexpr std::uint64_t ExpectedSourceHash = 0x0e3691d61e13470dULL;
        constexpr std::array<char, 22> GoldenPlain {
            'O', 'p', 'e', 'n', 'M', 'W', '-', 'P', 'S', '3', '-', 'L', 'Z', '4', '-',
            'G', 'O', 'L', 'D', 'E', 'N', '\n',
        };
        constexpr std::array<char, 24> GoldenBlock {
            static_cast<char>(0xf0), 7,
            'O', 'p', 'e', 'n', 'M', 'W', '-', 'P', 'S', '3', '-', 'L', 'Z', '4', '-',
            'G', 'O', 'L', 'D', 'E', 'N', '\n',
        };
        constexpr std::array<unsigned char, 37> GoldenFrame {
            0x04, 0x22, 0x4d, 0x18, 0x60, 0x40, 0x82,
            0x16, 0x00, 0x00, 0x80,
            'O', 'p', 'e', 'n', 'M', 'W', '-', 'P', 'S', '3', '-', 'L', 'Z', '4', '-',
            'G', 'O', 'L', 'D', 'E', 'N', '\n',
            0x00, 0x00, 0x00, 0x00,
        };

        void hashBytes(std::uint64_t& hash, const void* data, std::size_t size)
        {
            const auto* bytes = static_cast<const unsigned char*>(data);
            for (std::size_t index = 0; index < size; ++index)
            {
                hash ^= bytes[index];
                hash *= FnvPrime;
            }
        }

        void hashU32(std::uint64_t& hash, std::uint32_t value)
        {
            for (unsigned int shift : { 0U, 8U, 16U, 24U })
            {
                const unsigned char byte
                    = static_cast<unsigned char>((value >> shift) & 0xffU);
                hashBytes(hash, &byte, 1);
            }
        }

        void hashU64(std::uint64_t& hash, std::uint64_t value)
        {
            for (unsigned int shift : { 0U, 8U, 16U, 24U, 32U, 40U, 48U, 56U })
            {
                const unsigned char byte
                    = static_cast<unsigned char>((value >> shift) & 0xffU);
                hashBytes(hash, &byte, 1);
            }
        }

        std::array<char, SourceSize> makeSource()
        {
            constexpr std::array<unsigned char, 32> Phrase {
                'O', 'p', 'e', 'n', 'M', 'W', '-', 'P', 'S', '3', '-', 'L', 'Z', '4', '-', 'C',
                'o', 'n', 't', 'r', 'a', 'c', 't', '-', '0', '1', '-', 'A', 'r', 'c', 'h', '\n',
            };
            std::array<char, SourceSize> source {};
            std::uint32_t random = 0x6d5a56e9U;
            for (std::size_t index = 0; index < source.size(); ++index)
            {
                const std::size_t blockOffset = index & 1023U;
                if (blockOffset < 768U)
                {
                    source[index] = static_cast<char>(Phrase[index % Phrase.size()]);
                }
                else
                {
                    random ^= random << 13U;
                    random ^= random >> 17U;
                    random ^= random << 5U;
                    source[index] = static_cast<char>(random & 0xffU);
                }
            }
            return source;
        }

        template <std::size_t Size>
        bool roundTripBlock(const std::array<char, Size>& source,
            const char* compressed, int compressedBytes)
        {
            std::array<char, Size> restored {};
            const int restoredBytes = LZ4_decompress_safe(compressed,
                restored.data(), compressedBytes, static_cast<int>(restored.size()));
            return restoredBytes == static_cast<int>(source.size())
                && std::equal(source.begin(), source.end(), restored.begin());
        }

        template <std::size_t SourceBytes, std::size_t FrameBytes>
        bool roundTripFrame(const std::array<char, SourceBytes>& source,
            const std::array<unsigned char, FrameBytes>& frame, std::size_t frameBytes)
        {
            LZ4F_dctx* context = nullptr;
            if (LZ4F_isError(LZ4F_createDecompressionContext(
                    &context, LZ4F_VERSION)) != 0U || context == nullptr)
                return false;

            std::array<char, SourceBytes> restored {};
            std::size_t inputOffset = 0;
            std::size_t outputOffset = 0;
            std::size_t nextHint = 1;
            bool progress = true;
            while (nextHint != 0U && inputOffset < frameBytes
                && outputOffset < restored.size() && progress)
            {
                std::size_t inputBytes = frameBytes - inputOffset;
                std::size_t outputBytes = restored.size() - outputOffset;
                nextHint = LZ4F_decompress(context,
                    restored.data() + outputOffset, &outputBytes,
                    frame.data() + inputOffset, &inputBytes, nullptr);
                if (LZ4F_isError(nextHint) != 0U)
                {
                    LZ4F_freeDecompressionContext(context);
                    return false;
                }
                progress = inputBytes != 0U || outputBytes != 0U;
                inputOffset += inputBytes;
                outputOffset += outputBytes;
            }
            LZ4F_freeDecompressionContext(context);
            return nextHint == 0U && inputOffset == frameBytes
                && outputOffset == source.size()
                && std::equal(source.begin(), source.end(), restored.begin());
        }

        std::uint64_t encodedHash(const void* data, std::size_t size)
        {
            std::uint64_t hash = FnvOffset;
            hashBytes(hash, data, size);
            return hash;
        }

        bool readFile(const char* path, void* data, std::size_t capacity,
            std::size_t& bytes)
        {
            bytes = 0;
            std::FILE* input = std::fopen(path, "rb");
            if (input == nullptr)
                return false;
            bytes = std::fread(data, 1, capacity, input);
            const bool complete = std::ferror(input) == 0
                && std::fgetc(input) == EOF;
            std::fclose(input);
            return complete && bytes != 0U;
        }

#ifdef __PSL1GHT__
        bool writeFile(const char* path, const void* data, std::size_t bytes)
        {
            std::FILE* output = std::fopen(path, "wb");
            if (output == nullptr)
                return false;
            const bool complete = std::fwrite(data, 1, bytes, output) == bytes;
            return std::fclose(output) == 0 && complete;
        }
#endif
    }

    Lz4ContractResult runLz4Contract()
    {
        Lz4ContractResult result;
        result.version = static_cast<std::uint32_t>(LZ4_versionNumber());
        result.sourceBytes = static_cast<std::uint32_t>(SourceSize);
        const std::array<char, SourceSize> source = makeSource();
        result.sourceHash = FnvOffset;
        hashBytes(result.sourceHash, source.data(), source.size());

        std::array<char, LZ4_COMPRESSBOUND(SourceSize)> block {};
        const int blockBytes = LZ4_compress_default(source.data(), block.data(),
            static_cast<int>(source.size()), static_cast<int>(block.size()));
        if (blockBytes <= 0)
            return result;
        result.blockBytes = static_cast<std::uint32_t>(blockBytes);
        result.blockEncodedHash
            = encodedHash(block.data(), static_cast<std::size_t>(blockBytes));
        result.blockRoundTrip = roundTripBlock(source, block.data(), blockBytes);

        std::array<char, LZ4_COMPRESSBOUND(SourceSize)> highCompression {};
        const int highCompressionBytes = LZ4_compress_HC(source.data(),
            highCompression.data(), static_cast<int>(source.size()),
            static_cast<int>(highCompression.size()), LZ4HC_CLEVEL_DEFAULT);
        if (highCompressionBytes <= 0)
            return result;
        result.highCompressionBytes
            = static_cast<std::uint32_t>(highCompressionBytes);
        result.highCompressionEncodedHash = encodedHash(highCompression.data(),
            static_cast<std::size_t>(highCompressionBytes));
        result.highCompressionRoundTrip
            = roundTripBlock(source, highCompression.data(), highCompressionBytes);

        std::array<unsigned char, FrameCapacity> frame {};
        if (LZ4F_compressFrameBound(source.size(), nullptr) > frame.size())
            return result;
        const std::size_t frameBytes = LZ4F_compressFrame(frame.data(), frame.size(),
            source.data(), source.size(), nullptr);
        if (LZ4F_isError(frameBytes) != 0U || frameBytes == 0U)
            return result;
        result.frameBytes = static_cast<std::uint32_t>(frameBytes);
        result.frameEncodedHash = encodedHash(frame.data(), frameBytes);
        result.frameRoundTrip = roundTripFrame(source, frame, frameBytes);
        result.goldenBlockDecoded = roundTripBlock(GoldenPlain,
            GoldenBlock.data(), static_cast<int>(GoldenBlock.size()));
        result.goldenFrameDecoded
            = roundTripFrame(GoldenPlain, GoldenFrame, GoldenFrame.size());

#ifdef __PSL1GHT__
        if (!writeFile("/dev_hdd0/tmp/openmw_ps3_wp370_lz4_block.bin",
                block.data(), static_cast<std::size_t>(blockBytes))
            || !writeFile("/dev_hdd0/tmp/openmw_ps3_wp370_lz4_frame.bin",
                frame.data(), frameBytes))
            return result;
#endif

        std::array<char, 1> tooSmall {};
        result.boundedFailure = LZ4_compress_default(source.data(), tooSmall.data(),
            static_cast<int>(source.size()), static_cast<int>(tooSmall.size())) == 0;
        constexpr std::array<char, 1> MalformedBlock { static_cast<char>(0xf0) };
        std::array<char, 16> malformedOutput {};
        result.malformedInputRejected = LZ4_decompress_safe(MalformedBlock.data(),
            malformedOutput.data(), static_cast<int>(MalformedBlock.size()),
            static_cast<int>(malformedOutput.size())) < 0;

        std::uint64_t semanticHash = FnvOffset;
        hashU32(semanticHash, result.version);
        hashU32(semanticHash, result.sourceBytes);
        hashU32(semanticHash, result.blockBytes);
        hashU32(semanticHash, result.highCompressionBytes);
        hashU32(semanticHash, result.frameBytes);
        hashU64(semanticHash, result.sourceHash);
        hashU32(semanticHash, result.blockRoundTrip ? 1U : 0U);
        hashU32(semanticHash, result.highCompressionRoundTrip ? 1U : 0U);
        hashU32(semanticHash, result.frameRoundTrip ? 1U : 0U);
        hashU32(semanticHash, result.goldenBlockDecoded ? 1U : 0U);
        hashU32(semanticHash, result.goldenFrameDecoded ? 1U : 0U);
        hashU32(semanticHash, result.boundedFailure ? 1U : 0U);
        hashU32(semanticHash, result.malformedInputRejected ? 1U : 0U);
        result.semanticHash = semanticHash;
        result.passed = result.version == 10904U
            && result.sourceHash == ExpectedSourceHash && result.blockRoundTrip
            && result.highCompressionRoundTrip && result.frameRoundTrip
            && result.goldenBlockDecoded && result.goldenFrameDecoded
            && result.boundedFailure && result.malformedInputRejected;
        return result;
    }

    bool verifyLz4ExternalStreams(const char* blockPath, const char* framePath)
    {
        const std::array<char, SourceSize> source = makeSource();
        std::array<char, LZ4_COMPRESSBOUND(SourceSize)> block {};
        std::size_t blockBytes = 0;
        std::array<unsigned char, FrameCapacity> frame {};
        std::size_t frameBytes = 0;
        return readFile(blockPath, block.data(), block.size(), blockBytes)
            && readFile(framePath, frame.data(), frame.size(), frameBytes)
            && roundTripBlock(source, block.data(), static_cast<int>(blockBytes))
            && roundTripFrame(source, frame, frameBytes);
    }
}

namespace
{
    constexpr const char* ResultPath
        = "/dev_hdd0/tmp/openmw_ps3_wp370_lz4.txt";

    void writeResult(const OpenMWPS3::Dependencies::Lz4ContractResult& result)
    {
#ifdef __PSL1GHT__
        std::FILE* output = std::fopen(ResultPath, "wb");
        if (output == nullptr)
            return;
        std::fprintf(output,
            "schema=1\npassed=%u\nversion=%u\nsource_bytes=%u\n"
            "block_bytes=%u\nhc_bytes=%u\nframe_bytes=%u\n"
            "source_hash=%016llx\nblock_hash=%016llx\nhc_hash=%016llx\n"
            "frame_hash=%016llx\nsemantic_hash=%016llx\n",
            result.passed ? 1U : 0U, result.version, result.sourceBytes,
            result.blockBytes, result.highCompressionBytes, result.frameBytes,
            static_cast<unsigned long long>(result.sourceHash),
            static_cast<unsigned long long>(result.blockEncodedHash),
            static_cast<unsigned long long>(result.highCompressionEncodedHash),
            static_cast<unsigned long long>(result.frameEncodedHash),
            static_cast<unsigned long long>(result.semanticHash));
        std::fclose(output);
#else
        static_cast<void>(result);
#endif
    }
}

int main(int argc, char** argv)
{
    using OpenMWPS3::Dependencies::Lz4ContractResult;
    if (argc == 4 && std::strcmp(argv[1], "--verify-external") == 0)
    {
        const bool passed = OpenMWPS3::Dependencies::verifyLz4ExternalStreams(
            argv[2], argv[3]);
        std::printf("lz4_external_streams passed=%u\n", passed ? 1U : 0U);
        return passed ? 0 : 1;
    }
    std::printf("OPENMW_PS3_WP370_LZ4 schema=1\n");
    const Lz4ContractResult result = OpenMWPS3::Dependencies::runLz4Contract();
    std::printf(
        "lz4_result passed=%u version=%u source=%u block=%u hc=%u frame=%u "
        "source_hash=%016llx block_hash=%016llx hc_hash=%016llx "
        "frame_hash=%016llx hash=%016llx roundtrip=%u%u%u golden=%u%u "
        "failures=%u%u\n",
        result.passed ? 1U : 0U, result.version, result.sourceBytes,
        result.blockBytes, result.highCompressionBytes, result.frameBytes,
        static_cast<unsigned long long>(result.sourceHash),
        static_cast<unsigned long long>(result.blockEncodedHash),
        static_cast<unsigned long long>(result.highCompressionEncodedHash),
        static_cast<unsigned long long>(result.frameEncodedHash),
        static_cast<unsigned long long>(result.semanticHash),
        result.blockRoundTrip ? 1U : 0U,
        result.highCompressionRoundTrip ? 1U : 0U,
        result.frameRoundTrip ? 1U : 0U,
        result.goldenBlockDecoded ? 1U : 0U,
        result.goldenFrameDecoded ? 1U : 0U,
        result.boundedFailure ? 0U : 1U,
        result.malformedInputRejected ? 0U : 1U);
    writeResult(result);
    std::printf("OPENMW_PS3_WP370_LZ4_END failures=%u\n",
        result.passed ? 0U : 1U);
    return result.passed ? 0 : 1;
}
