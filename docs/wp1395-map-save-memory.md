# WP1395 — map-save memory and confirmed map loss

WP1394's closed runtime proves ordinary interior save/reload and retained journal
state, but its saves also reveal loss of explored map pixels. This work identifies
that loss and removes an avoidable full-image allocation from PS3 save preparation.
The correction is host-tested and built for PS3; it has not been run in RPCS3 or on
hardware. Low-memory map restoration, hardware New Game and stereo remain open.
The latest hardware update remains WP1385 v2.47.

## The saved map was lost

`reports/input/wp1395-map-loss-review-v1.json` independently decodes the GMAP DATA
PNG in all three private WP1394 saves, with the original save hashes pinned. Each
image is 954×864 RGBA: 3,297,024 decoded bytes. All three have the same map bounds
`[-29, 23, -19, 28]` and the same visited-location marker.

| Private save | PNG bytes | Pixels with nonzero alpha |
| --- | ---: | ---: |
| Original 2 p.m. fixture | 4,607 | 192 |
| First interior save, 5 p.m. | 4,616 | 192 |
| Save after reloading, 6 p.m. | 3,275 | 0 |

The last image is zero in every channel. This is stored map-data loss, not merely
a map pane failing to display its texture. Existing gameplay/journal observations
still stand. The sealed WP1394 review and all source saves remain unchanged; this
new assessment records the additional failure.

The closed `reports/runtime/wp1394-interior-preview-0001/TTY.log` shows the initial
map restore admitted at line 416. Lines 838 and 944 report `skip_image=1`, with
8,101,888 available bytes below the unchanged 8,388,608-byte reserve. The first
skipped image still contains explored pixels; the subsequent save contains none.
The retained MapWindow policy bypasses `GlobalMap::read` in this case, while still
restoring visited markers. The current source has SHA-256
`dd53e8474fc7967bcfd7b9ba0d98ff6967631e7db65195b4a5060695fa3c5ab5`;
any future edit must first reproduce its retained native object.

## Save preparation correction

StateManager calls `asyncPrepareSaveMap()` before optional screenshot admission.
The old PS3 GlobalMap path deep-copies the full explored-map image and queues a
PNG worker. The image copy remains owned until map serialization consumes the
worker result. For the actual WP1394 fixture, this creates a 3,297,024-byte pixel
allocation during preparation, in addition to PNG work that may overlap capture.

The new PS3 path publishes ready map pixels and leaves PNG encoding to the
existing synchronous fallback in `GlobalMap::write()`. It does not clone the
image or queue the worker. The fallback publishes ready pixels again and reads
the authoritative overlay. Bounds, pixel resolution and the existing PNG writer
are retained. The desktop branch retains its original deep copy and worker.

The OSG PNG writer uses row pointers into the input image; it does not need
another full image. Its codec still allocates working memory and compressed
output. This change removes the measured preparation copy; it does not claim
zero allocation, a measured native heap reduction, returned kernel pages, or
successful screenshot admission. Synchronous encoding can increase time spent
in the serialization stage; native save latency remains unmeasured.

This is a narrow source overlay:
`overlays/openmw-0.51.0/wp1395-ps3-map-save-memory.patch`. It changes no header,
class layout, memory reserve, fog, geometry, distant-terrain setting or owner data.
It does **not** fix the separate low-memory restore skip.

## Verification

The host harness extracts the actual `writePng`, `WritePng`, `asyncWritePng` and
`write` bodies from retained control and candidate sources. It uses real OSG
images, revision checks and the static PNG plugin. Only the publication scheduler
and work queue are modeled. AddressSanitizer and UndefinedBehaviorSanitizer pass.

The cases cover an empty image, ordinary save, publication after preparation,
clearing after preparation, repeated preparation and the no-preparation fallback.
Every resulting PNG decodes to the exact expected pixels. The five preparation
calls allocate five full-image arrays in the control and zero in the candidate.
Bounds remain intact, source ownership is unchanged, and stale pixels do not
return after a clear. Preprocessed non-PS3 source is unchanged; this is not a
desktop game build or a concurrency test of the real work queue.

Host result:
`artifacts/diagnostics/wp1395-map-save-memory-host-v1/result.json`, SHA-256
`a358d34a67a36750fd2e2f0126ff3f7c1101cb7a98b0537e01e04f548e333e8d`.

Native compilation starts from audited WP1392 retained sources. The unchanged
GlobalMap control reproduces object
`4efd51fc4dad810a348ae588321cafa5ab655207c141fd916df47ba2d7892a32`
exactly. The candidate object is
`30e31f1a8afc4dbd0c4c65704ffd0c41d18dac82c908044e20b48747f0df5bc7`.
Its dependency set is unchanged; only GlobalMap source content differs. All
temporary source overlays are restored. ROOT remains parked WP1350 and was not
built directly.

The full link retains the other 44 substituted objects and reproduces all three
previous archives before replacing GlobalMap. Scene-clear and preview bindings
remain shared. The 585-import audit, zero-inline-save/restore-branch check and
39-file restoration gate pass. Independent verification is recorded in
`reports/renderer/wp1395-map-save-memory-native-audit-v1.json`, with 5,060 files
rehashed. Audit SHA-256:
`68f198b716aebb901e7663e66c7bb1966aade6bb0be0dd64cd01cd260c3f782b`.

Native identity SHA-256:
`c3883bd4851268e8a3c2d788aafb0c1cc1ab7b97d02babd532763721cc918724`.
Unisolated EBOOT SHA-256:
`5b119dbc2f8a8bf610355ae40598fe5298f8f28babf1385c2f63c24442c7ec7d`
(18,632,880 bytes).

Runtime isolation uses a fresh WP1395 profile and private probe namespace. It
changes only the established fixed-length strings, retaining executable code
and the wait, GPU-progress and New Game traces. The isolated EBOOT is under
`artifacts/diagnostics/wp1395-map-save-memory-isolated-nativepack-v1`.
Independent reconstruction verifies 152 string changes and five unchanged code
sections. Isolated EBOOT SHA-256:
`422ed45f0ba70b7cbdc2c67a0168f6ebaf47f827518dc40fabe94979010a8f15`.
It is an experimental candidate, not a hardware update or a runtime success.

## Next work

Preserve explored map pixels during low-memory reloads without lowering the
reserve. Investigate decoding into existing overlay storage with bounded scratch
memory; account for image orientation, bounds changes, interlaced input, malformed
PNG data and partial-decoding failure before replacing the current policy. A
failed restore must not silently turn a later save into an empty map.

Then validate native save/reload with pixel comparisons across private saves,
ordinary nearby scenery and journal retention, and a correctly displayed save
preview where capture is admitted. Current evidence cannot establish that this
preparation change alone admits screenshot capture. Further New Game/regression
coverage and physical PS3 stereo evidence are still required before hardware
promotion. Keep the pending hardware-log question pending; do not ask it again.
