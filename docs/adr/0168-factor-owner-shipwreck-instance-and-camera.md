# ADR 0168: Factor the owner shipwreck instance and runtime camera

- Status: accepted static and existing-runtime factorization
- Date: 2026-08-25
- Work package: WP-989
- Production behavior changed: no

## Context

WP988 proved that the dominant `(3004 vertices, 2509 triangles)` packet is a
valid 19-shape weathered-wood merge from owner `ex_de_shipwreck.nif`. OpenMW
already flattens the complete nested NIF transforms. The unresolved boundary
was outside the asset: owner exterior reference placement, door destination,
runtime camera placement, or PS3 model-view handling.

The accepted WP981 census already contains the target's exact object bounds
and full model-view. A new emulator or hardware run is unnecessary until that
matrix is compared with the authoritative owner ESM records.

## Decision

Parse only Kevin's hash-pinned `Morrowind.esm`. The exterior cell `(16,4)`
places reference `225362`, `ex_de_shipwreck`, at
`(132474.25, 37845.8203125, -8.0109997)` with rotations
`(0.19896753, 0.19896753, 2.88328385)` radians. Interior door reference
`318216`, `in_de_ship_cabindoor`, targets exterior position
`(132578.84375, 37549.3828125, 403.35953)` with Z rotation
`5.98298883` radians.

Use the exact ObjectPaging convention. OpenMW builds
`qz(-z) * qy(-y) * qx(-x)` for its row-vector OSG transform. After the PS3
bridge transpose, the equivalent column-vector object rotation is
`Rx(-x) * Ry(-y) * Rz(-z)`. Factor this owner object-to-world transform from
WP981's target model-view to recover the view and camera.

The result is a rigid view: its rotation times its transpose differs from
identity by at most `4.66e-8`. The recovered camera is
`(132578.50115, 37550.65251, 41.57161)`. Its horizontal distance from the door
destination is `1.31511` units. Its yaw is `17.19999065` degrees, differing
from the owner destination yaw by only `2.69e-7` degrees. Those independent
matches support the owner shipwreck instance and show that the door's X/Y and
yaw reached the captured runtime state.

The vertical result is different: the recovered camera is `361.78792` units
below the destination Z itself, even before any expected first-person eye
height. The accepted frame therefore does not retain the owner destination Z.

## Evidence and boundary

The formal verifier passes all ten gates for the owner ESM hash and exact
records, accepted trace hash, target topology/hash/clip contract, WP988 object
bounds, rigid instance factorization, camera X/Y, camera yaw, missing
destination Z, and the OpenMW source path.

The source path uses the door's owner destination, moves and rotates the player
to it, and then forces `adjustPosition`. `World::adjustPosition` traces down as
far as one cell. Existing runtime evidence is sampled after the transition; it
cannot distinguish an immediate trace-down miss and snap from a later physics
fall. Consequently, do not modify renderer matrices, add another NIF or
instance transform, or yet bypass position adjustment. No production fix is
justified by WP989 alone.

No new RPCS3 run, Cell image, hardware package, or physical test request is
created. RPCS3 is implementation evidence only. Single-player and TES3MP keep
separate physical start-to-visible-world gates over shared infrastructure.

## Consequence

WP990 should use one bounded, release-disabled RPCS3 diagnostic to trace the
owner destination, player position before and after forced adjustment and
`traceDown`, exterior shipwreck physics insertion/collision bounds, water and
terrain state, and player/camera Z over the first exterior frames. Only after
separating an immediate snap from a later unsupported fall may a placement or
collision repair be adopted.
