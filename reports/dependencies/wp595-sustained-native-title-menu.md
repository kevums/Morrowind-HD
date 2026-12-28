# WP-595 sustained native title/menu boundary

## Result

The diagnostic v1.04 runtime reaches and sustains the owned-GOTY title/menu
render workload in pinned RPCS3 0.0.42 with the static PPU interpreter. The
bounded run remained active for 208.289 seconds, preserved the emulator
configuration byte-for-byte, and produced `fatal_lines=0`.

This advances the port from renderer initialization to a sustained native
title/menu loop. It does not yet prove interactive menu navigation, a loaded
gameplay cell, physical-console behavior, or a distributable playable release.

## Runtime evidence

- Evidence: `reports/runtime/wp595-owned-goty-smoke-rpcs3-0042-interpreter-v27-low-memory-title-loop`
- EBOOT SHA-256: `d5dd4ff882ca5c9fc6325c33afb71865ebe8f02df1e3eb82de8f62de5bfd310c`
- Final diagnostic package SHA-256:
  `f80e1fc15ed6911a35c7268f28f30c6e6e0f59432149eb5be56e754bbb074d84`
- PPU decoder requested/honored: `Interpreter (static)`
- Native lifecycle marker observed: yes
- Elapsed time: 208.289 seconds
- Fatal lines: 0
- Configuration unchanged: yes

The TTY trace loads Morrowind, Tribunal, and Bloodmoon, completes Lua and UI
localization startup, begins `music/special/morrowind title.mp3`, and continues
per-frame render-state checks until the runner ends the bounded observation.
The runner intentionally terminates the emulator after the observation window,
so `exit_code=null` is expected and no guest shutdown counters are available in
this evidence directory.

## Resolved boundaries

1. Eager common-asset preloading exhausted Cell main RAM before the menu.
   PS3 now leaves those assets to existing on-demand loads.
2. The 32 MiB RSX host reservation was reduced to a 1 MiB command buffer in a
   2 MiB host mapping. Probe-only 4 MiB readback is allocated lazily.
3. OSG's GL-error report path called a null `glCheckFramebufferStatus` pointer
   when the extension object existed but FBO support did not. The optional
   entry point is now checked before use.
4. MyGUI produced transient OSG arrays until a strong-reference cache reached
   its 64-entry limit. The cache now observes lifetimes without retaining dead
   arrays and has fenced round-robin eviction as a hard bound.
5. A title-music allocation failure was caught, then threw again while building
   a dynamic error log. PSL1GHT now stops only that stream using fixed text.

All changes remain free-engine/tooling changes. The runtime mounts the user's
external GOTY data through the existing junction; no proprietary content is
copied into Git or the update package.
