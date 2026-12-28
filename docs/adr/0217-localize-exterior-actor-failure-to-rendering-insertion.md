# ADR 0217: Localize the exterior actor failure to rendering insertion

- Status: accepted emulator diagnostic
- Date: 2026-08-26
- Work package: WP-1038
- Production target behavior changed: no

## Context

WP1037 established that the current shared image repeatedly creates, updates,
and removes the TES3MP remote actor in exterior cell `16,4`, while native actor
submission fails with `std::bad_alloc` even after an additional 15-second
settle. The existing catch in `Scene::addObjectToScene` covered three calls and
could not show whether rendering insertion, physics/navigation insertion, or
scale application threw.

WP1038 added a sentinel-gated trace for the `player` reference only. The stage
reused the exact WP1035 TES3MP payload, changing only the EBOOT and adding the
trace sentinel. It did not change an allocator, cache, memory floor, renderer,
physics, navigation, or content policy.

The accepted static-decoder RPCS3 run emitted exactly this ordered trace:

1. `before:rendering`, with 4,300,800 bytes available.
2. `exception:rendering`, with 3,514,368 bytes available and
   `std::bad_alloc`.

No rendering completion, physics/navigation entry, or scale entry was emitted.
The target reported 786,432 fewer available bytes at the exception boundary.
The remote actor still completed its network/engine update and disconnect
lifecycle, with zero native submissions.

## Decision

Classify the current exterior remote-actor failure as occurring inside the
first, broad rendering-oriented `addObject` overload called by
`Scene::addObjectToScene`. Exclude the later physics/navigation overload and
scale application from this failure.

Do not yet classify the failure as native RSX submission or even specifically
`insertObjectRendering`. The first overload also performs model lookup, node
rotation, mechanics and ripple registration, looping-particle restoration,
physics object insertion, and the Lua object-added notification.

WP1039 will trace those ordered substeps for the remote player. No memory
policy change is justified until that substep is identified.

## Consequence

The next diagnostic is narrower and independently testable; repeating peer
delay or tracing the later navigation and scale calls is no longer useful.

No hardware package or test is requested. This is RPCS3 implementation
evidence and does not close sustained TES3MP or either physical visible-world
gate.
