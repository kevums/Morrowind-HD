# ADR-0245: Reject stage-three cold-size optimization after runtime fatal regression

## Context

WP-1068 preserved Release performance but began the Census Office transition
with 3,710,976 bytes available and failed its first furniture assets.  WP-1069
therefore applied `-Os` to 48 additional component setup and event translation
units while leaving representative renderer, world, Lua scheduler, physics, and
input paths at `-O3`.

The static result exceeded its 256 KiB target: the loaded image fell by 480,144
bytes.  The warm RPCS3 route also averaged 44.159 FPS.  Static size and cadence
therefore were not the failing boundaries.

## Decision

Reject stage three as an active profile and return the Cell build to WP-1068's
stage-two selection.  Retain the incremental overlay only as reproducible
negative evidence.

Both WP-1069 runs reached native rendering and the ordinary controller route
through the customs-door press, but both terminated fatally during office
loading.  The cold run recorded 12 `std::bad_alloc` lines, four ENOMEM lines,
and two fatal lines.  The accepted warm run recorded 33 `std::bad_alloc` lines,
three ENOMEM lines, and two fatal lines before aborting.  Its office-transition
availability was 65,536 bytes below WP-1068 despite the smaller image.

## Consequences

Further broad `-Os` expansion is not justified by loaded-image size alone.  The
next iteration targets long-lived heap directly: native resource caches keep
their 4,096 geometry and 2,048 texture maxima, but allocate entry storage only
for the populated prefix instead of embedding every empty slot.

No hardware package is created and no physical test is requested.  These are
RPCS3 implementation results only; single-player, exterior streaming, and
TES3MP physical-PS3 gates remain open.
