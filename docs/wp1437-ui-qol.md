# WP1437: native cursors, text-only keyboard, and loading artwork

Source changes implement the three requested UI fixes. No RPCS3 session was
started. These changes have not been linked into an EBOOT or packaged; the
existing hardware release is unchanged.

The RSX cursor now uses the images selected by OpenMW's pointer resources.
Arrow, horizontal/vertical/diagonal resize, and ground-drop pointers retain
their authored size, hotspot, transparency, and rotation. Small CPU images
survive renderer resets; only the selected cursor has a native texture. The
generated arrow remains a fallback for missing resources. Shape changes also
invalidate stationary cursor geometry, so moving the mouse is unnecessary.

The PS3 text-input gate checks the focused widget and its ancestors. Read-only,
hidden, disabled, and list-only ComboBox widgets do not start SDL text input.
Editable text fields and editable combo boxes still do. This addresses stereo
and other option selectors without removing character-name or save-name entry.

PS3 area transitions now use wallpaper mode, avoiding the unsupported OSG
framebuffer-copy background. The staging tool replaces the old black 1-pixel
overrides with all 11 owned Morrowind splash images at 256 square. The existing
4:3/stretch setting remains in effect. A temporary image manager and one owned
texture prevent wallpaper rotation from accumulating images in the shared
world/MyGUI caches. One image costs 192 KiB RGB on the CPU and 256 KiB ARGB on
the GPU, plus decode storage during replacement and the bridge's shared upload
staging buffer.

## Reproduction

`tools/prepare_ui_qol_wp1437.py SOURCE OUTPUT --baseline IDENTITY` creates
reviewable sources while preserving retained hardware-source changes. The
baseline used here is the WP1436 `candidate-identity.json`. The platform delta
is `overlays/openmw-0.51.0/wp1437-native-cursor.patch`; the engine overlay is
`overlays/openmw-0.51.0/wp1437-ps3-ui-qol.patch`. The engine apply helper is
`scripts/apply-openmw-ui-qol-wp1437.sh`. It expects the existing PS3 cursor
visibility/submission integration (WP1216). The current repository bridge
already contains the platform cursor delta; do not apply it twice there.

`tools/check_ui_qol_wp1437.py CANDIDATE OUTPUT --baseline IDENTITY` cross-compiles
window manager, loading screen, native UI bridge, and MyGUI render manager to
isolated objects, using retained compiler flags where available. It does not
replace production objects, invoke Ninja builds, link, package, or run RPCS3.

`tools/stage_ui_wallpapers_wp1437.py "OWNED DATA FILES" NEW_OUTPUT` generates
the private `USRDIR/ps3-lowmem/Splash` replacement payload and a source/output
hash manifest. Include this payload when creating a new package and regenerate
that package's manifest; retain the existing late `ps3-lowmem` data override.
Do not modify a sealed package in place. Owned artwork stays under ignored
`artifacts`, outside version control.

## Validation

- All four native compilation checks passed:
  `artifacts/diagnostics/wp1437-ui-qol-retained-objects-v2/result.json`.
- Final retained candidate: `artifacts/diagnostics/wp1437-ui-qol-source-v5`.
- C++ cursor sampling/rotation/fallback tests passed with ASan and UBSan.
- Two wallpaper generation tests passed, including rejection of placeholder
  inputs and preservation of original files. All 11 real outputs round-trip
  through Pillow and were inspected together in a contact sheet.
- The older WP1216 tests passed 8/9. Its remaining failure asserts the historical
  `MaxTextureResources = 257` constant against an unchanged HEAD backend header.
  No resource capacity was changed by WP1437.

The private wallpapers and contact sheet are in
`artifacts/diagnostics/wp1437-ui-wallpapers-v1`. Runtime pointer appearance,
keyboard interaction, and wallpaper transitions remain unverified on hardware.
