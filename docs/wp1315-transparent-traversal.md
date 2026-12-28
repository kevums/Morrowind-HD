# WP1315: transparent-bin traversal and world alpha state

The closed WP1314 town trace rejects `TransparentDepthBinCallback` before the
native extractor can see any of its leaves. The engine callback already has a
PS3 branch that performs one ordinary bin traversal, but the extractor accepts
only its own callback pointer. Whole-bin rejection hides both supported and
unsupported transparent geometry from the leaf-level evidence.

`OsgSingleTraversalCallback.hpp` defines an explicit callback whose final draw
method performs exactly one ordinary bin walk. The PS3 engine's transparent
callback derives from it; the desktop callback implementation is unchanged.
The extractor traverses this type in normal OSG leaf/child-bin order, preserving
the state stack and continuation leaf. Unknown callbacks remain rejected.
The `DepthClearCallback` used for first-person hands/weapons does not satisfy
this contract and still needs a separate native depth implementation.

Inside the admitted bin, ordinary world materials may use SRC_ALPHA /
ONE_MINUS_SRC_ALPHA for both RGB and alpha, with the additive blend equation
and depth testing. Their source depth-write flag is preserved. Missing blend
state, mismatched factors, other equations and disabled depth testing reject.
Terrain and sky retain their existing distinct contracts. Program mapping,
texture/geometry validation and alpha-test restrictions still apply. This is
not yet acceptance of every particle, additive effect or transparent material.

The world RSX submission path also now writes its blend enable and factors for
each ordinary draw. Previously it did not read `packet.blendMode`, leaving the
state inherited from a preceding sky, terrain or UI draw. The existing world
vertex shader carries material/vertex alpha and the fragment shader multiplies
it by diffuse texture alpha. The candidate explicitly accepts disabled or
standard alpha blending for WorldLit and resets the state for opaque draws.
Its effect on real pixels, including simple water, needs the candidate runtime.

Host log `artifacts/wp1315-transparent-contract-host-v1.log` passes the existing
29 terrain cases and bridge regression suite, including new nested-bin order,
single visitation, unknown-callback rejection, state restoration, standard
alpha packets and five invalid alpha/depth states. The original WP1314 bridge
correctly fails the new traversal test. Compiling the patched engine header
with and without `__PSL1GHT__` verifies the PS3 contract and unchanged desktop
base class. The first preliminary host attempt failed on test-only const
StateSet access; the corrected preliminary V2 and comprehensive run pass.

Build entry: `scripts/build-openmw-transparent-traversal-wp1315.sh`, followed
by `scripts/finalize-transparent-traversal-wp1315.sh <completed-raw-sha>`.
They layer the transparent engine patch over the cumulative WP1314 producer,
preserving live resource sharing, SDL reconnect IDs and all terrain changes.
Both transparent source files restore on exit. Their restoration hashes are
checked in addition to the WP1314 finalizer's 15 original inputs. OpenMW
compilation objects/archives advance; old relink controls must not be bypassed.

The V1 build and an independent old-executable street test failed when Windows
ran out of commit memory. The build ended at step 164/285; no completed WP1315
executable was produced. WSL restarted and cleared temporary backups. Recovery
reversed all 16 cumulative source patches in a preserved scratch tree, recovered
the exact original Ninja-record prefixes, and reproduced the two original OSG
objects. Reinstating recorded archive timestamp fields reproduced both original
archive hashes. All 17 pinned inputs pass. Three parked diagnostic files match
the existing wp1183-current snapshot and a fresh application of its two overlays;
their pre-interruption hashes were not recorded. Full evidence is in
reports/renderer/wp1315-interrupted-build-recovery.json.

