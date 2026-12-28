# ADR 0018: Cache-only live-world replay boundary

- Status: accepted for the WP-130 native world route
- Date: 2026-08-14
- Work package: WP-130I

## Context

WP-130H proved the native RSX backend with one synthetic triangle. Connecting
that backend directly to an arbitrary live OSG frame would make renderer bugs,
desktop runtime timing, proprietary asset handling, and PS3 submission faults
difficult to separate. A deterministic intermediate boundary is needed, but
official Morrowind geometry and textures cannot become repository fixtures.

The live callback is also reached by multiple camera traversals. The largest
observed traversal can be a shadow camera rather than the player camera. OSG
matrices use row-vector composition, whereas the selected Cg programs multiply
column vectors. Finally, light and alpha state can change between world leaves
and cannot remain frame-global.

## Decision

Add `OMWPS3LW` schema 1, a cache-only binary snapshot between live OSG
lowering and native backend submission. The format is explicitly
little-endian, uses fixed-size records, and has hard maxima of 512 geometry
records, 256 textures, and 4,096 packets. The repository tracks the
serializer, strict reader/replayer, format constants, evidence hashes, and
tests, but never the binary snapshot or official asset payloads.

At capture time:

- prefer perspective callback traversals over orthographic traversals, then
  retain the most complete candidate within that camera class;
- transpose projection, model-view, texture, and shadow matrices once at the
  OSG-to-Cg boundary;
- retain only inputs consumed by the exact finite shader permutation, while
  continuing to require the canonical shadow set;
- store lights, emissive/specular multipliers, alpha state, and material per
  packet; and
- serialize only resources still referenced by the selected packet set,
  remapping their transient handles to dense record indices.

At replay time, reject malformed headers, non-finite floats, invalid enum or
boolean values, byte-count mismatches, out-of-range indices, unknown programs,
missing cascade handles, truncation, and trailing bytes. Release every resource
already uploaded if any later record or backend operation fails.

The optional CMake fixture path generates an assembly embedding in the build
directory. It is never a default source input. The native backend patches
fragment constants before loading RSX-local microcode, reloads after per-draw
alpha patches, publishes the FIFO every 32 accepted draws, and rotates before
a state-heavy packet reaches a reserved command-fragment jump slot.

The replay probe registers three borrowed cascade surfaces but has no caster
pass. Add a reflected `shadowContribution` constant: normal production calls
default to one, while this probe explicitly passes false/zero. Do not alter the
captured ambient or light state and do not bake a neutral-shadow approximation
into production rendering.

## Consequences

The same 6,639,332-byte Census Office snapshot can be validated on a host and
replayed by the OSG-free PS3 executable. Pinned RPCS3 accepts all 280 packets
and 21,795 triangles, produces a recognizable readback, stays inside the 1 MiB
command arena, and reclaims all 267 owned resources without a forced stall.

The format is a renderer-development interchange, not a save-game or public
asset container. Schema changes require an explicit version bump. Captures
remain local and reproducible only from user-supplied game data.

This decision proves a complete named interior snapshot, not a live gameplay
loop. It also does not prove shadow caster output, distinct cascades, outdoor
terrain, frame-packed stereo, performance, or physical-console behavior.

## Revisit trigger

Replace the blank borrowed cascade surfaces with three distinct targets
produced by a native outdoor shadow-caster pass. Revisit the capture boundary
only after that path is stable enough to run in-process without losing
deterministic failure isolation.
