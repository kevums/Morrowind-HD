# WP-425 pinned Cell OSG component-surface certificate

Status: host and PPU/RPCS3 complete OpenMW OSG library contracts passed;
static plugins, asset loading, full-engine link, and hardware performance remain
open

## Pinned inputs and licenses

| Input | Bytes | Identity |
|---|---:|---|
| OpenSceneGraph 3.6.5 commit `a827840baf0786d72e11ac16d5338a4ee25779db` | 5,783,343 | SHA-256 `8f6897a3831464981796269c5536fe64ffb55842c4a159e1b441738e432b8994`; SHA-512 `a68a71bc1f549566c5bf675cd16541542e25feb2185539be2f040ad47ad504673f8c5d9ea53b63c30155f7703059a26b1b7669df4551ffd9ada3f859c24053d4` |
| OSG `LICENSE.txt` | 29,956 | SHA-256 `71a26c322ba253aea9c6d6982291ea86ddf3bf317bfe3eca0fdf49a9ebc8eb56` |
| Accepted WP-420 Cell overlay | 12,510 | SHA-256 `66936d9e9eef09d03c19b283df86a2f3723e48a9e7fff71fd5fd36649d7317e4` |
| Additive WP-425 Cell overlay | 2,682 | SHA-256 `3fbfd68309b5bd9b2d8428e34904f04c570a8282dcc2eaa8b53d022f0cf7f4ee` |

OSG and OpenThreads use OSGPL 1.0, based on LGPL 2.1 with the wxWindows
exception. The exact source and license provenance remain inherited from and
verified by WP-420. The two overlays are separate so the accepted WP-420
identity is unchanged.

## Build and Cell compatibility

The clean workflow builds static `OpenThreads`, `osg`, `osgUtil`,
`osgAnimation`, `osgDB`, `osgGA`, `osgFX`, `osgParticle`, `osgText`,
`osgShadow`, `osgSim`, and `osgViewer` for host and big-endian Cell PPU.
Plugins, applications, examples, documentation, packages, deprecated
serializers, a windowing system, dynamic GL lookup, and OpenGL rendering remain
disabled. Native RSX is still the only render-device policy.

The WP-425 overlay is Cell-only and adds three bounded compatibility changes:

- osgDB dynamic-library loading returns no handle or symbol because plugins
  will be linked and registered statically;
- `PATH_MAX` is defined as 1,024 where PSL1GHT does not provide it; and
- `stat64` uses the available `stat` ABI.

## Component semantic contract

| Check | Host | Cell PPU in RPCS3 |
|---|---:|---:|
| Animation bone/name/transform | pass | pass |
| osgDB path and extension handling | pass | pass |
| Static-only dynamic-loader policy | pass | pass |
| GA key press/release queue | 2 events | 2 events |
| FX scribe state | pass | pass |
| Particle update position Q3 | `3000,1000,3250` | same |
| UTF-8 text | 6 codepoints / 8 bytes | same |
| Shadow masks | pass | pass |
| Simulation multiswitch | pass | pass |
| Viewer camera/event/scene state | pass | pass |
| GL shim calls | 0 | 0 |
| API errors | 0 | 0 |
| Semantic hash | `8bb55f1a43c754ee` | `8bb55f1a43c754ee` |

The finite GL link shim exists only to make accidental component-side GL calls
observable through the WP-420 counter. It is not an OpenGL renderer. All
accepted executions report zero calls.

## Observed clean artifacts

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| Host component contract | 2,869,992 | `9f0bc862b8bd6aa93e66844fe6eb4adf00d48b4d9398a2282c9ae40e62596779` |
| Unstripped PPU component contract | 15,934,040 | `446195df108479c635d5931e19995167bc132b7addd6e5ef0ad6d7f60d32a89e` |
| Packaged linked ELF | 5,383,480 | `f1a60e7c2167c0d1440ac5c490bfe471f4f19fb891d280f61ec1e27cbd52fd03` |
| EBOOT (accepted current SELF pack) | 1,885,088 | `a954b194e24be40af7c4e9434021d9d5923a68ffe5e0fd020ab96c94ecede57e` |

