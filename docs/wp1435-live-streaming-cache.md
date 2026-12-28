# WP1435: preserve live resources during exterior streaming

The owner asked development to continue with RPCS3 closed. This iteration uses
source review, the already-closed WP1434 trace, sanitizer tests, and native PS3
build checks. No new emulator run is authorized for this iteration.

WP1434's trace showed hundreds of cached meshes/textures cleared when a single
scenery object retired. That forces surviving scenery to upload again and can
contribute to texture pop-in. Its faster cadence also repeatedly scanned and
sorted a memory-blocked set while the player was stationary.

WP1435 retains the WP1434 replacement policy and speed improvements, with three
additional changes:

- Release retired scene owners and mesh-template caches, then prune only native
  geometry without scene parents and images held only by the native cache.
  Preserve live handles, shader programs, and capture resources. Full scene
  teardown and the established one-time transition recovery still use full clear.
- Keep only the eight highest-priority candidates in a fixed array, in the same
  stable order as the former complete sort. Count all eligible references for
  diagnostics, while avoiding a temporary vector and sort allocation each update.
- Back off stationary, blocked or completed work to 500 ms. Movement of 64 units
  wakes work immediately. Successful streaming retains the 50 ms cadence and the
  existing object/time limits; admission limits and draw distances stay unchanged.

The exact candidate prune method is exercised against real host OpenSceneGraph
geometry parents and image reference counts. Tests cover shared orphan geometry,
two active parents, live textures, releasing the final owners, repeated cleanup,
resident-byte accounting, and lookup-cache invalidation. Queue tests compare with
stable sorting across 200 populations, including 10,000 candidates and tied
priorities. The preceding return-trip and heap-admission sanitizer tests also run.

Four retained native consumers are rebuilt: scene, resource sink, world bridge,
and rendering manager (which includes the changed bridge declaration). The other
56 selected game objects remain retained. The root checkout stays parked and is
restored after compilation. This build retains the accepted New Game/EPA fix and
does not add a process-parameter header.

End-to-end return streaming, swamp coverage, hardware speed, and 3D remain to be
tested. Host policy tests do not establish those gameplay results.

The native build and import/isolation audits passed with an exact retained
control link, four rebuilt consumers, 56 retained consumers and restored source
inputs. WP1435 is retained as the intermediate native identity
`f9b7877edfa1862c9d2e06b18eec287801f9f52286b99d026958a369b43ebd81`.
Final review found a completed-work movement-anchor edge case; WP1436 corrects
it and is the intended hardware delivery. WP1435 was not packaged or run.
