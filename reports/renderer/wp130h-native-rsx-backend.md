# WP-130H bounded native RSX world backend

Status: `rpcs3_native_backend_complete`; evidence level:
`synthetic_native_rsx_draw_in_pinned_rpcs3`.

## Outcome

The finite OpenMW world packet contract now has a concrete PSL1GHT/RSX
consumer. The backend owns bounded RSX-local geometry and texture residency,
accepts frame-owned depth surfaces for the three canonical shadow roles, loads
the offline `world_lit` programs, translates packet state, and submits indexed
or non-indexed triangle commands.

The OSG-independent ABI now lives under `platform/ps3/renderer`. Existing OSG
code consumes aliases to the same structures, so the host extraction and
resource-lowering tests retain their API while the PS3 executable no longer
needs OSG headers for the final packet boundary.

## Bounds and lifetime

- geometry: 512 slots and a 64 MiB hard allocation ceiling;
- immutable textures: 256 slots and a 64 MiB hard allocation ceiling;
- borrowed frame textures: 8 slots, cleared at frame end;
- handles: 16-bit slot plus 16-bit generation, with zero reserved as invalid;
- retirement: three fixed epochs with at most 768 allocations per epoch; and
- programs: `world_lit` only, with complete reflected attributes, samplers,
  matrices, lights, material, fog, alpha, and shadow constants required.

Logical release invalidates a handle immediately. Owned memory remains charged
to the hard allocation budget until its RSX label retires, preventing an OSG
modified-count invalidation from freeing storage still referenced by the GPU.
Completed epochs are reclaimed without a stall; an explicit finish is reserved
for bounded queue or budget pressure.

## RPCS3 result

Pinned RPCS3 `0.0.42-19745-2dc6cf01`, firmware 4.93, ran probe schema 9 at
1280x720 with zero guest failures. The native probe reported:

- one geometry upload (162 bytes) and one 4x4 texture upload (64 bytes);
- three registered shadow roles, three hits, and one intentional miss;
- one accepted indexed draw;
- two rejected packets: unknown program, then stale handles;
- clear pixel `0x102040ff` and rendered center pixel `0x1020e040`; and
- two queued retirements, two fences, two reclaims, zero forced stalls, and
  zero allocated or resident bytes after collection.

Evidence is retained in
`reports/runtime/wp130h-rpcs3-20260814-003253`. TTY SHA-256 is
`094f98fa1e2813e7eeecd98193a501e88b8a09d7c4783e13f5add055d2f66d00`;
RPCS3 log SHA-256 is
`3d77cf73ac94446bc2f904665584e54d694d7fa1ad0a489aefd1d9d74120ffcf`.

## Rolling update

`wp130-v0.11` remains a two-file update containing only `PARAM.SFO` and
`USRDIR/EBOOT.BIN`. The finalized package SHA-256 is
`7eccd6434a46fecbc5a02a805f9cbae919216ed9bbdf3b29520b558c15447c44`;
the EBOOT SHA-256 is
`dbc0d7319e64945bbad78a7c613e92caa3e67027617bed20b8312be41d75e506`.

The canonical packager's `sprxlinker` step is mandatory. Diagnostic SELF files
made directly from the raw ELF left PSL1GHT import records unpatched and failed
before `main`; the repository packager produces the verified executable.

## Verification

- strict PS3 GCC 13 cross-build passed with warnings as errors;
- pinned OSG Release CTest suite: 8/8 passed;
- ASan/UBSan CTest suite: 8/8 passed with leak detection enabled;
- renderer Python suite passed with NumPy-capable pinned Python;
- no-assets and donor-import policies passed; and
- canonical v0.11 EBOOT completed the full RSX probe with `failures=0`.

## Evidence boundary

This validates the native backend with a synthetic triangle. It does not yet
replay the complete 721-packet live Census Office capture. The three canonical
handles borrow one depth surface under distinct role registrations; this is
not evidence of three separately rendered cascades. No frame-packed stereo,
frame-rate, or physical-console claim is made, so no hardware action is needed
at this checkpoint.

## Next gate

Connect the complete live world-bin path to this backend and render the Census
Office working set. Then capture an outdoor scene with three distinct native
shadow targets before judging cascade contents, comparison direction, bias, or
performance.
