# ADR 0127: Retain an identical adopted video handoff

## Context

WP937 single-player returned to XMB on physical PS3 after Start Game. Its
durable RSX trace completed context adoption, video planning, and display
surface adoption, then failed inside `configureVideo()`. It did not reach
shader initialization, OpenMW engine entry, content loading, or the shipwreck
cabin. WP935 TES3MP still has no physical result.

The pregame display path successfully configures video before registering its
two display buffers. The engine inherited those same live 720p buffers, but
then redundantly registered them and called `videoConfigure()` again even when
the target mode exactly matched the active mode. RPCS3 accepted that sequence;
the physical console did not.

## Decision

Classify the video handoff into three explicit strategies:

- retain adopted buffers and the live video configuration when resolution,
  aspect, width, and height are identical;
- for a changed mode using adopted buffers, configure video first and then
  register the buffers at the target dimensions;
- for runtime-owned buffers, preserve the existing register-then-configure
  transition.

For the identical adopted path, query and validate the current video state but
do not call `videoConfigure()` or `gcmSetDisplayBuffer()` again.

Write every transition boundary to
`/dev_hdd0/tmp/openmw_ps3_wp938_video_transition_trace.txt` and TTY. The durable
record includes configured/target resolution, pitch, capacity height, and
whether adopted buffers were reused.

## Evidence

WP937 physical evidence in `reports/runtime/wp937-hardware-xmb-0001` contains a
valid eight-record RSX trace ending at `video_configure complete value=0`.

The repaired exact EBOOT
`f3f4fbd0d138b89ca89981c49c1ab6a03b984d122dd8b095bde05188fcbf4ed7`
passed the owned-GOTY static-interpreter RPCS3 gate in
`reports/runtime/wp938-owned-goty-adopted-video-handoff-rpcs3-0002`. Its video
trace contains `begin`, `retained_state`, and `retained_adopted` with matching
720p resolutions and `reused_adopted=1`. All 27 RSX stages completed, all three
masters loaded, the new game activated `Unknown Shipwreck, Cabin`, and native
world presentation/readback passed with no fatal or `ENOMEM` lines.

The first WP938 RPCS3 attempt is discarded infrastructure evidence. Its ELF
had not been processed by `sprxlinker`, leaving application import counts at
zero; RPCS3 froze in the C runtime before `main()`. The corrected artifact has
nonzero application import counts and is the only accepted WP938 run.

## Consequences

RPCS3 answers the implementation question but is not physical proof. One new
single-player physical package is justified. The physical single-player
start-to-visible-world gate remains open until that package reaches visible
geometry on console. TES3MP remains a separate, untested physical gate over
the shared engine/RSX/input/display/content implementation plus its additional
session/network layer. CECHA/B work remains deferred.
