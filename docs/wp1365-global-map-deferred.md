# WP1365: deferred explored-map publication

WP1364 nativepack-v3 proves initial mono local-map/minimap publication. The
global exploration request can arrive before that local camera produces an
image, so WP1360's immediate CPU compositor needs a deferred producer/consumer
handoff. This candidate preserves the existing compositor and UI caching.

Each native local-map texture receives a small publication-state object.
It records pending, published or failed status for that exact capture
generation, without retaining a camera/target/texture cycle. A superseded
capture cannot overwrite the newer texture generation. Destroying a pending
capture marks failure so consumers can retire it.

The global-map queue retains weak source references and a generation identity.
It deduplicates destination cells and validates their coordinates against the
actual global-map grid, bounding entries without an arbitrary expansion-cell
cap. Failed, expired and superseded producers retire; idle retries do not dirty
the image. Explicit clear/read cancels stale work. Destination replacement or
resizing also prevents publication into stale storage.

A retained scene-root update callback drains the queue while the map window
is hidden as well as visible. It changes CPU image pixels only. The global-map
owner unregisters the callback before destruction or regeneration, and saving
flushes already-ready copies before snapshotting. No new per-frame GPU readback
or unchanged UI texture upload is introduced.

Source-v1 is prepared in `artifacts/diagnostics/wp1365-global-map-deferred-source-v1`.
Host-v2 passes ASan/UBSan with actual local-map callbacks, queue/capture
integration, alpha-mask placement, idle stability, deduplication, cancellation,
capture replacement, producer failure/abandonment, source expiration and grid
bounds. The existing complete WP1364 capture/UI probe also passes against the
candidate header. Existing UI/resource objects are reused only after all
recorded dependency hashes match. Host-v1 failed because its isolated header
tree omitted compositor includes; no implementation/runtime acceptance came
from that failed invocation.

Native object build-v1 passes: four consumers (globalmap, mapwindow,
localmap and OsgNativeWorldBridge), with 33 prior selected units retained.
All controls reproduce and inputs restore. Controls recreate every WP1364
platform/engine override before comparison, including UI capacity and the
terrain alias. No runtime has been scheduled.

A save-timing review found that an async PNG snapshot may become stale if a
deferred cell finishes after the copy. Source-v2 integrates
`OsgGlobalMapImageRevision.hpp`: track image identity and modified count when
copying, flush ready cells again after the PNG worker finishes, and encode the
current overlay if its revision changed. Desktop behavior remains unchanged.
Host-v3 passes with stale/cleared/replaced/expired snapshot coverage in addition
to the queue and callback/UI tests. Native build-v2 passes, reusing the four
controls and three unchanged candidate objects only after dependency and
command verification. Only globalmap.cpp was recompiled, and all inputs were
restored. Nativepack-v1 links/finalizes and passes its 3,894-file audit, 585
imports, zero savres branches and restoration checks. Identity:
`e3c38feed39433ff50509c73d72b47d34539370bc4b2bb33df91dfe5e41a2109`.
EBOOT: `08fbd3880264c1bf9a16c1ebe3a7b1f004410e0dbd7c17b841afd7bb4396281a`.
The first global-map runtime is CLOSED after 319.162 seconds with all 411+6
payload/owner files unchanged, input/configuration restored and lease released.
All twelve local cameras publish on attempt one. One queued exploration request
publishes before the first world capture, while the map is still hidden.
Three native captures were hash-verified, converted losslessly and viewed.
The global-map interior gains 77 changed pixels in bounds (629,466)–(646,479),
around the player, with all remaining interior pixels identical to WP1361.
Nearby buildings, terrain, NPC and weapon remain visible before and after the
menu. Menu UI submission median is 10.069 ms; this is emulator diagnostic timing,
not physical PS3 FPS. Initial mono deferred publication is accepted.

One diagnostic defect remains: PS3 printf prints `pending=zu` for `%zu`.
The final pending count is therefore unreadable, and the all-log-checks gate
remains false. The queued/published counters independently show the successful
handoff; do not pretend the unreadable counter passed. Use a supported format
and explicit cast in the next candidate, without modifying this frozen build's
pinned preparer. Full save/reload, stereo and hardware behavior remain open.
Evidence: `reports/renderer/wp1365-global-map-log-review-v1.json` and
`wp1365-global-map-visual-review-v1.json`.

The existing external gamepad helper also gains an optional, bounded 0–3
second right-strafe before opening the map. Its default remains zero for the
paired global-map test. This uses ordinary stick input and reads only marker
existence. The WP1365 stage wrapper can select the local-map view for a later
movement check. That follow-up run is CLOSED after 322.358 seconds with all
411+6 files unchanged, input/configuration restored, lease released and MAG
notified. Its three verified captures were viewed. The viewpoint and map
marker shift right, and the explored patch expands: in the defined map
interior, 230 pixels rise above brightness 16 and 37 fall below it, including
the moving marker. The map/minimap retain detail, and nearby buildings, ground,
NPCs and weapon remain visible after menu closure. All twelve tiles again
publish on attempt one. This short in-cell movement check is accepted. It
does not certify cell crossing, turning, map pan/zoom, saved exploration,
stereo or hardware performance. Evidence:
`reports/renderer/wp1365-local-map-walk-visual-review-v1.json`.

Latest hardware delivery remains WP1362 v2.40; WP1365 is not packaged yet.
