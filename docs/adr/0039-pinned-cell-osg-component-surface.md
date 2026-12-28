# ADR 0039: Pinned Cell OSG component surface

- Status: accepted
- Date: 2026-08-14
- Work package: WP-425

## Context

WP-420 established the minimal native-RSX OSG front end using static
`OpenThreads`, `osg`, and `osgUtil`. OpenMW commit
`f4bec41444214a7903bebd178389ca22ca13f646` additionally requires
`osgAnimation`, `osgDB`, `osgGA`, `osgFX`, `osgParticle`, `osgText`,
`osgShadow`, `osgSim`, and `osgViewer`. Those nodekits introduce filesystem,
dynamic-library, event, text, effect, particle, shadow, and viewer code that
had not crossed the Cell compiler or executed on the target ABI.

The port must retain OSG as a scene/update/cull front end while native RSX
remains the only render device. Merely producing archives is insufficient:
the libraries must link together under Cell's static runtime, exercise genuine
component objects, and make no calls into an OpenGL implementation.

## Decision

Keep the exact OpenSceneGraph 3.6.5 commit
`a827840baf0786d72e11ac16d5338a4ee25779db` and the accepted WP-420 overlay.
Apply the separate, additive WP-425 Cell overlay. It disables `dlopen`-style
loading on PSL1GHT, supplies a bounded `PATH_MAX`, and maps `stat64` to the
available `stat` ABI. Desktop behavior remains guarded and unchanged.

Build twelve static libraries for host and Cell: `OpenThreads`, `osg`,
`osgUtil`, and all nine additional OpenMW nodekits. Continue to disable OSG
plugins in this work package; plugin selection, static registration, and
VFS-backed asset loading are the next dependency boundary.

The component contract constructs and checks real objects from every nodekit:
an animation bone and transform, osgDB path/extension handling and the
static-only loader policy, a key event queue, an FX scribe, particle update,
UTF-8 text conversion, shadow masks, a simulation multiswitch, and a viewer
with camera/event/scene state. Its finite link shim routes any accidental GL
entry through the WP-420 counter, and the accepted result must remain zero GL
calls. Host and Cell results must share semantic hash `8bb55f1a43c754ee`.

## Consequences

The clean pinned workflow builds all twelve host and Cell archives. The Cell
contract reports 4,928,927 text, 354,760 data, and 280,408 BSS bytes:
5,564,095 bytes total before SELF compression. It stays below the WP-425
512 KiB BSS and 6 MiB total gates.

Four isolated RPCS3 launches of the final EBOOT complete with zero guest
failures, zero GL calls, and the exact host semantic hash. A fresh real OpenMW
Cell configure finds OSG 3.6.5 and every required nodekit, then stops at the
next exact boundary: nine static osgDB plugins.

This closes the complete OpenMW OSG library discovery and component-level Cell
ABI gate. It does not close plugin registration, archive/VFS asset loading,
MyGUI, the complete OpenMW link, final memory, or any frame-time target.

No physical PS3 run is required for this dependency-semantic gate. Hardware
remains necessary for final memory, scheduling, native RSX frame time, Move
tracking, and frame-packed 3D validation.

## Revisit trigger

Re-run WP-425 if OSG, the WP-420 or WP-425 overlay, compiler,
pthread/gthread runtime, GL shim, component set, or semantic contract changes.
Reopen the decision if a required static plugin cannot preserve the native-RSX
boundary or if physical hardware later disagrees with the accepted semantics.
