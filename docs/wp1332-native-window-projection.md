# WP1332 native window projection

The same saved character and Iron Dagger rendered in pinned desktop OpenMW
0.51.0 reveal a projection problem in WP1331: horizontal positions expand by
roughly 4/3 around the image center. The hand's open-finger grip also appears in
the desktop reference, so that shape alone is not evidence of failed skinning.
Full animation and close-wall behavior remain separate open checks.

## Reference and diagnostic

The desktop reference uses revision `f4bec41444`, the same owner masters and
archives, a copy of the same Autosave, the existing street/equipment startup
script, 1280x720 output and a 4,096-unit view distance. A local player Lua script
requests weapon stance after three seconds in the positioned street. Its closed
log confirms `stance=1 weapon=iron dagger race=dark elf` and position
`(-11299.90625, -70951.25, 217)`. The original save and game files remain unchanged.

`artifacts/diagnostics/wp1332-desktop-hand-reference-v1` retains the 18-second
bounded capture, its input identities and six extracted frames. The trace is
96,206,070 bytes with SHA-256
`ba19c44f369b6b29abebe42f4d7edfa6793a6ba893aacdb884ba17c05131b24c`.
All 390 frames replay. Forced bounded termination leaves an expected end-of-file
warning; the non-benchmark snapshot replay additionally reports two tiny
initialization drawable resize warnings (32x32 requested, 120x32 obtained).
Those warnings remain recorded. The inspected reference frames are 1280x720.

The reference confirms matching coarse hand shape and provides static building
landmarks. The preselected sloping roof edge above the weapon and chimney uses
41 image rows (80 through 120), horizontal search bounds 700 through 1099 and
image center x=640. Two sky-color thresholds produce identical edge positions.
Fitting horizontal scale around the center gives:

| Same WP1331 executable | Horizontal scale against desktop | RMS edge error |
| --- | ---: | ---: |
| Original video settings | 1.334182 | 0.503 pixels |
| Explicit 1280x720 video settings | 0.999903 | 0.154 pixels |

The second row comes from the closed
`reports/runtime/wp1332-projection-candidate-rpcs3-0001` run. Only two video
settings change in the existing equipped street fixture; the executable remains
WP1331 SHA-256 `fcdb48e98d858cb5a6f7a9fc77087efe65643b9a95e1d53d76ebc8762727a071`.
All shared scene/hand checks pass, with 32 nonempty seven-leaf color/depth
observations after the first later capture. The 326.242-second run preserves
410 payloads and six owner files, restores input settings and reports no fatal
or cell-memory errors. Captures two and three retain the hand/weapon, buildings,
actors, terrain, smoke and HUD with the corrected width.

The measurement validates this static projection landmark, not complete visual
parity. Desktop OpenMW still shows surrounding objects and atmospheric detail
absent from the constrained PS3 scene. Actor positions and animation phases are
not synchronized across the two platforms.

## Source cause and correction

The PS3 branch of `Engine::createWindow` takes window/viewport dimensions from
`NativeFrameLifecycle::frameSurface()`, but previously left the separate video
resolution settings unchanged. `RenderingManager::updateProjectionMatrix`
derives its aspect from those settings. The retained default is 800x600, a 4:3
aspect, while the native mono window is 1280x720. Stretching that projection to
16:9 predicts exactly the measured 4/3 horizontal expansion.

`wp1332-ps3-native-window-resolution.patch` synchronizes both video dimensions
when the engine adopts the native surface. A bounded initialization record
prints requested and logical dimensions. The logical layout already excludes
frame-packed HDMI blanking: frame-packed/sequential modes expose 1280x720, and
SBS exposes 1920x1080. Existing stereo projection policy disables automatic
split-aspect adjustment; its packed eye image must retain the intended display
aspect. Runtime stereo acceptance remains open.

Before changing this consumer, `reproduce_window_engine_wp1332.py` recompiles
the original engine object over the reconstructed production source. Its
352,536-byte object reproduces exactly, SHA-256
`91c6827c017dad6c36e0763b5cc55e89b67c5edad631611f8ea5084b15ec4b2c`.
The 1,184 dependencies have no shared-identity mismatch with WP1331, and all
protected originals restore. The incremental candidate adds this one changed
engine object to the 31 retained game objects; it reconstructs and verifies
the three archive member sequences before linking.

