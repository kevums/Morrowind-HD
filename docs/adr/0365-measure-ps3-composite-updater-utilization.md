# ADR 0365: Measure PS3 composite updater utilization

## Status

Measured. The result supports a bounded lazy-allocation candidate; it does not change production behavior and does not create a hardware package.

## Context

Each converted NIF node currently creates a `SceneUtil::CompositeStateSetUpdater` before applying node and drawable properties. The callback is attached only when at least one controller was added, but the updater allocation itself occurs unconditionally.

WP1244 added counters to the existing control-matched diagnostic path. It counted allocated updaters, updaters containing at least one controller, and total controllers without changing selection, rendering, callback, or visual policy.

## Evidence

Across the fixed 42-model distant-object corpus, 376 composite updaters were allocated and none received a controller: 376 unused allocations, zero users, and 0.0% utilization. The longboat model accounted for 89 allocations and also had zero users and zero controllers.

The run preserved 108 distant instances, all 42 small-NIF prebuffer samples, compact water, fixed-UI stereo, direct-save reads, and the 12 MiB memory floor. It produced no fatal lines and retained 18,128,896 bytes of minimum available memory.

These counts establish that unconditional allocation is pure overhead for the measured static distant models. They do not show that composite updaters are globally unnecessary: animated NIFs and controller-bearing properties outside the corpus must continue to work.

## Decision

Use this result to design a PS3-only candidate that creates `CompositeStateSetUpdater` on the first actual controller attachment. The candidate must preserve attachment order and callback nesting and must retain the current eager path on non-PS3 builds. It must also be tested with explicit controller-bearing fixtures, not only the static distant corpus.

Keep WP1239 plus the WP1231 prebuffer as the active production source until that candidate passes correctness and repeat performance gates.

## Source recovery

The first WP1244 cleanup attempted to reverse three overlapping patches. Although the diagnostic binary and runtime evidence were already complete, that cleanup truncated the cached `nifloader.cpp`.

The file was deterministically reconstructed from the last intact cached source plus the accepted WP1225 and WP1239 overlays. Reapplying the WP1228 and WP1244 diagnostic overlays produced the same compiled object SHA-256 as the original successful build: `b6de42326963864aaeb9dae24688b2842b55462431becfeccbe5d845ea5df349`. The restored production file SHA-256 is `a33ecee925ec0dad15c2ff6b8b7fbdf21719b20a0954166d6a36abcb0cc95b9d`.

The WP1244 build script now snapshots every source file touched by its overlapping overlays and restores those exact bytes on exit.

## Hardware boundary

RPCS3 establishes utilization and correctness for this corpus, not physical frame-packed performance. WP1214 has no software mouse. WP1216 remains the first/current cursor-enabled hardware package and the prerequisite for resumed physical stereo validation.
