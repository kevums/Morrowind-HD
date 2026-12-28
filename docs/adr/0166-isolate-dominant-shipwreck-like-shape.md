# ADR 0166: Isolate the dominant shipwreck-like shape without adopting deletion

- Status: accepted bounded RPCS3 diagnostic evidence
- Date: 2026-08-25

## Context

WP986 mapped the WorldLit shape `(3004 vertices, 2509 triangles)` to a cyan
mask spanning the frame and visually following detached shipwreck-like rails
and hull pieces. That was a screen-region inference, not a semantic mesh name
or proof that removing the source would repair the exterior.

The next diagnostic must change only that shape, retain every other ordinary
source, and preserve the ordinary controller-driven cabin-door and two-cycle
POV route. It must remain release-disabled and RPCS3-only.

## Decision

Add mutually exclusive `wp987-dominant-shape-control.enabled` and
`wp987-dominant-shape-suppression.enabled` sentinels to one Cell image. Both
variants wait for the completed POV route, select only ordinary perspective
WorldLit packets with the exact `(3004,2509)` shape, and trace the completed
frame. Control submits the target. Suppression omits it before backend submit.
Both retain and count every non-target source, fail closed if the target is
missing or repeated, and make the WP961 readback wait for the WP987 ready
marker.

The diagnostic frame state is a release-disabled singleton rather than a
member of every resource sink. This keeps the production sink object layout
unchanged and avoids worsening the existing host test's stack pressure.

## Evidence and boundary

The final shared v3 EBOOT is
`e1bc25eaa1e731c871ce16acf4d15ac680f9f2cb40ae92ca992013443939ea23`.
Both owner-only stages contain that exact image and differ by the mutually
exclusive WP987 sentinel.

The control evidence in
`reports/runtime/wp987-dominant-shape-control-rpcs3-0002` observes one target,
submits it, submits 48 non-targets, and completes with 49 ordinary sources.
The suppression evidence in
`reports/runtime/wp987-dominant-shape-suppressed-rpcs3-0003` observes the same
shape at the same draw slot, suppresses it, and submits 50 non-targets out of
51 observed sources. Both ordinary routes, independent readbacks, and target
contracts pass with zero fatal or allocation failures.

Visual inspection shows the large detached rail/hull-like structures in the
upper-left and center of the control are mostly absent in suppression. The
upper-left dark-pixel count below RGB 45 falls from 46,948 to 6,728. Together
with WP986's cyan mask, this supports the bounded inference that `(3004,2509)`
contributes those structures.

The captures are not a strict pixel-matched A/B. Their completed source counts
are 49 versus 51, their reported presentation draw counts are 49 versus 17,
and their clear colors differ. The verifier requires this timing confound to
be recorded and rejects strict pixel-level causal attribution. The remaining
right-side solids and black ground are still malformed. No geometry deletion
or production fix is adopted.

RPCS3 remains implementation evidence only. WP987 creates no hardware package
or physical-PS3 test request and changes neither the single-player nor TES3MP
physical start-to-visible-world gate.

## Consequence

WP988 should attribute the `(3004,2509)` shape to an owner-content NIF
mesh/node and audit its complete transform chain. That static work can identify
whether native lowering loses a nested transform without another emulator or
hardware run. Valid shipwreck geometry must not be permanently suppressed.
