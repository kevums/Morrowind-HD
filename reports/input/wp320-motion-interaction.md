# WP-320 motion combat and tracked-hand presentation

Status: `portable_contract_complete_engine_binding_and_physical_tuning_pending`;
evidence level: `host_tested_and_ps3_compile_linked`.

## Outcome

Native GEM poses now have a mandatory camera-to-player calibration boundary
before Move gameplay. Player-space motion is classified as chop, slash, or
forward thrust using validated speed, time, net-displacement, direction, and
refractory settings. Peak velocity produces a bounded charge value. Short
jitter, back-and-forth waggle, diagonal ambiguity, and backward-Z movement do
not become attacks.

The classifier feeds `InputRouter`'s existing gesture-held field. Motion and
trigger input therefore produce one ordinary attack start/release stream.
Attack type and charge are metadata for OpenMW's normal combat adapter, not a
new damage authority. Confidence loss releases a gesture safely, while a held
trigger remains usable and can keep the combined attack active.

The presentation composer enforces the requested modes: two fixed viewmodel
hands for DualShock 3, one selected tracked hand plus one fixed hand for Move
and Navigation, and two tracked hands for dual Move. UI panes remain fixed and
head tracking remains disabled. Tracked rays are exposed to the normal
activate, spell-aim, and fixed-UI channels; hand collision and ray physics are
explicitly non-authoritative.

## Verification

Release and ASan/UBSan suites pass 11/11. The motion test includes `OMI3`
encode/decode replay and compares independently routed attack results. Both
the general C++20 probe and CAMERA/GEM Move probe compile and link with pinned
big-endian PS3 GCC 13.2.0 under warnings-as-errors. Their linked section totals
are 1,653,779 and 557,411 bytes respectively.

The reproducible command is `scripts/test-input-wp320.sh` under WSL with
`PS3DEV` set to the pinned toolchain root.

## Evidence boundary

This checkpoint proves portable transforms, classification policy, ordinary
input-edge composition, deterministic replay, and presentation contracts. It
does not prove physical controller alignment or comfort, render either tracked
hand in OpenMW, bind the ray to live activate/spell/UI handlers, apply attack
metadata to OpenMW mechanics, implement pre-game calibration/UI, or establish
the simultaneous dual-Move plus frame-packed 30 fps gate. Those claims remain
open.
