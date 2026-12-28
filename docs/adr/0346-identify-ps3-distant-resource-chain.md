# ADR 0346: Identify the dominant PS3 distant resource chain

## Status

Accepted for diagnostic measurement only.

## Context

WP1224 split cold distant-template loading almost evenly between NIF acquisition/parsing and NIF-to-OSG conversion, but did not identify model paths or the resource work nested inside conversion. Its dominant sample contained 90 nodes and 43 renderable geometries.

## Decision

WP1225 adds a bounded PS3-only marker to the existing first-64 distant cold-load sample. It emits an FNV-1a hash of the normalized VFS path rather than the path text, splits NIF work into cache lookup, VFS open, content hash, parse body, and cache insertion, and separates image-manager calls from other OSG graph construction. The optional image-cache result reports the existing lookup result and performs no additional lookup.

Read-only inspection of the owned `Morrowind.esm` exterior references within two cells of `(16,4)` and TES3 BSA metadata found 16 possible 26-byte model paths. Only `meshes/x/ex_longboat02.nif` had comparable complexity: 204,380 bytes and 49 raw `NiTriShape` records, versus seven or fewer for every other same-length candidate. Its normalized-path hash is `d7454375ef9ea723`.

## Consequences

RPCS3 emitted 42 complete samples and proved that sample 16 is the longboat. It remained the dominant template at 63,388 microseconds: 21,186 for NIF work and 42,202 for OSG conversion. The NIF portion contained 5,156 microseconds of content hashing and 15,445 of record parsing. Conversion contained 25,914 microseconds in 43 image requests—33 hits and 10 misses—and 16,288 in remaining graph construction.

Across all 42 templates, NIF work totaled 133,218 microseconds and OSG conversion 142,768. Image-manager calls totaled 59,997 microseconds across 184 requests (142 hits and 42 misses); remaining graph construction totaled 82,771. The next bounded candidate is per-loader reuse of images already resolved for the same external `NiSourceTexture`, which preserves image identity while avoiding repeated path correction and cache lookup. Record parsing remains a separate later target.

The run passed ordinary save loading, exterior `(16,4)`, water, stereo/fixed UI, 108 distant instances, the memory floor, and zero fatal lines. The current RPCS3 configuration hash differs from WP1224, so no cross-run speed comparison is claimed. WP1225 remains diagnostic-only and produces no hardware package.
