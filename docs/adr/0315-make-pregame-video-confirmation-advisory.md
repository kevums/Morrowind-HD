# ADR 0315: Make pregame video confirmation advisory

## Context

WP1162 v1.95 restored the pre-WP962 1 MiB command buffer and 2 MiB host
allocation. Its physical PS3 trace reached `display_stage=video_confirm` with
`native_result=-1`. In this code path, `-1` means `videoConfigure()` and the
following `videoGetState()` both returned success, but the immediate state or
resolution value did not equal the requested value.

This is not an RSX allocation failure. It is the same overly strict immediate
confirmation invariant removed from the renderer by ADR 0128 after the WP939
physical result. Native-menu boot, added much later, had independently
reintroduced that invariant in `Ps3CpuDisplay`.

SDOJ's physical presenter also proceeds to display-buffer registration after
a successful configure and state query without requiring immediate mode
equality.

## Decision

Treat a successful `videoConfigure()` as authoritative in the pregame display
path. Keep the immediate `videoGetState()` query, but make both query failure
and transient value mismatch diagnostic rather than fatal.

Carry these values through `Ps3PreGameRuntimeResult` and persist them in the
schema-3 root gate snapshot:

- native confirmation result;
- observed state;
- observed resolution;
- state acceptance;
- resolution match;
- confirmation acceptance.

Do not change the restored RSX memory profile, single-player-first policy,
installed-title paths, menu behavior, game data, or renderer implementation.

## Evidence

The exact WP1162 physical capture is archived at
`reports/runtime/wp1162-v1.95-hardware-xmb-0001`. The root trace is 307 bytes
with SHA-256
`17aead78739f45130376525b228bd5de21a53f3b8a899e3915df35eac48b39c6`.

The exact repaired Cell image passes the static-interpreter RPCS3 gate at
`reports/runtime/wp1163-nonfatal-pregame-video-confirmation-rpcs3-0001`:
pregame status ready, one frame presented, RSX context published, renderer
handoff accepted, `Morrowind.esm` loaded, engine loop observed, and no fatal or
`ENOMEM` lines. This is implementation evidence, not physical proof.

## Consequences

WP1164 v1.96 is the next physical single-player test. If it exits, the same
root trace now retains the exact confirmation advisory and the later failing
stage. Single-player main-menu and shipwreck-cabin hardware gates remain open.
TES3MP stays parked and untested.
