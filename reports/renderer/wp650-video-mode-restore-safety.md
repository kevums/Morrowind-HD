# WP-650 capacity-aware video-mode restoration

WP-650 closes the display-mode transition at shutdown without assuming that
the console entered the game at 720p or that a replacement framebuffer has the
same pitch as the requested resolution. Every successful `videoConfigure` is
recorded immediately, including the intermediate ordinary-720p step required
before frame-packed 3D. A later initialization failure therefore still knows
which mode must be left safely.

Shutdown selects only a complete pair of live runtime buffers or, during a
partial initialization, a complete pair of still-owned pre-game buffers. The
same registered pitch is used for both `gcmSetDisplayBuffer` and
`videoConfigure`. The policy then:

- restores the exact incoming mode when the selected buffers can represent it;
- retains an already ordinary safe mode when the larger incoming mode cannot
  fit;
- forces ordinary 1280x720 when still in frame-packed 3D and exact restoration
  cannot fit; or
- reports an invalid restore instead of pretending success when frame-packed
  3D has no adequate buffer pair.

The focused GCC 13 Cell cadence probe exercised the production transition from
the RPCS3 1280x720 startup mode to 1920x1080/30 and back. Four frames completed,
then the shutdown marker reported `target=original`, `source=runtime`,
`buffers=1`, `result=0`, `resolution=0x02`, `size=1280x720`, and `pitch=7680`.
The 7680-byte pitch is deliberately the live 1080p buffer pitch, not a newly
invented 5120-byte pitch.

This proves the ordinary-mode exact-restore path in RPCS3 and the policy matrix
on the host. It does not claim physical frame-packed exit behavior. No WP-650
game package was created, and WP-625 v1.17 remains byte-identical as the next
physical-console renderer-handoff checkpoint.
