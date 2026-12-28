# WP1419 ordinary New Game, release, save and reload

The shipped WP1418 v2.53 executable completes ordinary controller character
creation, release into Seyda Neen, one fresh save and one ordinary Load in
RPCS3. This is additional validation of the existing private hardware update;
there is no new executable, package or baseline promotion.

The intended full-intro-plus-route gate remains **failed**. Closed logs show
only 1.343753 seconds inside movie playback. A second Cross command, sent when
the host observation still appeared to show the menu, overlaps playback. This
is consistent with an unintended skip, not proof of natural movie completion.
The earlier live commentary and handoff claiming a full intro in this run were
incorrect. WP1417's separate 59.345005-second full-intro test remains separate
evidence for the same executable; these runs are not combined into a single
uninterrupted pass.

## Observed route

Session 91274 ran for 3116.31 seconds with RPCS3 PID 41140, runner PID 22788,
134 receipted controller commands and 150 archived host UI observations.
The saved character is `1`, level 1, Dark Elf, generated Monk, The Apprentice.
The ordinary questionnaire, birthsign and review screens were completed.
Papers were collected and delivered to Sellus Gravius. The duties dialogue
awarded the Caius package, directions, 87 gold and a journal update. The
character then exited the census office into Seyda Neen.

The test started without imported saves. One normal Save used the default
description `Day 1 - 16 Last Seed 11 p.m.`. One normal Load returned to the
same outdoor scene, and a right-stick turn visibly changed the camera.
The parsed 145,524-byte save contains Morrowind, Tribunal and Bloodmoon
dependencies, `CharGenState=-1`, four journal records and one quest record.
The final 1280x720 native framebuffer matches its recorded FNV hash
`2b65ffbc86d6cefd`. No fatal, CELL_ENOMEM, movie-frame allocation or UI staging
allocation failures were found in the scoped TTY review.

## Preview and remaining issues

The save contains a valid 55,099-byte JPEG at 518x266, visually showing the
outdoor scene. The Load dialog displayed a black preview because its decode
was declined: 8,757,248 bytes free, an 8,388,608-byte reserve and a requested
1,048,576 bytes leave a 679,936-byte shortfall. Saving and loading still
completed. The reserve was not reduced to make the thumbnail appear.

Exterior buildings and trees appeared late during the first ship-to-dock
transition. The minimap remained mostly dark. Several tutorial messages still
refer to mouse controls. Two ICU missing-resource errors affected Time Played
formatting. These observations do not establish renderer completeness or FPS.
Audio output, synchronization, stereo and physical PS3 freeze resolution
remain unverified.

## Evidence and retained failures

- `reports/runtime/wp1419-intro-route-0001`: closed logs, frozen executed
  runners, controller commands/receipts, host observations and native capture.
- `reports/input/wp1419-intro-route-review-v1.json`: original independent
  review, **passed=false**, with `full_intro_duration=false` retained.
- `reports/input/wp1419-route-assessment-v1.json`: verified save metadata,
  input/movie overlap, preview memory decision and the narrower route result.
- `reports/input/wp1419-visual-v1.json`: post-closure native/preview inspection.
- `reports/input/wp1419-completion-v1.json`: closure and checksum seal.

The original runner exits 1. Its two false checks require trailing spaces
after native marker values that actually end the line. This was documented
before the first controller command. Exact token parsing independently
verifies both name commitment and review acceptance; the frozen runner and
original failure are retained unchanged. The native base session passes.
All 399 shipped payloads and six owner master/archive files match their
expected hashes after closure. Emulator settings and temporary mappings were
restored; the shared lease is available and its lock file remains in place.

The next physical test still uses the existing
[WP1418 v2.53 package](wp1418-new-game-intro-hardware-update.md). Select New
Game once in 720p mono, allow loading and the intro to complete, then follow
character creation through release and try saving/loading. Physical results
are still needed before declaring the reported hardware freeze fixed.
