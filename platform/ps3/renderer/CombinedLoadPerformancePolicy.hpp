#ifndef OPENMW_PS3_PLATFORM_PS3_RENDERER_COMBINED_LOAD_PERFORMANCE_POLICY_HPP
#define OPENMW_PS3_PLATFORM_PS3_RENDERER_COMBINED_LOAD_PERFORMANCE_POLICY_HPP

#include "DisplayProfilePolicy.hpp"
#include "GraphicsQualityPolicy.hpp"

#include <algorithm>
#include <cstdint>
#include <limits>

namespace OpenMWPS3::Renderer
{
    inline constexpr std::uint32_t CombinedLoadUsecsPerSecond = 1'000'000U;
    inline constexpr std::uint32_t CombinedLoadInputBudgetUsecs = 8'000U;
    inline constexpr std::uint8_t CombinedLoadMissesBeforeProtection = 3U;
    inline constexpr std::uint16_t CombinedLoadHitsBeforeRecovery = 120U;

    enum class CombinedLoadInputProfile : std::uint8_t
    {
        Gamepad = 0,
        MoveNavigation,
        DualMove,
    };

    enum class CombinedLoadQualityTier : std::uint8_t
    {
        Full = 0,
        ProtectGameplay,
        MinimumEffects,
    };

    struct CombinedLoadConfiguration
    {
        CombinedLoadInputProfile inputProfile
            = CombinedLoadInputProfile::Gamepad;
        std::uint8_t targetPairsPerSecond = 60;
        std::uint8_t expectedTrackedHands = 0;
        StereoPresentationMode stereoMode = StereoPresentationMode::Mono;
        GraphicsQualityPreset graphicsQualityPreset
            = GraphicsQualityPreset::Quality;
    };

    struct CombinedLoadFrameSample
    {
        std::uint32_t inputUpdateUsecs = 0;
        std::uint32_t frameWorkUsecs = 0;
        std::uint32_t pairIntervalUsecs = 0;
        std::uint32_t cadenceMissedSlots = 0;
        std::uint8_t trackedHands = 0;
        bool timingComplete = false;
        bool freshInput = false;
        bool inputReady = false;
    };

    struct CombinedLoadQualityDirectives
    {
        std::uint8_t maximumShadowCascades = 3;
        std::uint8_t distantTerrainPercent = 100;
        std::uint8_t distantObjectPercent = 100;
        std::uint8_t waterRippleUpdateDivisor = 1;
        bool presentationFilterAllowed = true;
        bool preserveMoveTracking = true;
        bool preserveTrackedHands = true;
        bool preserveStereoEyes = true;
        bool preserveFixedUi = true;
    };

    struct CombinedLoadPerformanceState
    {
        CombinedLoadQualityTier qualityTier = CombinedLoadQualityTier::Full;
        std::uint16_t consecutiveFloorHits = 0;
        std::uint8_t consecutiveFloorMisses = 0;
    };

    struct CombinedLoadPerformanceDecision
    {
        CombinedLoadQualityDirectives directives {};
        CombinedLoadQualityTier qualityTier = CombinedLoadQualityTier::Full;
        std::uint32_t pairBudgetUsecs = 0;
        bool valid = false;
        bool requiredMaximumLoad = false;
        bool measurementComplete = false;
        bool freshInput = false;
        bool inputReady = false;
        bool handsReady = false;
        bool inputBudgetMet = false;
        bool frameBudgetMet = false;
        bool cadenceBudgetMet = false;
        bool floorMet = false;
        bool qualityChanged = false;
    };

    constexpr std::uint8_t expectedTrackedHands(
        CombinedLoadInputProfile profile)
    {
        switch (profile)
        {
            case CombinedLoadInputProfile::Gamepad:
                return 0;
            case CombinedLoadInputProfile::MoveNavigation:
                return 1;
            case CombinedLoadInputProfile::DualMove:
                return 2;
        }
        return std::numeric_limits<std::uint8_t>::max();
    }

