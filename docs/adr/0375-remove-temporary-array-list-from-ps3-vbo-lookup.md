# ADR 0375: Remove the temporary array list from PS3 VBO lookup

- Date: 2026-09-04
- Status: Accepted candidate for production integration; no hardware promotion
- Work package: WP1293

WP1290 identifies `Geometry::getArrayList` collection as the largest measured
VBO subphase. The existing lookup copies all non-null arrays into a temporary
`vector<ref_ptr<Array>>` before looking for the first existing VBO. Repeating
that lookup during Geometry construction allocates the vector and temporarily
increments and decrements every collected array's reference count.

On PS3, scan the five fixed array members first, then texture-coordinate and
vertex-attribute slots in ascending order. Skip null slots and return the
first existing VBO. Preserve the original fresh-VBO construction when no array
has one. Leave `addVertexBufferObjectIfRequired`, array binding rules, and
the desktop implementation unchanged. The lookup adds no persistent cache,
changes no object layout, and introduces no new function descriptors.

The behavioral test compiles the real OSG `Geometry.cpp` twice: once with the
desktop path and once with the PS3 path selected. Both pass 4,109 cases covering
random combinations, competing VBOs, empty and sparse slots, ownership counts,
uncached VBO construction, and sharing through real vertex/normal/color/UV
setters. Across 100,000 existing-VBO lookups, the control allocates 300,000
times and the candidate allocates zero times. Host timings are recorded only
as observations, not estimates of PS3 frame rate.

The first host harness attempt accidentally tested the legacy lookup twice:
Git skipped the patch when invoked beneath the enclosing repository. The
corrected harness applies from the repository root with an explicit target
directory and verifies that the candidate source is present. The failed
harness outputs remain separate from the accepted `host-v2` results.

The PS3 candidate uses the existing WP1289 setter profile, omitting WP1290's
additional fine-grained timers. Its build wrapper applies the OSG optimization
after the WP1289 instrumentation, links the PPU executable, and restores the
authoritative source, object, both archives, Ninja metadata, and executable
to their exact original hashes. Packaging checks the pinned raw input, `.opd`
size, required diagnostic markers, inline save/restore branches, and all 585
linked imports. The RPCS3 stage reuses the existing owned-content junction.

The exact candidate passes the inherited RPCS3 runtime, corpus, and timing
accounting gates: 42 samples, 184 geometries, 662 arrays/setters, 529,584 source
bytes, and 108 distant instances. Save loading, native world, water, stereo UI,
and controller UI markers pass. Minimum reported available memory is
17,604,608 bytes against a 12,582,912-byte floor, with no fatal or ENOMEM lines.
The historical generic runner's session-summary failure remains visible in
`result.txt`; the inherited diagnostic runtime-boundary gate passes. No manual
whole-frame visual classification or physical performance claim is added.

Reproduction entry points:

- `scripts/test-direct-vbo-scan-wp1293.sh`
- `scripts/build-openmw-direct-vbo-scan-wp1293.sh`
- `scripts/package-openmw-direct-vbo-scan-nativepack-wp1293.sh`
- `scripts/stage-direct-vbo-scan-rpcs3-wp1293.ps1`
- `scripts/run-direct-vbo-scan-rpcs3-wp1293.ps1`

Existing outputs are protected from overwrite. See
`reports/renderer/wp1293-direct-vbo-scan.json` for exact artifact identities,
host results, and runtime acceptance. This candidate does not replace the
pending WP1292 hardware boot package or establish the requested stereo/Move
performance targets.
