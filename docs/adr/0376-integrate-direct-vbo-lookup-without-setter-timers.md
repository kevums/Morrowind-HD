# ADR 0376: Integrate the direct VBO lookup without setter timers

- Date: 2026-09-04
- Status: Accepted production candidate; physical baseline unchanged
- Work package: WP1294

WP1293 establishes the direct lookup's behavior with real OSG tests and an
instrumented PS3 runtime. WP1294 applies that same OSG overlay to the cumulative
WP1277 production path. It retains shared BSA readers, fused NIF little-endian
reads, the small-DDS stream policy, fused DDS payload/header reads, and direct
PSL1GHT filesystem reads. It does not apply the WP1289 setter instrumentation
or WP1290 internal VBO instrumentation.

The new build wrapper owns the Geometry source, object, both OSG archives,
shared Ninja metadata, and saved OpenMW executable. The inherited producer
owns the DDS transaction and OpenMW source overlays. The outer wrapper restores
Ninja metadata before entering the inner transaction and verifies the original
seven hashes at exit. Restoration failure forces a nonzero exit status.

Build, packaging, and runtime gates now also reject the newer OSG graph, array,
setter, and VBO profiling markers. This is removal of the recent load profilers;
older runtime markers needed by the regression fixture remain. The fixture is
not an installable hardware package and still deliberately drives an ordinary
save into the existing exterior scenario.

`tools/verify_ps3_direct_vbo.py` checks the linked PPU instructions. On ELFv1,
the public function symbol names a descriptor, so the verifier reads the code
address from that descriptor and bounds disassembly by the real symbol size.
The legacy control must call `getArrayList`. The candidate must omit both that
call and vector/ref_ptr helper calls, and retain the fresh-VBO allocation and
constructor. The old ELF supplied as its own candidate is a rejection control.
This check complements the WP1293 behavioral tests; it does not prove frame rate.

Two tooling errors are recorded separately from engine results. The first
disassembly attempt used an unbounded synthetic dot symbol and included later
functions. Its oversized dumps were removed after recording their hashes; the
corrected bounded outputs and rejection control are retained. The first build
linked its ELF but then failed because the outer script was edited while Bash
was executing it. All original build hashes were checked after that failure.
The corrected wrapper was then rerun without edits during execution; the report
records its completion and comparison with the first ELF.

The clean repeat exits successfully and produces the identical raw ELF
`4c32781a4b29db10cc676545cec9517ace87dd1ee0adac271f3a08f65366cfdb`.
The repeated raw image is a hard link to avoid duplicate storage. All eleven
original Geometry/DDS build files, shared metadata, and OpenMW executable pass
the final hash audit. The exact packaged EBOOT passes the inherited production
RPCS3 gate with 108 distant instances, save loading, water, stereo UI, cursor,
controller UI, zero recent profiler markers, and no fatal or ENOMEM lines.
Minimum reported available memory is 17,080,320 bytes, above the 12 MiB gate.

That base-only memory result does not establish expansion headroom. WP1088
previously measured about 15 MB of additional expansion-record residency and
an allocation failure during the full-GOTY office transition. Reintegrating
the expansion masters and measuring the current limit is the next requirement.

Entry points are `build-openmw-direct-vbo-scan-production-wp1294.sh`,
`package-openmw-direct-vbo-scan-production-nativepack-wp1294.sh`,
`stage-direct-vbo-scan-production-rpcs3-wp1294.ps1`, and
`run-direct-vbo-scan-production-rpcs3-wp1294.ps1` under `scripts/`.
The builder accepts `OPENMW_PS3_WP1294_OUTPUT_ROOT` for a separate verification
build and refuses an existing output directory. The runtime wrapper pins the
exact EBOOT, inherits production save/rendering/UI/memory gates, and requires
the direct-scan stage policy.

See `reports/renderer/wp1294-direct-vbo-scan-production.json` for artifact hashes,
build outcomes, code verification, runtime evidence, and limitations. WP1292
remains the pending physical menu checkpoint. The full GOTY content and gameplay
requirements remain open: the inherited fixture registers only Morrowind.esm.
