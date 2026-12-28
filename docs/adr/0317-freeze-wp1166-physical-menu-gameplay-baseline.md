# ADR 0317: Freeze WP1166 as the physical menu/gameplay baseline

Historical decision. On 2026-09-28 the owner promoted **WP1444 v2.71 r6** as
the current baseline; see [the current record](../current-baseline.md).
WP1166 remains an archived milestone, not the starting point for new work.

## Context

WP1166 v1.97 is the first owner-observed physical PS3 build in this line to
boot through the normal OpenMW startup into the native main menu with title
audio. The New Game route reaches `Loading cell Imperial Prison Ship`. The
Load route reaches a running frame/input loop and accepts controller activity
before terminating.

This is a substantial boundary advance, but it is not a playable-release
claim. The captured New Game loading screen is magenta rather than correctly
rendered. No correctly rendered in-game geometry has been confirmed. The Load
session terminates with `Native UI packet rejected with status 9`; the pinned
`NativeUiSubmitStatus` enumeration identifies status 9 as `BackendRejected`.

## Decision

Freeze the exact finalized WP1166 installer as the rolling physical benchmark.
Copy it byte-for-byte into a dedicated milestone archive with its package
inventory, package verification, payload manifest, milestone metadata, and
checksums. Do not rebuild or modify its EBOOT, configuration, SFO, or payload.

Preserve the two physical sessions separately:

- New Game/magenta loading evidence;
- Load/controller activity/status-9 crash evidence.

Later changes must be compared against this installer. A regression is any
loss of native menu, title audio, content load, Load-route engine loop, or
physical controller consumption. Fixing the magenta output and status-9 crash
are forward gates, not conditions for accepting the benchmark.

## Evidence boundary

The benchmark physically proves native OpenMW menu presentation, title audio,
base-content loading, a New Game interior-load attempt, and a Load-route
frame/input loop. It does not prove correctly rendered in-game geometry,
stable single-player gameplay, a complete New Game, acceptable performance,
or any TES3MP behavior.

## Consequences

WP1166 supersedes WP891 as the current physical rolling baseline. The
single-player start-to-visible-world and stable-gameplay gates remain open.
TES3MP remains parked behind the single-player work.
