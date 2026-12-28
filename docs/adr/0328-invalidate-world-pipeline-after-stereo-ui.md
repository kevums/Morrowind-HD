# ADR 0328: Invalidate the world pipeline after stereo UI

## Status

Accepted for WP1205.

## Context

The PS3 brute-force stereo traversal rendered a valid left eye and submitted
balanced left/right world draw counts, but the right eye remained at its clear
color. Right-eye UI was visible, which proved that the second color target and
the stereo compositor worked.

Depth-disabled and duplicate-view diagnostics isolated the failure. Rendering
the known-good left-eye world packets into the right target produced a complete
image, while CPU clip-space census showed that the native right-eye matrices
were finite and retained visible geometry. The draw order interleaves each
eye's world and UI. `submitUi` loaded the UI vertex and fragment programs but
left the cached world bindings marked valid. The first world draw of the next
eye therefore uploaded new constants without restoring the world programs.

## Decision

Loading the native UI programs invalidates both `mHaveConstantState` and
`mBoundWorldFragmentVariant`. The next world draw must reload its vertex and
fragment programs before it uploads the eye-specific matrices.

OpenMW's stereo callback also tags each eye with `openmwPs3StereoEye`, allowing
the PS3 bridge to route origin-local right-eye viewports to the right target.
The PS3 eye offset uses half the configured interocular distance per eye, in
line with OSG's stereo convention.

## Consequences

The first world draw following UI pays one bounded program/constant rebind.
WP1205 RPCS3 evidence now contains six world draws per eye, two non-blank
960x1080 eye images, and measurable disparity. The same two-eye render path is
used by 720p frame-packed presentation; final HDMI frame-packed interpretation
still requires a 3D-capable physical PS3 display.
