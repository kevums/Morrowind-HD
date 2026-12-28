#ifndef OPENMW_PS3_PLATFORM_PS3_RENDERER_PRESENTATION_CADENCE_POLICY_HPP
#define OPENMW_PS3_PLATFORM_PS3_RENDERER_PRESENTATION_CADENCE_POLICY_HPP

#include <cstdint>
#include <limits>

namespace OpenMWPS3::Renderer
{
    inline constexpr std::uint64_t PresentationCadenceUsecsPerSecond
        = 1'000'000U;
    inline constexpr std::uint32_t PresentationCadenceQueueLeadUsecs
        = 1'000U;
    inline constexpr std::uint8_t PresentationCadenceMaximumFps = 120U;

    struct PresentationCadenceState
    {
        std::uint64_t epochUsecs = 0;
        std::uint64_t nextSlot = 0;
        std::uint8_t targetFps = 0;
        bool initialized = false;
    };

    struct PresentationCadenceDecision
    {
        std::uint64_t dueUsecs = 0;
        std::uint32_t waitUsecs = 0;
        std::uint32_t missedSlots = 0;
        bool clockReset = false;
        bool valid = false;
    };

    constexpr bool isValidPresentationCadenceTarget(std::uint8_t targetFps,
        std::uint32_t queueLeadUsecs = PresentationCadenceQueueLeadUsecs)
    {
        return targetFps != 0
            && targetFps <= PresentationCadenceMaximumFps
            && queueLeadUsecs
                < PresentationCadenceUsecsPerSecond / targetFps;
    }

    namespace PresentationCadenceDetail
    {
        constexpr bool canScaleSlot(std::uint64_t slot)
        {
            return slot <= std::numeric_limits<std::uint64_t>::max()
                / PresentationCadenceUsecsPerSecond;
        }

        constexpr bool canScaleElapsed(
            std::uint64_t elapsedUsecs, std::uint8_t targetFps)
        {
            return elapsedUsecs <= std::numeric_limits<std::uint64_t>::max()
                / targetFps;
        }

        constexpr bool deadlineForSlot(std::uint64_t epochUsecs,
            std::uint64_t slot, std::uint8_t targetFps,
            std::uint64_t& deadlineUsecs)
        {
            if (!canScaleSlot(slot))
                return false;
            const std::uint64_t offsetUsecs
                = slot * PresentationCadenceUsecsPerSecond / targetFps;
            if (epochUsecs > std::numeric_limits<std::uint64_t>::max()
                    - offsetUsecs)
                return false;
            deadlineUsecs = epochUsecs + offsetUsecs;
            return true;
        }

        constexpr PresentationCadenceDecision resetCadence(
            PresentationCadenceState& state, std::uint8_t targetFps,
            std::uint64_t nowUsecs, bool clockReset)
        {
            state.epochUsecs = nowUsecs;
            state.nextSlot = 1;
            state.targetFps = targetFps;
            state.initialized = true;
            return { nowUsecs, 0, 0, clockReset, true };
        }
    }

    // Plan when to queue the next VSYNC flip. Deadlines are derived from one
    // epoch instead of repeatedly adding a rounded period, so 30/60 Hz do not
    // accumulate integer-microsecond drift. A short lead lets RSX queue the
    // flip before the target vblank. Late callers never burst to catch up;
    // they consume the current slot and report every fully missed slot.
    constexpr PresentationCadenceDecision planPresentationCadence(
        PresentationCadenceState& state, std::uint8_t targetFps,
        std::uint64_t nowUsecs,
        std::uint32_t queueLeadUsecs = PresentationCadenceQueueLeadUsecs)
    {
        PresentationCadenceDecision decision;
        if (!isValidPresentationCadenceTarget(
                targetFps, queueLeadUsecs))
            return decision;

        if (!state.initialized || state.targetFps != targetFps)
            return PresentationCadenceDetail::resetCadence(
                state, targetFps, nowUsecs, false);
        if (nowUsecs < state.epochUsecs)
            return PresentationCadenceDetail::resetCadence(
                state, targetFps, nowUsecs, true);

        std::uint64_t dueUsecs = 0;
        if (!PresentationCadenceDetail::deadlineForSlot(state.epochUsecs,
                state.nextSlot, targetFps, dueUsecs)
            || state.nextSlot == std::numeric_limits<std::uint64_t>::max())
            return PresentationCadenceDetail::resetCadence(
                state, targetFps, nowUsecs, true);

        std::uint64_t selectedSlot = state.nextSlot;
        if (nowUsecs > dueUsecs)
        {
            const std::uint64_t elapsedUsecs
                = nowUsecs - state.epochUsecs;
            if (!PresentationCadenceDetail::canScaleElapsed(
                    elapsedUsecs, targetFps))
                return PresentationCadenceDetail::resetCadence(
                    state, targetFps, nowUsecs, true);
            const std::uint64_t currentSlot
                = elapsedUsecs * targetFps
                / PresentationCadenceUsecsPerSecond;
            if (currentSlot > selectedSlot)
            {
                const std::uint64_t missed = currentSlot - selectedSlot;
                if (missed > std::numeric_limits<std::uint32_t>::max())
                    return PresentationCadenceDetail::resetCadence(
                        state, targetFps, nowUsecs, true);
                decision.missedSlots = static_cast<std::uint32_t>(missed);
                selectedSlot = currentSlot;
                if (!PresentationCadenceDetail::deadlineForSlot(
                        state.epochUsecs, selectedSlot, targetFps, dueUsecs))
                    return PresentationCadenceDetail::resetCadence(
                        state, targetFps, nowUsecs, true);
            }
        }

        const std::uint64_t queueUsecs = dueUsecs > queueLeadUsecs
            ? dueUsecs - queueLeadUsecs : 0;
        if (queueUsecs > nowUsecs)
        {
            const std::uint64_t waitUsecs = queueUsecs - nowUsecs;
            if (waitUsecs > std::numeric_limits<std::uint32_t>::max())
                return PresentationCadenceDetail::resetCadence(
                    state, targetFps, nowUsecs, true);
            decision.waitUsecs = static_cast<std::uint32_t>(waitUsecs);
        }

        state.nextSlot = selectedSlot + 1U;
        decision.dueUsecs = dueUsecs;
        decision.valid = true;
        return decision;
    }
}

#endif
