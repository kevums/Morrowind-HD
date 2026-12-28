# WP-635 persistent display-profile and stereo-depth menu

WP-635 moves the required display selection out of probe-only documentation and
into the durable pre-game contract. The gamepad-first default is 1280x720 at a
60 Hz target. The other choices are 1920x1080 at 30 Hz and HDMI frame-packed
1280x1470 with two 1280x720 views at a 30-pair target.

Only frame-packed output exposes `STEREO DEPTH`. It ranges from 0.0x to 2.0x in
0.1 steps and defaults to 1.0x. The menu stores an integer step so its 16-byte
saved record is deterministic; rendering will derive the float and still pass
it through WP-400's parallax clamp. Hardware comfort calibration remains open.

The `OMPI` record is now version 2. Display profile and depth use previously
reserved bits, the record remains 16 bytes, and CRC-32 still covers its first 12
bytes. Version-1 records migrate to 720p/60 and 1.0x while retaining input,
hand, look, and filter selection. Invalid enum values, excess depth, corruption,
and reserved bits restore safe defaults.

The host release and ASan/UBSan builds each pass 19/19 tests. The renderer
evidence suite passes 174/174 and the content suite remains 22/22. The pinned
GCC 13 Cell toolchain also compiles and links the updated native pre-game probe;
its ELF is 2,620,152 bytes with SHA-256
`58325eecb6798c680d03a6647a364a6ff20d47f27bcd9fa62835c21eab3700c4`.

This is deliberately not a new engine package. WP-625 v1.17 remains byte-for-
byte unchanged while its physical handoff trace is pending. The next renderer
slice must consume the selection, configure the native mode, enable OpenMW's
two-eye matrices, route each eye to its own RSX target, duplicate fixed UI at
zero disparity, and composite exactly one frame-packed pair.