    constexpr bool isValid(const CombinedLoadConfiguration& configuration)
    {
        const std::uint8_t hands
            = expectedTrackedHands(configuration.inputProfile);
        return hands <= 2
            && configuration.stereoMode <= StereoPresentationMode::SideBySide
            && isValid(configuration.graphicsQualityPreset)
            && configuration.targetPairsPerSecond != 0
            && configuration.targetPairsPerSecond <= 120
            && (configuration.stereoMode == StereoPresentationMode::Mono
                || configuration.targetPairsPerSecond == 30)
            && configuration.expectedTrackedHands == hands;
    }

    constexpr bool isRequiredMaximumLoad(
        const CombinedLoadConfiguration& configuration)
    {
        return isValid(configuration)
            && configuration.inputProfile
                == CombinedLoadInputProfile::DualMove
            && configuration.stereoMode != StereoPresentationMode::Mono
            && configuration.targetPairsPerSecond == 30
            && configuration.expectedTrackedHands == 2;
    }

    constexpr std::uint32_t combinedLoadPairBudgetUsecs(
        std::uint8_t targetPairsPerSecond)
    {
        return targetPairsPerSecond == 0 ? 0
            : (CombinedLoadUsecsPerSecond + targetPairsPerSecond - 1U)
                / targetPairsPerSecond;
    }

    constexpr CombinedLoadQualityDirectives combinedLoadQualityDirectives(
        CombinedLoadQualityTier tier)
    {
        CombinedLoadQualityDirectives result;
        if (tier == CombinedLoadQualityTier::ProtectGameplay)
        {
            result.maximumShadowCascades = 2;
            result.distantTerrainPercent = 75;
            result.distantObjectPercent = 75;
            result.waterRippleUpdateDivisor = 2;
            result.presentationFilterAllowed = false;
        }
        else if (tier == CombinedLoadQualityTier::MinimumEffects)
        {
            result.maximumShadowCascades = 1;
            result.distantTerrainPercent = 50;
            result.distantObjectPercent = 50;
            result.waterRippleUpdateDivisor = 4;
            result.presentationFilterAllowed = false;
        }
        return result;
    }

    constexpr CombinedLoadQualityDirectives combinedLoadQualityDirectives(
        CombinedLoadQualityTier tier, GraphicsQualityPreset preset)
    {
        CombinedLoadQualityDirectives result
            = combinedLoadQualityDirectives(tier);
        const GraphicsQualityPresetDirectives requested
            = graphicsQualityPresetDirectives(preset);
        result.maximumShadowCascades = std::min(
            result.maximumShadowCascades,
            requested.maximumShadowCascades);
        result.distantTerrainPercent = std::min(
            result.distantTerrainPercent,
            requested.distantTerrainPercent);
        result.distantObjectPercent = std::min(
            result.distantObjectPercent,
            requested.distantObjectPercent);
        result.waterRippleUpdateDivisor = std::max(
            result.waterRippleUpdateDivisor,
            requested.waterRippleUpdateDivisor);
        result.presentationFilterAllowed
            = result.presentationFilterAllowed
            && requested.presentationFilterAllowed;
        return result;
    }

    constexpr bool shouldRenderCombinedLoadShadowCascade(
        std::uint8_t cascadeIndex,
        const CombinedLoadQualityDirectives& directives)
    {
        return cascadeIndex < 3
            && cascadeIndex < directives.maximumShadowCascades;
    }

    constexpr float combinedLoadDistantTerrainScale(
        const CombinedLoadQualityDirectives& directives)
    {
        return static_cast<float>(directives.distantTerrainPercent) / 100.0F;
    }

    constexpr std::uint16_t combinedLoadDistantObjectActivationRadius(
        const CombinedLoadQualityDirectives& directives)
    {
        return static_cast<std::uint16_t>(
            4096U * directives.distantObjectPercent / 100U);
    }

