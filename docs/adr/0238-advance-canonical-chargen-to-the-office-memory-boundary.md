# ADR 0238: Advance canonical chargen to the office memory boundary

## Context

WP-1059 returned from the real race dialog to the exterior with the dock
collision skeleton intact, but the next authored single-player boundary was
unknown. The exterior scene deliberately retained only 20 references under
the PS3 memory floor. That corridor was sufficient for the player and guard,
but did not represent a complete or populated Seyda Neen.

## Decision

Drive the ordinary SDL controller path through the authored sequence: follow
the live chargen guard to his AITravel goal, approach and focus the real
`chargen customs door`, and press and release Cross. Retain that door alongside
the two actors and 17-reference collision skeleton. Do not write the player's
position, teleport, invoke a GUI callback, push the class menu, use the console,
or set race or class directly.

At the exterior-to-interior transition, unload the outgoing cell and attempt a
complete non-visual cache reclaim before loading the Census and Excise Office.
Keep all office geometry, textures, NPCs, and scripts enabled so the experiment
tests memory ownership rather than a reduced-content substitute.

## Evidence

`reports/runtime/wp1061-owned-goty-canonical-class-choice-rpcs3-0001`
proves that the guard follow, guard goal, customs-door residency, focus, Cross
press, and Cross release all occur. The office load then throws allocation
failures before the cell or class-choice gate completes.

`reports/runtime/wp1062-owned-goty-interior-transition-reclaim-rpcs3-0001`
proves that the reclaim runs before the office load. It clears 28 native
geometry residents, 22 native texture residents, and 20 deferred OSG unrefs,
but available main memory remains exactly 2,203,648 bytes and allocator trim
returns zero. Office asset and script allocations still fail.

The experiment rules out the native renderer cache alone as the blocker. It
does not prove physical-PS3 behavior.

## Consequences and boundary

The hatch/door automation is no longer the limiting issue. The next shared
single-player boundary is long-lived PPU code and CPU-side world/content
memory, not merely cached RSX objects.

The visible dock/bridge remains only a deliberately retained startup corridor.
The exterior beyond it is blank because general Seyda Neen activation is still
blocked by the memory ceiling. Census Office loading, class selection, full
character creation, a populated exterior, ordinary gameplay, and physical-PS3
single-player remain open gates. TES3MP-specific work remains parked and
CECHA/B remains deferred.

No WP-1061 or WP-1062 hardware package or test request is created.
