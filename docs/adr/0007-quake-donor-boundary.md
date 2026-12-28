# ADR 0007: Quake II donor boundary

- Status: accepted
- Date: 2026-08-13
- Work package: WP-090

## Context

The pinned public Quake II PS3 donor contains tracked GPLv2/GPL-2.0-or-later direct-RSX work with useful platform
patterns. The user's local Quake checkout is a different ancestor plus extensive mutable changes; critical RSX, shader,
and Move files are untracked and their authorship/origin are unresolved. Two critical local files changed hashes again
between WP-015 and WP-090.

## Decision

No Quake code is copied into OpenMW PS3 during WP-090. The public donor may inform clean-room initialization/present
design and concept-only shader packaging. Its heuristic upload lifetime and Quake scene frontend are prohibited.
All local working-tree material is capped at concept-only; local shader and Move source are do-not-reuse. Original
OpenMW PS3 implementations are written against pinned platform APIs and verified by independent tests.

The WP-015 local hashes remain a historical snapshot. Later local-tree drift is reported but never silently promoted.
Literal copying remains disabled unless a future review identifies exact source, copyright, compatible license,
notices, dependencies, destination, and authorization.

## Consequences

- WP-100 may implement public platform concepts without importing GPL source.
- WP-105 retains label-fenced epochs regardless of donor behavior.
- WP-310 receives no code from the local one-Move inertial implementation.
- WP-400 retains an independent hardware gate for HDMI frame packing.
- Every future donor-policy change must update the structured manifest and pass its verifier.

## Revisit trigger

Revisit a local component only after its exact source is immutable, authorship/origin and intended license are recorded,
all upstream notices are identified, and a compatibility review explicitly authorizes a new disposition.
