# WP1443 — repeated exterior visits

WP1442 v2.69 reproduces the owner's failure in RPCS3 using the supplied hill
save. Two outward/return cycles produce 500 activations and 508 retirements.
The last update has **zero resident exterior references**, 1,849 dormant
references, loading blocked, and 3,645,440 kernel-free bytes. There are no
`failed to render` exceptions. See `reports/renderer/wp1443-revisit-baseline.json`
and the closed `reports/runtime/wp1443-revisit-baseline-0002` run.

The route uses ordinary gamepad movement and backward walking on the return
legs. Terrain/collision changes make elapsed input time an imperfect measure
of distance. Screenshots and the recorded player coordinates supplement input
receipts. This is not a deterministic FPS benchmark.

## Changes

- Ordinary retirement updates the resource caches instead of clearing every
  key. Live mesh templates and shared images remain discoverable, avoiding
  duplicate loads while earlier instances still own their resources.
- PS3 resource managers use a minimum 50 ms expiry interval, including when
  an existing configuration requests zero. The retained generic cache otherwise
  drops live keys at zero expiry. This is implemented in the resource system,
  without changing the widely instantiated cache template or engine class ABI.
  NIF parsing buffers retain their existing zero-expiry policy.
- Native texture entries observe source images weakly. Their GPU copies have
  independent ownership; native entries no longer keep CPU image-cache entries
  alive. Expired slots release their old GPU allocation before reuse, respecting
  a draw packet's protected first texture.
- Selective cleanup repeats every half second while streaming has work. A
  retired object's last render owner can disappear after the retirement pass;
  later sweeps can reclaim it even when there are no new retirements. Low-memory
  recovery uses this cleanup instead of invalidating all visible GPU assets.
- Exterior grid shifts preserve live CPU keys and native uploads for overlapping
  cells. Physics and terrain managers registered after core construction receive
  the same effective expiry. Diagnostic readback scratch is released independently.

The admission thresholds, bounded insertion budget, WP1442 working radius/fog,
full interior/New Game cleanup, and all WP1441 UI assets remain in place.
There is no new stereo implementation in this update.

## Validation and provenance

The actual cleanup/recycling methods are extracted into a test using real OSG
parents, images, textures and the retained OpenMW cache. ASan/UBSan pass for
256 ownership/reclamation cycles, 200 live-key checks, delayed ownership,
protected handles, empty slots, and repeated cleanup. Negative controls fail
at the intended assertions when zero expiry or strong image ownership is
restored. These are host ownership tests, not 256 gameplay trips.

Four native units are rebuilt: scene, resource system, resource sink, and
native world bridge. Both consumers of the changed native cache layout are
rebuilt; 18 other UI/engine units remain byte-identical to WP1442. The native
builder reproduces the complete WP1436 control executable before applying the
22 selected units, verifies 585 imports, unchanged inputs and diagnostic data
isolation. WP1443 uses settings profile `OPENMWPS3-W1443` and title `OMWP00010`.

The first native-link attempt was interrupted during WSL execution and has no
valid identity report. Nativepack v2 passed three trips in candidate run 0001,
but the longer run 0002 reproduced missing scenery by its fourth return. Across
six input trips it recorded 681 blocked updates. Its final update had 11 residents
and 1,838 dormant references. This candidate is rejected for delivery.

That longer run shows why short observations are insufficient: live allocator
use stays around 136–142 MB, while free space inside its arena grows to 18 MB
and kernel availability falls below the 4 MiB admission floor. This is evidence
of allocation churn/fragmentation, rather than an equivalent increase in live
resource memory. The admission reserve is not lowered to mask the failure.

Source v2 extends selective cleanup to exterior grid crossings and normalizes
later manager registrations. Host tests v2 and native objects v2 cover this
revision; nativepack v3 is built from those exact inputs. Source v1 was reproduced
independently with all four original changed files matching after newline
normalization. Sources, host tests and native objects are hashed separately.

The baseline runner's obsolete menu-layout log assertion fails although the
menu was observed and the ordinary Load action was recorded. Its other checks,
including state restoration and owner-file preservation, passed. That assertion
is corrected for the candidate runner; the baseline failure report is retained.

Candidate gameplay observations and physical-package identity are recorded in
their separate reports. Physical PS3 acceptance requires the owner's test.

## Refined candidate observation

Closed run `wp1443-revisit-candidate-0003` uses the exact nativepack v3 EBOOT and
hardware-v2 package. Eight outward/backward trips record **2,317 activations,
2,256 retirements and zero memory-blocked updates**. All eight return screenshots
show the bridge and adjacent buildings present. Outward screenshots show the
rock/tree/plant area loading again. This verifies the supplied route without
reloading the save, rather than merely a successful initial load.

Kernel-free memory never drops below 7,315,456 bytes and ends at 7,446,528 bytes.
Grid samples remain above the admission floor; live allocations remain around
137–141 MB. Kernel availability still trends downward during warm-up, so this
is evidence for these eight trips, not a claim of unlimited exploration or a
hardware frame-rate result. The 16 grid cleanups preserve every live native
texture and remove only unused geometry instead of clearing all uploads.

The runtime runner's sole failed check is its final diagnostic capture: shutdown
interrupts the PPM write at 2,430,976 of 2,764,816 bytes before the completion marker.
The partial file and failed runner result are retained. All owner-file, profile,
config, executable and cleanup checks pass, with no fatal or CELL_ENOMEM errors.
The 16 independent exact-PID screenshots are complete. A separate short run
allows the capture to finish before shutdown; its result is reported separately.

The physical candidate is `wp1443-v2.70-revisit-r2`, 61,279,120 bytes. Its SHA256 is
`726f359b13a4154994edd84c5e020809b97a44c42816bc0b0d90a124d2a1daf2`.
EBOOT SHA256 is `5518ea8929aa155b6d636515672aa7b3f1d324dd4fa16282cd0e3a0d24f8c8eb`.
All 401 payloads verify; UI, loading screens and configuration are byte-identical
to WP1442. No saves are packaged. Install over the existing OMWP00010 title.

The separate capture retry, closed run `wp1443-revisit-candidate-0004`, passes
every scoped runner check using the unchanged final executable. Its native P6
capture is complete (1280 x 720, 2,764,816 bytes), with `image_written=1 passed=1`.
Visual inspection confirms the bridge, nearby building, signpost, vegetation,
terrain and HUD. This short run uses three seconds forward and three seconds
backward; it is not counted as another full hill trip. The earlier failed capture
report remains unchanged. RPCS3 is closed and owner files/settings are restored.

`reports/renderer/wp1443-revisit-delivery.json` records the final package identity,
runtime evidence and remaining limits. Physical PS3 acceptance, longer exploration,
frame-rate targets and further fog/pop-in tuning remain open.
