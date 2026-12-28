#ifndef OPENMW_PS3_PLATFORM_PS3_RENDERER_COMBINED_LOAD_PERFORMANCE_TELEMETRY_HPP
#define OPENMW_PS3_PLATFORM_PS3_RENDERER_COMBINED_LOAD_PERFORMANCE_TELEMETRY_HPP

#include "CombinedLoadPerformancePolicy.hpp"

#include <algorithm>
#include <cstdint>
#include <limits>

namespace OpenMWPS3::Renderer
{
    struct CombinedLoadPerformanceStats
    {
        CombinedLoadConfiguration configuration {};
        CombinedLoadPerformanceDecision lastDecision {};
        std::uint64_t inputSamples = 0;
        std::uint64_t invalidInputSamples = 0;
        std::uint64_t frameBegins = 0;
        std::uint64_t framesPresented = 0;
        std::uint64_t rejectedFrameSamples = 0;
        std::uint64_t completeMeasurements = 0;
        std::uint64_t requiredMeasurements = 0;
        std::uint64_t requiredFloorPasses = 0;
        std::uint64_t requiredFloorMisses = 0;
        std::uint64_t requiredIncompleteMeasurements = 0;
        std::uint64_t missingFreshInput = 0;
        std::uint64_t unreadyInput = 0;
        std::uint64_t incompleteTrackedHands = 0;
        std::uint64_t inputBudgetMisses = 0;
        std::uint64_t cadenceMissedSlots = 0;
        std::uint64_t cadenceCounterResets = 0;
        std::uint64_t qualityTransitions = 0;
        std::uint64_t checkpointAttempts = 0;
        std::uint64_t checkpointWrites = 0;
        std::uint64_t instrumentedIntervalResets = 0;
        std::uint64_t totalInputUpdateUsecs = 0;
        std::uint64_t totalPairIntervalUsecs = 0;
        std::uint64_t totalFrameWorkUsecs = 0;
        std::uint32_t maximumInputUpdateUsecs = 0;
        std::uint32_t maximumPairIntervalUsecs = 0;
        std::uint32_t maximumFrameWorkUsecs = 0;
        CombinedLoadQualityTier currentQualityTier
            = CombinedLoadQualityTier::Full;
        bool configured = false;
        bool requiredMaximumLoad = false;
    };

    namespace CombinedLoadPerformanceDetail
    {
        struct InputObservation
        {
            std::uint64_t sequence = 0;
            std::uint32_t durationUsecs = 0;
            std::uint8_t trackedHands = 0;
            bool ready = false;
            bool valid = false;
        };

        struct Runtime
        {
            CombinedLoadConfiguration configuration {};
            CombinedLoadPerformanceState policyState {};
            CombinedLoadPerformanceStats stats {};
            InputObservation input {};
            std::uint64_t consumedInputSequence = 0;
            std::uint64_t frameBeginUsecs = 0;
            std::uint64_t previousPresentUsecs = 0;
            std::uint64_t lastCadenceMissedSlots = 0;
            bool frameActive = false;
            bool configured = false;
        };

        inline Runtime& runtime()
        {
            static Runtime value;
            return value;
        }

        inline bool duration(std::uint64_t beginUsecs,
            std::uint64_t endUsecs, std::uint32_t& result)
        {
            if (endUsecs < beginUsecs
                || endUsecs - beginUsecs
                    > std::numeric_limits<std::uint32_t>::max())
                return false;
            result = static_cast<std::uint32_t>(endUsecs - beginUsecs);
            return true;
        }
    }

    inline bool configureCombinedLoadPerformance(
        const CombinedLoadConfiguration& configuration)
    {
        if (!isValid(configuration))
            return false;
        CombinedLoadPerformanceDetail::Runtime& runtime
            = CombinedLoadPerformanceDetail::runtime();
        runtime = {};
        runtime.configuration = configuration;
        runtime.stats.configuration = configuration;
        runtime.stats.configured = true;
        runtime.stats.requiredMaximumLoad
            = isRequiredMaximumLoad(configuration);
        runtime.configured = true;
        return true;
    }

    inline void clearCombinedLoadPerformance()
    {
        CombinedLoadPerformanceDetail::runtime() = {};
    }

    inline bool recordCombinedLoadInputSample(std::uint64_t beginUsecs,
        std::uint64_t endUsecs, std::uint8_t trackedHands, bool ready)
    {
        using namespace CombinedLoadPerformanceDetail;
        Runtime& runtime = CombinedLoadPerformanceDetail::runtime();
        if (!runtime.configured)
            return false;
        std::uint32_t durationUsecs = 0;
        if (!duration(beginUsecs, endUsecs, durationUsecs)
            || trackedHands > 2)
        {
            ++runtime.stats.invalidInputSamples;
            return false;
        }
        if (++runtime.input.sequence == 0)
            ++runtime.input.sequence;
        runtime.input.durationUsecs = durationUsecs;
        runtime.input.trackedHands = trackedHands;
        runtime.input.ready = ready;
        runtime.input.valid = true;
        ++runtime.stats.inputSamples;
        runtime.stats.totalInputUpdateUsecs += durationUsecs;
        runtime.stats.maximumInputUpdateUsecs = std::max(
            runtime.stats.maximumInputUpdateUsecs, durationUsecs);
        return true;
    }

    inline bool recordCombinedLoadFrameBegin(std::uint64_t timestampUsecs)
    {
        CombinedLoadPerformanceDetail::Runtime& runtime
            = CombinedLoadPerformanceDetail::runtime();
        if (!runtime.configured || runtime.frameActive)
        {
            if (runtime.configured)
                ++runtime.stats.rejectedFrameSamples;
            return false;
        }
        runtime.frameBeginUsecs = timestampUsecs;
        runtime.frameActive = true;
        ++runtime.stats.frameBegins;
        return true;
    }

