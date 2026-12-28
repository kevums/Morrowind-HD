# ADR 0349: Target PS3 texture decode after image-load profiling

## Status

Accepted as a diagnostic conclusion; the timing overlay was removed from the rolling baseline.

## Context

WP1225 found that 42 unique texture misses consumed a material part of cold distant-template conversion. WP1226 demonstrated that removing repeated, inexpensive cache-hit calls did not improve performance, but the miss path still combined texture-name correction, object-cache work, VFS access, reader selection, decode, post-processing, and cache insertion.

## Decision

WP1228 split those phases inside the same bounded 42-template exterior sample without changing texture selection, rendering, caching, or quality policy.

Across 184 image requests (142 hits and 42 misses), the image manager consumed 74,566 microseconds. Decode was the largest phase at 43,382 microseconds, or 58.18%, followed by VFS open at 23,996 microseconds, or 32.18%. The dominant longboat template spent 27,744 of its 36,161 image-manager microseconds in decode, a 76.72% share. Texture-path correction was only 4,325 microseconds outside the manager.

## Consequences

The next candidate will identify the format, reader, dimensions, and compressed/uncompressed result of the expensive misses, then optimize the dominant decode path without omitting textures, reducing texture resolution, or changing visual policy. VFS access remains the secondary target.

The probe passed ordinary save loading, exterior `(16,4)`, water, stereo/fixed UI, 108 distant instances, memory-floor, image-accounting, and fatal-line gates. Its diagnostic binaries and evidence remain reproducible, but the WP1228 source overlay is not part of the rolling baseline and no hardware package was created.
