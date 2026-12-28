# WP-860 full-GOTY camera-path certification

WP-860 is the first full-GOTY owner stage in this port to survive the extended
native-world gate repeatedly. The exact v1.48 EBOOT loaded `Morrowind.esm`,
`Tribunal.esm`, and `Bloodmoon.esm`, entered `Lost Shipwreck, Cabin`, connected
through the current TES3MP session path, submitted 14 authentic world draws,
captured the native 1280x720 framebuffer, and remained alive for the full
180-second post-session window in three RPCS3 runs. All three runs had zero
fatal lines and zero staged allocation markers.

The framebuffer is identical across the cold run and both warm repeats:
2,764,816 bytes, FNV-1a64 `9b9677352c51502d`, and SHA-256
`30d0d2730cfb25d21c2644c74a7376157da25a98d563cd618a813f636e001c8e`.

## Root cause and fix

Earlier compact-index builds failed with `std::bad_alloc` 39.7–39.9 seconds
after interior entry, around frame 1850. Nested markers localized the first
throw from `Engine::frame`, through `World::update` and
`RenderingManager::update`, to `Camera::update`.

`Camera::calculateTrackedPosition()` rebuilt an OpenSceneGraph
`NodePathList`—including nested vectors—both during the camera update and again
from the render-camera callback every frame. With about 1.94 MiB of late guest
memory available, that transient churn eventually failed. WP-860 caches the
same first-parent path when `processViewChange()` selects a tracking node and
reuses it for local-to-world calculation. The cached path follows parent zero
and is reversed into the same root-to-leaf order as the former first parental
path.

Expected fixed-function OSG warnings and per-attribute legacy-GL polling are
also disabled on PSL1GHT. That reduced the TTY from 15.7 MiB to roughly 24 KiB,
but controlled runs showed it did not move the failure frame; the camera path
allocation was the actual runtime fix.

## Scope

This certifies the current owner-only three-master stage, one six-reference
interior, native presentation/readback, and current TES3MP startup/session path
in RPCS3. It does not certify broad expansion gameplay, quests, combat, saves,
remote-player gameplay, sound, or visual completeness. Sound remains disabled
for this memory diagnostic and the authentic frame remains sparse.

The v1.48 free runtime package contains no Bethesda content and remains
RPCS3-only. No physical PS3 test is requested at this point.
