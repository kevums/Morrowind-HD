# ADR 0352: Accept a bounded PS3 small-NIF prebuffer

## Status

Accepted for the rolling PS3 source baseline. No hardware update package is created by this work package.

## Context

The measured distant-object route hashes every cold NIF by reading its complete VFS stream in 4 KiB blocks, seeks back to the start, and then parses the same archive bytes again. WP1227 showed that record-factory lookup is not the dominant parse cost. Read-only BSA metadata correlation showed that all 42 measured distant templates are at most 204,380 bytes.

## Decision

On PSL1GHT only, prebuffer a seekable NIF when 1 through 262,144 bytes remain. The BSA-backed stream is read once into an owned `std::istringstream`; the existing `Files::getHash` implementation and NIF parser then consume that memory stream. Files above the limit keep the existing hash-and-parse path. The hash algorithm, file bytes, model selection, viewing distance, textures, water, and stereo policy are unchanged.

The 256 KiB cap covers the complete measured distant-template set while bounding transient memory for general gameplay and expansion content.

## Evidence

Three identical RPCS3 static-interpreter runs prebuffered all 42 templates and the same 736,620 bytes. Every run retained 108 distant object instances, the 18,128,896-byte observed memory floor, direct save loading, compact water, fixed stereo UI, and zero fatal lines.

Compared with the three-run WP1230 medians:

- NIF time: 134,238 to 114,969 microseconds, a 14.35% reduction.
- Paired hash-plus-parse time: 105,021 to 87,193 microseconds, a 16.98% reduction.
- Parse body: 82,781 to 64,839 microseconds, a 21.67% reduction.
- Full NIF-plus-OSG resource chain: 277,295 to 249,612 microseconds, a 9.98% reduction.

The hash phase itself rose 23.18% because its measurement now includes the one archive read plus the unchanged memory hash. That cost is outweighed by avoiding the second archive-backed parser pass. Texture decode varied by -1.12%, outside the changed path, while image-manager and OSG medians improved.

The signed diagnostic passed the inline save/restore and import-table checks. The timing overlays were removed after measurement, and the clean retained source rebuilt to raw ELF SHA-256 `4db16a83667e574d67f2067f5888370922c93333ed18a70fab59288db419c4bd`.

## Hardware boundary

RPCS3 establishes this code-path and regression evidence, not physical frame-packed presentation. WP1214 has no software mouse. WP1216 remains the first/current software-cursor hardware package and must pass cursor visibility, movement, stereo fusion, and gameplay-hide checks before frame-packed 3D testing resumes.
