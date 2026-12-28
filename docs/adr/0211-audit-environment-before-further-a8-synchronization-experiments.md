# ADR 0211: Audit environment before further A8 synchronization experiments

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-26
- Work package: WP-1032
- Production behavior changed: no

## Context

WP1032 reran the exact WP1028 finish-disabled EBOOT and stage three times.
The retained WP1028 run contains 290 high-chroma pixels and two
saturated-primary pixels. All three current repeats passed the same route but
contain zero pixels in both categories.

Across all four observations the signature occurred once, but it occurred zero
times in the three current repeats. The previously failing binary is therefore
valid historical evidence but is not an on-demand positive control under the
current RPCS3 conditions.

## Decision

Do not change renderer synchronization again yet. WP1033 will diff the failing
and clean exact-WP1028 runs across structured results, TTY event ordering,
RPCS3 configuration, available cache-state evidence, timing, and trace counts.

A new dynamic experiment must target a concrete environmental or temporal
candidate found by that audit. Finish remains uncredited and A8 remains a
diagnostic candidate, not a production repair.

## Consequence

The investigation shifts temporarily from renderer mutation to evidence
reconciliation. This avoids treating unrelated timing drift as a successful
synchronization fix.

No hardware package or test is requested. RPCS3 remains implementation
evidence only, and the separate single-player and TES3MP physical visible-world
gates remain open.
