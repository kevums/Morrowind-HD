# ADR 0125: Close the RPCS3 single-player visible-world gate

## Context

WP903 established a stable ordinary single-player framebuffer A/B: seven
WorldLit draws were captured once normally and once with only those draws
suppressed. Its original runtime produced identical black world regions, so the
ordinary single-player visibility gate remained open. WP904-WP932 progressively
localized that failure and restored the epoch-owned fragment constant path.

The WP903 verifier also inherited a localization ceiling suitable for a remote
actor: it rejected differences covering more than 75 percent of the frame. An
ordinary first-person world is allowed to fill the framebuffer, so that ceiling
is not valid when the surrounding runtime protocol proves that the only
controlled change is suppression of the same ordinary WorldLit draw set.

## Decision

Stage the exact WP932 repaired runtime as WP933 with only four `.enabled`
sentinels: native readback, content-memory telemetry, single-player selection,
and the WP903 ordinary-world A/B switch. Reject any diagnostic draw, geometry,
raster, shader, material, or fragment-constant sentinel.

Retain all WP903 external controls: equal positive completed draw counts, equal
first sequence and projection identity, adjacent readbacks, explicit present
and suppressed markers, successful session and presentation handoff, 300-second
process stability, and zero fatal lines.

Classify a scene-filling framebuffer difference as valid for WP933 only when
those external controls pass. The frame-only verifier still requires matching
dimensions, at least 64 changed pixels in both the full frame and world region,
and a nontrivial RGB delta. It records that the suppression controls are an
external requirement.

## Evidence

The exact EBOOT is the WP932 NPDRM SELF: 18,621,088 bytes with SHA-256
`ffc41c03ec41c5db14e518c37a2ed081cb5a02a5a4f98f37849196c0b6e9febf`.
It came from the strict Cell build and full OpenMW link accepted by ADR 0124.
The owner-only stage contains 369 files and has payload-manifest SHA-256
`7d12d22f68730a97e016d108e4c434b2ddbeea114101f831aab1287c470861e3`.
Kevin's GOTY data is linked rather than copied and is excluded from the payload
manifest.

The accepted static-interpreter run is
`reports/runtime/wp933-owned-goty-single-player-world-repaired-ab-rpcs3-0001`.
It completed in 355.124 seconds, remained alive through the 300-second grace
period, and reported zero fatal lines. Six Cell `ENOMEM` events were observed
and explicitly recovered after native-world activation.

Both phases completed seven ordinary draws with first sequence 0 and projection
hash `11a107ac15cb05cb`. The present frame SHA-256 is
`d7d666a9fc546923ff78f63a29b9e41bc3a58afd24533a9aa6ebfe8d1d22cd30`;
the suppressed frame SHA-256 is
`18594232ef079db2921b687f993ed4781694f8ddb3197dab093ae477963d3177`.
They differ at 910,937 of 921,600 pixels, including 689,864 pixels in the
540-line world region, with an aggregate RGB delta of 30,942,475.

Visual inspection of the preserved present frame shows the textured wooden
interior of `Unknown Shipwreck, Cabin`, a door tooltip for Azura's Coast,
crosshair, and HUD. The paired suppressed frame retains the tooltip, crosshair,
and HUD over a black world. This agrees with the controlled pixel result and is
ordinary owner-world geometry rather than a diagnostic primitive.

All eight focused WP933 tests, 158 WP8 tests, 134 WP9 tests, and 31 standalone
WP929-WP933 verifier/comparator tests passed, for 323 unique focused renderer
tests. The exact reused WP932 runtime had already passed the strict Cell build,
full OpenMW link, and all 32 compiled host tests including live OSG coverage.

## Consequences and boundary

The ordinary owner-GOTY single-player start-to-visible-world gate is closed in
RPCS3. This is the first accepted ordinary single-player scene produced by the
shared OpenMW/OSG/RSX path; it is not merely a diagnostic triangle.

TES3MP remains a separate gate. Its ordinary remote-actor start-to-visible-world
RPCS3 evidence remains passed, and the preserved server was still responsive
after WP933. Neither RPCS3 result proves physical hardware behavior.

During WP933, Kevin reported seeing “actual geometry” resembling wooden doors.
Until he confirms that this was the physical PS3 running frozen WP891 v1.71,
the observation remains provisional and does not close the physical
single-player gate. The physical TES3MP gate remains open. No WP933 hardware
package or request is created, frozen WP891 remains unchanged, and CECHA/B
remains deferred.
