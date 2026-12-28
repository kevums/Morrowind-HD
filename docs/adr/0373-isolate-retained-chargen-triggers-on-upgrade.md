# ADR 0373: Isolate retained chargen triggers on upgrade

## Status

Accepted for WP1292 hardware testing; RPCS3 comparison completed.

## Problem

WP1291 excludes six chargen trigger files from its new PKG, but its executable
still looks for the same installed absolute paths. An older installation can
retain those files. Checking only the new package's inventory is insufficient
to establish an ordinary interactive menu/gameplay route after an update.

The seven surviving probes include the earlier WP1052 canonical-new-game
diagnostic in addition to the six files identified in WP1291. Prior stereo
trigger paths were already isolated in WP1287 and remain isolated here.

## Change

Start with the hash-locked linked WP1291 ELF. Redirect those seven probes to
equal-length, version-specific `.w1292of` paths which are never packaged. Give
the profile and thirteen durable logs fresh WP1292 names. Parse ELF64 section
metadata and reject any replacement overlapping an executable section; compare
all executable sections byte-for-byte afterwards. Re-sign the image using the
pinned tooling. Keep code, imports, layout, owner content and saves unchanged.

This is a bounded hardware diagnostic derived from an existing tested image.
Normal future source builds must make automated test routes an explicit build
or test-fixture choice; this package is not a substitute for that integration.

## Evidence and limits

Both runs use the same installed-title fixture with nine retained route/stereo
files, Morrowind owner data through a junction, 720p mono, gamepad, and the
static interpreter. WP1291 enables WP1181/WP1182 automation; WP1292 does not.
Both reach the ordinary main-menu layout and title music and survive the
90-second observation after pre-game handoff, with no fatal/ENOMEM messages.
All nine files remain byte-identical. No world entry occurs in either run.

Therefore the retained files demonstrably enable unwanted automation, but this
comparison does **not** prove that they caused the reported physical freeze.
The previous claim that their presence alone automatically enters the world
is not supported by this experiment. Physical diagnosis still needs logs.

The inherited WP705 generic gate expects a TES3MP summary line compiled out of
this single-player hardware image. Its original failed results remain intact.
The WP1292 evaluation independently requires the captured single-player/mono/
gamepad marker, exact executable hash, successful handoff, loaded content,
main-menu layout and title music, requested decoder, process survival and no
fatal/ENOMEM. The candidate additionally forbids chargen activation and world
entry. This is a menu/upgrade check, not a world-rendering or FPS certificate.

WP1292 v2.35 is the next hardware diagnostic. It is not promoted to the rolling
baseline, does not include game assets, and still registers only Morrowind.esm
for this boot-isolation test. Expansions remain in the full product objective.
