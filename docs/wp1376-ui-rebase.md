# WP1376: retain current freeze diagnostics with UI program reuse

This is a source-only candidate. WP1375 v2.45 remains the delivered hardware
diagnostic package, and physical New Game and stereo freezes remain unresolved.

`tools/prepare_ui_reuse_latest_wp1376.py` reconstructs the WP1373 UI program
reuse change over native identity
`f873420f05096ac9e20ad9779c95ff6ef4cd823e1c4376974d0570c8dbdac1a1`.
The preparer checks the accepted 41-unit identity, its independent audit,
exact source controls, and all four retained WP1375 New Game engine sources.
It neither modifies ROOT nor compiles or links an executable.

The backend header and implementation reproduce the reviewed WP1373 source
bytes. The device combines the eight conservative UI program invalidations
with the WP1374 first-frame GPU diagnostics. Applying the two transformations
in either order produces identical bytes. Removing only the eight added
invalidations reproduces the latest device control exactly. The bounded
WP1372 wait trace and both later freeze diagnostics are retained.

Prepared output:
`artifacts/diagnostics/wp1376-ui-reuse-source-v1/source-manifest.json`.
Manifest SHA-256:
`ecf10a9321f38943b7f2e992a2bf77b86a47ba9a15bfc8a0034e35f00bbc4263`.
Review: `reports/renderer/wp1376-ui-rebase-source-v1.json`.

| Prepared source | SHA-256 |
| --- | --- |
| RsxNativeWorldBackend.hpp | fcf20ee2d39c05856dfaf007b42e4c8b6d28d2b2e636737e09c2881f6daa9a89 |
| RsxNativeWorldBackend.cpp | 2842a50d6f536368643b3113bbf92200cfff3c5263072ee305b93e2aa42742e8 |
| RsxRenderDevice.cpp | d473b6e11953d1042a4bbbc40bbd0075986976090478c77a2e90d06f62932400 |

The prior WP1373 host comparison, native audit and closed mono/frame-packed
observations concern that older executable. They do not prove the combined
image. Runtime samples ended before menu opening, so no measured menu speedup
is available. The stereo blue clear-color strip also remains unexplained;
see `docs/wp1373-ui-program-reuse.md`.

Before promotion, reconstruct the latest baseline transactionally, reproduce
affected control objects, rebuild affected consumers, and retain every other
selected unit plus all engine-source overrides. The old WP1373 compiler's
39-unit assumption is obsolete; v2.45 has 41 selected units. Independently
audit the final nativepack and isolate a fresh profile before runtime tests.
Use the shared lease, exclude concurrent RPCS3/native compilation, freeze
observation inputs and read guest evidence only after closure.

A matching WP1377 baseline stereo observation now reproduces the blue strip,
establishing that it predates UI program reuse. See
`docs/wp1377-stereo-clear-control.md`. Investigate current-surface clear routing and
physical-versus-logical coordinates without changing the initial color merely
to hide uncovered pixels. Neither this visual defect nor the UI optimization
currently explains the physical first-flip freeze.
