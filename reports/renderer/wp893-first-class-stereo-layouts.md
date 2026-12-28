# WP-893 first-class stereo layouts

Frame-packed, frame-sequential, and side-by-side are now separate saved display
profiles backed by distinct RSX presentation layouts. Stereo depth, native eye
routing, fixed-UI duplication, presentation filters, and combined-load
classification apply to all three modes.

The Cell combined-load probe and the full OpenMW image link. Isolated RPCS3
runs pass the mono regression, four side-by-side pairs as four presentations,
and four frame-sequential pairs as eight alternating presentations. Each run
records zero cadence and frame-lifecycle rejection. Frame-packed remains a
Cell-compiled path because RPCS3 does not expose the physical PS3 HDMI mode.

This is not a hardware or gameplay milestone. No new package was created, and
Kevin has not seen in-game geometry on the physical PS3 in either single-player
or TES3MP. WP-891 v1.71 remains the pending hardware target.
