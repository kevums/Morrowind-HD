# WP-420 pinned Cell OSG/OpenThreads front-end certificate

Status: host and PPU/RPCS3 minimal OSG front-end contracts passed; the full
OpenMW OSG component, engine-link, and hardware-performance gates remain open

## Pinned inputs and licenses

| Input | Bytes | Identity |
|---|---:|---|
| OpenSceneGraph 3.6.5 commit `a827840baf0786d72e11ac16d5338a4ee25779db` | 5,783,343 | SHA-256 `8f6897a3831464981796269c5536fe64ffb55842c4a159e1b441738e432b8994`; SHA-512 `a68a71bc1f549566c5bf675cd16541542e25feb2185539be2f040ad47ad504673f8c5d9ea53b63c30155f7703059a26b1b7669df4551ffd9ada3f859c24053d4` |
| OSG `LICENSE.txt` | 29,956 | SHA-256 `71a26c322ba253aea9c6d6982291ea86ddf3bf317bfe3eca0fdf49a9ebc8eb56` |
| Khronos `glcorearb.h` at OpenGL-Registry `e8f7cd0e35ac8d6f5667a021ff83d04b1fec41ef` | 434,366 | SHA-256 `65fae555a8b3b5709099837001e0c14228b3e45651e2d0fa2ad22649833921e1` |
| Khronos `khrplatform.h` at EGL-Registry `3d7796b3721d93976b6bfe536aa97bbc4bce8667` | 11,131 | SHA-256 `7b1e01aaa7ad8f6fc34b5c7bdf79ebf5189bb09e2c4d2e79fc5d350623d11e83` |
| Cell OSG overlay | 12,510 | SHA-256 `66936d9e9eef09d03c19b283df86a2f3723e48a9e7fff71fd5fd36649d7317e4` |

OpenMW requires OSG 3.6.5; the archive is pinned to the exact upstream tag
commit rather than a moving branch. OSG and OpenThreads are distributed under
OSGPL 1.0, based on LGPL 2.1 with the wxWindows exception. The two official
Khronos headers carry SPDX MIT notices. Source and notices must accompany any
distribution as required by those licenses.

The Khronos headers provide only GL types and prototypes. The build supplies
an empty archive as a compile-time marker; neither OpenGL implementation nor a
dynamic GL loader is present in the resulting executable.

## Build and compatibility policy

Only static `OpenThreads`, `osg`, and `osgUtil` are built. The profile uses
GLCORE headers with `OSG_WINDOWING_SYSTEM=None`; plugins, applications,
examples, documentation, packages, and deprecated serializers are disabled.
Native RSX remains the only render device.

The Cell-only overlay selects pthread OpenThreads and GCC atomic builtins,
forces `sched_yield`, preserves C linkage for PSL1GHT pthread declarations,
handles structured `pthread_t` values without scalar casts or comparisons,
and returns null from OSG's runtime GL lookup. Process-wide OSG registries are
left lazy on PS3. Diagnostic-only `iostream` use in the pthread and notify
paths is replaced on PS3 so libstdc++ standard streams are not initialized
before `main`. Desktop behavior remains guarded and unchanged.

The linked contract reuses the accepted WP-395 pthread archive and gthread
supplement. Function/data sections and link garbage collection bound the
isolated executable; full archive sizes are not final-game footprint claims.

## Scene, culling, ordering, and thread contract

The contract uses genuine OSG 3.6.5 types and code. It creates a transformed
scene graph, computes exact quantized bounds, performs cull-stack visibility
tests, and verifies RenderBin traversal order across a negative bin, a
StateGraph leaf, and a positive bin.

| Check | Host | Cell PPU in RPCS3 |
|---|---:|---:|
| OSG version 3.6.5 | pass | pass |
| Scene graph | pass | pass |
| Bounds Q3 | `1000,1000,-6000` to `3000,5000,-4000` | same |
| Visible / culled boxes | 1 / 1 | 1 / 1 |
| Ordered leaves | 3 | 3 |
| Workers started / joined | 3 / 3 | 3 / 3 |
| Unique thread IDs | 3 | 3 |
| Mutex/condition, barrier, atomic | pass | pass |
| GL shim calls | 0 | 0 |
| API errors | 0 | 0 |
| Semantic hash | `2f95093b69e2ce68` | `2f95093b69e2ce68` |

