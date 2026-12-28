# WP-892 full product-requirements audit

The port is not complete. WP-892 replaces chronological optimism with a direct
audit of Kevin's 25 explicit product requirements at source checkpoint
`0b4095b43de82253d8abb855e91f5e880acf07ed`.

One requirement is currently verified: the iterative rolling-baseline delivery
policy. Twenty requirements have partial implementation or bounded evidence,
the four external Vanilla+ sources are missing, and three required capabilities
have no implementation: 720p frame-sequential stereo, 720p side-by-side stereo,
and the optional CECHA/CECHB EE/GS/VU research mode.

The audit also corrects two evidence boundaries. No physical PS3 run has shown
in-game geometry, and WP-665's accepted RPCS3 timing run used gamepad plus
1080p30 rather than the required dual-Move plus frame-packed maximum load.

The next independent source task is WP-893: refactor the display profile and
saved-selection contracts so frame-packed, frame-sequential, and side-by-side
are distinct first-class stereo modes. This starts with host policy, migration,
fixed-UI, and routing tests; physical HDMI and Move acceptance remain later
hardware gates.
