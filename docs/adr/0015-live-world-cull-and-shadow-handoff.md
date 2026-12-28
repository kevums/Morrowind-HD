# ADR 0015: Live world cull and explicit shadow handoff

- Status: accepted for the WP-130 live-world route
- Date: 2026-08-13
- Work package: WP-130F

## Context

The OSG bridge, finite shader mapper, and bounded resource sink had previously
been verified independently. A live Census Office cull was needed to establish
whether their contracts matched the actual OpenMW `RenderingManager` scene
root and to size the first native interior workload.

The pinned desktop configuration enables three cascaded shadow maps. OpenMW
reserves global texture units from the top of its 32-unit desktop range, so a
world draw has diffuse unit 0 and shadow units 29 through 31. Rejecting every
unit above zero prevented all live leaves from reaching the finite shader and
resource stages. Silently discarding those units would instead allow an
incomplete packet to look submission-ready.

## Decision

Install `OpenMWPS3WorldBin` on the named `Scene Root` in the OpenMW source
overlay immediately after the node is created. Preserve `USE_RENDERBIN_DETAILS`
semantics so explicitly routed child bins keep their own routes. The named-bin
callback resolves a complete cull synchronously while OSG state and leaves are
valid.

Record active texture-unit occupancy as a 64-bit mask in every resolved draw.
Unit 0 remains the immutable diffuse image handled by the bounded residency
sink. Other occupied units are not treated as malformed OSG state; after the
geometry and diffuse texture become resident, the native sink records
`UnsupportedAuxiliaryTextures` and skips submission. This keeps the current
boundary honest until a frame-owned render-target registry can translate the
three OSG shadow textures into native RSX handles.

The live-capture backend is observational. A nonfatal native lowering refusal
is counted but does not abort later leaves. Backend allocation/submission
failures retain their fatal semantics in the production sink.

For the cache-only Linux preload probe, build against the exact OpenMW OSG fork
and reject generated headers that define `OSG_USE_FLOAT_MATRIX`. The official
OpenMW runtime uses double matrices; float-matrix headers shift relevant
private `osg::State` fields by 64 bytes without changing the library SONAME.
The production overlay uses the target OpenMW build's own configured headers.

## Consequences

- A genuine live Census Office cull resolves and finite-maps all 721 world
  leaves without rejection or abort.
- The measured bounded working set is 284 geometry residents (1,143,302 bytes)
  and 100 decoded diffuse residents (5,820,416 bytes).
- All live mapped draws expose the same texture mask, `0xe0000001`, making the
  three cascaded shadow targets the explicit next submission gate.
- No incomplete packet is reported as submitted: native packet and triangle
  counts remain zero until auxiliary render targets are registered.
- A nested bin with its own callback stays outside the native path; its leaves
  are not traversed or counted and the bin is reported for later classification.
- The preload probe can exercise the application seam without modifying or
  redistributing the official OpenMW binary or user-owned game data.

## Revisit trigger

Introduce a bounded, frame-owned render-target registry when the native shadow
pass allocates its depth targets. Replace the auxiliary-texture rejection with
three explicit shadow handles only after their lifetime, cascade ordering,
matrices, comparison direction, and depth-bias convention are represented in
`NativeDrawPacket`. Classify the remaining foreign-callback bin before routing
it through native command emission.
