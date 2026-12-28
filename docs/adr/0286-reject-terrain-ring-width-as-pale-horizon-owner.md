# ADR 0286: Reject terrain-ring width as the pale horizon owner

## Decision

Do not promote the WP1122 five-by-five LAND ring. Extending the compiled
exterior grid from radius one to radius two leaves the open-marsh pale band
effectively unchanged while consuming about 6 MiB of the PS3 memory reserve.
The current three-by-three ring is therefore not the demonstrated owner of
the discontinuity.

The next diagnostic should identify whether the pale pixels are produced by
background clear, fog, or atmosphere output. It must retain the bounded
three-by-three LAND ring and the accepted WP1120 ground-cover policy so that
reference residency does not confound the classification.

## Compile-time A/B design

The accepted WP1121 marsh view is the control. Its EBOOT SHA-256 is
`7a08b1e3763895e4dbee5d757676178235e06f006a0d04f10717df40047ee325`.
The WP1122 probe changes the compiled `ps3ExteriorActiveGridRadius` from one
to two and replaces the truthful terrain-ring marker. The resulting EBOOT
SHA-256 is
`9a97a712690668434a358fb9ad5cca7d9032f7a8e6967e914fc93aeea0666064`.

The probe registers 25 exterior LAND cells: one player cell with 20 initial
references and 24 neighbors with zero initial references. The ordinary
single-player new-game route, open-marsh look target, dynamic reference
policy, and ground-cover tier remain the same. The raw executable preserves
the accepted PPC64 `.opd` size `0x280578` and contains zero unsafe
`retainNearPosition` compiler clones.

## RPCS3 result

The accepted control is
`reports/runtime/wp1121-base-morrowind-marsh-view-v1-rpcs3-0001`. The accepted
probe is
`reports/runtime/wp1122-base-morrowind-extended-terrain-ring-v1-rpcs3-0003`.
The probe loaded `Morrowind.esm`, traversed the single-player cabin and
character-generation route, presented the native world, and captured a
1280x720 panorama. Its local WP1122 gate passed with one radius-two grid
marker, 25 exact residency registrations, zero fatal events, zero Cell
`ENOMEM` events, and zero `std::bad_alloc` events.

The control pale band contains 112,441 pixels across rows 312 through 425.
The probe contains 112,601 pixels across the identical rows 312 through 425.
Dark-world pixels change only from 370,870 to 369,895. Those small deltas are
consistent with the slight ordinary-controller yaw variation between runs;
they do not show new distant terrain filling the band.

Minimum available memory falls from 14,589,952 bytes in the control to
8,298,496 bytes in the probe, a loss of 6,291,456 bytes. The probe remains
above 8,000,000 bytes and averages 41.48 simulated FPS in RPCS3, but it dips
below the configured 8 MiB reference-activation floor. A policy that costs
that reserve without changing the defect is not suitable for promotion.

## Compile and termination classification

The first probe attempt ended during a long RPCS3 LLVM compile before guest
entry. A partial warm retry reached the native world near its 600-second
limit. The fully warmed accepted run contained no LLVM compile phase and was
stopped by exact verified RPCS3 PID after the durable class-choice marker.
The overall wrapper therefore remains false because peaceful shutdown was not
requested; the local WP1122 classification gate is the relevant result.

## Evidence boundary

This is RPCS3 implementation evidence only. It does not establish complete
single-player world continuity or any physical PS3 behavior. The five-by-five
ring is diagnostic-only, no hardware package is created, and no hardware test
is requested. The single-player start-to-visible-world gate remains open.
TES3MP-specific work remains parked and its separate gate remains open.
