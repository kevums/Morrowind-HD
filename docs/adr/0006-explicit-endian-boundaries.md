# ADR 0006: Explicit endian boundaries

- Status: accepted
- Date: 2026-08-13
- Work package: WP-020

## Context

The Cell PPU is big-endian while Morrowind content and OpenMW's canonical serialized data are little-endian.
OpenMW 0.51.0 contains useful endian helpers and several endian-aware paths, but it also contains direct typed
stream I/O in ESM, BSA, and cache-related code. A successful desktop parse therefore cannot establish PS3 safety.

## Decision

All new PS3-side binary boundaries use `LittleEndianReader` and `LittleEndianWriter`, fixed-width fields, and byte-wise
magic values. Generated caches include a schema version, source-content identity, writer-host endian marker, and
converter version. Packed color is represented as explicit channel bytes; float16 is transported as explicit 16-bit
payload bits. RSX uploads, SPU mailboxes, saves, and network/debug messages remain separately audited boundaries.

The reader/writer templates expose a simulated host-order policy solely for tests. Native and forced-big host tests
must consume and reproduce the same golden bytes and emit identical semantic JSON. This test mechanism does not
replace a real-PS3 fixture run; hardware evidence is added once a legal-format fixture runner exists.

## Consequences

- Existing upstream parsers are not assumed safe merely because `components/misc/endianness.hpp` exists.
- Direct typed file reads/writes are conversion candidates until a format-specific fixture proves them safe.
- Host tools and PS3 runtime use the same canonical little-endian cache representation.
- Cache schema changes are explicit and stale caches can be rejected instead of misread.

## Revisit trigger

Revisit only if OpenMW adopts an equivalent audited canonical I/O layer across all required formats, or if a target
ABI requires a non-little-endian canonical representation for a documented external interface.
