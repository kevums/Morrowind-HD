# WP1389 ordinary reload comparison

WP1388's scene cleanup restores nearby scenery in a controlled RPCS3 load/reload
comparison. The WP1386 control loses the office after the second load; WP1388
renders its walls, door and lantern again. Both retain the saved journal entry.
This verifies one stationary exterior reload, not the hardware freezes or the
complete game. The full goal remains ACTIVE; latest hardware update is WP1385
v2.47 and ROOT remains WP1350, never built directly.

## Comparison

Both runs use the same 90,524-byte WP1387 save, copied privately before startup.
SHA-256: b4d0fc6b6cd2c510a69ba69b3377eb8ccebef68e63c9b8abe03c1713d9396509.
Each 398-file payload differs from the WP1385 hardware stage only in EBOOT.
Settings, owner content, mono 720p, controller, menu-first startup, conservative
fog and disabled distant terrain/object paging match. No save or owner content
enters a package. No memory reserve, activation radius or budget is changed.

| Observation | WP1386 control | WP1388 candidate |
| --- | --- | --- |
| First load: nearby office | Visible | Visible |
| Second load: nearby office | Missing | Visible |
| Journal after second load | Caius delivery orders readable | Same orders readable |
| First load: streamed activations / residents | 118 / 126 | 118 / 126 |
| Second load: streamed activations / residents | 0 / 8 | 118 / 126 |
| Second load: logged updates / blocked updates | 505 / 505 | 15 / 1 |

The eight initial residents precede streamed activation. The candidate's final
activation batch is still memory-blocked. This result does not establish that
all exterior objects can load, or that the kernel-only guard accounts adequately
for reusable heap memory.

Control EBOOT:
016658a7c08af143503010a9a46a14b8e7571d075a3179fade1bb46d395fd7fe.
Candidate EBOOT:
97acb74c8c22462e72e398e5cb8784106968108fbd8d0e491c15680800885f73.
See the machine-readable review for authoritative full identities.

Each run uses twelve host commands: ten observed 500 ms button presses, one
renderer capture request and one finish request. The button sequence matches:
Down, Up, Cross, Cross, Start, Cross, Cross, Cross, L1, Circle. First and second
world observations each include at least 30 seconds of neutral settling after
an initial 15-second wait. Wall-clock idle times differ; total observation lengths
737.587 and 452.989 seconds are not load-time or frame-rate measurements.

Owned-window observations comprise fifteen control and fourteen candidate
images. Both final 1280x720 native renderer readbacks were inspected independently
of the host window, with pixel hashes and lossless PNG conversions verified.
Control native image FNV: 480423a9ae25c126.
Candidate native image FNV: 3e5560f7a7f5199b.

## Cleanup evidence

The candidate emits exactly seven ordered memory stages between the two loads.
From cleanup begin to allocator trim, allocated libc bytes fall by 9,560,464;
free heap grows by 9,556,368 bytes (about 9.11 MiB). Kernel-free bytes rise by
1,048,576, from 10,067,968 to 11,116,544. The arena shrinks by only 4,096 bytes.

The reclaim record reports 293 geometry and 255 texture residents cleared,
125 deferred unrefs flushed, a 1 MiB readback released, and a successful trim.
The reported geometry/texture native bytes are cache accounting, not an
additional independent measure of kernel or heap memory returned; do not sum them
with the heap delta. Seven snapshots identify the actual changes in each pool.

Control post-reload availability is 3,645,440 kernel bytes initially and
4,694,016 in the last record, with zero streamed activations throughout. Candidate
starts its post-load streaming with 11,116,544 kernel bytes and restores the
same 126-resident count seen before reload. The comparison supports the omitted
cleanup as a cause of this repeatable reload failure. It does not prove the cause
of the user's New Game or stereo hardware freeze.

## Original gates and verification

Both original runners remain FAILED, with 48/49 run-specific checks passing.
The inherited menu_layout predicate requires initial New Game focus. With the
fixture save present, the actual title menu correctly highlights Load. A separate
postclosure review records that mismatch and the visual observations; no original
gate, runner, helper, or input was changed after launch.

The generic shell gate also remains false: its expected TES3MP shell-result
marker is absent. Its nested exit code is 1. The shared-lease wrapper itself
returns 0 without propagating that code, so shell status is not treated as success.
Future observation tooling should define the relevant session contract before
launch and propagate child failures. Do not reuse these frozen runners unchanged
as an all-green release gate.

The review verifies 27 frozen inputs, reconstructs five generated tools, checks
both twelve-command receipt streams and their identical button sequences, and
hashes 1,818 files. All payload, six owner-file, save-source/copy, profile,
diagnostic-marker and display restoration checks pass. Both helpers complete
without errors. RPCS3 processes 37772 and 21624 and tool sessions 30651 and 10191
are closed. An independent ReadWrite/FileShare.Read lease probe passed after both
runs; the other project's task was notified. No live guest log/memory reads,
native compilation, source change or hardware-package promotion occurred.

Evidence is under reports/runtime/wp1389-reload-{control,candidate}-0001.
Review: reports/input/wp1389-reload-comparison-v1.json.
Visual notes: reports/input/wp1389-{control,candidate}-visual-observations-v1.json.
Frozen tool derivation and inputs are retained alongside the review.

## Next work

Revisit the full ordinary New Game/chargen/save/reload route using WP1388, including
empty-world cleanup and the longer history of interior/exterior transitions.
Keep nearby objects the priority and do not add distant work or lower reserves
to hide the remaining memory limit. A later hardware update needs a concrete
description of its tested scope.

Hardware New Game and stereo freezes, target FPS, Move, keyboard/mouse paths,
map/menu behavior, later mouse-worded tutorials and the original content,
Lua and multiplayer requirements remain open. Do not repeat the pending
installed engine-log request. Unrelated WP1182 edits and existing scratch remain.
