# WP1427: trace the first startup collision sweep

The supplied WP1426 physical PS3 run stops inside the player's downward body
sweep. All 22 supplied files are preserved in
`reports/hardware/wp1427-new-game-freeze-20260926`, with hashes and analysis in
`reports/input/wp1427-hardware-freeze-review-v1.json`.

The 1,575 cell records finish with `interior_scope_exit`, after 10.658360 seconds.
Kernel available memory at that boundary is 23,371,776 bytes. Startup records
79–89 complete actor lookup, optional probe checks, actor offset and sweep setup.
Record 90 begins `bullet_convex_sweep` and has no exit. The later floor ray has
not begun. Available memory and the old first-frame GPU records do not establish
heap integrity or GPU health at the later freeze. The precise faulting
instruction remains unknown.

The candidate adds diagnostic scopes inside the actual linked Bullet 3.17
implementation. They cover the profiling hook, velocity and temporal bounds,
DBVT thread-index lookup and both broadphase trees, selected object and shape,
compound/mesh traversal, triangle index, continuous collision calculation,
GJK closest points and penetration/EPA calculation. The entry also records the
current thread's available stack interval. This is a diagnostic, not a verified
fix; no floor collision, filter, distance or loading step is bypassed.

Only the first sweep while the synchronous startup script trace is active is
recorded. An atomic thread owner excludes worker threads; it is cleared on query
exit. The separate `openmw_ps3_w1427_bullet_sweep.txt` uses the existing bounded
writer (2,048 detail records plus a terminal record). A missing exit narrows the
last durable boundary, not necessarily the exact failing instruction.

Source preparation checks that removing inserted diagnostic lines recovers all
original collision operations verbatim. Six Bullet translation units and the
game's `trace.cpp` are selected; the other 53 previously selected objects remain
unchanged. The parked WP1350 checkout and original native libraries are restored
after compilation. Retained Bullet source copies are recorded alongside engine
copies in the next native identity, and the reconstructed Bullet archive becomes
the fifth audited archive in the rolling link.

Host ASan/UBSan tests compare actual unmodified and instrumented Bullet on twelve
sweeps: box, mesh and compound floors; filter rejection; initial overlap; and
misses. Results match exactly. The instrumented run records 386 records,
including penetration/EPA scopes. Disabled and foreign-thread calls do not
evaluate diagnostic arguments; exception unwinding is recorded as incomplete.
The initial host-v1 test incorrectly assumed an initially overlapping triangle
mesh must report a hit; unmodified Bullet disproved that assumption. Host-v2
compares those overlap cases directly and retains explicit hit/miss expectations
for the other nine cases. The failed run is preserved.

Native compilation v1 reproduced all seven original objects, then stopped on
the older Bullet SDK's missing C99 `std::snprintf` declaration. V2 adds the
existing game build's `_GLIBCXX11_USE_C99_STDIO=1` compatibility definition only
to diagnostic Bullet objects. GCC reports `std::optional` inlining warnings in
the game trace; the optionals are default initialized and the host lifetime and
unwind tests pass. These warnings are retained in the compile log.

Native v2 and the independent object/link audits pass. All seven controls and
the full WP1426 ELF reproduce exactly. The candidate keeps 53 other selected
objects unchanged and verifies ordered membership of all five reconstructed
archives. Text grows by 60,016 bytes, data by 488 and BSS by 64. The finalized
binary retains 585 imports and has zero inline savres branches. Runtime path
isolation changes no executable section. The isolated EBOOT SHA-256 is
`b4a91192c2d897e9a4cdf1e038c9d32318dd1927ab788600c0c62476e3914111`;
native identity SHA-256 is
`d7c73a0f9e9113b2cdbc976433d185c3a82c61f14cd0397c618eb8da2f693a04`.

The closed RPCS3 observation (`wp1427-bullet-sweep-mono-0001`, session 27590)
passes all 64 scoped checks. It runs 426.131 seconds with one 180 ms New Game
press, the original intro (60.222589 sampled seconds), and all three masters and
archives. The verified 1280x720 native frame visibly shows Jiub, the ship,
blank Name entry and gamepad OK prompt. No name, movement, save or later
character-creation input is supplied. The generic session-finished gate remains
false for this host-ended observation; it is not rewritten as a full-game pass.
All owned processes have stopped, the shared lease is available, configuration
and controller profiles are restored, and 399 payloads plus six owner files
are preserved.

The separate Bullet trace has 410 records, no lost/dropped writes and all spans
return. Independent timestamp correlation places it inside the exact first
player floor sweep: one candidate object (world index 92, shape type 31),
57 object-query scopes, 56 concave traversals, 14 triangle checks, 21 GJK queries,
and two penetration/EPA calculations. Entry stack space is 1,032,144 bytes of a
1,048,576-byte thread stack in the emulator. The 0.530182-second outer sweep
includes synchronous logging and is not a performance measurement. The next
physical run is needed to locate which internal boundary stops there.

Hardware acceptance remains outstanding. Priorities remain New Game, interior
transitions, framerate/texture pop-in, then stereo. Emulator success does not
resolve the physical freeze or establish completion of character creation.

The audited private update is `artifacts/updates/wp1427-v2.58-bullet-sweep/
openmw-ps3-wp1427-v2.58-bullet-sweep-update.gnpdrm.pkg` (one path),
52,649,376 bytes, SHA-256
`2538f74bbf05ae78f14d063d95edfead6f8900d7a2d23d2f61c296c056f2c8b6`. All 399 payloads and the finalized header
are verified. EBOOT and SFO change, the passive release label is replaced, and
396 WP1426 payloads remain identical. Packaging/audit session 83480 exits 0.
Install over OMWP00010; use the hardware test directions in
`docs/wp1427-bullet-sweep-hardware-update.md`. This package has not been tested
on physical hardware and does not establish a hardware freeze fix.
