#pragma once

#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>

namespace OpenMWPS3::World
{
    enum class NearbyReferenceKind : unsigned
    {
        Npc, Creature, Door, Static, Activator, Container, Light, Other, Count
    };

    struct NearbyReferenceCounts
    {
        unsigned resident = 0, dormant = 0;
        unsigned eligibleResident = 0, eligibleDormant = 0;
        unsigned nearResident = 0, nearDormant = 0;
        unsigned radiusResident = 0, radiusDormant = 0;
    };

    // Observes live residency decisions. The caller supplies eligibility from
    // the real policy; this helper does not infer visibility or change loading.
    template <std::size_t NearestCapacity = 16>
    struct NearbyReferenceCensus
    {
        struct Missing
        {
            std::size_t index = 0;
            float distanceSquared = 0;
            NearbyReferenceKind kind = NearbyReferenceKind::Other;
        };
        explicit NearbyReferenceCensus(float nearRadius, float activationRadius)
            : nearSquared(nearRadius * nearRadius), activationSquared(activationRadius * activationRadius)
        {
        }

        void observe(std::size_t index, NearbyReferenceKind kind, bool active, bool deleted,
            bool enabled, bool resident, bool eligible, float distanceSquared)
        {
            ++registered;
            registeredResidents += resident;
            if (!active) { ++inactive; return; }
            if (deleted) { ++deletedCount; return; }
            if (!enabled) { ++disabled; return; }
            if (!std::isfinite(distanceSquared) || distanceSquared < 0) { ++invalidPosition; return; }
            const auto ordinal = static_cast<unsigned>(kind);
            if (ordinal >= byKind.size()) kind = NearbyReferenceKind::Other;
            const auto add = [&](NearbyReferenceCounts& counts) {
                if (resident)
                {
                    ++counts.resident;
                    counts.eligibleResident += eligible;
                    counts.nearResident += distanceSquared <= nearSquared;
                    counts.radiusResident += distanceSquared <= activationSquared;
                }
                else
                {
                    ++counts.dormant;
                    counts.eligibleDormant += eligible;
                    counts.nearDormant += distanceSquared <= nearSquared;
                    counts.radiusDormant += distanceSquared <= activationSquared;
                }
            };
            add(total);
            add(byKind[static_cast<unsigned>(kind)]);
            if (resident || !eligible) return;
            const Missing value { index, distanceSquared, kind };
            std::size_t position = 0;
            while (position < nearestCount
                && (nearest[position].distanceSquared < distanceSquared
                    || (nearest[position].distanceSquared == distanceSquared && nearest[position].index < index)))
                ++position;
            if (position == NearestCapacity) return;
            if (nearestCount < NearestCapacity) ++nearestCount;
            for (std::size_t i = nearestCount - 1; i > position; --i) nearest[i] = nearest[i - 1];
            nearest[position] = value;
        }

        unsigned registered = 0, registeredResidents = 0;
        unsigned inactive = 0, deletedCount = 0, disabled = 0, invalidPosition = 0;
        NearbyReferenceCounts total;
        std::array<NearbyReferenceCounts, static_cast<unsigned>(NearbyReferenceKind::Count)> byKind {};
        std::array<Missing, NearestCapacity> nearest {};
        std::size_t nearestCount = 0;
        float nearSquared, activationSquared;
    };
}
