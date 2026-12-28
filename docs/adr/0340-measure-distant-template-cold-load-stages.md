# ADR 0340: Measure distant-template cold-load stages

## Status

Accepted for diagnostic evidence; not a production-policy change.

## Context

WP1217 attributed 678,606 microseconds of the initial eight-chunk burst to scene-template requests. WP1218 avoided 100 cache-hit requests without improving time, proving the remaining cost is cold template construction rather than repeated cache lookup.

## Decision

Add a backward-compatible optional distant-trace flag to `SceneManager::getTemplate`. For the first 64 distant cache misses on the PS3 route, measure file/NIF load, filtering visitors, shader visitor, template optimizer/state sharing, bound generation, and cache insertion. Object paging is the only caller that enables the flag.

No load, shader, optimizer, bound, cache, candidate, stereo, water, or cursor policy changes.

## Consequences

The next optimization can target the measured cold-load substage rather than reducing object coverage. The optional parameter recompiles all dependent units, preventing a partial class/API build from becoming evidence.
