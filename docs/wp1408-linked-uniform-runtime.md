# WP1408 linked uniform candidate

This continues the sealed source/object checkpoint in
`docs/wp1408-leaf-uniform-batch.md`. The candidate links one changed renderer
object against the current WP1406 native build, retaining the other 44 units.

The link reconstructed all three archive controls exactly. Finalization passed
585 PS3 imports, zero inline save/restore branches, and restoration of all 39
protected inputs. Independent audit rechecked 7,131 files and the exact object,
dependency, source, archive, link-command and shared-symbol relationships.

Native identity: `e29a0b7eeff54b8c3779d13471ffe8636ce3f58cca511f02ed60409bc4f61c22`.
Raw ELF: `beb335f1e30968637118b32e8088ad37f2532cd8efdda90d67f8e069a7aa87d3`.
Linked ELF: `2e9b0495cbfe6fd169df8485f97c6076edd60d0ff15228f343d88a9d4a0ed15e`.

Boot isolation changes 152 fixed-length strings to the fresh `OPENMWPS3-W1408`
profile. Independent reconstruction confirms all five executable sections are
unchanged and all 585 imports remain valid. W1372 RSX wait, W1374 GPU progress,
W1375 New Game and W1402 cell-load diagnostic paths remain available.

Isolated EBOOT: `06057e3da9788f30a7751c6acb5eff7e39fe9b43e5882c11919833d6234fc0ee`.
Isolated linked ELF: `092ddf043d00e70fad3e660305d230ed165fb85ceb6523b294046490131a811b`.

The first tool derivation stopped on a whitespace-specific replacement absent
from the audit template. No build started. The two generated files were retained
and verified identical on retry; the derivation report records the correction.

Runtime comparison uses fresh WP1406 control and WP1408 candidate runs with the
established WP1407 timed inventory schedule. Each fixture has 402 shared payload
files; owner content is shared, and runtime-writable configuration/save files are
copied. Only EBOOT and isolated private key names differ between the fixtures.

The comparison must consider combined binding/lighting/view cost, world and
engine totals, and draw/leaf workload counts. Inclusive scopes overlap and cannot
be added together. Host timings do not establish physical PS3 FPS. Inventory and
world recovery captures do not alone establish first-person weapon rendering.

## Mono observation

Fresh closed control/candidate runs both pass 53 scoped checks. Five native
captures per run pass independent FNV, byte-count and lossless PNG checks.
The inventory capture shows the character and dagger preview. The later third
capture shows restored world/HUD, buildings, ground, fence, NPCs and chimney
smoke. No rendering regression was visible in these inspected frames.

Menu samples: control 64, candidate 72. Combined binding/lighting/view median
is 32.204 ms versus 11.5445 ms; engine total median is 128.1815 versus 115.4725 ms.
However, the control menu has 219 leaves and candidate 246. The rendered NPC
positions differ, and all three comparison intervals have unequal workload
histograms. The results are encouraging but do not isolate a causal speedup.
Menu UI workloads match at 554 calls, 553 batches, 12 uploads and 230 hits.

Both logs contain only empty first-person extraction samples: zero color/depth
hand leaves. Inventory preview does not fill that validation gap. Generic session
gates remain false because these bounded observations stop from the host before
normal session completion/peaceful shutdown; scoped results are separate.

## Frame-packed observation and remaining validation

Fresh frame-packed control/candidate runs also pass 53 scoped checks each.
All five native captures per run are 1280x1470 with two nonblank 1280x720 eye
regions separated by 30 black rows. Both eye regions were visually inspected
in each inventory and later-third recovery capture. Character/dagger preview,
world geometry, NPCs and HUD remain visible. This does not prove physical HDMI
stereo signaling, correct perceived depth, or a hardware freeze fix.

Menu samples: control 28, candidate 37. Combined binding/lighting/view median
is 80.200 ms versus 24.186 ms; engine total is 260.8065 versus 210.582 ms.
Menu leaves differ at 486 versus 481, and every comparison interval again has
unequal workload histograms. Recovery leaves differ at 438 versus 478. Do not
present these observations as a controlled overall improvement or PS3 FPS.

All four observations and all build/audit sessions are closed. The emulator,
controller helpers and owned runners are stopped; the shared lease is available
and its lock retained. Owner content, input profiles, configurations and capture
markers pass restoration checks. No guest evidence was inspected during a run.

Before packaging, test actual drawn first-person weapons and repeat the timing
comparison with fixed actors in both executables. The existing diagnostic
`tests/fixtures/wp1316-seyda-neen-street-static-ai.txt` shows a leading `ToggleAI`
approach. It needs adapting to retain the current dagger setup and needs its own
runtime verification, matching leaf/draw counts and retirement/cache histories.
AI must remain enabled for ordinary gameplay. Keep these original AI-enabled
observations as functional evidence; do not discard their workload mismatch.

No hardware package or baseline promotion has been made; WP1405 v2.50 remains
the delivered update. The physical New Game/stereo freezes and full original
port goal remain unresolved.
