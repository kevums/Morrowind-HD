# ADR 0102: Isolate WorldLit vertex lighting color

## Context

WP-909 proved that the `WorldLit` vertex program's clip-position output is
correct when paired with a no-input constant-magenta fragment program. WP-908
proved that the existing `ui_textured` fragment program, white diagnostic
texture, and native world target produce magenta when driven by the UI vertex
program. The unresolved boundary was the `WorldLit` vertex program's primary
color output.

## Decision

Add an opt-in selected by
`/app_home/openmw/wp910-single-player-world-diagnostic-lighting.enabled`. It is
effective only with the WP903-WP909 single-player diagnostic sentinels.

Retain the complete `WorldLit` vertex program and its vertex constants, the
known white three-vertex/three-index triangle, identity transforms, diagnostic
raster controls, native world target, and adjacent suppressed frame. Replace
the original world fragment program with the already embedded `ui_textured`
fragment program. Bind the same one-pixel white texture proven by WP908.

The semantic contract is direct: `world_lit.vcg` writes `lightingOut` to
`COLOR0`, and `ui_textured.fcg` consumes its vertex tint from `COLOR0`. The
fragment output is therefore the world vertex lighting value multiplied by
white texture data, without the original world shadow, fog, alpha, specular,
or fragment-constant logic.

The marker must report all stable draws, one known-triangle upload, indexed
three-element topology, `vertex_program=world_lit`,
`fragment_program=ui_textured`, `varying=COLOR0`, and `texture=white`. The
verifier retains the exact triangle mask and accepts either intended magenta
or an exact black silhouette as a conclusive split.

## Evidence

`reports/runtime/wp910-owned-goty-single-player-world-diagnostic-lighting-rpcs3-0001`
passes the WP910 isolation gate with a black-lighting classification:

- WP795 presentation and independent RGB readback passed;
- WP800 failed only at the expected zero-depth-difference prerequisite because
  the diagnostic disables depth writes;
- all session, owner-content, cell, native-world, stable A/B, 300-second
  survival, and fatal-line controls passed;
- the marker and TTY independently report 7 source draws, 7 submitted draws,
  1 upload, 3 vertices, 3 indexed elements, `world_lit` vertex,
  `ui_textured` fragment, `COLOR0`, and the white texture;
- the runtime draw record reports zero source lights plus magenta global
  ambient, material ambient, material diffuse, and material emission inputs;
- the predicted triangle vertices remain `(480, 439.2)`, `(800, 439.2)`, and
  `(640, 259.2)` in the 1280 by 720 readback;
- 28,620 of 28,720 predicted interior pixels are black, while all 54,992
  surrounding target pixels remain nonblack;
- 83,612 of 83,712 suppressed target pixels are black; the 100 exceptions are
  the fixed crosshair;
- the classification is
  `worldlit_vertex_lighting_varying_rasterized_black`.

The initial postprocessor treated only magenta as a gate pass. The same
captured evidence was reprocessed after making the already explicit black
classification an accepted isolation outcome; RPCS3 was not rerun.

## Consequences and boundary

The first visible defect in the `WorldLit` pair is upstream of its original
fragment logic: the vertex primary-color path reaches the proven UI fragment
as black despite diagnostic magenta packet inputs. This explains WP-907's
black output without requiring an original world-fragment defect, although the
original fragment path is not yet independently cleared.

The remaining boundary is between `WorldLit` vertex lighting computation and
the `COLOR0` semantic handoff. A diagnostic vertex variant that keeps the
world matrix transform but writes constant magenta to `COLOR0`, consumed by
the same UI fragment, will split those two possibilities. If that passes, the
production world vertex lighting computation or constant usage is the defect.

This remains synthetic RPCS3 implementation evidence. Ordinary single-player
owner-world geometry is not visible, TES3MP remains a separate explicit gate,
and neither mode has displayed in-game geometry on physical PS3.

No WP910 hardware package or request is created. Frozen WP891 v1.71 remains
the only pending physical target, and CECHA/B remains deferred.
