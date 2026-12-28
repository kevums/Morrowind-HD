# WP1410 v2.51 hardware update

Install this update over the existing **OMWP00010** installation. Do not
uninstall the game. The package contains no game content or saves and retains
the existing menu-first configuration. It uses the separate
**OPENMWPS3-W1408** settings profile, initially gamepad/720p mono unless that
profile has already been configured on the console.

Package:

`artifacts/updates/wp1410-v2.51-renderer-update/openmw-ps3-wp1410-v2.51-renderer-update-update.gnpdrm.pkg`

- Title/version: **OpenMW PS3 WP1410 Renderer Update / 02.51**.
- Size: **26,636,448 bytes**.
- SHA-256: `7e1651cd066fedd3763b60ad5bac95015b65dbb8b00ce74d99289c261e867b80`.
- EBOOT: `06057e3da9788f30a7751c6acb5eff7e39fe9b43e5882c11919833d6234fc0ee`.

## Changes and validation

The update packages the tested WP1408 executable: current UI shader-program
reuse and batched per-leaf uniform selection. It retains the previous stereo
composition correction and New Game cell-load diagnostics. The original
physical New Game and stereo freezes are **not confirmed fixed**.

Compared with the delivered WP1405 payload, 395 files are unchanged. EBOOT and
PARAM.SFO change, and the passive version label is replaced. There are 398
files, 63 directories and 461 package entries. Hardware packaging performs no
native rebuild and includes no test save, AI toggle, startup test script or
private capture keys. Normal gameplay AI is preserved.

Packaging session 41308 and independent audit session 78007 both exited 0.
The audit verifies all 398 raw payloads, exact base preservation, SFO identity,
finalized package header and final checksum. Its record is
`reports/input/wp1410-hardware-package.json`. WSL reported a networking fallback
while starting; local packaging completed successfully. No network download
was needed. The separate completion record freezes this document and the
package audit after checking process closure and the shared lease.

WP1408 first passed ordinary AI-enabled mono/frame-packed world and inventory
observations. WP1409 then checked visible first-person weapons in both modes
and compared fixed-actor menu/recovery workloads. All six WP1409 observations
pass 53 scoped checks each. Thirty native captures pass byte/FNV/PNG checks;
twelve were visually inspected, including both frame-packed eye regions.

In one fixed-actor RPCS3 interpreter pair per mode, matching menu workloads
show median engine CPU time reductions of 22.40% in mono and 25.96% in
frame-packed mode. Recovery reductions are 14.18% and 21.02%. These are
**not physical PS3 FPS measurements** or whole-game performance guarantees.
See [the runtime record](wp1409-weapon-static-runtime.md) for sample counts,
workload comparisons and limitations. The inherited generic session gates
remain false because observations stop from the host before normal session
completion; their scoped rendering checks are separate.

The exact executable above is retained from those tests. Frame-sequential mode
has not been retested with this executable; earlier WP1403 sequential evidence
does not establish current-build acceptance or actual television eye
alternation. HDMI signaling, perceived depth, Move, full expansion gameplay
and the requested frame-rate targets remain outside these observations.

## Hardware test and logs

1. Install the finalized `.gnpdrm.pkg` over the existing installation.
2. Test **New Game in 720p mono first**. Copy these files from `/dev_hdd0/tmp`:
   `openmw_ps3_w1402_cell_load_trace.txt` and
   `openmw_ps3_w1375_new_game_trace.txt`.
3. Separately test loading a save, opening/closing the menu, and drawing a
   weapon. Record whether menu slowdown has improved.
4. Test frame-packed and frame-sequential modes separately, restarting after
   selecting the mode. Copy `openmw_ps3_w1408_rsx_init_trace.txt`,
   `openmw_ps3_w1408_video_transition_trace.txt`,
   `openmw_ps3_w1372_rsx_wait_trace.txt` and
   `openmw_ps3_w1374_gpu_progress.txt`.
5. Preserve each run's logs before another launch. If it freezes, record the
   last visible screen, approximate wait time and whether the PS button works.

The package version is WP1410, most executable logs retain W1408 names, and
the first-interior loader/New Game traces intentionally retain W1402/W1375.
This remains a hardware test candidate; the production baseline and full port
goal are not marked complete.
