# ADR 0357: Pivot distant-load work from array sharing to properties

## Status

Accepted. Do not implement model-local geometry-array sharing from WP1236; profile the larger non-image property phase next. No hardware update package is created.

## Context

WP1235 measured 529,584 source bytes copied into 662 OSG vertex, normal, color, and UV arrays. WP1236 used exact length and byte comparisons within each NIF to determine whether content sharing could avoid a meaningful part of that construction.

## Findings

The 42-template corpus contained 113 byte-identical repeat arrays, or 17.07% by count, but only 16,928 reusable bytes, or 3.20% of the copied data. The dominant `ex_longboat02` model contained 12 repeat arrays and 2,672 reusable bytes: 7.95% by count and 1.72% by bytes.

The matches are therefore concentrated in small arrays. A production implementation would have to hash or compare the full 529,584-byte population, maintain per-type lookup state, and hold additional references to avoid 16,928 copied bytes. OSG flattening and merge paths also clone shared arrays before mutating a destination, reducing retained sharing and potentially reintroducing the avoided copies.

## Decision

Do not create or benchmark a production array-sharing candidate from this evidence. The expected gain is too small for the lookup, ownership, optimizer interaction, and regression surface.

Return to the WP1232 profile, where node-property work excluding image loading used 21,266 microseconds, or 29.55% of the measured graph. Split that work by property kind and by state/controller operation before selecting the next quality-neutral optimization.

The WP1228 and WP1236 diagnostic overlays are removed after measurement. WP1231 remains the active rolling source baseline.

## Hardware boundary

RPCS3 establishes this code-path and correctness evidence, not physical frame-packed presentation. WP1214 has no software mouse. WP1216 remains the first/current cursor-enabled hardware package and the prerequisite for resumed physical stereo testing.
