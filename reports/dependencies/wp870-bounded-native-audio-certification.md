# WP-870 bounded native-audio certification

WP-870 is the first owner-only full-GOTY stage in this port to pass the
extended native-world gate with native PS3 audio enabled. The exact v1.54
EBOOT loaded `Morrowind.esm`, `Tribunal.esm`, and `Bloodmoon.esm`, entered the
seven-reference `Unknown Shipwreck, Cabin`, completed the TES3MP startup and
renderer handoff, opened OpenAL Soft on `PS3 System Audio`, opened a real
exploration MP3 from the owner-linked data tree, captured the native 1280x720
framebuffer, and remained alive for the full 180-second observation window in
two warm RPCS3 runs.

Both runs passed WP-795, WP-800, and WP-805. Their color capture is identical:
2,764,816 bytes, FNV-1a64 `1e8e77fdbb632a72`, and SHA-256
`6bb1ddc66989d3734423ac45bf58fd4e7f0e76de0011d482d7f07dc62ff6f2c5`.
Depth timing varied, so only the color result is claimed deterministic.

## Audio memory profile

The upstream 256-voice OpenAL context consumed roughly 3 MiB and failed during
early cell loading. WP-870 keeps 16 sources, creates eight active voices
initially, grows in blocks of eight, reduces the asynchronous event ring to 31,
and disables EFX only on PS3. Music streaming retains three 125 ms buffers—a
375 ms queue—plus one reusable decode buffer. The OpenMW sound cache is bounded
to 1 MiB and HRTF is disabled.

RPCS3 independently records the Cell audio backend opening at 48 kHz stereo,
`cellAudioPortStart(portNum=0)`, and owner MP3 file opens. The two passing runs
selected `mx_explore_4.mp3` (3,140,964 bytes) and `mx_explore_7.mp3`
(3,327,374 bytes).

## Recovered memory pressure and gate correction

Each passing run reports three `CELL_ENOMEM` lines before native readback.
They are allocator fallback attempts, not terminal failures: positive native
world activation, verified readback, music open, continuing PPU syscalls, and
180-second process survival all follow them. The runner now retains their count
as telemetry and treats them as recovered only when a positive native-world
marker follows and the guest remains alive. Otherwise they remain terminal.

The native-world marker gate also previously matched decimal strings such as
`submitted=1*geometry_uploads=1*`; that accidentally rejected valid counts like
`geometry_uploads=8`. WP-870 parses both counters numerically and requires each
to be greater than zero.

## Scope and remaining boundary

This checkpoint certifies native exploration music, not the full sound mix.
Dense simultaneous SFX, voice, footsteps, underwater loops, lazy voice growth,
and EFX remain unverified. The unattended RPCS3 stage suppresses only the idle
vanity transition; manual POV control remains available, but the memory-heavy
first-to-third-person animation rebuild has not yet been certified with sound
enabled. The safe cell contains no water and no actor references, avoiding the
old flooded-cabin test's unrelated hazards.

The free v1.54 package contains no Bethesda content and remains RPCS3-only. No
physical PS3 test is requested yet. A separate WP-871 overlay fixes `%zu`
rendering in PS3 stream telemetry and is intentionally not claimed as part of
the hash-locked v1.54 EBOOT.

## Verification

All 24 focused WP-865/WP-870/WP-871 tests pass, the PS3 cross-build and package
completed, and two extended RPCS3 runs passed. A repository-wide explicit
module sweep ran 420 tests: 411 passed, two NIF fixture modules could not import
the optional NumPy dependency, and seven older evidence tests retained stale
historical source-hash or value locks. The latter group includes the expected
WP-790 runner-hash change from the numeric native-world counter parser; it did
not expose a functional regression in this checkpoint.
