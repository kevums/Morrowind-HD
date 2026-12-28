# WP1340 rejected unused native-cache experiment

The candidate is rejected. Production source is restored to WP1339 (`17fac0f4`),
which remains the verified build baseline. Hardware remains WP1312 v2.37.

WP1339's stationary nearby scene remained below the 8 MiB activation floor.
Existing native/resource cache clearing is triggered by actual object retirement,
so a stationary blocked scene does not attempt reclamation. The late WP1338
reclamation event is evidence for investigating this trigger, not proof that
unused native resources explain the whole memory shortfall.

The WP1340 experiment adds a selective native cache operation. It releases geometry only when
all its strong references belong to the native cache, counting every primitive
entry, including primitives removed after upload. A scene parent or any other
external owner preserves the geometry. Images are released only when the native
cache owns their sole reference; resource-manager references also preserve them.
Program caches, live handles, staging buffers and transient readbacks are retained.
Backend releases use the existing retirement epochs. No explicit GPU wait or
blanket clear is added. Limits are 64 geometry and 64 texture releases per call,
with bounded geometry ownership comparisons and an incomplete-scan result.

The scene performs one attempt after three consecutive successful memory queries
block activation. It rearms only on a scene/position epoch, using the existing
movement threshold. Successful activations do not rearm it. The existing full
retirement cleanup consumes that epoch's attempt. No visibility radius, activation
budget, cache expiry, memory floor or distant-land setting changes. Reclamation
runs after the blocked activation loop; the next update makes its usual memory
query before adding anything.

The scene change is an overlay on the verified WP1330 production scene source.
Its before hash is 56eca6d8f0ff2b9460145c29685eecfd4f3db8f2805563ef2cc8861f21f26207.
The native build transaction applies this candidate and existing engine overlays,
recompiles all four affected consumers, then restores protected source files.
The other 28 controlled native objects are retained from WP1339.

Host session 51943 exits 0. Actual resource-sink tests verify source-object
lifetimes, parent and non-parent ownership, multiple and removed primitives,
active cache hits without uploads, reclaimed-slot reuse, the 64-release bound,
shutdown cleanup and the stationary attempt gate. The existing pipeline,
primitive-validation, phase-timing, 4,096 uniform semantics cases and five hand
profiles pass. First host attempt 50795 failed compiling a test-only use of
DrawElementsUShort::data(); indexed element access fixes that API mismatch.

Native build 91114 and finalization/audit 74215 exit 0. The audit verifies
2,075 files, all 40 protected originals, 585 valid imports and zero inline
savres branches. EBOOT SHA is
4c75ddd1208707de2f9cf5fa1379a164e219d6daf078940d3a302bbc7dfa6303.
The link retains the verified WP1312 reconnect SDL archive.
Finalization attempts 1-2 stopped before producing an EBOOT: the first shell
invocation lost the hash argument; the second refused an existing restoration
report. Those logs and the original report are retained. Attempt 3 uses the
verified literal hash and a fresh report name after preserving the old report.

## Closed result and rejection

Shared runner 2168, tool session 95476, exits 0 after 328.73 seconds. The
emulator stops, configuration/input restore exactly, its temporary profile is
removed, 410 payloads and six owner files pass audit, and the shared lease is
released. MAG is notified; its server and DNS are untouched.

The pressure attempt runs once at RPCS3 time 144.058734 seconds and takes
250 microseconds. It examines 200 geometry entries: 143 have scene parents and
57 have other external owners. All 211 images have external owners. The scan
is complete and releases zero resources, zero native bytes and zero heap bytes;
no allocator trim runs. Availability remains 8,364,032 bytes and allocated
heap remains 149,250,624. The existing cache-only ownership hypothesis does not
explain this sampled pressure state. Engine resource caches may themselves be
external owners; this result does not prove every retained asset is needed by
gameplay.

The acceptance gate fails for one CELL_ENOMEM, with zero fatal errors. At
RPCS3 time 140.790467 (log line 29069), shared-memory allocation requests
0x4e0000 / 5,111,808 bytes with 0x4da000 / 5,087,232 available: 24,576 short.
An immediately preceding allocation of the same size succeeds; that mapping
is freed after the failure. The call address 0x011d9d6c resolves in the exact
raw candidate to `__librt_sbrk_r`. Source line and higher-level allocation caller
are unknown. The failure precedes the prune attempt by 3.268267 seconds, and
the prune never releases anything. Do not attribute the failure to resource
removal. The runner's recovered-after-native-world flag does not waive the
no-ENOMEM acceptance requirement.

The candidate linked ELF grows 65,536 bytes (56,108,408 to 56,173,944); initial
kernel availability falls by the same amount (14,852,096 to 14,786,560), while
kernel total and the initial 143,106,048-byte heap arena are unchanged. Initial
allocated heap differs by 768 bytes. This is consistent with a tighter memory
margin, but does not isolate a causal explanation for the allocation failure.

All remaining routing and hand checks pass, including 40 opaque snapshots and
32 nonempty hand observations. All three images are inspected: buildings,
ground and HUD remain, one actor is visible in each, and the dagger/hand appears
in views 2-3. Full nearby visual completeness is still unproven.

All 256 timing joins and partitions pass, frames 191-446, with four captures
198/238/302/398 excluded. Rendering median is 97.847 ms versus WP1339's
109.901 ms, but loading and actor activity differ. Residency updates within
the timing window range 24-69 versus 24-72; carrying the preceding update into
the first engine sample yields 16 as the initial reported count in both.
Final residency is 69 versus 72. No performance gain is accepted. Geometry
uploads are 539 with 406 non-capacity invalidations; texture uploads are 75;
capacity evictions are zero. These remain static-interpreter observations,
not physical PS3 FPS.

## Production disposition and reproduction

All four changed production files are restored byte-for-byte to their pinned
WP1339 versions; the new production header is removed and the original host
test restored. No candidate engine overlay or native object is promoted.
Continue native development from the WP1339 identity, not WP1340. A fresh WP1339 audit (session 25075, exit 0) rehashes all 2,065 baseline files and verifies all 40 protected originals after restoration.

The exact candidate source/test and original host entry point remain in
`artifacts/diagnostics/wp1340-unused-cache-source-v1`. The tracked root-source
experiment patch is `overlays/ps3/wp1340-unused-native-cache-experiment.patch`;
applying it to a small isolated copy reproduces all six candidate source texts.
The engine scene overlay is retained separately. To reproduce the exact native
hash-pinned inputs, restore the candidate snapshot bytes in an isolated checkout;
do not silently apply the experiment to the rolling production baseline.
The host entry point now rejects the restored baseline before creating any test
output. Negative guard session 99000 exits 1 as expected. Its as-run predecessor
is retained with the host evidence hash.

Continue investigating libc heap-growth/transient allocation and the owners
held by engine resource/shared-state caches. Avoid another cache-only cleanup
attempt without new ownership evidence. Do not lower the memory floor or add
blanket cache clears based on this failed experiment. The full port goal and
hardware frame-rate targets remain open.
