# ADR 0287: Identify the pale horizon as exposed clear background

## Decision

Treat the exact pale open-marsh band as exposed camera clear, not fogged
terrain or atmosphere geometry. Do not promote the diagnostic magenta clear
color. Restore OpenMW's normal behavior, in which the camera clear color and
fog state receive the same weather color, and keep the accepted three-by-three
LAND ring and bounded ground-cover policy.

This classification identifies the pixel owner only. It does not prove that
seeing the clear background is itself incorrect: upstream OpenMW intentionally
uses the current fog color as the camera clear color. The next comparison must
determine whether desktop OpenMW exposes the same background from an equivalent
view, or which expected opaque world or sky submission is absent on PS3.

## Compile-time A/B design

The accepted WP1121 open-marsh panorama is the control. Its EBOOT SHA-256 is
`7a08b1e3763895e4dbee5d757676178235e06f006a0d04f10717df40047ee325`.
The WP1123 probe changes only the PSL1GHT camera clear color from the weather
fog color to exact magenta `(255,0,255)`. It preserves the original fog-state
and atmosphere updates, the same camera target, radius-one terrain residency,
and the accepted ground-cover tier. Its EBOOT SHA-256 is
`4aebe116a9d3f3ce12925ec3ecb46829d43ec2bb9acbcb15ced8d27529a5f185`.

The raw executable retains the accepted PPC64 `.opd` size `0x280578`, contains
zero unsafe `retainNearPosition` compiler clones, and traverses the ordinary
single-player new-game route. Only `USRDIR/EBOOT.BIN` differs in the staged
payload. The diagnostic is retained as an overlay but removed from the live
source after evidence capture.

## RPCS3 result

The accepted control is
`reports/runtime/wp1121-base-morrowind-marsh-view-v1-rpcs3-0001`. The accepted
probe is
`reports/runtime/wp1123-base-morrowind-clear-background-probe-v1-rpcs3-0002`.
Both runs loaded `Morrowind.esm`, traversed the cabin and character-generation
route, presented the native world, and captured 1280x720 panoramas without a
fatal event, Cell `ENOMEM`, or `std::bad_alloc`.

The control contains exactly 112,303 pixels of the configured cloudy-day fog
color `(245,235,224)`. They occupy rows 312 through 425. The probe contains
zero pixels of that color and exactly 112,524 magenta pixels across the same
rows. The ordinary yaw difference is less than 0.001 radians. Blue sky output,
the near ship, dock, land, ground cover, and bottom-quarter dark-world coverage
remain bounded. Transparent water changes tint because it blends over the
camera clear buffer.

The exact spatial and color substitution proves that the pale band exposes the
camera clear buffer. It does not prove why no opaque world or sky surface covers
that area, nor whether an equivalent desktop OpenMW view would do so.

## Evidence boundary

This is RPCS3 implementation evidence only. It does not establish complete
single-player world continuity or any physical PS3 behavior. No hardware
package is created and no hardware test is requested. The single-player
start-to-visible-world gate remains open. TES3MP-specific work remains parked
and its independent gate remains open.
