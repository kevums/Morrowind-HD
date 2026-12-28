# WP1393 — bounded preview and ordinary save/reload runtime

The WP1392 image now completes the previously failing Load-menu scenario in
RPCS3. It opens the WP1390 save, loads the world, creates a new ordinary save and
reloads it. The nearby Seyda Neen office and Caius journal entry remain visible.
No fatal error, CELL_ENOMEM, legacy screenshot rejection or UI staging OOM was
logged. This establishes one mono emulator scenario, not physical PS3 New Game,
stereo or frame-rate success. The hardware update remains WP1385 v2.47.

## What the preview test establishes

The original 104,630-byte save is unchanged, including its all-black 1280×658
JPEG. At TTY line 408 the Load dialog decodes that JPEG to 259×133. The dialog
stays responsive, and the ordinary save-file read begins at line 413. This
covers the old oversized preview that previously caused a fatal allocation.

The new save uses the normal Save dialog and a separate 3 p.m. name. At line 770
the older screenshot policy sees 9,543,680 kernel-free bytes and admits the
attempt. The stronger capture check at line 771 sees 9,019,392 bytes, below the
8 MiB floor plus its 2 MiB allowance, and rejects the optional capture. Line 772
reports width=0, height=0, captured=0. Saving completes at line 774. The saved
SCRN subrecord is empty, rather than another encoded black or full-size image.
Neither the memory floor nor world rendering policy was weakened.

The new save is 90,510 bytes, SHA-256
`09f158a3f5e1e50f4cd69d1006a0d9a182f84106618f065199aa2aa1bc580178`, retained only at
`artifacts/diagnostics/wp1393-save-preview-live-0001/stage/USRDIR/userdata/openmw/saves/1/Day_2___17_Last_Seed_3_p_m_.omwsave`.
It has the same four journal records, one quest record, CharGenState=-1 and
Morrowind/Tribunal/Bloodmoon dependencies. Its Load menu opens without error;
the ordinary confirmation is accepted and the second file read begins at line
819. The journal remains readable after loading. Do not package these saves.

The populated-scene cleanup is also exercised. Its seven samples show allocated
heap falling by 8,448,656 bytes and free heap rising by the same amount; kernel
free rises by 1 MiB. The native readback buffer is released. These allocator
measurements are distinct from cache byte counters and must not be added to them.

## Preserved result and independent review

The original combined runner result remains **failed, 58/59 checks**. Its only
failed predicate, `menu_layout`, incorrectly expects New Game to receive initial
focus. This fixture contains a save and correctly seeds Load. The native session
gate passes, and the outer process exits 1 as expected from the combined gate.
Neither the frozen runner nor its original result was changed after launch.
A future runner should declare the appropriate Load-focus predicate before
freezing its inputs.

`reports/input/wp1393-save-preview-review-v1.json` separately verifies 968 file
hashes, 21 frozen inputs, three reconstructed tool derivations, 22 acknowledged
controller/terminal commands, 28 owned-window captures, all 398 staged payloads,
six owner master/archive files and the restoration gates. Review SHA-256:
`cfe10c23e634ebbb3fdd8e26f4a82bb6d38029ed2449763a757f2470fc2dd5ee`.
The helper ends neutral with capture=1 and finish=1; no helper error was emitted.
The run lasted 812.409 seconds using the static PPU interpreter. Its displayed
frame rates are not hardware performance measurements.

A native 1280×720 world readback matches its logged FNV pixel hash
`b6fa8d3c15074141`. The lossless PNG was inspected and retains the office walls,
pillar, door, lantern, NPC and HUD. This diagnostic readback is separate from
the save-thumbnail capture, which was not admitted. The mostly dark map fill
with icons does not establish correct map rendering.

RPCS3 PID 35672, runner PID 14388 and session 22304 are closed. Guest evidence was
read only after exit. The shared lease was released, an exclusive-open probe
passed and the M.A.G. task was notified. Configuration, profiles, markers and
temporary junction restoration checks passed. No restart or timeout was used.

## Candidate and remaining work

The run uses the audited WP1392 isolated EBOOT, SHA-256
`9da100095f3428ba6acf8fe1283adcf66660132ab37c958c3749af26668bf23d`, under
`OPENMWPS3-W1392`. Payload manifest
`fdbc4a21b7d128b8f4f62821ad1f393a33eb7fb2d969218f0f3b8e30facd9314`
contains the WP1385 398-file payload with only EBOOT replaced. The old SFO title
and version identify the payload baseline; the EBOOT hashes identify this
diagnostic candidate. ROOT remains parked WP1350 and was not built directly.

The next missing preview evidence is an admitted capture producing a nonblack
518×266 saved JPEG and correctly oriented 259×133 Load preview. An ordinary
transition into a smaller interior may provide enough headroom; establish that
from a fresh, frozen diagnostic run without reducing reserves or world settings.
Then complete any needed full New Game/regression validation before promoting
the accumulated native fixes to a hardware update. Keep this run and its original
failed assertion intact. Physical New Game/stereo freezes, map/menu performance,
Move and the rest of the full goal remain open. Do not repeat the pending request
for hardware engine logs.
