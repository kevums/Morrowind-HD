# ADR 0377: Retain the full-GOTY memory failure as the control

- Date: 2026-09-04
- Status: Accepted measurement; runtime candidate rejected
- Work package: WP1295

The WP1294 executable passes the inherited base-game fixture, but the product
requires both expansions. WP1295 changes only its configuration: all three
GOTY masters and archives are registered in canonical order. It keeps the
same save, graphics, controller, stereo and exterior fixture. Existing owner
content is shared through a junction and is not copied into the package or Git.
The staging script verifies the base payload and records the six content hashes.

The full-GOTY run announces all three masters and opens all three archives.
It reads the ordinary save and reaches the cabin/native-world boundary, but
does not reach the expected exterior or its 108 distant instances. RPCS3 logs
one `CELL_ENOMEM` from `sys_mmapper_allocate_shared_memory`. Minimum reported
available memory is 9,347,072 bytes, below the unchanged 12,582,912-byte floor.
The inherited production gate and the full-GOTY gate both fail. Its recovered
allocation-error flag is not grounds for acceptance.

Later timing inspection found a separate input-fixture limitation: the final
handoff trace closes at about 9.42 seconds; the helper waits 35 seconds and then
sends 12 five-second Cross cycles. That window ends at roughly 104.42 seconds,
before the native-world marker appears at 114.68 seconds. The initial missing
exterior therefore does not isolate an engine transition failure. Its memory
and allocation failures remain valid. WP1296 adds an optional fresh native-world
marker wait and repeats this control under the same readiness policy used for
the candidate. The original capture and decision remain unchanged.

The readiness-controlled repeat (`0002`) confirms a real transition failure:
Cross reaches the activation path, the engine announces Azura's Coast (16,4),
and the distant loader prepares 108 instances. Rendering the shipwreck and
slaughterfish then reports `std::bad_alloc`, followed by activation/frame errors
and fatal `std::bad_alloc`. Minimum available memory is 9,216,000 bytes. Four
ENOMEM log lines include a repeated-syscall summary (`x261`); they are not a
count of four allocation attempts. The inherited exterior gate never passes.
The run ends at 182.211 seconds with a failed result. It overlaps the candidate
compile, so elapsed-time comparisons must not be used as performance evidence.

Keep the failed capture, original inherited result and separate initial
full-GOTY analysis unchanged. The analyzer now also reports allocation failures
found only in the emulator log, verifies the staged configuration hash, and
requires the inherited final pass as well as its production gate. Eight
behavioral tests cover positive scope, missing registrations/announcements,
image/config changes, inherited failures, emulator-only ENOMEM, memory failure,
and refusal to overwrite evidence. Candidate image identity is an explicit
argument, allowing the same full-content gates to evaluate a later memory fix.

Source inspection found duplicate resident dialogue INFO data after setup:
`InfoOrder::extractOrderedInfo` deep-copies its list into `Dialogue::mInfo`
while retaining the construction list. WP1296 will test transfer of those
nodes on PS3, including the two FillJournal consumers that currently read the
construction list. It must preserve all dialogue, journal, script and condition
data. Reducing content registration is not an acceptable final solution.

Evidence: `reports/renderer/wp1295-full-goty-reintegration.json` and
`reports/runtime/wp1295-full-goty-reintegration-rpcs3-0001`. This is a loading
and base-world regression fixture with expansion records present; it does not
validate expansion quests, expansion cells, physical boot, or hardware FPS.
