# WP1433: reproduce and correct the exterior admission probe

The owner rejected WP1432 v2.62 on hardware and supplied a second kevy save
facing the unlocked Census and Excise Office. The new save is retained privately
as `artifacts/diagnostics/wp1433-owner-door-save-v1/kevy/Door_Test.omwsave`;
SHA-256 `cb402c95cd7fd32831255e1d76932e9a968cb736a243aa6b3ff433d80d8a464e`.
It is never included in an update package. The reattached WP1430 transition log
is byte-identical to the previously retained hardware trace, not a fresh WP1432
observation.

## Exact WP1432 reproduction

`reports/runtime/wp1433-door-save-0001` used the delivered WP1432 hardware stage
and executable `8e95f94ae9f7cdfbca456c6d354bed550258ef6761490782a254e99d02bca928`.
Ordinary Load selected only the second save. Controller actions 4 and 6 entered
and exited the unlocked office, with tooltips visually confirmed. Captures 07
and 09 show the furnished interior and the subsequent bare exterior with an NPC.
The closed run restored emulator settings and preserved owner files and payloads.
Those fixture checks passed; gameplay failed.

Initial exterior loading reached 128 residents. On return, the scene had nine
residents, 165 pending objects, and zero activations. Cleanup left 7,184,384
kernel-free bytes and 7,109,360 free malloc bytes. All 16 bounded WP1432 rejection
records report reason 6 (HeapGrowth), with no successful reserve admission.
The first rejected probe grew the arena from 150,421,504 to 150,491,136 bytes
and reduced kernel availability by 131,072 bytes. Subsequent retries continued
alternating kernel availability without inserting objects. This directly locates
the stall in the dummy allocation guard, rather than the door or asset lookup.

## Candidate

WP1433 is a single scene-unit change over the retained cumulative WP1430 source
identity (59 other game objects retained). It replaces the dummy allocations with
an admission budget: kernel-free plus half the reported malloc free space, with
heap credit capped at 4 MiB. Near objects require an 8 MiB discounted budget and
at least 4 MiB kernel-free. Far-tier admission is unchanged. Pressure loading
inserts at most one object per update and samples again for the next object.
No allocator reserve is held and no probe allocation is made.

This is conservative accounting, not a guarantee that every individual allocation
fits fragmented memory. Runtime acceptance requires visible scenery restoration
after repeated door exits and reactivation during movement. Native and host
checks alone cannot establish acceptance. New Game/EPA fixes and process
parameters remain unchanged; 3D and hardware FPS are not part of this test.

## Closed runtime validation

The delivered WP1433 executable was tested with the owner's second save in
`reports/runtime/wp1433-exterior-budget-0001`. Controller actions 5/7 and 16/18
entered and exited the unlocked office twice. Both returns visibly restored
nearby buildings. Full-session TTY records show 105 activations and a peak of
113 residents after the first return, then 102 activations and a peak of 107
residents after the second. WP1432 had remained at nine residents on return.
Three of the second visit's activations occurred after local movement, including
`ex_nord_house_03`, with retirement and replacement both observed. Activation
resumed within 0.06 seconds of each exterior-ready marker in RPCS3; this is not
a hardware frame-rate measurement.

The bounded durable trace stops recording after its event allowance and therefore
does not contain every activation. The runtime assessment uses the full TTY
records. Fixture restoration and owner-file preservation checks passed, and the
closed run had no fatal or out-of-memory errors. The generic shell gate does not
establish gameplay acceptance; the separate scoped assessment is retained at
`reports/renderer/wp1433-exterior-runtime-assessment-v1.json`.

Visible pop-in, pending objects, and memory admission blocks remain. Intermediate
captures still show an incomplete nearby house before later movement loads more
scenery. This validates nearby restoration and local replacement, not complete
scenery coverage or long-distance cell-boundary traversal. Physical PS3 behavior,
hardware FPS, New Game regression testing, and 3D remain unverified by this run.

## Hardware delivery

Install version 02.63 over the existing OMWP00010 installation and test in 720p
2D. Package: `artifacts/updates/wp1433-v2.63-exterior-heap/openmw-ps3-wp1433-v2.63-exterior-heap-update.gnpdrm.pkg`.
It is 52,651,712 bytes, SHA-256
`dd29c0f0e23fffcad86eefcc135b423abbd14cab2f6160fcf264b683ac69b752`.
The tested EBOOT SHA-256 is
`c4662ceeab82e7b0021e50836a4e7cff8603fc186c96b22eff3a606f9c9a4e05`.
Only the executable, SFO, and passive version marker change; saves and game
archives are not included. Test instructions are beside the package in
`HARDWARE-TEST.txt`.

Build-time receipts retain their original pre-runtime status. Subsequent runtime
validation and package identity are joined in
`reports/input/wp1433-delivery-closure-v1.json`; earlier receipts were not rewritten.