`ppu-size` reports 4,928,927 text, 354,760 data, and 280,408 BSS bytes,
5,564,095 total. The accepted gates are BSS below 512 KiB and total below
6 MiB. Archive and binary hashes are observations from this build, not
path-independent reproducibility promises. In particular, PSL1GHT's SELF
packing uses randomized encryption: an independent pack of the unchanged
linked ELF produced EBOOT SHA-256
`cb39147f540eb6ed4467362a0716a5dc22e5d475176182d5ade99ce9c2998cfe`.
Both SELF identities passed four isolated RPCS3 runs. A full OpenMW link map
will supersede this isolated footprint.

## Real OpenMW configure boundary

A fresh cross-configure uses OpenMW commit
`f4bec41444214a7903bebd178389ca22ca13f646`, the accepted OpenMW dependency
overlays, and the exact WP-425 Cell prefix. It finds OSG 3.6.5, OpenThreads,
and every required component. It then fails only because these nine static
plugins are absent:

`osgdb_bmp`, `osgdb_dae`, `osgdb_dds`, `osgdb_freetype`, `osgdb_jpeg`,
`osgdb_osg`, `osgdb_png`, `osgdb_serializers_osg`, and `osgdb_tga`.

The accepted configure log is 6,782 bytes with SHA-256
`dd5b92a924c9bedd1e99d071e1a6c002b47a852c7fcfa2932bb58198dfcc5b33`.
This proves the component discovery gate, not plugin necessity for every legal
game-data set. WP-430 must reconcile upstream's configured list with the
asset inventory before the final plugin set is frozen.

## RPCS3 evidence and repeatability

RPCS3 0.0.42-19745-2dc6cf01 completed the current EBOOT four successive times
with a 90-second cap. Every pass reports `timed_out=false`,
`probe_completed=true`, `guest_failures=0`, zero GL calls, and semantic hash
`8bb55f1a43c754ee`. Passing ignored evidence directories are:

- `reports/runtime/wp425-repacked-rpcs3-run-1`
- `reports/runtime/wp425-repacked-rpcs3-run-2`
- `reports/runtime/wp425-repacked-rpcs3-run-3`
- `reports/runtime/wp425-repacked-rpcs3-run-4`

The preceding independently packed EBOOT also passed four successive runs
under `reports/runtime/wp425-final-rpcs3-run-1` through `-4`.

For the accepted fourth run, `TTY.log` is 321 bytes / SHA-256
`99c66a160a9ef35b8208b547c7d1f7b70f225713409b210ea5644c525d46f56d`,
`RPCS3.log` is 306,365 bytes /
`4a8f23160495042fd75727885c9e92e7cbbf7931601a4b52dfff363eb4b947f1`,
`result.txt` is 352 bytes /
`3ac5f65a690b3d48e365a50f7b2009830349549db26045a23ed86b2b5da4b1b7`,
and the 280-byte guest result is
`780c3c635c934af410a37c741c47785dfa063deb7c2faeec4107133907c9ca06`.

## Regression and remaining gates

The complete host suite passes 15/15 in Release and 15/15 with ASan/UBSan:
the fourteen ordinary repository tests plus this component contract.

Reproduce with `scripts/test-osg-components-wp425.sh`, prove the real OpenMW
boundary with `scripts/probe-openmw-osg-components-wp425.sh`, package with
`scripts/package-osg-components-probe.sh`, and collect emulator evidence with
`scripts/run-probe-rpcs3.ps1 -ProbeKind osgcomponents`.

No physical PS3 check is required for this dependency correctness gate. Not
claimed: static plugin registration, VFS or game-asset loading, MyGUI, full
OpenMW linking, physical-console timing, final linked-game footprint, 720p/60,
1080p/30, or frame-packed 3D performance.
