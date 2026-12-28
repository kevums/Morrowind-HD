#pragma once

#include <cstdint>

struct OpenMWPS3FfmpegContractResult
{
    std::uint32_t passed = 0;
    std::uint32_t versionPassed = 0;
    std::uint32_t boundedTxPassed = 0;
    std::uint32_t binkPassed = 0;
    std::uint32_t mp3Passed = 0;
    std::uint32_t wavPassed = 0;
    std::uint32_t videoFrames = 0;
    std::uint32_t videoWidth = 0;
    std::uint32_t videoHeight = 0;
    std::uint32_t binkAudioSamples = 0;
    std::uint32_t mp3Samples = 0;
    std::uint32_t wavSamples = 0;
    std::uint32_t binkAudioNonZero = 0;
    std::uint32_t mp3NonZero = 0;
    std::uint32_t wavNonZero = 0;
    std::uint32_t apiErrors = 0;
    std::uint64_t bytesRead = 0;
    std::uint64_t binkAudioAbsSum = 0;
    std::uint64_t mp3AbsSum = 0;
    std::uint64_t wavAbsSum = 0;
    std::uint64_t videoHash = 0;
    std::uint64_t binkAudioHash = 0;
    std::uint64_t mp3Hash = 0;
    std::uint64_t wavHash = 0;
    std::uint64_t semanticHash = 0;
};

OpenMWPS3FfmpegContractResult openmwPs3RunFfmpegContract();
