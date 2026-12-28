#pragma once

#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <cstring>
#include <istream>
#include <optional>
#include <vector>

namespace OpenMWPS3::Audio
{
    inline constexpr std::size_t MaximumPcmWaveBytes = 2 * 1024 * 1024;

    struct PcmWaveEffect
    {
        int sampleRate;
        unsigned channels;
        std::size_t bytes;
    };

    // Plain 16-bit PCM needs no codec or packet buffers; every other form continues through the complete decoder.
    // Claude v5.36: also files with more chunks around the samples (a text tag behind them, a loop note): 86 of the
    // game's own sounds. FFmpeg searches the samples of 16-bit WAV files for hidden MP3 or DTS, up to 128 KB of them.
    // Leaves the stream at the first sample.
    inline std::optional<PcmWaveEffect> readPcm16WaveHeader(std::istream& stream)
    {
        std::array<unsigned char, 20> header{};
        const auto word = [&](unsigned offset) {
            return std::uint32_t(header[offset]) | (std::uint32_t(header[offset + 1]) << 8);
        };
        const auto dword = [&](unsigned offset) { return word(offset) | (word(offset + 2) << 16); };
        const auto read = [&](std::size_t bytes) {
            return static_cast<bool>(stream.read(reinterpret_cast<char*>(header.data()), std::streamsize(bytes)));
        };

        if (!stream.seekg(0, std::ios::end))
            return std::nullopt;
        const std::streamoff length = stream.tellg();
        if (length < 44 || !stream.seekg(0, std::ios::beg) || !read(12) || std::memcmp(header.data(), "RIFF", 4)
            || std::memcmp(header.data() + 8, "WAVE", 4))
            return std::nullopt;

        PcmWaveEffect wave{};
        std::streamoff samples = 0;
        unsigned block = 0;
        unsigned chunks = 0;
        for (std::streamoff at = 12; at + 8 <= length;)
        {
            if (++chunks > 16 || (at != 12 && !stream.seekg(at, std::ios::beg)) || !read(8))
                return std::nullopt;
            const std::streamoff size = dword(4);
            const bool format = !std::memcmp(header.data(), "fmt ", 4);
            const bool data = !std::memcmp(header.data(), "data", 4);
            at += 8;
            if (format)
            {
                if (block != 0 || (size != 16 && size != 18) || !read(std::size_t(size)) || word(0) != 1
                    || word(14) != 16 || (size == 18 && word(16) != 0))
                    return std::nullopt;
                const auto channels = word(2);
                const auto rate = dword(4);
                block = word(12);
                if ((channels != 1 && channels != 2) || rate < 8000 || rate > 192000 || block != channels * 2
                    || dword(8) != rate * block)
                    return std::nullopt;
                wave.sampleRate = static_cast<int>(rate);
                wave.channels = channels;
            }
            else if (data)
            {
                // Check the VFS extent before reserving space for the sample data.
                if (block == 0 || samples != 0 || size == 0 || size > std::streamoff(MaximumPcmWaveBytes)
                    || size % block != 0 || at + size > length)
                    return std::nullopt;
                samples = at;
                wave.bytes = std::size_t(size);
                if (at + size == length)
                    return stream.seekg(samples, std::ios::beg) ? std::optional(wave) : std::nullopt;
            }
            else if (size < 4 && !std::memcmp(header.data(), "LIST", 4))
                return std::nullopt; // the decoder refuses such a file
            at += size + (size & 1);
        }

        if (samples == 0 || !stream.seekg(samples, std::ios::beg))
            return std::nullopt;
        return wave;
    }

    inline bool readPcm16WaveSamples(std::istream& stream, char* destination, std::size_t bytes)
    {
        if (!destination || !bytes || bytes > MaximumPcmWaveBytes || bytes % 2 != 0
            || !stream.read(destination, static_cast<std::streamsize>(bytes)))
            return false;
        // OpenAL uses native byte order for AL_FORMAT_MONO16 and STEREO16.
        if constexpr (std::endian::native == std::endian::big)
            for (std::size_t i = 0; i < bytes; i += 2)
                std::swap(destination[i], destination[i + 1]);
        return true;
    }

    inline std::optional<PcmWaveEffect> readPcm16WaveEffect(std::istream& stream, std::vector<char>& pcm)
    {
        const auto wave = readPcm16WaveHeader(stream);
        if (!wave)
            return std::nullopt;
        std::vector<char> decoded(wave->bytes);
        if (!readPcm16WaveSamples(stream, decoded.data(), decoded.size()))
            return std::nullopt;
        pcm.swap(decoded);
        return wave;
    }
}
