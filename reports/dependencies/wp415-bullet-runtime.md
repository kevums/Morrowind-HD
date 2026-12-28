# WP-415 pinned Cell Bullet collision-runtime certificate

Status: host and PPU/RPCS3 double-precision collision contracts passed;
OpenMW Bullet discovery and precision checks passed; engine physics and
hardware performance gates remain open

## Pinned input and license

| Input | Bytes | Identity |
|---|---:|---|
| Bullet 3.17 archive | 131,995,187 | SHA-256 `baa642c906576d4d98d041d0acb80d85dd6eff6e3c16a009b1abf1ccd2bc0a61`; SHA-512 `a5105bf5f1dd365a64a350755c7d2c97942f74897a18dcdb3651e6732fd55cc1030a096f5808cf50575281f05e3ac09aa50a48d271a47b94cd61f5167a72b7cc` |
| Bullet `LICENSE.txt` | 1,022 | SHA-256 `885cd516a8420acb7c3e0b1a7119913b686495001ae564e3229740460e8cff59` |
| PS3 `<memory.h>` compatibility header | 157 | SHA-256 `1063f67415e59b763d8104df469f5bc3a2b65acf6c9d6a683edaf716a043f97f` |
| OpenMW Cell discovery overlay | 3,610 | SHA-256 `d273625e07dc96a1a1a57a18533f2deff8ee3638aabef317cfeb7ee7fc953d9f` |
| Contract implementation | 16,598 | SHA-256 `fe33e1fcf47d2b6939e7451cff69940acd769fae8abd31dd5333f7dba726ffc3` |
| Contract header | 894 | SHA-256 `fd9270fd3d49e2c5280d228a65d24bd7c4af032feebd2276231518e867dc9d3c` |

The archive URL and SHA-512 are the exact Bullet 3.17 fallback identity pinned
by OpenMW commit `f4bec41444214a7903bebd178389ca22ca13f646`. Bullet's selected source is
under the zlib license; Extras and examples can carry other terms, but neither
is built or linked by this profile. The notice must remain with distributed
source.

## Build policy

Only `BulletCollision` and `LinearMath` are built and later offered to OpenMW.
Both host and PPU builds are static and define `BT_USE_DOUBLE_PRECISION` and
`BT_THREADSAFE=1`. OpenMP, TBB, Bullet 3, pybullet, demos, examples, unit
tests, networking helpers, graphical benchmarks, EGL, and install targets are
disabled.

The PPU build uses `-O2`, Cell hard-float flags, function/data sections, and
C++20. Bullet 3.17's CMake appends `-std=c++11` when thread safety is enabled;
the accepted profile appends `-std=gnu++20` later to restore the project's
validated C++ runtime. The dependency source remains unmodified. A target
compatibility `<memory.h>` forwards to newlib's standard `<string.h>`.

The contract links the accepted WP-395 pthread archive and libstdc++ gthread
supplement. The isolated linked output is constrained to less than 512 KiB
BSS and less than 1.5 MiB total text+data+BSS.

## Collision and concurrency contract

The scene contains a quantized-BVH triangle-mesh floor, a unit-half-extent
box, and a Z-axis capsule. It exercises the same collision categories OpenMW
uses for terrain/static geometry, actors, projectiles, line of sight, and
movement traces.

| Check | Host | Cell PPU in RPCS3 |
|---|---:|---:|
| Bullet version | 317 | 317 |
| `sizeof(btScalar)` | 8 | 8 |
| Thread-safe compile mode | pass | pass |
| Shape/AABB contract | pass | pass |
| Box ray fraction Q6 | 300,000 | 300,000 |
| Capsule ray fraction Q6 | 300,000 | 300,000 |
| Triangle-mesh floor ray fraction Q6 | 500,000 | 500,000 |
| Sphere/box contact distance Q6 | -500,000 | -500,000 |
| Swept-sphere/box fraction Q6 | 312,500 | 312,500 |
| Workers created / joined | 4 / 4 | 4 / 4 |
| Concurrent query iterations | 256 / 256 | 256 / 256 |
| API errors | 0 | 0 |
| Semantic hash | `e0243f1ad22b6c7e` | `e0243f1ad22b6c7e` |

Each worker constructs an independent collision world and performs 64 complete
query sets. This validates concurrent library use and the target C++ thread
substrate without claiming that an unlocked shared collision world is safe;
OpenMW supplies its own locking policy around shared-world access.

