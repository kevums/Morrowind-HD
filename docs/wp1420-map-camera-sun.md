# WP1420 map-camera sunlight

The PS3 leaf renderer now resolves `LightBuffer[0]` even when
`PointLightCount` is zero or absent. OpenMW's shader evaluates the sun
before its point-light loop, and `configureStateSetSunOverride` supplies
a map-camera sun without adding point lights. The previous PS3 loop
discarded that override and could substitute the published world sun.
This is particularly relevant to nighttime maps: the map camera requests
fixed ambient and diffuse light independently of the world time.

The five-line overlay changes one renderer source file. Positive light
counts, the eight-light capacity, UBO priority, state override/protected
selection and the existing fallback for unusable light buffers remain
covered. It introduces no per-leaf allocations. No visibility distances,
render budgets, map resolution or memory reserves change.

## Source and native checks

The actual retained and candidate resolver bodies are compiled against real
OSG for 20 cases each. ASan/UBSan pass. The control reproduces the dropped
camera override; the candidate preserves it. Only platform sentinel queries
are modeled. Two expected OSG type-mismatch warnings belong to intentional
invalid-uniform cases; other stderr remains a failure.

The original PS3 object reproduces exactly. One object is rebuilt and the
other 51 selected game objects are retained. The complete WP1417 raw control
ELF also reproduces byte for byte, including the bounded movie queue and
Bink audio support. Four reconstructed archives have verified ordered member
contents. Finalization verifies 585 imports, zero inline savres branches and
restoration of all 39 protected inputs. Linked text grows by 48 bytes; data
and BSS remain unchanged. The parked root baseline is not promoted.

Native identity: `4419583519c68216865731d9c8724eed4e848ed3a5044e6eb4548aaa6f54febd`.
Raw ELF: `be90c4005a399a926d8cdfe2d7c9466f178593be5debc707b40d6f4fd832e698`.
Isolated EBOOT: `a2a107adc0ad276347909215fcf918a2f5456e2a058d8ff7b6de0ae37d50bb5e`.

Runtime isolation changes 152 fixed-length data strings to the private
`OPENMWPS3-W1420` profile. All five executable sections remain unchanged.
The inherited boot template contains historical counts; the current unit
composition is established by the compiler and link audits above.

## Retained tooling failures

The first host attempt failed to compile an invalid FloatArray fixture
constructor. The second ran both variants successfully but rejected the two
expected negative-case OSG warnings. The corrected third attempt passes.
Their source snapshots and outputs remain available.

The first linker wrapper rejected two distinct `loadcell.cpp.obj` members
in the components archive because it assumed unique basenames. It stopped
before linking. The second wrapper checks basename plus payload hash and
verifies the complete ordered archive contents. The failed receipt remains.
Its single verified temporary archive was removed, reclaiming 139,317,356
bytes. Original archives and failed diagnostics remain.

## Runtime comparison

The comparison uses the same saved scene, fixed camera and rendering
assets in the current shipped executable and the candidate. Its diagnostic
startup requests hour 23, timescale zero and stationary actors. Each fixture
has 402 payloads. The first control capture showed Inventory rather than
the full Map tab. It is retained as successful startup/Inventory evidence,
not map acceptance. The corrected sequence opens Inventory at host 180
seconds, selects Map with L2 at 186, requests native capture at 196,
closes the menu at 216 and ends observation at 240. No host screenshots or
live guest log reads are requested. These diagnostic settings do not enter
a hardware package.

Both corrected runs pass all 40 scoped checks, including all three GOTY
masters/archives, no fatal/ENOMEM errors, restoration of settings/input and
preservation of all 402 payloads plus six owner content files. Each publishes
12 local-map captures. All five native captures per run pass FNV, byte-count
and lossless PNG checks. The emulator, helpers and runners are stopped;
the shared lease is available and its lock is retained.

The candidate's explored map is visibly brighter and warmer. In a 96x104
region selected from the control before inspecting the candidate, mean
encoded luma rises from 8.266 to 11.554 on a 0–255 scale. There are 5,650
changed pixels. These are image measurements, not physical luminance or
performance measurements. Unexplored surrounding areas remain black.
Inspected world captures retain buildings, terrain, NPCs and chimney smoke.
Whole frames are not pixel-identical; animation/capture histories differ.

Control session 23505 lasts 245.247 seconds; candidate session 73574 lasts
245.132 seconds. The first control session 46559 lasts 364.969 seconds.
All observation wrappers exit 0. The inherited general session-completion
gate remains false because these bounded tests end from the host rather
than normal in-game shutdown; its result is preserved separately.

The patch has narrow stationary nighttime map acceptance. Walking/new-cell
exploration, the world map and current stereo modes have not been retested.
WP1418 v2.53 remains the delivered hardware update. Physical New Game/stereo
freeze resolution, FPS and the full port goal remain unverified.
