# ADR 0257: Reject the post-load office cache-reclaim boundary

## Context

WP-1080 attributed 86.12 percent of the measured office NPC attachment
footprint to scene-template lookup and first-time loading. `SceneManager`
cache clearing removes cache ownership while live shallow clones retain their
required source objects through `Resource::TemplateRef`, so WP-1081 placed a
SceneManager-only cache clear after `loadCell` returned for
`Seyda Neen, Census and Excise Office`.

The probe preserved actors, appearance, equipment, live clone references,
world content, and the 4096/2048 native cache capacities. It did not clear
keyframes, images, NIF parse data, or other resource managers.

## Decision

Reject the post-cell-insertion boundary as too late. Retain the negative
runtime evidence, remove the active WP-1081 probe, and move the same bounded
SceneManager-only experiment earlier: immediately after the third required
office NPC (`chargen class`) finishes assembly and before later office objects
compete for memory.

Two initial runs were LLVM compile-only and are excluded. The 904.869-second
cold route and the 304.991-second warm route both entered the engine, loaded
owned GOTY content, presented the native world, crossed the interior transition,
and preserved the route. Neither reached the post-`loadCell` marker. The warm
run maintained 43.632 simulated FPS, then emitted three allocation failures and
the known terminal failure while the office insertion was still incomplete.

## Consequences

The experiment does not measure how many bytes a scene-cache clear can release;
it proves that waiting for all destination references to finish inserting
cannot prevent the current failure. The next probe must run between the already
measured required-NPC assembly and later furniture insertion. Its cache scope
and live-reference safety constraints remain unchanged.

No hardware package is created and no physical test is requested. RPCS3 is
implementation evidence only. Complete office insertion, character creation,
exterior population, ordinary single-player, physical-PS3 single-player, and
TES3MP start-to-visible-world remain open.
