# ADR 0214: Refresh current-image TES3MP before remote-actor work

- Status: accepted emulator diagnostic
- Date: 2026-08-26
- Work package: WP-1035
- Production behavior changed: no

## Context

Single-player and TES3MP share the OpenMW engine, RSX renderer, input, display,
and owner-content implementation. TES3MP adds its session and network layer, so
its start-to-visible-world gate must still be proven separately. The prior
TES3MP visible-cabin evidence used the older WP954 image.

WP1035 restaged the exact WP1028 image. It changed `session-mode.txt` to
`tes3mp` and removed the legacy single-player sentinel; no file was added and
no other manifest entry changed. The EBOOT remained
`ac1f71abee60fb4bc07c0340e0a4dd7eeb8cf441fd63a2462c0057be45ea16f3`.

Against the preserved stock server, the log-verified static interpreter
observed packet IDs 16, 220, and 139, loaded all three GOTY masters, activated
`Unknown Shipwreck, Cabin`, submitted 15 native world draws, and captured a
nonblack 1280x720 framebuffer. The server process remained alive with its
original start time.

## Decision

Accept current-image TES3MP start-to-visible-shipwreck-cabin as passing in
RPCS3. This is a separate emulator gate from the single-player evidence, but it
does not prove remote actors, a sustained session, or any physical behavior.

WP1036 will exercise the already compiled remote-actor diagnostic on this exact
shared image by adding only its diagnostic sentinel.

## Consequence

The current shared engine image now has emulator visible-cabin evidence in both
single-player and TES3MP modes. The stock server remains preserved for the next
networked diagnostic.

No hardware package or test is requested. RPCS3 is not physical proof, and both
physical start-to-visible-world gates remain open.
