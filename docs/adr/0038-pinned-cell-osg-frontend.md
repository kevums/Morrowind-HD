# ADR 0038: Pinned Cell OSG front-end and OpenThreads runtime

- Status: accepted
- Date: 2026-08-14
- Work package: WP-420

## Context

After the pinned Bullet runtime passed, the real OpenMW Cell configure stopped
at OpenSceneGraph 3.6.5 and OpenThreads. The renderer architecture already
assigns presentation and drawing to native RSX while retaining OSG for scene
construction, update traversal, culling, state resolution, and RenderBin
ordering. A Cell OSG port must therefore compile the GL-facing types without
creating a second OpenGL renderer or dynamic GL loader.

OpenMW commit `f4bec41444214a7903bebd178389ca22ca13f646` requires
OSG 3.6.5. The exact upstream tag commit is
`a827840baf0786d72e11ac16d5338a4ee25779db`. OSG's pthread backend also
assumes scalar `pthread_t`, C++ linkage for pthread declarations, and eager
process-wide singleton construction, none of which is safe as-is with the
accepted PSL1GHT/newlib runtime.

## Decision

Pin the exact OSG commit and build static `OpenThreads`, `osg`, and `osgUtil`
with the GLCORE profile and no windowing system, plugins, applications,
examples, documentation, packages, or deprecated serializers. Pin
`glcorearb.h` and `khrplatform.h` by exact official Khronos registry commits
and hashes. The headers provide types and prototypes only; an empty archive
marks the compile-time front-end dependency and no OpenGL implementation is
linked.

Apply a Cell-only OSG overlay that:

- selects pthread OpenThreads and GCC atomic builtins;
- uses a C-linkage pthread wrapper and structured-handle-safe equality and ID
  conversion;
- avoids unsupported dynamic GL symbol loading;
- leaves singleton access lazy instead of running fragile registries before
  `main`; and
- avoids pulling global C++ standard streams solely for diagnostics in the
  pthread and notification paths.

Reuse the validated WP-395 pthread archive and libstdc++ gthread supplement.
Keep the OSG front end distinct from the native RSX render device: the
contract must make zero calls through its finite GL shim.

The contract constructs a real OSG graph, computes transformed bounds, tests
visible and rejected cull boxes, and reproduces negative-bin, StateGraph, and
positive-bin ordering. Three OpenThreads workers must start, synchronize with
a barrier, exercise mutex/condition/atomic behavior, expose three unique
thread IDs, and join. Host and Cell results must share semantic hash
`2f95093b69e2ce68`.

## Consequences

The clean pinned host workflow and exact packaged Cell EBOOT pass. The Cell
contract reports 2,346,527 text, 108,952 data, and 280,088 BSS bytes:
2,735,567 bytes total before SELF compression. All scene, bounds, culling,
ordering, thread, and front-end-isolation checks pass with zero API errors and
zero GL calls.

One cold RPCS3 launch reached the condition-complete marker, showed all three
guest workers exit, then stalled in one emulator-side `pthread_join`. The
unchanged EBOOT passed the next four isolated launches, including three
consecutive 30-second repeatability runs. This is retained as an emulator
scheduling outlier, not hidden and not treated as physical-hardware evidence.

This closes exact source/header provenance, the minimal OSG/OpenThreads Cell
ABI, core scene/cull/order semantics, bounded linked footprint, and the
native-RSX/no-OpenGL boundary. It does not yet provide all OpenMW-required OSG
libraries (`osgAnimation`, `osgDB`, `osgGA`, `osgFX`, `osgParticle`,
`osgText`, `osgShadow`, `osgSim`, and `osgViewer`), plugins and VFS-backed
asset loading, MyGUI, full engine linking, or performance certification.

No physical PS3 run is required for this dependency correctness gate.
Hardware remains necessary for final memory, thread scheduling, frame time,
Move tracking, and frame-packed 3D validation.

## Revisit trigger

Re-run WP-420 if OSG, Khronos headers, compiler, pthread/gthread runtime,
front-end overlay, GL shim, or semantic contract changes. Reopen the decision
if a required OSG component cannot preserve the native-RSX boundary, repeated
RPCS3 runs show the join outlier as a sustained failure, or physical hardware
disagrees with the accepted semantics.
