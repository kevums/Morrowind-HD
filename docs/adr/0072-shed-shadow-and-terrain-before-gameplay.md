# ADR-0072: Shed shadow and terrain cost before required gameplay paths

- Status: accepted for source integration; physical maximum-load run pending
- Date: 2026-08-20
- Work package: WP-670

## Context

WP-665 measures the exact combined maximum-load configuration and defines
three quality tiers. Its presentation-filter directive already had a production
consumer, but the shadow-cascade and distant-terrain directives did not. A tier
transition therefore could report a lower effects budget without reducing
those two costs.

Physical renderer handoff is still pending the WP-660 trace mirrored to the
proven WP530 path. That prevents a physical performance claim, but it does not
prevent connecting and compiling the bounded consumers.

## Decision

Ask the native frame graph whether each matched shadow cascade should render
before beginning an RSX shadow pass. Full, protect-gameplay, and minimum-effects
tiers admit three, two, and one cascades respectively. An omitted cascade emits
no native caster draws and opens no RSX shadow target. When the later world draw
requests all three fixed bindings, the existing ensure path clears and
publishes a neutral texture for the omitted cascade. This preserves the
three-cascade shader and matrix contract instead of deleting a required
binding. Record admission and suppression counts in the frame-lifecycle
summary.

Connect distant-terrain percent to a PSL1GHT-only OpenMW rendering-manager
method. Scale only each `Terrain::World` view distance, after OpenMW's existing
field-of-view compensation, and clamp the scale to 0.5 through 1.0. Apply a new
value only when the directive changes, apply it to existing and newly created
worldspace chunk managers, and restore 1.0 outside the running game state.
Do not change camera far range, fog, object paging, actors, Move tracking,
tracked-hand presentation, stereo eyes, or fixed UI.

Keep the WP-665 filter suppression as the third consumer. All quality tiers
continue to preserve the four required paths named by that contract.

## Consequences

A reported tier change now changes all three optional-effect controls. Far
shadow cascades avoid their RSX pass and draw submissions, and terrain chunks
receive the reduced view distance. The neutral-cascade fallback retains a
stable world-shader interface.

The current callback still walks and classifies the OSG shadow render bin before
discarding suppressed native draws. WP-670 therefore does not claim that all
CPU extraction cost for an omitted cascade is eliminated. The focused RPCS3
probe forces the protected tier and executes the Cell admission consumer, then
checks ordinary 1080p/30 frame plumbing. It does not render physical Move
camera input, certify frame-packed HDMI, or prove sustained console performance.
No WP-670 game package supersedes WP-660.

## Revisit trigger

Decode the WP-660 WP530 fallback trace and repair the physical renderer handoff.
Then package the integrated runtime and run the strict ten-minute WP-665
dual-Move plus frame-packed hardware acceptance. If CPU shadow extraction is a
measured bottleneck, move admission ahead of OSG bin extraction without changing
the neutral-cascade contract.
