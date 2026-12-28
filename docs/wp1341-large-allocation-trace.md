# WP1341 large-allocation caller trace

WP1339 remains the production baseline. WP1341 adds diagnostic link wrappers
without rebuilding its 32 controlled game objects or changing engine source.
This is not a hardware update or an accepted performance improvement.

The owner resumed after the HDD-reset pause. The fresh WP1339 audit passed:
2,065 files match and all 40 protected originals are intact. The forwarding
host test passed in `artifacts/diagnostics/wp1341-large-alloc-host-v1`.

## Question

The closed WP1339 run makes two 5,111,808-byte shared-memory allocations
around viewer updateTraversal and frees both about 0.76 seconds later. In
WP1340 the second request fails, 24,576 bytes short. Its rejected cache-only
prune runs later and frees nothing. The earlier successful allocation pair
coincides with WP1339 engine sample 3/frame 190, where updateTraversal takes
768,545 microseconds. We need the higher-level callers before changing heap
policy, resource ownership or visibility.

The actual link selects the WP962 128-KiB-region `librt.a`, SHA-256
`5b8759f213fcbc44e18678c56f4e49c014804fe81bd4998a52cf788341520201`.
The default SDK allocator uses a different region size and is not evidence
for the linked game implementation.

## Diagnostic scope

The wrappers cover `malloc`, scalar and array C++ `new`, `calloc`, `realloc`
and `memalign`. They retain the original arguments, return values and exception
behavior, recording the caller return address and result. Logging is enabled
only by the existing nearby diagnostic, for terrain frames 1 through 15,
requests of at least 1 MiB and at most 64 request records. Nested new/malloc
records can represent the same allocation; do not sum them as separate memory.
Calls internal to a library object that the linker cannot wrap may be absent.

The host test verifies all six forwarding paths, disabled/early/late/size gates,
null results, a propagated C++ exception, overflow-safe calloc logging and the
64-record bound. It emits 64 begin records and 63 end records because one
recorded C++ allocation throws. No production test suite is repeated for this
diagnostic-only addition.

The native builder reconstructs each of the three controlled archives and
requires exact WP1339 hashes. It verifies all retained objects and compile
rules, compiles one extra object, then adds only that object and six linker
wrap options to the baseline link. Protected engine sources are never changed.
Scratch archives are removed after successful verification. The final audit
checks the exact link transformation, wrapper symbols, dependencies, restored
originals and finalized executable imports.

## Native verification

Native build session 63527 and finalization/audit session 8746 completed with
exit 0. The audit checks 2,218 files, all six linked wrappers, 40 protected
originals, 585 imports and zero inline savres branches. The three reconstructed
archives reproduce WP1339 exactly and are removed after successful verification.

Native root: `artifacts/diagnostics/wp1341-large-alloc-nativepack-v1`.
Raw ELF SHA-256:
`97bbcb8f4e63c92491e4c69a127240419f223f9eb348e332dae91f579703bad0`.
EBOOT SHA-256:
`e5b67c5bf802ec829613a70c449aca4f62464bd7ccb0e36a0b0fd7b790f854dc`.
The linked executable is 56,173,944 bytes, 65,536 above WP1339. That layout
change is relevant to the small available-memory margin.

## Closed runtime result

Shared runner 24888/tool session 79614 completed with exit 0 after 337.65 seconds.
RPCS3 stopped, input/configuration state was restored, the temporary profile was
removed, all 410 payloads and six owner files passed audit, and the lease was
released. MAG was notified. Evidence is CLOSED at
`reports/runtime/wp1341-large-alloc-rpcs3-0001`.

Two requests were captured, both at terrain frame 2/RSX frame 190. Each requests
5,116,608 bytes. The first returns `0x48cc3f20`; the second returns null. The
kernel region request is 5,111,808 bytes; do not confuse the libc request size
with the kernel region size. The run has one CELL_ENOMEM and zero fatal errors.
It is not accepted or promoted. All other sampled scene checks pass, including
terrain/water/sky, unchanged camera/fog, no lowering skips and later captures.
There are 40 hand snapshots and 32 nonempty hand rows. The three reviewed images
show buildings, ground, HUD and one actor each; views 2-3 show hand/dagger.
Full nearby-category correctness and hardware FPS remain unproven.

The exact raw ELF resolves return addresses `0x1e70614` and `0x1e70688` to
`osg::gluScaleImage(PixelStorageModes*, ...)`. Disassembly at the preceding
instructions confirms both calls branch to `__wrap_malloc`. The pinned OSG
implementation allocates full input/output `GLushort` buffers, fills the input,
scales it, writes the output, then frees both. Failure of either allocation
frees both and returns GLU_OUT_OF_MEMORY. This identifies the allocating routine;
it does not yet identify its higher-level native caller or image arguments.

The next completed engine record is sample 3/frame 190, update time 9,177 us.
That temporal association is taken from TTY order. RSX lifecycle frame counts
and OSG engine frame stamps are distinct counters even when their values match.
The short failed update is not an accepted speedup over WP1339's successful
768,545-us update. Trace overhead and executable layout also prevent using this
run as a production speed comparison.

## Equal-size image-copy reproduction

The staged save's GMAP PNG is 756 x 846, 8-bit RGBA. Its bounds are X -18..23,
Y -19..27, or 18 pixels per cell. That image contains 2,558,304 bytes; an
intermediate RGBA `GLushort` buffer contains exactly 5,116,608 bytes.

Host session 46793 exits 0. It uses the pinned real static OSG library to copy
a 756 x 846 RGBA image through `Image::copySubImage`, with a pattern covering
all byte values. The wrappers capture exactly two 5,116,608-byte malloc calls,
and all 2,558,304 output bytes equal the source. This independently reproduces
the observed allocation sizes for a copy that requires no format conversion.
Evidence: `artifacts/diagnostics/wp1341-image-copy-host-v1` and
`reports/renderer/wp1341-host-evidence.json`.

Static source identifies `GlobalMap::copyResult` as a candidate: its update
callback copies a completed RTT image through `Image::copySubImage`. OSG sends
even equal-dimension copies through `gluScaleImage`. The save dimensions and
host reproduction support that investigation; they are not a native stack
trace proving the global-map caller. Next confirm dimensions, types, offsets,
row packing and ownership at that boundary, then validate a direct row-copy
path for matching formats while retaining conversion behavior where needed.
Do not lower the memory floor or drop nearby content to hide this allocation.

Production remains WP1339, and hardware remains WP1312 v2.37. No production
optimization or new hardware package is claimed by this diagnostic work.