The GL shim deliberately supplies only the finite legacy entry points needed
to link this front-end contract. Any call increments a counter and would fail
the native-RSX boundary; the accepted host and Cell executions make zero.

## Observed build artifacts

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| Host `libOpenThreads.a` | 76,480 | `2e555e16ca758859483f29b9118438629bd894c677fcdfa2d97cced0e69e3937` |
| Host `libosg.a` | 11,557,504 | `83baf56e192d59024c7730d6597703f74af51a0fd57bb1476d064598e19c949f` |
| Host `libosgUtil.a` | 5,540,120 | `15efd8ce716a5fed4d4476597dee100f8ce0f111d2309199051b3abd72b6fa0b` |
| Host contract | 2,956,896 | `a3ad01954504c400bedbe2008d64dbb28c60da86a0fb9f06e65cb6730f8d7176` |
| PPU `libOpenThreads.a` | 82,344 | `d7870ae221b5907cf658cc47e88836dd76e89c0b8c0e682478f5b01d193211e6` |
| PPU `libosg.a` | 12,968,486 | `905a995a179e728cb6a09caedc19f1cb2cf9d2ec66b657af2dc9e5372559d10a` |
| PPU `libosgUtil.a` | 6,119,554 | `7ab2fdef0e4dc34fbe44206382d78e5af18f0e78409c6d36985c817536170cca` |
| Unstripped PPU contract ELF | 12,276,392 | `689e6d6c98ab95b20d0bedc51a37c3b623e27d6c0bb8315d5a660134728d8ea9` |
| Packaged linked ELF | 2,629,144 | `b311dcf2aada99fa8ebebdcc36c9f681998f545d70ff6881b1e3d08ee5a3eb87` |
| EBOOT | 910,752 | `7cda5ed2377e3459f6df510265508c756672556e13c09e9fdfb213a2fdfb7350` |

`ppu-size` reports 2,346,527 text, 108,952 data, and 280,088 BSS bytes,
2,735,567 total. Archive and binary hashes are observations from the accepted
build, not path-independent reproducibility promises. A full OpenMW link map
will supersede this isolated footprint.

## RPCS3 evidence and repeatability

RPCS3 0.0.42-19745-2dc6cf01 completed the exact final EBOOT four successive
times. The accepted evidence is the final 30-second isolated run under ignored
directory `reports/runtime/wp420-rpcs3-20260814-201652`.

| Evidence | Bytes | SHA-256 |
|---|---:|---|
| `TTY.log` | 356 | `7a36c72820c2f6284ead90b49650aa4614e6606a951dd3066b03bb3bb6a6f00d` |
| `RPCS3.log` | 316,635 | `c85dc5825729d6bd0ce953e7569e67a9655b0582a0188b1d2abc0e6838489382` |
| `result.txt` | 340 | `dcbbef1bcb7474c179ce3ead730c4f7da4be5884fe37ed504791b6e3988ce591` |
| Guest result | 326 | `5f6775f725de5fa62b16cc0ee370aa960f731808043f08aa99756c03f2fbda0f` |

One cold-cache run of the same final EBOOT reached `condition_done`, recorded
all three guest thread exits, then timed out in one emulator-side
`pthread_join`. No rebuild was performed before the four passing runs. The
outlier is retained under `reports/runtime/wp420-rpcs3-20260814-201314`; it is
not treated as a semantic failure or as evidence about physical PS3 timing.

## Remaining gates

The complete repository host suite passes 15/15 in Release and 15/15 with
ASan/UBSan, including the new OSG contract.

WP-420 validates the minimal front-end slice, not the complete OSG surface
required by OpenMW. The next dependency step must cross-build and audit
`osgAnimation`, `osgDB`, `osgGA`, `osgFX`, `osgParticle`, `osgText`,
`osgShadow`, `osgSim`, and `osgViewer`, then continue the real Cell configure.
Plugin/VFS loading, MyGUI, complete engine linking, final memory, and frame
time remain open.

Reproduce with `scripts/test-osg-wp420.sh`, package with
`scripts/package-osg-probe.sh`, and collect emulator evidence with
`scripts/run-probe-rpcs3.ps1 -ProbeKind osg`.

No physical PS3 check is required for this dependency correctness gate. Not
claimed: complete OpenMW OSG integration, plugin or asset loading, MyGUI,
physical-console scheduling, final linked-game footprint, 720p/60, 1080p/30,
or frame-packed 3D performance.
