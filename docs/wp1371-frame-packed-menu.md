# WP1371 exact v2.42 frame-packed menu observation

The user reports that physical PS3 switches to 720p frame-packed 3D after
restart and then locks up. New Game also freezes; its exact phase and hardware
logs remain pending. This work does not fix or accept either hardware path.

## CLOSED emulator control

`reports/runtime/wp1371-frame-packed-menu-rpcs3-0001` is CLOSED after 243.838
seconds. It ran the exact delivered WP1369 v2.42 EBOOT
`cf1764c95b7235de2fe6bbb3374f7c8bd0985736aeff320aff139be84131e39e` in RPCS3
0.0.42-19745 with static PPU interpretation, Vulkan, 3D Display Enabled and
1280x720 output selection. No native build ran during observation.

A temporary OPENMWPS3-W1369 saved-selection profile selected frame-packed
display profile 2, depth 10, gamepad, Balanced and no filter. It was derived
from the unchanged default profile; only display bits/CRC and the fixed-length
SFO profile name changed. No forced-stereo sentinel, internal chargen hooks,
New Game request or controller button was used. One private renderer-capture
key and a timed external capture request were present only in the runtime stage.

All 39 scoped checks pass, with zero fatal/ENOMEM log lines. All 398 package
payloads and six owner files audit successfully; the expected runtime settings
append is explicitly accounted for. Configuration, controller input, title
junction, temporary selection profile and capture files were restored. The
owned emulator/helper stopped and the shared runner released its lease.
The inherited generic session gate remains false; raw results are unchanged.

All 29 RSX initialization checkpoints completed, including stereo routing.
Video transition records mode 0x81 and 1280x1470. Both the resolution query
and current-mode query match. These are emulator observations, not evidence
about where the physical console stalled.

## Native frame review

`tools/assess_frame_packed_menu_wp1371.py` verified the CLOSED identity chain,
saved selection, capture byte length and native pixel FNV hash, then converted
the PPM losslessly. The 1280x1470 image contains two identical 1280x720 fixed
main-menu images separated by 30 entirely black rows. Both show Morrowind's
title, New/Options/Credits/Exit entries, version text and a cursor at upper left.
The PNG was opened and visually inspected. Identical fixed menu images do not
establish world stereo depth, controller interaction or gameplay.

Native pixel FNV: `b113cb4d10d339d3`.
PNG SHA-256: `50038694a7b3f62c0846ba2562cb519df603805a416e4ad4fcfdd72ca4b49d20`.
Review: `reports/input/wp1371-frame-packed-menu-review-v1.json` and separate
visual review. The host PrintWindow image was also inspected during the run;
its title FPS is not a physical PS3 measurement.

The frozen wrapper's payload-audit work-package label still says WP1369, and
the reused PrintWindow tool labels its metadata WP1370. Paths, selected PID,
hashes and copied execution sources establish WP1371 run identity; these
inherited labels do not change acceptance scope. Keep the executed scripts
and raw reports unchanged.

## Next boundary

Physical logs already requested in `docs/wp1370-hardware-freezes.md` are needed
to compare the last hardware checkpoint against this completed initialization.
The TV entering 3D alone cannot distinguish videoConfigure, subsequent RSX
initialization, first flip or a later gameplay stall. Existing idle/flip waits
are unbounded; that is a diagnostic gap, not an established cause. Never skip
an unsignaled GPU fence to claim recovery. Preserve working mono loaded-game
rendering and the v2.42 artifacts. Latest delivered remains v2.42; full goal
active, no hardware fix promoted by this observation.