The native build and finalization pass. The candidate root is
`artifacts/diagnostics/wp1332-window-resolution-nativepack-v1`:

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Raw ELF | 94,729,712 | `fabcc61d57a3e5487e2c9d830e5b2b2047656f9254059a629bd9cde862cf3303` |
| Linked ELF | 56,108,408 | `b716d9e599bb5cfe2f8cf80de4fe3a3ed1bed2f0f0c15c075bf3219a0a60f576` |
| EBOOT.BIN | 18,573,808 | `4e17c5a2de3b7598d6ad70095b6fb011c6f3a9376b8eee98af7ac89fea94e253` |

The independent native audit rehashes 1,991 files, checks all 40 protected
originals (including the newly affected engine.cpp), and verifies zero inline
savres branches and 585 imports. The engine source transaction has closed and
restored its originals; the retained original archives are unchanged. This
build audit alone does not accept runtime behavior.

## Native game acceptance

The CLOSED `reports/runtime/wp1332-native-projection-candidate-rpcs3-0001`
run uses the corrected executable with byte-identical WP1331 settings and no
resolution override. Its initialization record confirms requested 800x600 and
logical 1280x720. The same desktop roof comparison yields a horizontal scale
of 0.999715, RMS error 0.260 pixels and maximum error 0.924 pixels at both
thresholds. All seven native-window checks and the shared scene/hand gates pass.

The 327.494-second run preserves all 410 staged payloads and six owner files,
restores all four input/emulator identities, and has no fatal/cell-memory
errors. The generic menu-action gate is false for this direct-save fixture;
the separate closed renderer handoff is true. Eight empty hand bypass records
remain, and all 32 nonempty hand observations occur after the first later
capture, with seven color and seven depth leaves and no abort/unsupported bin.

All three native later captures were inspected. The first is holstered with
two actors; the next two show the drawn Iron Dagger and blue-gray hand at the
corrected scale, with buildings, actors, smoke, terrain and fixed HUD retained.
Together with all six inspected desktop frames and the three settings-only
captures, this accepts the bounded mono projection correction and continued
hand visibility. It does not accept complete scene parity, synchronized hand
animation, nearby-wall depth or actual stereo/Move gameplay.

`reports/renderer/wp1332-runtime-review.json` binds the native/control/reference
identities, all 12 reviewed source captures and both runtime assessments.

## Frame cost remains open

Correcting the aspect widens the visible scene. The settings-only diagnostic
increases early submissions from WP1331's 130-190 to 150-227 and triangles from
34,423-39,106 to 44,663-49,930. Later submissions are 166/180/207. Callback times
span 91,200-177,529 us; final residency is 72 with 7,643,136 bytes available,
below the unchanged 8 MiB activation floor. These interpreter-based emulator
runs do not prove hardware FPS or a performance gain. Nearby residency and
whole-frame cost still take priority over distant land.

The native fix run has 150-228 early submissions, 44,663-50,016 triangles and
callback samples of 110,602-207,498 us. Its three later observations have
190/182/207 submissions, 45,153/43,748/46,503 triangles and
158,149/154,866/175,620 us callbacks. Final residency is 108 with 7,380,992 bytes
available. Residency/actor timing differs from the settings-only run, so those
timings are not a controlled performance comparison.

The closed settings-only run provides a specific cache lead for that work.
Its first `OPENMW_PS3_NATIVE_RESOURCE_CACHE` record has 127 resident textures.
`RsxNativeWorldBackend` allows 257 total texture slots and reserves 130 for
MyGUI/cursor use, leaving exactly 127 for the world. Several early main passes
upload 110 textures despite sharing the same camera. On a backend slot rejection,
`OsgNativeResourceSink::evictTextureForBackendCapacity` evicts by a rotating
cursor and retries the upload; current-draw diffuse handles are protected.
These observations justify tracing capacity evictions, image invalidations and
repeated upload bytes separately. They do not yet prove how much of the frame
cost comes from capacity churn. Preserve UI reservations, retirement safety and
byte budgets when evaluating a correction; do not expand view distance to hide
missing content or claim that a larger cache alone meets the frame target.

Hardware remains WP1312 v2.37 for the pending controller reconnect test. No
hardware package is promoted by this checkpoint. Selected RPCS3, the desktop
reference runtime and native compilation/finalization are stopped.