    inline CombinedLoadPerformanceDecision recordCombinedLoadFramePresent(
        std::uint64_t presentBeginUsecs, std::uint64_t completedUsecs,
        std::uint64_t cumulativeCadenceMissedSlots)
    {
        using namespace CombinedLoadPerformanceDetail;
        Runtime& runtime = CombinedLoadPerformanceDetail::runtime();
        CombinedLoadPerformanceDecision rejected;
        if (!runtime.configured || !runtime.frameActive
            || presentBeginUsecs < runtime.frameBeginUsecs
            || completedUsecs < presentBeginUsecs)
        {
            if (runtime.configured)
                ++runtime.stats.rejectedFrameSamples;
            return rejected;
        }

        CombinedLoadFrameSample sample;
        sample.timingComplete = duration(runtime.frameBeginUsecs,
            completedUsecs, sample.frameWorkUsecs);
        if (runtime.previousPresentUsecs != 0)
        {
            sample.timingComplete = duration(runtime.previousPresentUsecs,
                completedUsecs, sample.pairIntervalUsecs)
                && sample.timingComplete;
        }
        else
            sample.timingComplete = false;

        if (cumulativeCadenceMissedSlots
            >= runtime.lastCadenceMissedSlots)
        {
            const std::uint64_t missed = cumulativeCadenceMissedSlots
                - runtime.lastCadenceMissedSlots;
            if (missed <= std::numeric_limits<std::uint32_t>::max())
                sample.cadenceMissedSlots
                    = static_cast<std::uint32_t>(missed);
            else
                sample.timingComplete = false;
        }
        else
        {
            ++runtime.stats.cadenceCounterResets;
            if (cumulativeCadenceMissedSlots
                <= std::numeric_limits<std::uint32_t>::max())
            {
                sample.cadenceMissedSlots = static_cast<std::uint32_t>(
                    cumulativeCadenceMissedSlots);
            }
            else
                sample.timingComplete = false;
        }

        sample.freshInput = runtime.input.valid
            && runtime.input.sequence != runtime.consumedInputSequence;
        if (sample.freshInput)
        {
            sample.inputUpdateUsecs = runtime.input.durationUsecs;
            sample.trackedHands = runtime.input.trackedHands;
            sample.inputReady = runtime.input.ready;
            runtime.consumedInputSequence = runtime.input.sequence;
        }

        const CombinedLoadPerformanceDecision decision
            = evaluateCombinedLoadPerformance(runtime.policyState,
                runtime.configuration, sample);
        runtime.previousPresentUsecs = completedUsecs;
        runtime.lastCadenceMissedSlots = cumulativeCadenceMissedSlots;
        runtime.frameActive = false;
        ++runtime.stats.framesPresented;
        runtime.stats.lastDecision = decision;
        runtime.stats.currentQualityTier = decision.qualityTier;
        runtime.stats.cadenceMissedSlots += sample.cadenceMissedSlots;
        if (sample.timingComplete)
        {
            ++runtime.stats.completeMeasurements;
            runtime.stats.totalPairIntervalUsecs += sample.pairIntervalUsecs;
            runtime.stats.totalFrameWorkUsecs += sample.frameWorkUsecs;
            runtime.stats.maximumPairIntervalUsecs = std::max(
                runtime.stats.maximumPairIntervalUsecs,
                sample.pairIntervalUsecs);
            runtime.stats.maximumFrameWorkUsecs = std::max(
                runtime.stats.maximumFrameWorkUsecs,
                sample.frameWorkUsecs);
        }
        if (decision.requiredMaximumLoad)
        {
            if (sample.timingComplete)
            {
                ++runtime.stats.requiredMeasurements;
                if (decision.floorMet)
                    ++runtime.stats.requiredFloorPasses;
                else
                    ++runtime.stats.requiredFloorMisses;
                if (!sample.freshInput)
                    ++runtime.stats.missingFreshInput;
                if (!sample.inputReady)
                    ++runtime.stats.unreadyInput;
                if (!decision.handsReady)
                    ++runtime.stats.incompleteTrackedHands;
                if (!decision.inputBudgetMet)
                    ++runtime.stats.inputBudgetMisses;
            }
            else
                ++runtime.stats.requiredIncompleteMeasurements;
        }
        if (decision.qualityChanged)
            ++runtime.stats.qualityTransitions;
        return decision;
    }

    inline void cancelCombinedLoadFrame()
    {
        CombinedLoadPerformanceDetail::Runtime& runtime
            = CombinedLoadPerformanceDetail::runtime();
        if (!runtime.configured || !runtime.frameActive)
            return;
        runtime.frameActive = false;
        ++runtime.stats.rejectedFrameSamples;
    }

    inline void noteCombinedLoadCheckpoint(bool written)
    {
        CombinedLoadPerformanceDetail::Runtime& runtime
            = CombinedLoadPerformanceDetail::runtime();
        if (!runtime.configured)
            return;
        ++runtime.stats.checkpointAttempts;
        if (written)
            ++runtime.stats.checkpointWrites;
        runtime.previousPresentUsecs = 0;
        ++runtime.stats.instrumentedIntervalResets;
    }

    inline CombinedLoadPerformanceStats combinedLoadPerformanceStats()
    {
        return CombinedLoadPerformanceDetail::runtime().stats;
    }

    inline CombinedLoadQualityDirectives combinedLoadQualityDirectives()
    {
        return combinedLoadQualityDirectives(
            CombinedLoadPerformanceDetail::runtime()
                .policyState.qualityTier,
            CombinedLoadPerformanceDetail::runtime()
                .configuration.graphicsQualityPreset);
    }
}

#endif
