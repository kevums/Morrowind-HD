# ADR 0212: Fix RPCS3 decoder evidence before A8 timing experiments

- Status: accepted static diagnostic
- Date: 2026-08-26
- Work package: WP-1033
- Production behavior changed: no

## Context

The corrupt exact-WP1028 run entered native-world presentation at frame 174.
Three clean repeats entered at frames 152, 151, and 151. The extra 22 or 23
pre-world frames map exactly to 21 additional UI draws and one geometry upload
per frame. By fixed frames 240 and 360, the corrupt run consequently has a
materially different cumulative world submission phase.

The captured RPCS3 version, OS, GPU and driver, Vulkan settings, shader mode,
cache policy, active configuration hash, and binary are identical. Final
readback-buffer parity does not distinguish the corrupt run. Host-load telemetry
was not captured, so the delayed entry is a candidate rather than causal proof.

The audit also found that every structured result says `Recompiler (LLVM)`
while every RPCS3 log proves `Interpreter (static)`. The runner leaves the
active decoder unchanged unless its interpreter switch is set, then reports the
requested default without parsing the effective log value.

## Decision

WP1034 will first make decoder selection explicit in the active RPCS3 config and
derive the effective decoder from RPCS3.log. A mismatch will fail the run.

Only after that evidence boundary is fixed will the exact WP1028 control run
under separately verified recompiler and interpreter modes. Entry-frame and A8
signature differences will determine whether decoder timing can reproduce the
failure condition.

## Consequence

Existing WP1028/WP1032 pixel evidence remains valid, but its structured decoder
label is rejected in favor of the captured RPCS3 log. The decoder mismatch
affects every sample and therefore does not explain corrupt versus clean.

No hardware package or test is requested. RPCS3 remains implementation
evidence only, and the separate single-player and TES3MP physical visible-world
gates remain open.
