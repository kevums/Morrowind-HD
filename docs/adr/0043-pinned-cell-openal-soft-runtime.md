# ADR 0043: Pinned Cell OpenAL Soft runtime

- Status: accepted
- Date: 2026-08-15
- Work package: WP-445

## Context

After WP-440 cleared MyGUI and the pinned PS3 SDL2 package, OpenMW 0.51.0
required OpenAL. Its audio manager uses OpenAL 1.1 buffer/source operations,
EFX objects, and the `AL_SOFT_events`, `AL_SOFT_source_spatialize`,
`ALC_SOFT_HRTF`, `ALC_SOFT_pause_device`, and `ALC_SOFT_reopen_device`
extension surfaces.

The installed PS3 SDL2 archive contains a PSL1GHT audio backend, but the
backend is incomplete: its device playback body and `PlayDevice` registration
are commented out. An OpenAL Soft prototype over that backend reached
`PSL1GHT_AUD_Init` in RPCS3 and never completed device creation. SDL2 audio is
therefore not an acceptable OpenAL output boundary.

PSL1GHT exposes the native PS3 audio port API. It runs at 48 kHz, consumes
interleaved floating-point blocks of exactly 256 frames, and supports bounded
hardware rings with event-queue notification.

## Decision

Pin OpenAL Soft 1.23.1 tag commit
`d3875f333fb6abe2f39d82caca329414871ae53b` and archive SHA-256
`dfddf3a1f61059853c625b7bb03de8433b455f2f79f89548cbcbd5edca3d4a4a`.
Build a static library with OpenAL 1.1, EFX, HRTF logic, and the SOFT
extensions required by OpenMW. Disable utilities, examples, EAX, runtime
dynamic loading, embedded HRTF data, CPU-specific SIMD, and all ordinary host
output backends.

Add an LGPL-compatible `PS3 System Audio` playback backend. It opens one
two-channel, eight-block native audio port at 48 kHz; exposes stereo float,
256-frame updates to the OpenAL mixer; zeroes the ring before start; and uses
the PSL1GHT audio notification queue to render one bounded block at a time.
Shutdown joins the mixer thread before detaching the queue and closing the
port. Capture is not claimed or enabled.

Keep the always-built OpenAL Soft null backend for deterministic host tests,
but make the Cell contract explicitly open `PS3 System Audio`. A missing or
broken native backend therefore fails closed and cannot be hidden by the null
fallback.

Apply only the bounded upstream registration/configuration patch, the native
backend files, a PSL1GHT `readlink` guard, and a Cell-only compatibility header
for C99 math functions that newlib exports but the pinned libstdc++ does not
place in namespace `std`. Continue using the validated WP-440 libstdc++ stream
constructor object and WP-395 thread supplement at final link.

## Consequences

Release and ASan/UBSan host suites pass 16/16. Diagnostic startup levels zero
through four all return failure and cannot certify a partial contract. The
Cell contract reports 1,819,975 text, 59,596 data, and 782,520 BSS bytes:
2,662,091 total, below the 1 MiB BSS and 4 MiB total gates. Host and Cell share
semantic hash `59262aa9933fbefc` for device/context creation, exact 48 kHz
frequency, required extension entry points, buffer metadata, EFX objects,
queueing, and observed playback progress.

Four isolated RPCS3 launches explicitly using the native backend complete
with zero guest failures and byte-identical guest results. A fresh OpenMW
0.51.0 Cell configure accepts the exact OpenAL headers/static archive and the
following pinned zlib 1.2.11 check, then stops at Lua.

OpenAL Soft and the backend remain LGPL-2.0-or-later. No upstream source,
archive, or built library is vendored. A redistributed statically linked game
must satisfy the exact LGPL relinking/source and notice obligations; this ADR
does not itself authorize distribution.

The contract proves the native API lifecycle and mixer progress in RPCS3. It
does not prove audible physical-console output, underrun behavior under full
engine load, output latency, final memory, or surround routing. Those checks
remain hardware and integration gates. No physical PS3 run is required at
this dependency boundary.

## Revisit trigger

Re-run WP-445 if OpenAL Soft, OpenMW's OpenAL call surface, PSL1GHT audio or
event APIs, the thread/runtime bridge, block geometry, channel format, backend
registration, static-link policy, or the contract changes. Reconsider a
larger OpenAL Soft revision only with an explicit feature, code-size, license,
and runtime comparison.
