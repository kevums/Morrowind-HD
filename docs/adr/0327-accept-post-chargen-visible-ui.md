# ADR 0327: Accept post-chargen visible UI checkpoint in RPCS3

## Status

Accepted as an RPCS3 single-player post-chargen framebuffer and ordinary UI checkpoint. This is not physical PS3 evidence and does not close broad start-to-visible-world, save/reload, sustained-gameplay, or performance gates.

## Context

WP1182 reuses the accepted WP1181 authentic title-menu New Game, canonical chargen, and measurable movement route. It then opens and closes the ordinary inventory through SDL controller B press/release events and requests a native 1280x720 framebuffer only after the engine has returned to world mode with controls enabled.

An initially passing run reused WP961 door-transition filenames. Its renderer capture occurred before the inventory sequence because an older diagnostic actor could write the shared ready marker. That run was rejected as final-frame proof. WP1182 now owns isolated ready, readback, and image paths plus dedicated renderer state and telemetry. The acceptance gate requires WP961 to remain disabled and requires the ordered sequence inventory close, WP1182 ready, isolated renderer capture, then WP1182 completion.

## Decision

Accept `reports/runtime/wp1182-post-chargen-visible-ui-rpcs3-0010` as the authoritative WP1182 RPCS3 run. It uses EBOOT SHA-256 `4b111e5f449abe9be9814798f13185ca47e99804bd685a20a1f420d54083dd1f`, RPCS3 PPU Recompiler (LLVM), and a two-thread LLVM compile cap.

The run completes the authentic New Game and chargen route in `Seyda Neen, Census and Excise Office`, selects class `Acrobat` and birthsign `Elfborn`, and measures 57.281342 units of controller-driven movement. It opens and closes inventory through ordinary controller events, observes world mode and controls restored, arms the isolated WP1182 readback, captures the next native buffer, and only then records completion. The independent verifier accepts the 1280x720 frame with 917998 nonblack pixels and 688336 world-region nonblack pixels. The frame SHA-256 is `3a0cf4dda9fc25d8c6f92ba080640a9efa4c021b7f9a44a1338346e64f8a17be`. WP961 is disabled; WP1181 failures, WP1182 failures, native UI rejections, bad allocations, and fatal lines are all zero.

## Consequences

WP1182 closes the RPCS3 gap for combining accepted chargen movement, an ordinary post-chargen UI open/close cycle, and an independently classified final visible framebuffer. It does not certify physical PS3 behavior, broad world completeness, save/reload, sustained gameplay, or performance. No hardware package or request is created, and TES3MP remains parked behind the single-player-first boundary.

The next independently testable gap is an authentic controller-driven save/reload checkpoint followed by sustained representative single-player gameplay.
