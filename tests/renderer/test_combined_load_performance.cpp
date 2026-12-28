#include "CombinedLoadPerformancePolicy.hpp"
#include "CombinedLoadPerformanceTelemetry.hpp"

#include <iostream>

namespace
{
    int gFailures = 0;

#define CHECK(condition)                                                        \
    do                                                                          \
    {                                                                           \
        if (!(condition))                                                       \
        {                                                                       \
            std::cerr << __FILE__ << ':' << __LINE__                            \
                      << ": check failed: " #condition << '\n';                \
            ++gFailures;                                                        \
        }                                                                       \
    } while (false)
}

int main()
{
    using namespace OpenMWPS3::Renderer;

    constexpr CombinedLoadConfiguration MaximumLoad {
        CombinedLoadInputProfile::DualMove, 30, 2,
        StereoPresentationMode::FramePacked
    };
    constexpr CombinedLoadConfiguration Gamepad {
        CombinedLoadInputProfile::Gamepad, 60, 0,
        StereoPresentationMode::Mono
    };
    constexpr CombinedLoadConfiguration PerformanceGamepad {
        CombinedLoadInputProfile::Gamepad, 60, 0,
        StereoPresentationMode::Mono,
        GraphicsQualityPreset::Performance
    };
    constexpr CombinedLoadConfiguration BalancedGamepad {
        CombinedLoadInputProfile::Gamepad, 60, 0,
        StereoPresentationMode::Mono,
        GraphicsQualityPreset::Balanced
    };
    static_assert(isValid(MaximumLoad));
    static_assert(isValid(Gamepad));
    static_assert(isValid(PerformanceGamepad));
    static_assert(isValid(BalancedGamepad));
    static_assert(isRequiredMaximumLoad(MaximumLoad));
    static_assert(!isRequiredMaximumLoad(Gamepad));
    static_assert(combinedLoadPairBudgetUsecs(30) == 33'334);
    static_assert(combinedLoadPairBudgetUsecs(60) == 16'667);
    static_assert(!isValid({
        CombinedLoadInputProfile::DualMove, 30, 1,
        StereoPresentationMode::FramePacked }));
    static_assert(isRequiredMaximumLoad({
        CombinedLoadInputProfile::DualMove, 30, 2,
        StereoPresentationMode::FrameSequential }));
    static_assert(isRequiredMaximumLoad({
        CombinedLoadInputProfile::DualMove, 30, 2,
        StereoPresentationMode::SideBySide }));

    CombinedLoadPerformanceState policy;
    const CombinedLoadFrameSample passing {
        4'000, 25'000, 33'334, 0, 2, true, true, true
    };
    CombinedLoadFrameSample gamepadPassing = passing;
    gamepadPassing.trackedHands = 0;
    CombinedLoadPerformanceDecision decision
        = evaluateCombinedLoadPerformance(policy, MaximumLoad, passing);
    CHECK(decision.valid);
    CHECK(decision.requiredMaximumLoad);
    CHECK(decision.floorMet);
    CHECK(decision.inputBudgetMet);
    CHECK(decision.frameBudgetMet);
    CHECK(decision.qualityTier == CombinedLoadQualityTier::Full);
    CHECK(decision.directives.preserveMoveTracking);
    CHECK(decision.directives.preserveTrackedHands);
    CHECK(decision.directives.preserveStereoEyes);
    CHECK(decision.directives.preserveFixedUi);
    CHECK(shouldRenderCombinedLoadShadowCascade(0, decision.directives));
    CHECK(shouldRenderCombinedLoadShadowCascade(1, decision.directives));
    CHECK(shouldRenderCombinedLoadShadowCascade(2, decision.directives));
    CHECK(combinedLoadDistantTerrainScale(decision.directives) == 1.0F);
    CHECK(decision.directives.distantObjectPercent == 100);
    CHECK(combinedLoadDistantObjectActivationRadius(decision.directives)
        == 4096);
    CHECK(combinedLoadDistantObjectResidentTarget(decision.directives)
        == 152);
    CHECK(decision.directives.waterRippleUpdateDivisor == 1);

    CombinedLoadPerformanceState requestedPolicy;
    CombinedLoadPerformanceDecision requested = evaluateCombinedLoadPerformance(
        requestedPolicy, PerformanceGamepad, gamepadPassing);
    CHECK(requested.directives.maximumShadowCascades == 1);
    CHECK(requested.directives.distantTerrainPercent == 50);
    CHECK(requested.directives.distantObjectPercent == 50);
    CHECK(combinedLoadDistantObjectActivationRadius(requested.directives)
        == 2048);
    CHECK(combinedLoadDistantObjectResidentTarget(requested.directives)
        == 96);
    CHECK(requested.directives.waterRippleUpdateDivisor == 4);
    CHECK(!requested.directives.presentationFilterAllowed);
    requestedPolicy = {};
    requested = evaluateCombinedLoadPerformance(
        requestedPolicy, BalancedGamepad, gamepadPassing);
    CHECK(requested.directives.maximumShadowCascades == 2);
    CHECK(requested.directives.distantTerrainPercent == 75);
    CHECK(requested.directives.distantObjectPercent == 75);
    CHECK(combinedLoadDistantObjectActivationRadius(requested.directives)
        == 3072);
    CHECK(combinedLoadDistantObjectResidentTarget(requested.directives)
        == 124);
    CHECK(requested.directives.waterRippleUpdateDivisor == 2);
    CHECK(requested.directives.presentationFilterAllowed);

    CombinedLoadFrameSample slowInput = passing;
    slowInput.inputUpdateUsecs = CombinedLoadInputBudgetUsecs + 1U;
    CombinedLoadPerformanceState isolatedPolicy;
    decision = evaluateCombinedLoadPerformance(
        isolatedPolicy, MaximumLoad, slowInput);
    CHECK(!decision.inputBudgetMet);
    CHECK(!decision.floorMet);

    CombinedLoadFrameSample slowFrame = passing;
    slowFrame.frameWorkUsecs = 33'335;
    isolatedPolicy = {};
    decision = evaluateCombinedLoadPerformance(
        isolatedPolicy, MaximumLoad, slowFrame);
    CHECK(!decision.frameBudgetMet);
    CHECK(!decision.floorMet);

    CombinedLoadFrameSample missed = passing;
    missed.pairIntervalUsecs = 33'335;
    for (std::uint8_t index = 0;
         index < CombinedLoadMissesBeforeProtection; ++index)
    {
        decision = evaluateCombinedLoadPerformance(
            policy, MaximumLoad, missed);
    }
    CHECK(decision.qualityChanged);
    CHECK(decision.qualityTier
        == CombinedLoadQualityTier::ProtectGameplay);
    CHECK(!decision.directives.presentationFilterAllowed);
    CHECK(decision.directives.maximumShadowCascades == 2);
    CHECK(decision.directives.distantTerrainPercent == 75);
    CHECK(decision.directives.distantObjectPercent == 75);
    CHECK(decision.directives.waterRippleUpdateDivisor == 2);
    CHECK(shouldRenderCombinedLoadShadowCascade(0, decision.directives));
    CHECK(shouldRenderCombinedLoadShadowCascade(1, decision.directives));
    CHECK(!shouldRenderCombinedLoadShadowCascade(2, decision.directives));
    CHECK(combinedLoadDistantTerrainScale(decision.directives) == 0.75F);

    for (std::uint8_t index = 0;
         index < CombinedLoadMissesBeforeProtection; ++index)
    {
        decision = evaluateCombinedLoadPerformance(
            policy, MaximumLoad, missed);
    }
    CHECK(decision.qualityTier
        == CombinedLoadQualityTier::MinimumEffects);
    CHECK(decision.directives.maximumShadowCascades == 1);
    CHECK(decision.directives.distantTerrainPercent == 50);
    CHECK(decision.directives.distantObjectPercent == 50);
    CHECK(decision.directives.waterRippleUpdateDivisor == 4);
    CHECK(shouldRenderCombinedLoadShadowCascade(0, decision.directives));
    CHECK(!shouldRenderCombinedLoadShadowCascade(1, decision.directives));
    CHECK(!shouldRenderCombinedLoadShadowCascade(2, decision.directives));
    CHECK(combinedLoadDistantTerrainScale(decision.directives) == 0.5F);

    for (std::uint16_t index = 0;
         index < CombinedLoadHitsBeforeRecovery; ++index)
    {
        decision = evaluateCombinedLoadPerformance(
            policy, MaximumLoad, passing);
    }
    CHECK(decision.qualityTier
        == CombinedLoadQualityTier::ProtectGameplay);
    for (std::uint16_t index = 0;
         index < CombinedLoadHitsBeforeRecovery; ++index)
    {
        decision = evaluateCombinedLoadPerformance(
            policy, MaximumLoad, passing);
    }
    CHECK(decision.qualityTier == CombinedLoadQualityTier::Full);

    clearCombinedLoadPerformance();
    CHECK(configureCombinedLoadPerformance(MaximumLoad));
    CHECK(recordCombinedLoadInputSample(1'000, 5'000, 2, true));
    CHECK(recordCombinedLoadFrameBegin(6'000));
    decision = recordCombinedLoadFramePresent(18'000, 20'000, 0);
    CHECK(decision.valid);
    CHECK(!decision.measurementComplete);

    CHECK(recordCombinedLoadInputSample(21'000, 25'000, 2, true));
    CHECK(recordCombinedLoadFrameBegin(26'000));
    decision = recordCombinedLoadFramePresent(51'000, 53'334, 0);
    CHECK(decision.measurementComplete);
    CHECK(decision.floorMet);
    CombinedLoadPerformanceStats stats = combinedLoadPerformanceStats();
    CHECK(stats.inputSamples == 2);
    CHECK(stats.framesPresented == 2);
    CHECK(stats.completeMeasurements == 1);
    CHECK(stats.requiredMeasurements == 1);
    CHECK(stats.requiredFloorPasses == 1);
    CHECK(stats.requiredFloorMisses == 0);
    CHECK(stats.maximumInputUpdateUsecs == 4'000);
    CHECK(stats.maximumPairIntervalUsecs == 33'334);

    CHECK(recordCombinedLoadFrameBegin(54'000));
    decision = recordCombinedLoadFramePresent(84'000, 86'668, 0);
    CHECK(decision.measurementComplete);
    CHECK(!decision.freshInput);
    CHECK(!decision.floorMet);
    stats = combinedLoadPerformanceStats();
    CHECK(stats.requiredFloorMisses == 1);
    CHECK(stats.missingFreshInput == 1);

    noteCombinedLoadCheckpoint(true);
    CHECK(recordCombinedLoadInputSample(87'000, 91'000, 2, true));
    CHECK(recordCombinedLoadFrameBegin(92'000));
    decision = recordCombinedLoadFramePresent(110'000, 115'000, 0);
    CHECK(!decision.measurementComplete);
    stats = combinedLoadPerformanceStats();
    CHECK(stats.checkpointAttempts == 1);
    CHECK(stats.checkpointWrites == 1);
    CHECK(stats.instrumentedIntervalResets == 1);
    CHECK(stats.requiredIncompleteMeasurements == 2);

    clearCombinedLoadPerformance();
    CHECK(!recordCombinedLoadInputSample(10, 9, 2, true));
    return gFailures == 0 ? 0 : 1;
}
