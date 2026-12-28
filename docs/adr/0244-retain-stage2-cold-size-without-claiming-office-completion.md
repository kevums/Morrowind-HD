# ADR-0244: Retain stage-two cold-size optimization without claiming office completion

## Context

WP-1067 restored Release-class emulator performance by applying `-Os` only to
57 template-heavy Lua registration translation units, but its warm run left
only 368,640 bytes available at the office transition.  It could not load the
Census Office or activate any of the 296 deferred exterior references.

Whole-engine MinSizeRel had previously reached the office, but reduced the
instrumented simulation average by about 25 percent.  The next profile therefore
needed to recover at least 2.50 MiB without changing the optimization level of
the renderer, world simulation, input, physics, resource scene manager, or Lua
scheduler.

## Decision

Add an independently gated stage-two PS3 size profile.  It applies `-Os` to
310 parser, registration, store-construction, save-state, and event-driven UI
translation units.  The four continuous UI/engine paths most likely to affect
frame cadence—HUD, postprocessor HUD, loading screen, and window manager—remain
at Release `-O3`, as do the six representative hot engine files checked by the
contract.

Retain this profile as an optimization ingredient because it:

- recovers 2,706,128 loaded bytes over WP-1067;
- is 358,152 bytes smaller than the WP-1063 Release image;
- passes the pinned Cell import and inline-save/restore ABI checks; and
- records 42.267 FPS in the accepted warm RPCS3 route, above the 41.322 floor.

Do not call it memory-complete.  The controller-driven route pressed the customs
door and began loading the Census Office with 3,710,976 bytes available, but
the first two furniture NIFs raised `std::bad_alloc`.  RPCS3 also recorded three
recovered `CELL_ENOMEM` calls.  The office marker was not emitted and all seven
exterior residency attempts remained blocked.

## Consequences

The next build must recover at least another 256 KiB of loaded image or
equivalent long-lived heap, then repeat the warm office route.  The 256 KiB
target exceeds the exact 131,072-byte difference between WP-1068 and WP-1064's
office-reaching transition and retains a small measurement margin.

Progressive exterior activation remains the following independent gate.  The
current all-or-nothing 8 MiB activation floor continues to leave the world
beyond the retained dock/bridge corridor blank.

No hardware package is created and no physical test is requested.  The result
is RPCS3 implementation evidence only; it does not prove physical-PS3
single-player or TES3MP operation.