## Observed build artifacts

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| Host `libBulletCollision.a` | 2,448,518 | `a0d608793e8791acff81214e7a8294807f89d4ef37891f39f619e70f38f56ae4` |
| Host `libLinearMath.a` | 300,928 | `76be934da92a793ad601af067e57d4d265c5c24576e9ea9087119050dc097bc6` |
| Host contract | 682,264 | `c066645dca73da80071ed189e522ae6ff427c447c5912539ddb99e3c504b5061` |
| PPU `libBulletCollision.a` | 2,685,272 | `4d2db3e25fb5c3e127287327e07329c548b01c48bd59924b5614b696b77bcabb` |
| PPU `libLinearMath.a` | 324,582 | `91032fe7f1dec4296e39e14ee652c02e6c526764b8372eddae1d2f0f8d740199` |
| Unstripped PPU contract ELF | 2,999,528 | `51f4afb31d7bcedd39c8cb3d525e9f8b8554ff64698120c736a7ef1d0a5830f8` |
| Packaged linked ELF | 792,880 | `f3d810b6939b6ce6d6a57a764856874bfb06b3de17af304bbc2b989a5e43ec4a` |
| EBOOT | 345,120 | `af2ea5a7187a680181f8ac9ae4ff5bc2ef6542e6566dae3411a222acae6a147e` |

`ppu-size` reports 702,731 text, 22,732 data, and 268,008 BSS bytes,
993,471 total. Archive and binary hashes are observations from the accepted
build, not path-independent reproducibility promises. The full static archives
include many members absent from this contract; final OpenMW link-map numbers
will supersede this isolated footprint.

## RPCS3 evidence

RPCS3 0.0.42-19745-2dc6cf01 completed the exact final EBOOT before the
120-second timeout and reported zero guest failures. Evidence is retained in
the ignored `reports/runtime/wp415-rpcs3-20260814-183759` directory.

| Evidence | Bytes | SHA-256 |
|---|---:|---|
| `TTY.log` | 367 | `f11ba6b3bb09f9ddb4ae5a0a653c6b493acf9573ad5da36074cf36cbffba3c99` |
| `RPCS3.log` | 316,645 | `3bc96b8cf8df150a68080c5a766f7e5844f5e686631089e6e33e3ba8162976fa` |
| `result.txt` | 344 | `1945b912bcf5333b0f2536fbeac4e6b1fa362e1d943ae417f982708460e73a19` |
| Guest result | 334 | `bd6b9e7f62ee1b4686142642d15243582df9382f133b9aaee97d192f739333f3` |

The log records all four contract worker exits before the success result. It
also retains unrelated PSL1GHT/newlib startup and post-success `CELL_ENOENT`,
`CELL_EBADF`, `CELL_EINVAL`, and `CELL_ESRCH` noise.

## OpenMW configure boundary

The WP-415 configure-only overlay is restricted to the existing native-RSX
Cell audit. It requires explicit Bullet include, collision-library, and
linear-math paths, identifies them as 3.17-float64, and leaves desktop
discovery unchanged. OpenMW's own `CheckBulletPrecision.cmake` try-compile
passes and reports `Bullet uses double precision`.

With ICU, all five FFmpeg components, and Bullet accepted, the real configure
now stops at OpenSceneGraph 3.6.5. Missing components are OpenThreads plus
osgAnimation, osgDB, osgGA, osgFX, osgParticle, osgText, osgUtil, osgShadow,
osgSim, osgViewer, and core osg. This is the WP-420 direction.

## Regression and remaining gates

- The pinned-source host and PPU Bullet workflow passes.
- The exact final EBOOT passes RPCS3 with host-identical semantics.
- 14/14 host Release tests pass.
- 14/14 host ASan/UBSan tests pass.
- Established Cell C++20, Move, and pre-game targets rebuild successfully.

Reproduce the dependency build with `scripts/test-bullet-wp415.sh`, package
with `scripts/package-bullet-probe.sh`, and collect emulator evidence with
`scripts/run-probe-rpcs3.ps1 -ProbeKind bullet`.

No physical PS3 check is required for this dependency correctness gate. Not
claimed: full OpenMW physics integration, exhaustive NIF collision content,
actor movement correctness, terrain streaming, shared-world contention,
physical-console timing, final linked-game footprint, 720p/60, 1080p/30, or
frame-packed 3D performance.
