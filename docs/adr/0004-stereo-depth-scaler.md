# ADR-0004: Require a user-adjustable stereo depth scaler

- Status: accepted
- Date: 2026-08-13
- Work package: WP-400

## Context

The product target includes native 1280x720-per-eye frame-packed 3D. The base
requirements already identify eye separation, convergence, parallax clamp,
hand-depth scale, and near plane as comfort controls. The user additionally
requires a single, explicit depth/intensity scaler.

## Decision

Expose `stereo_depth_scale` in the video settings UI for the frame-packed
profile. It is a presentation control only: it must not add head tracking or
alter gameplay simulation. WP-400 will define the safe numeric range, default,
projection mapping, and parallax clamp from RPCS3 development evidence and an
independent physical-console/display validation.

## Consequences

- The control is part of release acceptance, including dual Move plus
  frame-packed 3D at no less than 30 stereo pairs per second.
- A generic multiplier cannot bypass comfort clamps.
- Exact tuning is intentionally deferred until native frame-packed output is
  proven on hardware.

## Verification

`config/product-requirements-overlay.json` records the machine-readable delta.
WP-400 tests zero/minimum, default, and maximum safe settings and captures
per-eye output plus frame timing.
