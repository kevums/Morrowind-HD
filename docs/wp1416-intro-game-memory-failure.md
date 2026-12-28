# WP1416: intro integration exposes the decoded-frame memory limit

WP1416 links the verified WP1415 Bink RDFT libraries into the current game and
corrects the New Game movie mapping. The full-game observation fails with
frame allocation and UI staging out-of-memory errors. **This candidate is
rejected for hardware delivery. WP1414 v2.52 remains the latest hardware update.**

The retained WP1413 game reproduces byte-for-byte before replacing the five
FFmpeg archives. All 48 patched game objects remain unchanged. Public FFmpeg
headers are identical. The candidate adds 496 text bytes and 16 initialized
data bytes; BSS remains 3,172,144 bytes. Finalization verifies 585 imports,
the savres check, and restored sources. Native build session 97966 and fixture
preparation session 87266 exit 0.

The fixture retains 396 of 398 WP1414 payloads. It replaces EBOOT and changes
`Movies_New_Game` from the nonexistent `new_game.webm` to `mw_intro.bik`, adding
the `owned-goty-v1/media` content root. The runtime mounts the owner's `Video`
directory at `media/Video`. No owned media enters tracked files or an update
package. The game uses isolated settings profile `OPENMWPS3-W1416`.

The full-playback test selects New Game with Cross at 90 seconds, requests a
native capture at 245 seconds, and plans to finish at 600 seconds. It exits
early with failure after 304.611 host seconds. The closure receipt confirms
the emulator and helper stopped, the lease was released, and settings, input
profiles, payloads, and owned files were restored or unchanged. Guest outputs
were read only after closure. Session 11213 and lease runner 19100 are closed;
the observation exits 1, even though the guest process itself exits 0.

The first interior finishes. The owned intro is opened successfully. Its
playback then reports 381 `av_image_alloc failed` messages and two 640x480
UI staging allocation failures. New Game throws `Native UI packet rejected
with status 7 backend reason 0`, 6.957256 seconds after `video_play_begin`.
There is no `video_play_end` or `world_start_complete`. The later
`menu_dispatch_return` is exception recovery, not successful New Game.
The runner's inherited `new_game_complete` check is insufficient by itself;
the overall runner remains failed and the dedicated assessment records this.

The original player defines `VIDEO_PICTURE_QUEUE_SIZE` as 50 and reserves
one extra slot to protect the image currently displayed. Each 640x480 RGBA
frame uses 1,228,800 bytes. The decoded-frame storage ceiling is therefore
62,668,800 bytes (59.77 MiB), before decoder state and UI staging. Available
kernel memory after the first interior was 23,830,528 bytes (22.73 MiB),
falling to 106,496 bytes at exception cleanup. Exact peak queue occupancy was
not instrumented, but the oversized queue and observed allocation failures
identify a concrete memory problem in the integrated player.

The next candidate should use two queued frames plus the existing extra
display slot on PS3, bounding this storage at 3,686,400 bytes for the intro.
The retained desktop limit remains 50. The header changes `VideoState` layout,
so all four native consumers must be rebuilt together: `videostate.cpp`,
`videoplayer.cpp`, `audiodecoder.cpp`, and `movieaudiofactory.cpp`.
Playback failure handling also retries failed frame allocations; it is not
fixed by WP1416. Controller skipping is deferred until normal playback works.

The unused review helper originally named a nonexistent first checkpoint.
Its v2 correction uses `menu_sound_begin`, recorded before any reviewer ran.
Neither success-review helper was used for the failed observation; the
dedicated failure assessment preserves its negative outcome.

No movie frame was captured. Full playback, audible output, A/V sync,
controller/keyboard skipping, and physical PS3 behavior remain unverified.
This failure is newly exposed by restoring the missing intro and does not
establish the cause of the user's original WP1400 hardware freeze.

Authoritative records: `reports/renderer/wp1416-intro-game-native-audit-v1.json`
and `reports/input/wp1416-intro-memory-failure-v1.json`. The isolated runtime
EBOOT hash is `e6d6835274f3c378637681f86b56b1d460a83ded622fd6cdc7be0899c122cde4`.
