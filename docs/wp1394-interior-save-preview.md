# WP1394 — interior save-preview experiment

The audited WP1392 image completed a normal exterior-to-interior transition,
two separate saves and both reloads in one RPCS3 process. The Census and Excise
Office interior, guard and Caius journal remained visible. Both optional save
screenshots were omitted because kernel-free memory was below the existing
8 MiB reserve. This experiment did not exercise admitted thumbnail capture.
No native code, memory reserve, fog or world settings changed. Hardware New Game
and stereo failures remain unresolved; WP1385 v2.47 remains the hardware update.

## Route and observations

The run loaded the original WP1390 2 p.m. save through the ordinary Load menu.
The door at the previously described exterior landmark identified **Seyda Neen,
Census and Excise Warehouse**, lock level 45 (host-007-door-range.png). This
corrects the office label used in WP1389/1390/1393. The earlier geometry retention
observations still stand; their sealed records have not been rewritten.

The player backed away, turned through town and approached the unlocked Census
and Excise Office door (host-012-office-range.png). A normal activation entered
the office (host-014-interior.png). The first save used the new 5 p.m. automatic
name and appeared separately from the 2 p.m. fixture. Its preview was blank.
Normal Load confirmation restored the interior (host-027-reloaded-interior.png).

The run was explicitly extended with one save after that reload to test whether
scene cleanup changed capture availability. The first additional Save dialog
proposed the duplicate 5 p.m. name; it was cancelled. After returning to the
world, the name advanced to 6 p.m. The 6 p.m. save completed and appeared as a
third file. Its preview was also blank. Normal Load confirmation restored the
interior again; the Caius Cosades orders remained readable in the journal.

One native diagnostic framebuffer capture was requested after closing the
journal. Its 1280x720 RGB bytes match logged FNV `8690f3aa32adc490`; the lossless
PNG retains the lantern, wooden door, cabinet, plates, guard, chandelier and HUD.
This readback is a separate path from save-thumbnail capture. The helper waited
55.217 seconds between capture and finish. All 47 command receipts end neutral.

## Closed-log findings

TTY lines 407-408 admit and decode the original all-black 1280x658 JPEG to a
bounded 259x133 image. The ordinary initial file read begins at line 413.
The first office transition is line 758.

| Attempt | Screenshot policy | Save completed | Subsequent reload |
| --- | --- | --- | --- |
| 5 p.m. interior | Line 801: available 4,825,088 bytes, reserve 8,388,608, skip=1 | Line 803, 1,749.31 ms | Line 836 |
| 6 p.m. after reload | Line 907: available 4,956,160 bytes, reserve 8,388,608, skip=1 | Line 909, 1,892.22 ms | Line 942 |

These are emulator save durations, not physical PS3 performance measurements.
Neither attempt reaches `SAVE_PREVIEW_MEMORY phase=capture`,
`SAVE_PREVIEW_CAPTURE` or `SAVE_PREVIEW_IMAGE`. Both saved SCRN subrecords are
present but empty. No admitted DMA, JPEG encoding or nonblack Load preview is
established. The original 2 p.m. fixture and its source are unchanged.

Both reloads exercise all seven scene-clear memory stages. Allocated libc heap
falls by 9,642,240 and 9,634,816 bytes respectively, with matching increases in
free heap. The heap arena stays 149,508,096 bytes; kernel-free stays 8,101,888
bytes during each cleanup. There is no resident readback allocation to release.
These samples distinguish heap reuse from memory returned to the PS3 kernel.
Do not add cache byte counters to allocator deltas or infer that smaller visible
rooms automatically restore the kernel reserve.

Private saves are retained only under
`artifacts/diagnostics/wp1394-interior-preview-live-0001/stage/USRDIR/userdata/openmw/saves/1`:

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| Day_2___17_Last_Seed_5_p_m_.omwsave | 90,946 | `4f15461bc7a60291102bfc0bda98c5fd32096824338ef173b6d39caab3b6f416` |
| Day_2___17_Last_Seed_6_p_m_.omwsave | 89,582 | `481ec660cf376cec19b817d5ca9921539e0f459cb3ae66ce7e2854feb4a59c5f` |

Both have four JOUR records, one QUES, CharGenState=-1 and dependencies on
Morrowind, Tribunal and Bloodmoon. Do not package these saves or owner assets.

## Evidence integrity and preserved failure

The original runner stays **failed, 54/62 checks**. Five exact-count predicates
expect one save/two loads/two files and conflict with the disclosed extension
(two completed saves, three loads, three files, plus one cancelled Save dialog).
Three capture predicates are genuinely unfulfilled: admitted capture, captured
518x266 image, and decode of a new preview. The native session gate passes.
There are no fatal, CELL_ENOMEM, legacy glReadPixels rejection, load exception
or UI staging OOM markers. Frozen predicates and original results were not edited.

The independent closed review verifies 1,070 file hashes, all 21 frozen inputs,
two reproduced tool derivations, 47 receipts, 53 owned-window captures, 398 staged
payloads, six owner master/archive files and restoration. Review:
`reports/input/wp1394-interior-preview-review-v1.json`, SHA-256
`095eed2de995815065ddaa5e9341808dff91ff9aa7df61618f9cf7bd8b78ce4e`.
Evidence: `reports/runtime/wp1394-interior-preview-0001`.

RPCS3 PID 33796, runner PID 24052 and session 74321 are closed. The session exited
1 after 2,260.859 seconds because the combined gate failed. No timeout or restart
was used. Guest evidence was read only after exit. Configuration, profiles,
markers and temporary junctions were restored. An exclusive lease probe passed;
the M.A.G. task was notified of release. The shared lock file remains in place.

The run reuses the WP1393 398-file payload, with audited isolated EBOOT
`9da100095f3428ba6acf8fe1283adcf66660132ab37c958c3749af26668bf23d`.
Payload manifest remains
`fdbc4a21b7d128b8f4f62821ad1f393a33eb7fb2d969218f0f3b8e30facd9314`.
No additional native build or full payload baseline was created. ROOT remains
parked WP1350 and must never be built directly.

## Next work

Do not repeat the same interior experiment expecting capture headroom. Inspect
the live allocation and cache policy around Save/Load and interior residency,
using the audited source chain. The scene-clear samples demonstrate substantial
libc heap reuse without kernel-page release. Preserve the 8 MiB reserve and avoid
dropping nearby geometry to make an optional thumbnail pass. Any native change
needs controlled source/object provenance, host checks and a fresh frozen runtime.
Admitted capture still needs nonblack 518x266 JPEG and correctly oriented 259x133
Load-menu evidence. Complete required New Game/regression checks before hardware
promotion. Hardware stereo/New Game, map/menu performance, Move and the full goal
remain open; do not repeat the pending request for hardware engine logs.
