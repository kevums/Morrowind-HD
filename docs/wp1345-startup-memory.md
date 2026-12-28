# WP1345: startup memory with the existing executable

WP1344 measured only 6,158,504 logical bytes in ImageManager at the first
memory block, against 149,367,584 allocated heap bytes. NIF and Land cleanup
was already running. The next question is where memory grows before nearby
object loading, including the 120,132,224 heap bytes already allocated before
leaving the cabin.

The verified WP1342 executable already contains WP810's opt-in content-memory
probe. Its linked ELF contains the installed-title flag path
`/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp810-content-memory.enabled` and the
`OPENMW_PS3_CONTENT_MEMORY` record format. There is no need to rebuild native
code or add a new allocation wrapper to activate these existing observations.
The fresh native audit in `reports/renderer/wp1345-wp1342-native-verification.json`
passes 2,230 file identities, all 42 restored originals, 585 imports and zero
inline savres branches. Tool session 24402 exited 0.

The isolated stage is `artifacts/diagnostics/wp1345-startup-memory-rpcs3-v1`.
All 410 files match the accepted WP1342 nearby fixture exactly. The sole added
payload is `USRDIR/openmw/wp810-content-memory.enabled`, containing `WP1345`
and a newline, SHA-256
`4cc8b821b3e2677a464ce11b8c5a0850e5c1f3f360bbe39cc168d5a8ed1a0c9b`.
Its hash is included in the new 411-file manifest. Six owner content files
remain shared by junction. The executable is the original WP1342 EBOOT:
`44719b49f9d71ac5ee2fe24e2b8d5f5e4a8c673ce8333224d27be84c33dbd8a1`.

The payload auditor and scene assessor now accept an explicit count of 411
for this additional diagnostic file; their default remains 410. The WP1345
assessment additionally requires all original 410 names/hashes to match
WP1342 and the only extra entry to be the exact probe. Quality, camera/fog,
residency limits, resource lifetime, content, input fixture and game code do
not change. PowerShell and Python syntax checks pass.
The default 410-file scene assessment was rerun against the closed WP1344
evidence and reproduced its entire earlier result exactly, apart from the
new explicit payload-count field. The comparison is retained at
`artifacts/diagnostics/wp1345-default-assessor-regression.json`.

The existing probe reports kernel available memory across content loading,
store setup/validation, physics, navigation, rendering-manager construction,
common assets and weather. These are kernel usage differences, not allocation
sizes or ownership. Content loading overlaps loading-screen work, so its delta
is not automatically exclusive to the ESM loader. Earlier engine/UI allocation
precedes the first checkpoint.

## Closed result and next change

The run is CLOSED at `reports/runtime/wp1345-startup-memory-rpcs3-0001`.
Shared runner 25048/tool session 59811 exited 0 after 327.760 seconds. Shutdown,
controller/configuration restoration, temporary-profile removal, all 411 payloads
and six owner files pass. MAG was notified after lease release. There are zero
fatal/ENOMEM lines, all 11 scene and four hand gates pass, and all 256 engine
timing partitions pass. Three captures were viewed: buildings, ground, HUD and
smoke remain; hand/dagger appear in captures 2-3. Actor activity differs, so this
is not a frame-rate comparison. The generic menu-action gate remains false,
as in the baseline, separately from accepted nearby-scene evidence.

The first assessor attempt incorrectly expected three `content_loaded` entries
and omitted `builtin.omwscripts`, which also appears in WP1342's original log.
It now requires that built-in Lua entry followed by all three masters in exact
order. All 19 checkpoints pass without changing the evidence or rerunning.

| Interval | Kernel used-byte increase |
| --- | ---: |
| Morrowind.esm loading | 35,913,728 |
| Tribunal.esm loading | 4,587,520 |
| Bloodmoon.esm loading | 5,373,952 |
| Lua content completion | 262,144 |
| Store setup | 655,360 |
| Store validation | 262,144 |
| Physics initialization | 7,208,960 |
| Rendering-manager construction | 655,360 |
| Navigation, common assets and weather checkpoints | 0 each |

The first checkpoint has 82,403,328 bytes already used; the last weather
checkpoint has 137,256,960 used and 83,992,576 available. Three-master loading
adds 45,875,200 bytes (43.75 MiB). Physics initialization adds 6.875 MiB before
nearby collision shapes are inserted. Another 37,355,520-byte available-memory
decrease occurs between weather completion and the later saved-map restore
checkpoint; UI/player initialization and save loading are not yet separated.
The final scene is still memory-blocked at 95 residents, 1,754 dormant references
and 7,708,672 bytes available. The guard stops further activation; no allocation
failure occurs. This does not establish full nearby completeness.

Source review identifies a concrete next candidate: `PhysicsSystem` constructs
Bullet's default collision configuration, whose manifold and algorithm pools
each preallocate 4,096 entries. Bullet 3.17's dispatcher has existing heap
fallbacks when these pools fill, unless contact-pool dynamic allocation is
explicitly disabled. Measure those exact pools and verify contact/algorithm
overflow behavior before reducing their preallocation. This can potentially
recover memory without reducing collision coverage, geometry or texture quality;
the constructor checkpoint alone does not prove the pool byte cost or safety.

See `reports/renderer/wp1345-startup-memory-assessment.json` and
`reports/renderer/wp1345-runtime-review.json`. No production source or hardware
package is promoted. WP1342 and WP1343 v2.38 remain authoritative, and physical
FPS/controller timeout recovery remain unverified.
