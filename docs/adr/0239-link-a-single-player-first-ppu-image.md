# ADR 0239: Link a single-player-first PPU image

## Context

WP-1062 proved that clearing native renderer and OpenMW resource caches before
the Census Office transition recovered zero net main memory. The combined
single-player/TES3MP ELF occupied 59,072,412 loaded bytes before ordinary game
data. It also reserved three 145,456-byte shader-program caches for historical,
sentinel-gated diagnostics even when no corresponding sentinel existed.

The current product priority is base Morrowind single-player. TES3MP is an
additional session/network layer over the shared engine and is explicitly
parked until the single-player world is functional.

## Decision

Build the diagnostic PPU image with `OPENMW_PS3_TES3MP_GAME_SHELL=OFF`. Keep
the OpenMW engine, renderer, input, display, audio, scripts, owned GOTY content,
and expansions unchanged. Preserve the separate TES3MP server process.

Replace the three eager WP-974, WP-977, and WP-999 diagnostic
`ProgramPermutationCache` objects with one shared, `nothrow`, session-lifetime
cache allocated only after a legacy diagnostic sentinel enables a probe.
Production rendering does not allocate that cache.

Do not increase exterior residency based only on the static saving. First
measure whether the bytes become available to the engine at the real customs
door and office transition.

## Evidence

The loaded PPU image falls from 59,072,412 to 57,762,944 bytes, a reduction of
1,309,468 bytes (2.217%). The linked import count falls from 640 to 585, the ELF
contains zero `OpenMWPS3::Tes3mp` symbols, and the three 145,456-byte eager
diagnostic-cache symbols are absent.

`reports/runtime/wp1063-owned-goty-single-player-footprint-rpcs3-0002`
preserves the real guard-follow and customs-door route. Available memory at the
office checkpoint rises from the WP-1062 baseline of 2,203,648 to 2,859,008
bytes, a 655,360-byte gain. Allocation failures fall from 43 to two, localized
to `furn_com_tapestry_04.nif` and `furn_com_pm_stool_02`.

The static saving is therefore real and partly available to OpenMW, but it is
not sufficient: the Census Office and class-choice gates do not complete.
Instrumented RPCS3 simulation FPS is effectively unchanged and is not physical
PS3 performance evidence.

## Consequences and boundary

Single-player diagnostics should continue using a single-player-first image
until the base game is functional. This is a build-profile separation, not a
fork of the shared engine; TES3MP can later be restored and optimized as its
own explicit product gate.

Only 20 exterior references are resident while 296 remain dormant. The 8 MiB
activation floor is still far above the roughly 2.86 MiB available, so the
world beyond the dock/bridge corridor remains blank. A populated Seyda Neen,
Census Office, class selection, character creation, ordinary gameplay, and
physical-PS3 single-player all remain open gates.

No WP-1063 hardware package or request is created. CECHA/B remains deferred.
