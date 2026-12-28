# ADR 0052: publish OpenMW shadow traversals into the native RSX frame graph

## Status

Accepted for WP-490.

## Context

WP-485 installed the finite native world bridge on OpenMW's production scene
root, but deliberately bypassed its shadow bindings. The RSX backend already
had three bounded color-encoded cascade targets and the cache-only WP-130M
replay had proved that two captured caster traversals could feed a perspective
consumer. Production still lacked an authoritative mapping from an OpenMW
`ShadowData` texture and camera projection to those targets.

Inferring that mapping from sampler units alone is unsafe: traversal order can
change, multiple views can share a traversal number, and the perspective pass
must resolve the exact texture objects placed in its state set. The late
`shadowSpaceMatrix0..2` values also belong to the view-dependent shadow state,
not to a cached drawable.

## Decision

- Publish a bounded value snapshot while `MWShadowTechnique` owns the
  authoritative per-view state: traversal number, the three late shadow-space
  matrices, exact `Texture2D` identities and units, cascade indices, texture
  sizes, and each shadow camera projection.
- Retain at most four publications. A repeated traversal number creates a new
  slot so sequential stereo cull visitors remain distinct. Producer and
  consumer lookup use exact projection and three-texture identity matches;
  ambiguous or incomplete state fails closed.
- Add a `NativeWorldFrameGraph` contract alongside the native resource backend.
  It owns render-target switching, neutral clears, producer publication, exact
  frame-texture registration, and restoration of the main surface. OSG never
  receives RSX offsets or native resource handles.
- Begin a cascade lazily on the first accepted `ShadowAlpha` draw in a named-bin
  callback. Publish it only when the whole extraction completed without a
  rejected or skipped leaf and submitted at least one caster draw. Otherwise
  discard the pass.
- Before a `WorldLit` draw, require all three exact sampler/texture bindings and
  matrices. Apply missing late matrices from the matching publication and ask
  the frame graph to ensure all three targets. A cascade without a completed
  producer becomes a registered white far-plane target.
- Enable frame-texture resolution and shadow sampling in the production world
  bridge. Keep the fixed three-target, 256-by-256 color-depth representation
  and existing finite shader corpus.
- Extend frame-lifecycle telemetry and the packaged RSX probe. Schema 12 renders
  and publishes three distinct maps through the production frame-graph API,
  resolves them as consumers, then proves three neutral fallbacks in a fresh
  frame.

## Consequences

The linked OpenMW shell now contains a bounded production route from
`MWShadowTechnique` through exact texture/matrix publication to the RSX shadow
producer and perspective consumer. The schema-12 RPCS3 probe passes the frame
graph, neutral fallback, distinct-depth, alpha-cutout, world, and UI checks with
zero guest failures.

This establishes the production contract and exact Cell link, not an observed
gameplay shadow from the complete shell. RPCS3 must still compile the changed
large SELF and then reaches its known loader boundary before OpenMW `main`;
physical-console execution, scenic shadow quality, performance, and stereo
gameplay remain separate gates.
