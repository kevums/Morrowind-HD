#include "FrontendComparison.hpp"

#include "DirectRecordAdapter.hpp"
#include "FrontendReplayFixture.hpp"
#include "GlRsxMembrane.hpp"

namespace OpenMWPS3::Renderer
{
    namespace
    {
        volatile std::uint64_t sBenchmarkGuard = 0;
    }

    bool runFrontendComparison(MicrosecondClock clock, std::uint32_t iterations, ComparisonResult& result)
    {
        result = {};
        result.iterations = iterations;
        result.compatibilityObjectBytes = sizeof(GlRsxMembrane);
        result.directObjectBytes = sizeof(DirectRecordAdapter);
        result.compatibilityEventBytes = sizeof(CompatibilityEvent);
        result.directRecordBytes = sizeof(DirectRecord);
        if (clock == nullptr || iterations == 0 || Fixture::Workloads.size() != result.workloads.size())
            return false;

        GlRsxMembrane compatibility;
        DirectRecordAdapter direct;
        CommandSink sink;
        bool valid = true;
        for (std::size_t index = 0; index < Fixture::Workloads.size(); ++index)
        {
            const WorkloadFixture& fixture = Fixture::Workloads[index];
            WorkloadComparison& comparison = result.workloads[index];
            comparison.name = fixture.name;
            comparison.draws = fixture.submittedDraws;
            comparison.mappedDraws = fixture.mappedDraws;
            comparison.compatibilityEvents = static_cast<std::uint32_t>(fixture.compatibilityEventCount);
            comparison.directRecords = static_cast<std::uint32_t>(fixture.directRecordCount);
            comparison.compatibilityInputBytes
                = static_cast<std::uint32_t>(fixture.compatibilityEventCount * sizeof(CompatibilityEvent));
            comparison.directInputBytes
                = static_cast<std::uint32_t>(fixture.directRecordCount * sizeof(DirectRecord));

            ReplayStats compatibilityStats;
            ReplayStats directStats;
            const bool compatibilityPassed = compatibility.replay(
                fixture.compatibilityEvents, fixture.compatibilityEventCount, sink, compatibilityStats);
            const bool directPassed
                = direct.replay(fixture.directRecords, fixture.directRecordCount, sink, directStats);
            comparison.redundantAssignments = compatibilityStats.redundantAssignments;
            comparison.commandHash = directStats.commandHash;
            comparison.passed = compatibilityPassed && directPassed
                && compatibilityStats.draws == fixture.submittedDraws
                && directStats.draws == fixture.submittedDraws
                && compatibilityStats.commandHash == fixture.expectedCommandHash
                && directStats.commandHash == fixture.expectedCommandHash;

            std::uint64_t start = clock();
            for (std::uint32_t iteration = 0; iteration < iterations; ++iteration)
            {
                const bool replayPassed = compatibility.replay(
                    fixture.compatibilityEvents, fixture.compatibilityEventCount, sink, compatibilityStats);
                sBenchmarkGuard = compatibilityStats.commandHash ^ static_cast<std::uint64_t>(replayPassed);
            }
            comparison.compatibilityMicroseconds = clock() - start;

            start = clock();
            for (std::uint32_t iteration = 0; iteration < iterations; ++iteration)
            {
                const bool replayPassed
                    = direct.replay(fixture.directRecords, fixture.directRecordCount, sink, directStats);
                sBenchmarkGuard = directStats.commandHash ^ static_cast<std::uint64_t>(replayPassed);
            }
            comparison.directMicroseconds = clock() - start;
            valid = comparison.passed && valid;
        }

        const CompatibilityEvent invalidEvent {
            static_cast<CompatibilityOpcode>(255), 0, false, 1, 0, 0, 0
        };
        ReplayStats invalidStats;
        result.invalidCompatibilityRejected
            = !compatibility.replay(&invalidEvent, 1, sink, invalidStats);
        const DirectRecord invalidRecord { 1, 1, 1, 1, 0, 1, false };
        result.invalidDirectRecordRejected = !direct.replay(&invalidRecord, 1, sink, invalidStats);
        result.benchmarkGuard = sBenchmarkGuard;
        result.passed = valid && result.invalidCompatibilityRejected && result.invalidDirectRecordRejected;
        return result.passed;
    }
}
