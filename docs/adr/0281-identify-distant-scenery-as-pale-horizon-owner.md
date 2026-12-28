# ADR 0281: Identify distant scenery as the pale horizon owner

## Decision

Accept distant exterior scenery residency as the owner of the pale gap visible
through Seyda Neen. Do not promote the broad WP1117 policy: it activates too
many small distant statics and crosses the pre-activation 8 MiB memory floor
after the final allocation. The next repair will retain the normal 2,048-unit
mixed-detail radius while extending only exterior structures toward 4,096
units.

WP1117 uses one EBOOT for a production control and a sentinel-gated diagnostic.
After chargen resumes, the diagnostic raises the visible-scenery radius from
2,048 to 4,096 units, the retirement radius from 2,560 to 4,608 units, and the
stationary target from 96 to 160. No release-default behavior changes.

## Evidence

Both RPCS3 runs load only `Morrowind.esm`, preserve the bounded terrain, water,
and stationary-settling routes, capture a 1280x720 panorama, and report no
fatal, Cell ENOMEM, or `std::bad_alloc` condition. The control reaches 128
exterior residents and averages 37.43 simulated FPS. The expanded run reaches
157 residents and averages 36.56 simulated FPS.

The control panorama contains 8,345 exact pale pixels in the through-town gap.
The expanded panorama contains zero. The same region gains more than 7,000
neutral stone/structure pixels, including the missing building and wall. The
expanded run activates 70 references beyond 2,048 units, including
`ex_nord_house_01`; 22 have exterior-structure IDs. This identifies the missing
distant scenery as the gap owner.

The broad policy is intentionally rejected for production. Forty-eight of its
distant activations are non-structural clutter such as flora, small rocks,
furniture, or markers, and reported available memory falls to 6,725,632 bytes.
The next bounded candidate is a structure-only distant tier that prioritizes
houses, walls, platforms, and their doors while leaving foliage and small
detail inside the existing near radius.

This is RPCS3 implementation evidence only. It does not establish physical PS3
behavior, broad-world completion, or single-player completion. No hardware
package is created or requested.
