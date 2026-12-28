# WP1442: exterior residency under memory pressure

The owner confirms that PS3 package WP1440 v2.67 still fails to populate new
areas and return visits, while the emulator loads them. WP1441 changes UI and
loading artwork but retains WP1440's streaming implementation. This candidate
keeps all WP1441 changes and addresses working-set pressure. Physical behavior
is unverified; this is not a declaration that the reported hardware bug is fixed.

## Evidence

The exact supplied save is preserved privately as `Hill_Return.omwsave`, SHA256
`9787f84259cafcec781881feec15c1b45485bfff0b411ad7c8c636c458ef3485`.
An isolated run of the exact WP1441 hardware EBOOT loaded it through the normal
Load menu. Host screenshots show new trees and plants along the bridge/hill
route. Closed traces record 217 activations and 163 retirements, with kernel
availability between 10,723,328 and 17,408,000 bytes. The final stationary
position repeatedly blocked distant admission at 10,723,328 bytes because its
12 MiB reserve was unmet. No near-budget rejection or insertion exception was
recorded in this run. That demonstrates pressure in the emulator, not the cause
of the physical console's failure.

The game window closed after 316 seconds, before the return route completed.
The result remains failed/incomplete; there is no accepted round trip, FPS,
stereo, or physical PS3 result. The runner restored emulator configuration,
input profiles, captured guest markers and title junction, and preserved the package,
owner data and save. Evidence: `reports/runtime/wp1442-hill-baseline-0001`.

## Candidate changes

The existing view-distance slider remains the requested maximum. The streaming
working radius begins at 2048 units, contracts by 256 units per half-second
below 12 MiB kernel headroom, and bottoms out at 1536. Sustained headroom of at
least 16 MiB grows it by 128 units every two seconds, up to the requested and
automatic-quality limits. The wide hysteresis avoids rapid boundary churn.

The same radius gates activation and retirement, with a 256-unit retirement
band. Retired references remain registered for future activation. The existing
per-object admission checks, 8 MiB near reserve, conservative heap credit,
4 MiB minimum kernel reserve and 12 MiB far reserve are unchanged. This reduces
the set being requested; it does not allow previously rejected allocations.

Exterior land fog now ends at no more than 80% of the current working radius,
and starts at no more than 65% of that fog endpoint. It preserves denser weather,
interior and underwater behavior. Large object bounds and an insertion that
takes longer than one time slice can still produce visible transitions; this
does not promise zero pop-in or a measured hardware FPS gain.

The stationary completion gate also checks for pending retirement. Previously
an empty activation queue could bypass unloading even after a short walk moved
resident objects outside the radius. An extracted-source regression demonstrates
the old early return and verifies the corrected condition.

## Reproduction

Use the retained WP1441 candidate; do not build the parked WP1350 checkout.
`tools/prepare_working_set_wp1442.py` creates a fresh source candidate by applying
the engine overlay and copying the new policy header. The compiler rebuilds only
scene and rendering manager, retaining the other 17 coherent UI/distance units.
No existing engine class layout changes.

Run under the configured WSL environment:

```
python3 tools/test_working_set_wp1442.py
python3 tools/compile_working_set_wp1442.py
python3 tools/build_working_set_wp1442.py
python3 tools/package_working_set_wp1442.py
```

Tools refuse to overwrite sealed outputs. The link reproduces the WP1436 control
executable exactly, verifies retained headers and archive members, and preserves
the New Game/EPA fix and isolated runtime strings. Package verification compares
every payload. Version 02.69 keeps title ID OMWP00010 and uses the fresh
OPENMWPS3-W1442 input/display profile. Saves and game masters are not packaged.

Hardware acceptance remains the owner's hill route, return to town, a second
out-and-back, and an interior/exterior transition with the same character.

The retained W1436 exterior trace filename was outside the baseline runner's
marker list. It was collected after shutdown and left in place; its earlier
contents cannot be established. The runner now covers that filename too. Its
original executed receipt remains unchanged and the closure records this gap.

## Delivery

WP1442 v2.69: 61,278,544 bytes, 401 fully verified payloads. All WP1441 UI and
wallpaper payloads are byte-identical; only EBOOT, SFO and the passive version
marker differ from that stage. Native control reproduced exactly, 585 imports,
no rejected process-parameter segment, and 7 host sanitizer checks passed.

Installable PKG SHA256:
`4bdfd7a9cba0d32b53fed2d00d763f5f869478f4268746a73f04b69cbf13362b`.

EBOOT SHA256:
`06f81dbb2c2db257bc85b27403cc4bd8f29e44839af6589eca007ee533207ec7`.

Source-overlay reproduction matches the compiled source text; Windows CRLF and
WSL LF account for the two engine-file byte differences. The policy header is
byte-identical. No WP1442 emulator or hardware runtime result is claimed.