The seven cumulative producers now store recovery backups in a durable user
cache instead of /tmp and retain failed restorations. Normal successful cleanup
still removes these per-build backups. Build and emulator runs are now serial.
V2 completed all 277 build steps with OPENMW_PS3_BUILD_JOBS=1; host log
artifacts/wp1315-transparent-traversal-build-v2.log. Finalizer 76335 also passed:
all 17 protected inputs restored, zero savres branches, five import checks and
585 imports. Its output root is
artifacts/diagnostics/wp1315-transparent-traversal-nativepack-v2. Raw ELF SHA:
0bf6f80ce6da2f49a98baa827092e362377541eb19329e5a78080db8f91471a8;
linked ELF fce77cd664de3099edb985a66cceb83d01447c7d90e273c44b49efac06bb0bc6;
EBOOT 167c3a37d6aee1bbddf2383c8726f9c6e3b6d9b3eb19e385e2c0d804d7813766
(18,549,248 bytes). Stage wp1315-nearby-town-rpcs3-v1 passed 409 payload and six
owner-file hashes. Runtime exec 75773 completed in 320.645 seconds, exit zero;
CLOSED evidence reports/runtime/wp1315-nearby-town-rpcs3-0001. All seven common
checks and seven of eight render checks pass. The admitted transparent bin is
empty in all sixteen main samples, so the leaves/submissions gate fails. Frame
color and depth hashes match WP1314 exactly, with 82 final residents and the
same 135-158 draws. Rejections drop from three to the two known other routes,
with no new rejections or lowering skips. This does not validate the alpha path.
All 409 payload/six owner hashes and the new outer configuration-restoration
gate pass after shutdown. No candidate acceptance or hardware package yet.

The runtime comparer `tools/compare_transparent_town_wp1315.py` checks CLOSED
evidence against WP1314: identical camera/fog, initial references and shared
activation order; one admitted bin per main pass with leaves and submissions;
retained terrain/water/sky and original opaque draw floor; no lowering skips;
only the two known remaining extractor rejections; and the eighth-frame capture.
The unchanged WP1314 run correctly fails the three new traversal/rejection
gates in `artifacts/wp1315-unchanged-town-negative-control-v2.json`. Any new
material or particle rejection must be diagnosed, not hidden by relaxing gates.

The serial street-control retry completed in 316.251 seconds and the candidate
in 317.047 seconds. Both are CLOSED under reports/runtime/wp1315-street-*-rpcs3-*
(control 0002, candidate 0001). The view is outside the tutorial trigger; nearby
building, doors and actors are visible. Both runs use the same fixture bytes,
initial references, shared activation prefix, camera/fog and loading policy.
The separate street comparer preserves the original town gates. Its unchanged
control fails the three new-path checks as expected.

In the candidate, eleven main samples submit four transparent draws each, with
five and later six leaves in the admitted bin. All eight common checks and
seven of eight rendering checks pass. The remaining gate FAILS because the bin
also contains an unsupported ParticleSystem with textures/tx_firealpha01.dds.
The native extractor's osg::Geometry requirement rejects it. Later there is
another unsupported drawable and the original MissingTexCoords rejection; the
bounded detailed trace does not establish their identities. No failures were
removed from the acceptance criteria. See wp1315-transparent-street-comparison.json
and wp1315-transparent-street-assessment.json under reports/renderer.

The lantern area changes in the image, but actors also advance their AI and
animation; whole-image changes are not solely alpha effects. Final residency
falls from 108 to 91 between the matched street runs. This is unresolved and
must be investigated before acceptance. No physical frame-rate claim follows
from these interpreter captures. All 409 stage payloads, six owner files and
configuration/input hashes pass after both runs. All owned sessions are terminal.

The next implementation needs native particle geometry and source blend/depth
state, with OSG billboard scaling, rotation, UV tiles, current color/alpha and
ordering preserved. The ordinary OSG draw also updates protected _last_frame
and _dirty_dt for culling/update bookkeeping; directly reading particles without
replacing these effects is insufficient. NifOsg supplies an overall normal of
(0.3,0.3,0.3). First-person depth and missing-UV geometry remain separate gaps.
No particle implementation or candidate acceptance has been completed here.

For narrower alpha isolation, an optional original Raw Glass fixture is prepared
but not run. The stager's -IncludeRawGlass switch selects
tests/fixtures/wp1315-seyda-neen-alpha.txt on a fresh stage. Its ingredient ID,
archived mesh identity and standard alpha flags are recorded in
reports/renderer/wp1315-alpha-fixture-asset-selection.json. No game data is added.

A read-only ELF symbol census records WP1314's 39,584,648
text bytes in `reports/renderer/wp1315-prior-text-footprint.json`. Resolving
PPU function descriptors and merging code intervals finds 61,236 bytes in
functions whose names contain "diagnostic", and 97,720 bytes in named native
world backend methods. Name matching does not isolate inline diagnostics or
prove removability; this does not justify assuming legacy renderer diagnostics
dominate executable memory. The 43 MB intermediate symbol dump was hashed,
summarized and removed; the original ELF remains intact.

WP1312 v2.37 remains the hardware test package. Physical reconnect recovery,
complete nearby rendering, Move/stereo performance and the full product scope
remain unverified.
