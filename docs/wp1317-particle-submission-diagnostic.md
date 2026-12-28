# WP1317: particle submission diagnostic

WP1316's first closed street run reaches two particle systems. The first is
skipped downstream in samples 8-18; the second submits successfully in samples
16-18. The existing first-terrain-skip record only covers the first terrain
frame, before either particle arrives. The failed acceptance checks remain
unchanged.

`OsgNearbyRenderCensus.hpp` now emits at most 32 particle submission records per
process, only in the opt-in main-scene diagnostic's first 16 terrain frames.
Records include geometry identity/counts/bindings, shader mapping status and
permutation hash, resource visited/skipped/status, last backend reason, raster
state, texture identity/format and sampler state. They observe the actual sink
result; no draw is added, dropped or rerouted. A backend reason is meaningful
for the current failure only when resource lowering reports BackendRejected.
The existing census and rendering gates are unchanged.

The native bridge's unchanged object was reproduced byte for byte using its
actual Ninja compiler rule and SDK. Its complete recorded dependency closure
has 360 files. The header has exactly one compiled consumer, established by
scanning all recorded Ninja dependencies. The diagnostic compilation checks
that this header is the only changed dependency and writes to isolated output;
the original object, Ninja state and protected external inputs stay unchanged.
Both object compilations passed:

- Control: `5e61adedbfcea3b145ff0664d99dfbb3f51ea5da1a27a84c70c08f22f1179d8d`.
- Candidate: `d2b2eedc14a53ec1ab7826a669c09462603804ba9b6e7e2d69b52654468e941b`.
- Candidate census header: `40a6241745da4fa7d115d4cf370d648c12b34c5e6d90a598fc3775db198a4d28`.

`tools/compile_native_world_unit_wp1317.py` produced these controls.
`tools/relink_particle_trace_wp1317.py` validates WP1316's exact raw link control,
checks unchanged inputs, replaces only the native bridge member in a scratch
components archive, verifies every other member's ordered payload identity and
links the diagnostic. The scratch components archive is removed after success;
its sole changed object and original archive remain available.

The link completed via exec 38294, exit zero. Raw ELF:
`94b561c7d2cc263ecfa95bc091f7ab393aaed25bf6e2589f2acd32a76b90300c`.
Output: `artifacts/diagnostics/wp1317-particle-trace-nativepack-v1`.
Finalization completed via exec 65949, exit zero: all 39 protected inputs,
zero register-save branches and all five import checks passed (585 imports).
The diagnostic marker is present in the linked raw ELF. EBOOT SHA-256:
`50d127117c5df5e3f272fb88ea279704aebf38cb16552cf70aa3cbe7cd0aeaa9`.
The unchanged street fixture completed via exec 96819, outer collection exit
zero, in 316.347 seconds. Closed evidence:
`reports/runtime/wp1317-street-candidate-rpcs3-0001`. The selected RPCS3 stopped,
all four configuration/input identities restored, and all 409 payload and six
owner-content hashes passed. No fatal or CELL_ENOMEM lines occurred. The generic
menu-action gate remains false for this fixture. No hardware promotion.

Reports:

- `reports/renderer/wp1317-particle-trace-object-control.json`
- `reports/renderer/wp1317-particle-trace-object-candidate.json`
- `reports/renderer/wp1317-particle-trace-link.json`
- `reports/renderer/wp1317-particle-trace-build.json`
- `reports/renderer/wp1317-generated-dependency-audit.json`
- `reports/renderer/wp1317-particle-submission-diagnosis.json`

Both compiler-generated dependency files were independently compared against
the full 360-input closure. An initial Windows check needed path normalization
for relative `..` segments; after normalization both match exactly. The compiler
and linker helpers now reject newly introduced dependencies instead of trusting
only the older Ninja dependency record. This matters for future diagnostics
that introduce additional includes.

## Identified failure

The 14 bounded particle records account for every reached/submitted particle in
all 16 sampled main frames (185-200). All five diagnostic integrity checks pass.
The unchanged street comparer passes all eight common checks and seven of eight
rendering checks; the no-lowering-skips check still fails. The particle assessor
also correctly fails, including the captured-frame and full-system-accounting
requirements.

`textures/tx_firealpha01.dds` uses permutation
`f12d9124144400869208e8e94f51552e2220f873221b8a94da9eab1575e571dd`.
It produces 11 records, frames 190-200, with status 8 (`UnknownPermutation`),
zero resource visits and zero submissions. Its additive, depth-tested,
non-depth-writing geometry reports matching per-vertex position/color/normal
counts and bindings. This is a shader mapping failure, not an observed RSX
resource rejection.

`textures/tx_smokealpha00a.dds` uses the known no-shadow world permutation
`99b24394b9a2c70a688fe202f4397baaf37743c25c493a53acc7d4c0941d52f2`.
It produces three records, frames 198-200, each with successful resource and
backend submission. Both textures are 64x64 compressed RGBA; fire uses repeat
wrapping and additive blending, smoke uses clamp-to-edge and source alpha.

Source inspection finds that `ShaderVisitor` sets `additiveBlending` from
SRC_ALPHA/ONE. In compatibility `objects.frag`, that enables ADDITIVE_BLENDING;
`fog.glsl` then fades RGB toward black instead of the scene fog color. The native
world fragment currently interpolates toward its fogColor uniform. The complete
live fire shader sources/defines still need capture or exact offline hash
reproduction before claiming this is the only difference. Do not map the new
hash to the ordinary world shader without preserving its actual fog contract.

The captured image was reviewed and still shows the isolated right-hand door
during streaming; the captured frame has no successful particle submission.
Final residency is 88 versus control 108. The candidate has no guard retirement
or corresponding cache clear, while the control has one of each. This remains
an unmatched actor/cache event history, not an isolated memory or frame-rate
regression. See `wp1317-street-retirement-analysis.json` and
`wp1317-street-visual-review.json` under `reports/renderer`.

Use the original WP1315 street fixture, mono 720p, balanced quality, far 4096,
distant terrain/object paging disabled. Inspect only closed runtime evidence.
Require all current gates and perform the 409-payload/six-owner-file/config
restoration audit. Diagnostic logging adds overhead; do not claim performance
improvement from this build.

An independent closed-trace lead for missing UVs: `active_chimney_smoke02` loads
immediately before `Tri_Box02` first appears at frame 197, and the already
extracted owner mesh `meshes/chimney_smoke02.nif` contains `Tri Box02`.
Several other meshes also contain that name. This is a candidate association,
not proof that the rejected shape belongs to this reference or the missing
building. The current capture occurs during streaming; persistent missing
scenery needs evidence after streaming settles.
