# WP1304: Identify the initial skipped native draw

WP1303 restores visible terrain textures, but its first main terrain pass has
six weighted bases, no later layers and one SinkRejected. The extractor sets
aborted=true and returns false when its sink rejects a draw, so one failure
can prevent all remaining bin traversal. Existing detailed tracing starts only
after one main terrain frame and therefore misses that exact failure.

The opt-in nearby census now copies the first skipped draw while its resolved
state is live. It emits the snapshot only for the first primary perspective
pass with submitted terrain. Cabin and map failures cannot consume the report;
a shared flag limits it to one report even if finish fails repeatedly. The
snapshot records shader mapping, resource-visit/skip deltas, last resource status,
raw last backend reason, draw/material/texture names and relevant raster fields.
A stale backend reason is not independently proof of the failing operation;
resource-visit deltas and the other records must agree.

The native backend also records at most eight frame-state rejections per process
when the census is enabled and active. These include old/requested ambient, fog
and shadow parameters, plus the prepared-fragment/constant flags. The existing
backend refuses a different frame state once those constants are prepared;
this is a specific hypothesis to test, not an established cause. No acceptance
condition or rendering state is changed, and no extra GPU calls are introduced.

Host capture-policy tests cover disabled/inactive reporting, cabin/map exclusion,
successful passes, one-shot reporting, reset and later-frame exclusion. The
configured PPU compiler passes OsgNativeResourceSink, OsgNativeWorldBridge and
RsxNativeWorldBackend. The host osg_resource_lowering test passes. Sixteen Python
auditor tests pass, including malformed/duplicate initial records, retained
weighted failures and bounded state traces. Check log artifacts/wp1304-checks.log.

The 231-step full build and packaging finished. All 15 restoration checks,
zero savres branches and 585 linked imports pass. The raw ELF contains both
new diagnostic markers and exactly one copy of the existing checked terrain
blend shader. Raw SHA:
250eda7a2893bd03fa6ae213f6e37233e2437be27132aea34e1ccb3c1987a2a0;
OPD 281040; EBOOT:
dbbd641ccccd0da019c2db4bea1123bc159f569ac7a124d5d8e7a3732f9af21f.

RPCS3 session 80233 finished after 317.799 seconds. Stage:
artifacts/diagnostics/wp1304-nearby-first-skip-rpcs3-v1; evidence:
reports/runtime/wp1304-nearby-first-skip-rpcs3-0001.
All 409 payloads and six shared owner files verify after runtime; the pregame
record is restored. Thirty-four nearby checks pass with no faults, 96 exterior
updates over 193.364136 seconds, and 20,619,264 bytes minimum available memory.
Only EBOOT differs from WP1303. The capture retains textured ground, water,
rock, platform/rails, sky and HUD. This does not validate actors/effects/hands.

The initial main pass is frame 268: six weighted bases, no later layers and one
skip. Its ordinal 21 / sequence 20 is a weighted terrain draw with
textures/tx_land_darkstone02.dds, 289 vertices and 1536 indices. Shader mapping
passed, resource visitation and skipping both incremented, and resource status
is BackendRejected (22). Raw backend reason 0 does not identify its exact check.
No frame-state rejection was recorded on frame 268. Separate state_locked
rejections occurred earlier on frames 157 and 267; those are not resolved.

The remaining 15 main samples each submit ten weighted bases and 21 later
layers without a lowering skip. Four strict rendering gates still fail, as
expected for the incomplete first pass. Neither the capture nor callback timing
establishes physical frame rate or full nearby correctness.

Report: reports/renderer/wp1304-terrain-initial-skip.json. A separate host probe
reproduces eviction of a diffuse handle while loading the same draw's blend map.
WP1305 protects that pending handle and passes host and PPU checks, but requires
a new full PS3 build/runtime comparison to establish whether it fixes this
specific initial-frame failure. No rendering gate has been relaxed.
