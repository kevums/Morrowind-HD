# WP-890 exact hardware-visible-world handoff

WP-890 refreshes the generated legal-triangle world onto the current v1.70
engine. It is self-contained, requires no base package, and contains no Bethesda
or third-party content.

The first refreshed RPCS3 run exposed a current-runtime dependency on
`xbase_anim.1st.kf`. Two 165-byte geometry-free generated KF containers now
satisfy the first/third-person preload paths without supplying game animation.

The corrected diagnostic stage and the exact final-package stage both pass the
static PPU-interpreter gate. The final run enters the generated interior,
activates the cell, stays alive through the 60-second grace interval, completes
presentation stages 1 through 4 with one world draw and 116 geometry uploads,
writes the native-world marker, and records zero fatal lines. The final package
is raw-inventory verified as 361 files and 64 directories.

The hardware test is now required because RPCS3 cannot answer the remaining
question: whether those submissions become visible geometry on the physical
PS3 display. Kevin has not yet seen any in-game geometry on hardware, so WP-890
is explicitly awaiting its first physical observation rather than claiming a
hardware pass.
