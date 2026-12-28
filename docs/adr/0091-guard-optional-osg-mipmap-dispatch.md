# ADR 0091: Guard optional OSG mipmap dispatch during PS3 saves

## Context

The rejected WP-899 front-winding experiment left the ordinary owner-world
framebuffer byte-for-byte unchanged. Later in that same RPCS3 run, the
single-player path reached an automatic save and faulted at `0x01e3bc28`.
The unstripped image maps that address to
`osg::Texture::mipmapAfterTexImage(osg::State&,
osg::Texture::GenerateMipmapMode) const`; its caller chain passes through
`MWGui::LoadingScreen::draw()`, `MWWorld::World::write()`, and
`MWState::StateManager::quickSave()`.

OpenSceneGraph 3.6.5 obtains a `GLExtensions` object and calls its optional
`glGenerateMipmap` member without checking either pointer in that callback.
The native PS3 renderer deliberately does not provide every legacy-GL entry
point. OSG's separate `generateMipmap()` path already treats that member as
optional.

## Decision

Guard both the extension object and `glGenerateMipmap` before the callback.
This is a narrow defensive change in the pinned OSG overlay. It preserves the
call whenever the entry point exists and skips only an impossible dispatch.

Add a PSL1GHT-only, sentinel-scoped diagnostic to the OpenMW main loop. After
the first completed world frame it invokes the real
`StateManager::quickSave("Autosave")` path once and emits requested and
complete markers. Ordinary stages do not contain the sentinel, so ordinary
runtime behavior is unchanged. The diagnostic exists to make a previously
input- and timing-dependent save boundary reproducible in RPCS3.

## Evidence

The accepted transcript is
`reports/runtime/wp899-owned-goty-autosave-mipmap-rpcs3-0002`. With the static
PPU interpreter it selected single-player, skipped TES3MP networking, loaded
all three owner GOTY masters, activated the owner cell, presented/read back a
native-world frame, and then recorded this ordered sequence on frame 162:

1. `stage=requested`
2. screenshot for `Autosave`
3. writing `Autosave`
4. save completed in 2876.58 ms
5. `stage=complete`

RPCS3 remained alive for the runner's full 300-second grace window with zero
fatal lines and no access violation. The save file was written at 28,043
bytes. The independent verifier accepted exactly one requested marker and one
complete marker on the same frame.

## Consequences and boundary

This closes the emulator-reproduced single-player autosave null-dispatch
boundary. It does not prove physical PS3 behavior. It also does not prove that
ordinary textured world geometry is visible: the native framebuffer gate
passed, but visible-world interpretation remains open. TES3MP was not rerun
for this single-player-only gate; it continues to share the corrected OSG and
renderer infrastructure while retaining its separate session/network gate.

The failed front-winding hypothesis remains rejected and is not part of the
implementation. WP-891 v1.71 remains the frozen physical target pending
Kevin's result, and no WP-899 hardware package or hardware-test request is
created.
