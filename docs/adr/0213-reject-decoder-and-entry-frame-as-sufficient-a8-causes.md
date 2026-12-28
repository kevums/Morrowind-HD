# ADR 0213: Reject decoder mode and entry frame as sufficient A8 causes

- Status: accepted emulator diagnostic
- Date: 2026-08-26
- Work package: WP-1034
- Production behavior changed: no

## Context

The WP705 runner previously reported the requested default PPU decoder without
forcing that decoder or reading the effective value back from RPCS3. Four old
results therefore claimed LLVM while their logs proved that the static
interpreter ran.

WP1034 makes selection symmetric: every run writes exactly one active decoder
field, captures the effective configuration, parses the observed decoder from
RPCS3.log, and fails if requested and observed values differ.

The exact WP1028 EBOOT and stage then passed under both verified modes. LLVM
took 973.655 seconds and requested native-world presentation at guest frame 33.
The static interpreter took 373.233 seconds and requested it at frame 179. Both
door-transition frames contained zero high-chroma and zero saturated-primary
pixels.

The historical corrupt static-interpreter run requested the world at frame 173.
The clean WP1034 static run therefore entered six guest frames later and still
did not corrupt.

## Decision

Decoder mode is not accepted as the A8 corruption cause, because both proven
modes are clean. Delayed native-world entry remains a temporal descriptor of
the historical sample, but is rejected as a sufficient cause because a later
verified interpreter entry is clean.

No synchronization change will be called a repair without an on-demand matched
failure. WP1035 instead refreshes the independently open TES3MP emulator
start-to-visible-world gate using the current shared engine image and the
repaired decoder evidence boundary.

## Consequence

The runner evidence defect is closed. The intermittent A8 failure remains real
historical RPCS3 evidence, but neither a decoder cause nor an entry-frame cause
is established and no production repair is selected.

No hardware package or test is requested. RPCS3 is not physical proof.
Single-player and TES3MP retain separate physical start-to-visible-world gates.
