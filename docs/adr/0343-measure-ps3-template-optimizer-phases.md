# ADR 0343: Measure PS3 distant-template optimizer phases

## Status

Accepted for diagnostic measurement only.

## Context

After WP1221, template optimization still consumed 126,519 microseconds across 42 cold distant templates. Both template preparation and merged ObjectPaging chunks run flatten-transform, redundant-node, and geometry-merge passes. However, non-merged instances bypass the chunk optimizer, so removing the template optimizer wholesale is not a safe inference.

## Decision

WP1222 adds PS3-only timing inside `SceneUtil::Optimizer` and enables it only for the bounded WP1219 cold distant-template sample. It reports flattening, shared-state deduplication, redundant-node removal, geometry merge, residual time, and flatten-loop passes.

No optimization flag, graph operation, candidate budget, or render policy changes.

## Consequences

The evidence will identify whether a specific pass can be moved, cached, or conditionally avoided without sacrificing non-merged object correctness.
