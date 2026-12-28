# WP1346: smaller initial collision pools with dynamic overflow

WP1345 measures a 7,208,960-byte kernel usage increase during physics
construction. The actual Bullet 3.17 host library uses a 1,568-byte manifold
element and 192-byte algorithm element in its double-precision build. Its two
default 4,096-entry pools allocate exactly 7,208,960 payload bytes. This makes
pool preallocation a concrete candidate, rather than a reason to remove
collision shapes or reduce nearby content.

`CollisionPoolPolicy.hpp` changes both initial capacities to 512. All other
construction defaults remain intact. Bullet's existing dispatcher flags and
dynamic allocation/free paths remain unchanged. This is an initial reserve,
not a collision limit. The expected logical pool reduction is 6,307,840 bytes;
kernel savings and game behavior require native verification.

## Real Bullet host evidence

The host uses the pinned BulletCollision and LinearMath libraries, with their
actual `BT_THREADSAFE=1` and `BT_USE_DOUBLE_PRECISION` definitions. The test
creates 1,024 spatially separated pairs using boxes, spheres, mixed pairs and
compound shapes. It compares all 2,560 contact records, contact positions,
normals and distances; 68 ray/sweep query results; and the re-contact records
after moving the pairs apart and back together. Results match the 4,096-entry
configuration exactly. The 512-entry configuration has 512 actual manifolds
outside its pool. Both algorithm pools also deliberately overflow by 17
allocations, which are freed through the dispatcher. All pool entries return
after object removal, and custom aligned-allocation accounting returns to zero.

The first test attempt failed in the original configuration because it expected
all separated manifolds to disappear immediately. Bullet retains some empty
manifolds during deferred broadphase cleanup. The corrected fixture requires
zero actual contacts after separation, compares re-contact results between
configurations, and requires complete release after object removal. Both retain
692 empty manifolds at that intermediate point. No game or Bullet code was
changed to satisfy that expectation. V1 is retained; V2 passes in
`artifacts/diagnostics/wp1346-collision-pools-host-v2` (tool call 8.149 seconds,
exit 0). Host pool bytes fall from 7,208,960 to 901,120, with no tracked leaks.

## Native candidate

The candidate starts from WP1342's 33-object identity. A source snapshot changes
only the PS3 construction call in `PhysicsSystem` and adds one startup record
of actual pool dimensions, bytes and dispatcher flags. The original consumer
reproduces exactly before the changed consumer is built. The build retains
all 33 existing game objects and all five existing applied source copies,
then adds the physics object and sixth applied source copy. Both original
physics source/object identities extend protection from 42 to 44 files.

Build session 89147 and finalization/audit session 14919 finish with exit 0.
The audit rehashes 2,601 files, verifies all 44 protected originals, all 585
imports, zero inline savres branches, and exact reproduction of the two
unaffected archives. Output is
`artifacts/diagnostics/wp1346-collision-pools-nativepack-v1`.

Candidate identity SHA:
`9a6de4874a91fc07d833969bcf900e316d876c7e83489e52393cb8086abbdb97`.
Raw ELF SHA:
`422084c83ba7ea8dbc7ffcf55e5f5820a8a32f00980a436197b89df78ee6b261`.
Linked ELF SHA:
`e7e35637c44ef477797bd356a609e264c58a62368faba0f3a2eab1766e144b4e`.
EBOOT SHA:
`bc64739cc75c21cda30feaa6a4d6b4096e6a0a0e453df2168fc23146884f1fdd`.

The existing startup-probe stager now accepts an explicit candidate work package
and EBOOT hash, retaining its original WP1345 defaults. It requires every other
WP1342 payload to remain byte-identical and adds the exact same probe bytes as
WP1345. The resulting 411-file fixture differs from WP1345 only in EBOOT.
This permits a direct comparison of the same 19 startup checkpoints.

## Accepted native runtime

WP1346 is the new verified source baseline. Shared tool session 33595, runner
14212, finishes with exit 0. The emulator stops, input/configuration and INPUTCFG
are restored, the temporary controller/profile is removed, and all 411 stage
payloads plus six owner files pass the audit. The shared lease is released and
MAG is notified. CLOSED evidence is
`reports/runtime/wp1346-collision-pools-rpcs3-0001` (327.380 seconds).

The native pool record confirms 512 entries each, 1,568/192-byte elements,
901,120 pool bytes, and 6,307,840 fewer logical preallocation bytes. Dispatcher
flags remain 2, with dynamic contact allocation enabled. All 14 pre-physics
checkpoints exactly match WP1345. Physics construction then increases kernel
usage by 917,504 bytes instead of 7,208,960: **6,291,456 bytes (6 MiB) saved**.
That same difference remains at every checkpoint through weather completion.
This isolates the measured startup saving to the intended construction phase.

The unchanged fixture reaches 128 residents with 1,721 dormant references and
zero memory-blocked activation records, versus 95 residents, 1,754 dormant and
496 blocked records in WP1345. The last activation record reports 13,213,696
available bytes. This is an activation checkpoint, not a measurement of the
minimum available memory throughout all later frames. The unchanged stationary
target is 124; an eight-object batch crosses it to reach 128. The dormant total
also includes references outside the eligible nearby area and does not establish
how many visible objects remain missing.

All 11 sampled scene gates and four hand gates pass, including nearby terrain,
water and sky submissions, unchanged camera/fog, no lowering skips, and joined
later captures. All 256 engine timing partitions are valid. There are 40
snapshots and 32 nonempty hand rows. Three inspected 1280x720 images show one
fully visible actor, buildings, ground, smoke and HUD in each; the second also
shows a partial actor at the left edge. The hand and dagger appear in images
2-3. There are zero fatal or CELL_ENOMEM lines. The inherited generic menu-action
gate remains false as in the baseline; the separate nearby-scene gates pass,
and the original result remains intact.

| Median sampled engine phase | WP1345 | WP1346 |
| --- | ---: | ---: |
| Physics | 27.345 ms | 30.162 ms |
| Rendering | 138.969 ms | 135.491 ms |
| Whole measured engine partition | 197.028 ms | 195.458 ms |

These are static-interpreter emulator measurements with different residency
and actor activity. They show broadly similar sampled frame cost, not a proven
sustained or physical FPS gain. The accepted benefit is lower initial memory
use and more nearby objects resident without memory blocking in this fixture.

Future production links must begin from WP1346's 34-object identity and preserve
all six applied source copies, including the new `physicssystem.cpp` entry and
the earlier global-map copy. There are 44 protected originals. The candidate
identity and initial native audit retain their pre-review promotion fields;
`reports/renderer/wp1346-runtime-review.json` records the later promotion.
The hardware package remains WP1343 v2.38; no new hardware package or physical
FPS claim is made.

Next count eligible nearby references still dormant and partition render cost
per object/pass on this baseline. The memory block removed here must not be
replaced by blindly increasing the stationary target. Nearby completeness and
frame cost remain ahead of distant-land work.