    constexpr std::uint16_t combinedLoadDistantObjectResidentTarget(
        const CombinedLoadQualityDirectives& directives)
    {
        const std::uint8_t bounded = directives.distantObjectPercent < 50
            ? 50 : directives.distantObjectPercent > 100
                ? 100 : directives.distantObjectPercent;
        return static_cast<std::uint16_t>(96U
            + (56U * (bounded - 50U) + 25U) / 50U);
    }

    constexpr void resetCombinedLoadPerformanceState(
        CombinedLoadPerformanceState& state)
    {
        state = {};
    }

    constexpr void incrementSaturating(std::uint8_t& value)
    {
        if (value != std::numeric_limits<std::uint8_t>::max())
            ++value;
    }

    constexpr void incrementSaturating(std::uint16_t& value)
    {
        if (value != std::numeric_limits<std::uint16_t>::max())
            ++value;
    }

    constexpr CombinedLoadPerformanceDecision evaluateCombinedLoadPerformance(
        CombinedLoadPerformanceState& state,
        const CombinedLoadConfiguration& configuration,
        const CombinedLoadFrameSample& sample)
    {
        CombinedLoadPerformanceDecision result;
        result.valid = isValid(configuration);
        if (!result.valid)
            return result;

        result.requiredMaximumLoad = isRequiredMaximumLoad(configuration);
        result.pairBudgetUsecs = combinedLoadPairBudgetUsecs(
            configuration.targetPairsPerSecond);
        result.measurementComplete = sample.timingComplete;
        result.freshInput = sample.freshInput;
        result.inputReady = sample.inputReady;
        result.handsReady = sample.trackedHands
            >= configuration.expectedTrackedHands;
        result.inputBudgetMet = sample.inputUpdateUsecs
            <= CombinedLoadInputBudgetUsecs;
        result.frameBudgetMet = sample.timingComplete
            && sample.frameWorkUsecs <= result.pairBudgetUsecs;
        result.cadenceBudgetMet = sample.cadenceMissedSlots == 0;
        result.floorMet = sample.timingComplete && sample.freshInput
            && sample.inputReady && result.handsReady
            && result.inputBudgetMet && result.frameBudgetMet
            && sample.pairIntervalUsecs <= result.pairBudgetUsecs
            && result.cadenceBudgetMet;

        const CombinedLoadQualityTier previousTier = state.qualityTier;
        if (!result.requiredMaximumLoad)
            resetCombinedLoadPerformanceState(state);
        else if (sample.timingComplete)
        {
            if (result.floorMet)
            {
                state.consecutiveFloorMisses = 0;
                incrementSaturating(state.consecutiveFloorHits);
                if (state.consecutiveFloorHits
                    >= CombinedLoadHitsBeforeRecovery)
                {
                    if (state.qualityTier
                        == CombinedLoadQualityTier::MinimumEffects)
                    {
                        state.qualityTier
                            = CombinedLoadQualityTier::ProtectGameplay;
                    }
                    else if (state.qualityTier
                        == CombinedLoadQualityTier::ProtectGameplay)
                        state.qualityTier = CombinedLoadQualityTier::Full;
                    state.consecutiveFloorHits = 0;
                }
            }
            else
            {
                state.consecutiveFloorHits = 0;
                incrementSaturating(state.consecutiveFloorMisses);
                if (state.consecutiveFloorMisses
                    >= CombinedLoadMissesBeforeProtection)
                {
                    if (state.qualityTier == CombinedLoadQualityTier::Full)
                    {
                        state.qualityTier
                            = CombinedLoadQualityTier::ProtectGameplay;
                    }
                    else if (state.qualityTier
                        == CombinedLoadQualityTier::ProtectGameplay)
                    {
                        state.qualityTier
                            = CombinedLoadQualityTier::MinimumEffects;
                    }
                    state.consecutiveFloorMisses = 0;
                }
            }
        }

        result.qualityTier = state.qualityTier;
        result.qualityChanged = previousTier != state.qualityTier;
        result.directives = combinedLoadQualityDirectives(
            state.qualityTier, configuration.graphicsQualityPreset);
        return result;
    }
}

#endif
