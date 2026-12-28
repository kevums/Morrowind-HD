# WP-640 native frame-packed OpenMW draw routing

WP-640 connects the WP-635 pre-game display selection to the running source
renderer. Frame-packed output keeps a logical 1280x720 OpenMW window while RSX
owns a physical 1280x1470 scanout. OSG's left and right 640x720 traversal
viewports are retained in native draw packets and expanded onto independent
full-resolution 1280x720 color/depth targets. The PS3 overlay keeps fixed GUI
inside those two eye traversals instead of restoring a full split-screen
viewport, preventing a second backend duplication of already-per-eye UI.

The routing contract is exact and fail closed. Left-half world packets go only
to the left target, right-half packets only to the right target, and scissors
are clipped and doubled horizontally into the selected target. Fixed UI
packets in the stereo traversal follow the same one-packet-per-eye route
without modifying their matrices or clip-space geometry, preserving zero
disparity. A genuinely single-pass full-viewport fixed UI producer can still
target both eyes. Ambiguous perspective viewports are rejected.

The game frame lifecycle clears both eye targets, composites them once into
rows 0--719 and 750--1469, blanks the 30-row interval, and then applies the
existing eye-isolated presentation filter. The selected 720p, 1080p, or HDMI
3D native mode is configured before new display buffers are allocated.

The OpenMW overlay selects its existing brute-force stereo manager only for the
frame-packed profile. It disables multiview, custom views, custom eye
resolution, and horizontal-split aspect auto-adjustment on PS3. The saved depth
step scales OSG eye separation; no view orientation or head-tracking callback
is installed.

Host policy, OSG extraction/lowering, presentation-binding, Python evidence,
and GCC 13 Cell compilation cover this source boundary. Release host tests pass
20/20, the OSG-enabled host tests pass 23/23, ASan/UBSan tests pass 20/20,
renderer evidence passes 180/180, and content evidence passes 22/22. The Cell
build compiles the patched OpenMW engine/stereo objects and links the RSX probe;
the 2,118,704-byte ELF has SHA-256
`a882021c6fdb6d6bf5f33b550fbb28d609a6167b29a7fc5ae53f61f2b5f92d14`.

There is intentionally no WP-640 package. WP-625 v1.17 remains unchanged at
20,738,448 bytes with SHA-256
`99badff14b4ca3e813a3253eb7752c4b951fcaea3c02e0fa218f65c11118acc3`
pending its physical handoff trace, so HDMI mode transition, physical stereo
correctness, comfort, and frame-rate claims remain open.
