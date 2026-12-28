# WP-495 native OpenMW pre-game handoff certificate

Status: the production OpenMW executable now runs the native control-profile
transaction before acquiring RSX; the shared schema-2 package passes RPCS3;
the complete shell links and packages; RPCS3 still stops before `main`

## Production boot handoff

`GameShell::begin` now calls the same `runNativePreGame` implementation used by
the packaged probe. The fixed page loads `OPENMWPS3-INPUT/INPUTCFG`, keeps DS3
as the safe default, previews Eye/GEM only for Move profiles, and does not
silently substitute a profile when required hardware is unavailable.

Confirm remains transactional. The runtime accepts a configuration only after
an exact 16-byte save and a rendered confirmation frame. It then stops Move
preview, unregisters its sysutil callback, releases pad and display ownership,
and shuts down its RSX context before the OpenMW render device initializes.

The selected `InputConfiguration` is published once by value through a
generation-counted process binding. Invalid and second publications fail
closed. Startup failure and normal game-shell shutdown clear the binding.

## Host and Cell gates

All 19 configured host tests pass, including the new immutable-binding test.
All 94 renderer evidence tests pass. The shared runtime compiles under GCC
13.2.0 PPU with warnings as errors. The complete OpenMW target links and
contains `OpenMWPS3::Frontend::runNativePreGame()` and
`OpenMWPS3::GameShell::begin()`.

The probe debug ELF is 2,601,040 bytes with SHA-256
`0b6e5b73bf6dbda3f6c138935379e88be5a4545ff1abdc1bed0242d83aa21852`.
The complete debug ELF is 1,081,049,576 bytes with SHA-256
`441b57d8d1f0e113680c7b0c17d4a92e35065d782834bbf914722e4fe4fd2886`.

## Exact RPCS3 probe

Pinned RPCS3 `0.0.42-19745-2dc6cf01` executes the exact v0.66 EBOOT with guest
status zero. It loads and saves 16 bytes, presents 61 frames, retains render
hash `f80679e5cb95faab`, validates the DS3 configuration, and reports:

```text
OPENMW_PS3_WP350_PREGAME_END frames=61 runtime_bound=1 binding_generation=1 result_written=1 path=/dev_hdd0/tmp/openmw_ps3_wp350_pregame.txt
```

The runner independently requires the guest result fields
`handoff_ready=1`, `handoff_configuration_valid=1`, `display_presented=1`, and
`openmw_runtime_bound=1`. Evidence is retained under
`reports/runtime/wp495-native-pregame-handoff-rpcs3-certified`.

## Rolling updates

Both payloads contain exactly `PARAM.SFO` and `USRDIR/EBOOT.BIN`.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| v0.66 probe EBOOT | 134,944 | `266f2ccf7cf6b9d1f3b02548a3af3cf1f494e35ce3b108c95be5f3a98410b5af` |
| v0.66 finalized package | 136,560 | `f0f5eb89904c6dd1ef1c146da747d86f05e405c9a0274125915863c2c4c35ca7` |
| v0.67 stripped/sprxlinked ELF | 61,284,664 | `de56f4e876efa7a74845b46ffe3a7bc7e8f34933cbadc7738b62227a02b1138f` |
| v0.67 game-shell EBOOT | 20,018,224 | `4b83538630a09ed077c466237aea0a58f0d0bbbae4f43115ee6c8040a494676e` |
| v0.67 finalized package | 20,019,824 | `203d31c01b35e5986104bc644b02e35e4d182e3fca3fe9d7e56806c00a137ef8` |

## Complete-shell RPCS3 boundary

The exact v0.67 SELF completed a 1,801.223-second cold-cache run. A warm run
reads the OPD at 2.965 seconds, reaches `cellProcessElf` at 22.489 seconds, and
reaches the repeatable `_sysProcessElf` HLE TODO at 22.543 seconds. It emits no
fatal lines and preserves RPCS3 configuration SHA-256
`7efdfb666f5d52103b7913a9a0d949fd37cffaff88661642431af229e09aed24`.

This boundary occurs before OpenMW `main`, so the complete shell cannot yet
show the production page in RPCS3. WP-495 proves the linked boot ordering and
the exact shared runtime in its packaged executable probe. It does not claim
that `MWInput::InputManager` consumes the binding, physical controller
usability, simultaneous Move/frame-packed performance, or physical-console
execution.
