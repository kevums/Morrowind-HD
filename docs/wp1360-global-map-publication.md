# WP1360: preserve the CPU global overlay

WP1357's Map panel receives a valid 954x864 base image but an image-less
18x18 overlay. The remaining global-map RTT fallback requests a cell-sized
legacy texture copy. OSG `Texture2D::copyTexImage2D` explicitly discards the
destination image and sets its dimensions to the copied rectangle. This
matches the observed state, although that call itself has not been traced.

`OsgGlobalMapPublication.hpp` keeps the overlay's CPU image and full dimensions
authoritative. Ready source pixels use the tested crop/filter/alpha-mask
compositor. Missing source pixels leave explored data and its revision intact;
invalid data is likewise rejected without clearing good pixels. The engine
snapshot returns before the legacy overlay camera on PS3, retaining the
existing path on other platforms. Base, mask and overlay CPU images are kept
after texture application.

Host tests compile the actual UI bridge, reproduce the detached-image state,
verify republication, preserve pixels while awaiting a local image, and verify
one native texture refresh after that image arrives. Existing orientation,
crop, filtering, mask, padding and alias/invalid-input cases also pass.
Evidence: `reports/renderer/wp1360-global-map-publication-host.json` and
`artifacts/diagnostics/wp1360-global-map-publication-host-v1`.

The prepared engine snapshot is
`artifacts/diagnostics/wp1360-global-map-publication-source-v1`.
The native build reproduces the prior global-map consumer exactly, replaces
that one object, and retains the other 33 game objects, including WP1359's
640-entry UI cache. Source restoration, 585 imports and zero inline savres
branches pass; the independent audit rehashes 3,105 files. Native identity:
`3174dcbb1bfdddd22d5f1eb9267db3d34016cb1a3512aa9c4aa120c068ada789`.
EBOOT: `39a9e0b3e788a2bcfedd0cba657047395e2c7b7ed1dcd2725995f21852d473b2`.

The CLOSED 375.740-second run is
`reports/runtime/wp1360-global-map-publication-rpcs3-0001`. All 411 payloads
and six owner files are unchanged, config/input are restored, and the shared
lease is released. There are no fatal/ENOMEM or UI rejection records.
Publication records keep the destination at 954x864 even while awaiting a
local image. The UI observes the full 954x864 RGBA CPU overlay, replacing the
previous image-less 18x18 state.

All three captured pixel hashes pass and their lossless PNGs were inspected.
The global Map panel now displays Vvardenfell terrain, coastline and the
player marker. Buildings, ground, NPCs and the dagger remain visible before
and after the menu. This is scoped global-map visibility acceptance in RPCS3.
Pan/zoom and new exploration updates are not yet accepted. Local maps still
require a native offscreen producer and remain blank. Reports are the native,
capture, observation and visual reviews under `reports/renderer/wp1360-*`.
Hardware and production baselines are not promoted; this executable still
uses the pre-WP1356 SDL library.
