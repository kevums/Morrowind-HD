# ADR 0350: Optimize PS3 BSA bulk reads for DDS payloads

## Status

Accepted as a diagnostic conclusion and candidate selection; the WP1229 timing overlay was removed from the rolling baseline.

## Context

WP1228 identified texture decode as the largest image-manager phase during cold distant-template construction. That label covered any format-specific conversion and the reader's consumption of the VFS stream, so it did not establish whether a codec, pixel conversion, or archive I/O was responsible.

## Decision

WP1229 recorded the format, decoded layout, byte size, compression state, and timing of each of the 42 unique texture misses in the same bounded exterior sample. All 42 were compressed DDS images: 37 DXT1 and five DXT3. Their decoded data remained compressed and totalled 928,800 bytes, so this path performs no quality-losing pixel expansion.

The dominant texture hash correlated uniquely, through read-only `Morrowind.bsa` directory metadata, to `textures/tx_longboatsail02.dds`. Its 349,632-byte archive entry produced a 349,504-byte, 512x512 DXT3 image with seven mip levels and consumed 11,441 microseconds in the reader.

Source inspection shows that the DDS reader requests the payload in bulk, but `ConstrainedFileStreamBuf` relies on the base `std::streambuf::xsgetn`, which repeatedly refills and copies an 8 KiB buffer. Each refill also queries the backing file position. The next candidate will add a bounded direct `xsgetn` path for large reads and track the file position in the stream buffer.

## Consequences

The candidate changes neither DDS bytes, compression, dimensions, mip levels, texture selection, nor visual policy. It should also benefit large NIF and other BSA reads, but must preserve constrained-range and seek semantics. It requires host unit coverage plus identical RPCS3 resource-chain and image-phase gates before promotion.

WP1229 passed ordinary save loading, exterior `(16,4)`, water, stereo/fixed UI, 108 distant instances, memory-floor, exact format/decode accounting, and fatal-line gates. Its diagnostic binaries and evidence remain reproducible; no hardware package was created.
