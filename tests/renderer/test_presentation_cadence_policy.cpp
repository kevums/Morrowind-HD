#include "PresentationCadencePolicy.hpp"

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

    static_assert(isValidPresentationCadenceTarget(30));
    static_assert(isValidPresentationCadenceTarget(60));
    static_assert(!isValidPresentationCadenceTarget(0));
    static_assert(!isValidPresentationCadenceTarget(121));
    static_assert(!isValidPresentationCadenceTarget(60, 16'666));

    PresentationCadenceState thirty;
    const PresentationCadenceDecision first
        = planPresentationCadence(thirty, 30, 1'000'000);
    CHECK(first.valid);
    CHECK(first.dueUsecs == 1'000'000);
    CHECK(first.waitUsecs == 0);
    CHECK(first.missedSlots == 0);
    CHECK(!first.clockReset);
    CHECK(thirty.nextSlot == 1);

    const PresentationCadenceDecision early
        = planPresentationCadence(thirty, 30, 1'016'000);
    CHECK(early.valid);
    CHECK(early.dueUsecs == 1'033'333);
    CHECK(early.waitUsecs == 16'333);
    CHECK(early.missedSlots == 0);
    CHECK(thirty.nextSlot == 2);

    const PresentationCadenceDecision onQueueDeadline
        = planPresentationCadence(thirty, 30, 1'065'666);
    CHECK(onQueueDeadline.valid);
    CHECK(onQueueDeadline.dueUsecs == 1'066'666);
    CHECK(onQueueDeadline.waitUsecs == 0);
    CHECK(onQueueDeadline.missedSlots == 0);

    PresentationCadenceState sixty;
    CHECK(planPresentationCadence(sixty, 60, 0).valid);
    const PresentationCadenceDecision sixtySecond
        = planPresentationCadence(sixty, 60, 0);
    CHECK(sixtySecond.dueUsecs == 16'666);
    CHECK(sixtySecond.waitUsecs == 15'666);
    const PresentationCadenceDecision sixtyThird
        = planPresentationCadence(sixty, 60, 16'666);
    CHECK(sixtyThird.dueUsecs == 33'333);
    CHECK(sixtyThird.waitUsecs == 15'667);

    PresentationCadenceState late;
    CHECK(planPresentationCadence(late, 30, 0).valid);
    const PresentationCadenceDecision missed
        = planPresentationCadence(late, 30, 100'000);
    CHECK(missed.valid);
    CHECK(missed.dueUsecs == 100'000);
    CHECK(missed.waitUsecs == 0);
    CHECK(missed.missedSlots == 2);
    CHECK(late.nextSlot == 4);
    const PresentationCadenceDecision recovered
        = planPresentationCadence(late, 30, 110'000);
    CHECK(recovered.dueUsecs == 133'333);
    CHECK(recovered.waitUsecs == 22'333);
    CHECK(recovered.missedSlots == 0);

    PresentationCadenceState rollback;
    CHECK(planPresentationCadence(rollback, 60, 1'000'000).valid);
    const PresentationCadenceDecision reset
        = planPresentationCadence(rollback, 60, 999'999);
    CHECK(reset.valid);
    CHECK(reset.clockReset);
    CHECK(reset.dueUsecs == 999'999);
    CHECK(rollback.epochUsecs == 999'999);
    CHECK(rollback.nextSlot == 1);

    const PresentationCadenceDecision profileChange
        = planPresentationCadence(rollback, 30, 1'100'000);
    CHECK(profileChange.valid);
    CHECK(!profileChange.clockReset);
    CHECK(profileChange.dueUsecs == 1'100'000);
    CHECK(rollback.targetFps == 30);

    PresentationCadenceState invalid;
    CHECK(!planPresentationCadence(invalid, 0, 42).valid);
    CHECK(!invalid.initialized);

    return gFailures == 0 ? 0 : 1;
}
