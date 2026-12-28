# ADR 0341: Measure PS3 distant ShaderVisitor phases

## Status

Accepted for diagnostic measurement only.

## Context

WP1219 measured 217,468 microseconds in `ShaderVisitor` across 42 true cold distant-template loads, or 35.02 percent of their total load time. The native RSX bridge rejects leaves without an `osg::Program` and hashes the generated shader sources into its finite shader-pack lookup, so skipping the visitor is not a valid optimization.

## Decision

WP1220 adds PS3-only, bounded counters to the existing WP1219 cold-load sample. It separates state-set inspection, program creation/state installation, shader-manager program lookup, geometry adjustment, and traversal/residual time. It also reports node, drawable, geometry, state-set, program, unique-program, and geometry-adjustment counts.

The probe preserves the shader visitor, optimizer, candidate set, and native render policy. It does not create a hardware update package.

## Consequences

The resulting RPCS3 evidence can distinguish repeated cached-program lookup from per-drawable state allocation, tangent generation, or plain graph traversal before a production optimization is attempted.
