#pragma once

#include "FrontendReplayTypes.hpp"

#include <array>
#include <cstddef>
#include <cstdint>

namespace OpenMWPS3::Renderer
{
    using MicrosecondClock = std::uint64_t (*)();

    struct WorkloadComparison
    {
        const char* name = nullptr;
        bool passed = false;
        std::uint32_t draws = 0;
        std::uint32_t mappedDraws = 0;
        std::uint32_t compatibilityEvents = 0;
        std::uint32_t directRecords = 0;
        std::uint32_t compatibilityInputBytes = 0;
        std::uint32_t directInputBytes = 0;
        std::uint32_t redundantAssignments = 0;
        std::uint64_t commandHash = 0;
        std::uint64_t compatibilityMicroseconds = 0;
        std::uint64_t directMicroseconds = 0;
    };

    struct ComparisonResult
    {
        bool passed = false;
        bool invalidCompatibilityRejected = false;
        bool invalidDirectRecordRejected = false;
        std::uint32_t iterations = 0;
        std::uint32_t compatibilityObjectBytes = 0;
        std::uint32_t directObjectBytes = 0;
        std::uint32_t compatibilityEventBytes = 0;
        std::uint32_t directRecordBytes = 0;
        std::array<WorkloadComparison, 2> workloads {};
        std::uint64_t benchmarkGuard = 0;
    };

    [[nodiscard]] bool runFrontendComparison(
        MicrosecondClock clock, std::uint32_t iterations, ComparisonResult& result);
}
