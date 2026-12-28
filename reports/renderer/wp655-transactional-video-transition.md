# WP-655 transactional video-mode transition

WP-655 removes a startup ordering hazard that RPCS3 can hide. The renderer no
longer asks the display controller to enter 1080p or the 1470-row frame-packed
mode while it is still backed only by smaller pre-game buffers. It first plans
the complete transition, allocates or adopts adequate storage, registers the
buffer pair, and only then performs the blocking mode switch.

The policy treats the incoming scanout as live during registration. Ordinary
mode changes use capacity covering both the incoming and target shapes.
Frame-packed changes preserve or construct an ordinary 1280x720 bridge:

- a compatible adopted pair carries the incoming mode and bridge without being
  freed;
- otherwise runtime buffers cover the incoming, 1280x720 bridge, and packed
  target;
- the bridge pair is registered as 1280x720 before its configure call; and
- target buffers are registered before the target configure call.

Adopted allocations are retired only after `videoGetState` confirms the final
requested resolution. On a partial failure, the WP-650 restore policy can use
the exact adopted pair whenever target-only runtime capacity cannot represent
the incoming mode.

The final GCC 13 cadence probe exercised the production 1280x720-to-1920x1080
path in RPCS3 0.0.42. Its plan selected a 7680-byte pitch and 1080-row capacity;
the transition completed, four 1080p/30 frames passed with zero overruns and
missed slots, and shutdown restored 1280x720 through the live runtime pair.

Verification passes 23/23 host release tests, 26/26 OSG-host tests, 23/23
ASan/UBSan tests, 198/198 renderer/evidence tests, and 22/22 content tests. Both
Cell RSX targets compile and link with warnings as errors. The focused final
ELF is 1,642,336 bytes with SHA-256
`a477eca15a30769f34c9c660d4380b687619cbb27bad22bbc5341da88e1ac131`.

The hardware attachment is still the coarse WP-530 trace: four launches reach
`1-6`, `1-4`, `1-6`, and `1-6`. Sequence 6 says only that renderer handoff
began. It cannot identify the exact call that returns to XMB. No WP-655 game
package is created, and the WP-625 v1.17 diagnostic remains byte-identical as
the next hardware checkpoint. Retrieve
`/dev_hdd0/tmp/openmw_ps3_wp625_handoff_trace.txt` after its Start Game crash.
