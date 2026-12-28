# ADR 0325: Reject the cloud-gradient composite

## Status

Rejected for release behavior. The implementation remains available only behind the WP1180 diagnostic sentinel. WP1141 remains the release sky path.

## Context

WP1179 proved a structure-bearing Seyda Neen frame but left the pale exterior sky unresolved. Earlier same-EBOOT experiments established that the cloud draw exists yet contributes only one or two framebuffer levels, that replacing the background with a constant value is incorrect, and that the WP1141 atmosphere fade is the correct release default. WP1180 therefore reconstructed the WP1141 atmosphere per fragment and applied the desktop cloud source-alpha formula in the pass-2 shader.

The ordinary native-menu harness did not reach the title within its bounded RPCS3 windows, so those runs are timing evidence only. The renderer question was instead isolated with the existing canonical New Game marsh route. Control and candidate stages use the same EBOOT and differ only by `wp1180-cloud-gradient-composite.enabled`.

## Decision

Do not promote the WP1180 cloud-gradient composite. Retain its code and sentinel as diagnostic infrastructure, but keep release behavior sentinel-free and on WP1141.

The accepted targeted evidence is `reports/runtime/wp1180-cloud-gradient-control-rpcs3-0003` and `reports/runtime/wp1180-cloud-gradient-candidate-rpcs3-0001`. Both reach native world rendering with 469 world draws and no fatal or allocation failure. Their broad parent sessions time out by design, so only the independent WP1180 late-frame gate is accepted.

The candidate clean-sky crop contains no horizontal edge of at least six summed RGB levels and no attributable cloud shape. More importantly, the large foreground tree visible in the control disappears: its fixed crop falls from 26,147 dark pixels to 315 and from 213 to 212 geometry uploads. Visual inspection agrees with the automated metrics. A cloud experiment that neither restores visible clouds nor preserves the landmark set is not release-safe.

## Consequences

WP1180 creates no hardware package or test request. It changes no physical claim: WP1166 remains the physical menu/audio milestone, New Game remains incomplete on hardware, and Load reached the ship/gameplay loop before a MyGUI native-packet `BackendRejected` status 9 crash.

The next single-player-first gap is ordinary New Game completion followed by stable controller interaction. WP1181 should statically trace status 9 and UI packet lifetime, then use the authentic title menu and ordinary controller events to complete chargen and exercise post-chargen movement without a native UI rejection. TES3MP remains parked and CECHA/B remains deferred.
