#include "DirectRecordAdapter.hpp"
#include "FrontendComparison.hpp"
#include "FrontendReplayFixture.hpp"
#include "GlRsxMembrane.hpp"

#include <cassert>
#include <cstdint>

namespace
{
    std::uint64_t deterministicClock()
    {
        static std::uint64_t value = 0;
        value += 100;
        return value;
    }
}

int main()
{
    OpenMWPS3::Renderer::ComparisonResult result;
    assert(OpenMWPS3::Renderer::runFrontendComparison(&deterministicClock, 2, result));
    assert(result.passed);
    assert(result.invalidCompatibilityRejected);
    assert(result.invalidDirectRecordRejected);
    assert(result.compatibilityObjectBytes > result.directObjectBytes);
    assert(result.workloads.size() == OpenMWPS3::Renderer::Fixture::Workloads.size());
    for (std::size_t index = 0; index < result.workloads.size(); ++index)
    {
        const auto& comparison = result.workloads[index];
        const auto& fixture = OpenMWPS3::Renderer::Fixture::Workloads[index];
        assert(comparison.passed);
        assert(comparison.draws == fixture.submittedDraws);
        assert(comparison.mappedDraws == fixture.mappedDraws);
        assert(comparison.commandHash == fixture.expectedCommandHash);
        assert(comparison.compatibilityEvents == fixture.compatibilityEventCount);
        assert(comparison.directRecords == fixture.directRecordCount);
    }
    return 0;
}
