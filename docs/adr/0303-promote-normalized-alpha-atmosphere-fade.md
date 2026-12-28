# ADR 0303: Promote the normalized-alpha atmosphere fade

## Status

Accepted for the RPCS3-tested PS3 single-player image. Physical PS3 validation remains open.

## Context

WP1139 proved that composing pass-0 atmosphere emission over the weather fog clear with the sky dome's vertex alpha restores the gradient seen in the locked stock OpenMW desktop reference. WP1140 then proved that the current PS3 sky packet's material emission alpha is effectively zero: multiplying it into the vertex alpha collapses the whole sky to fog clear.

## Decision

Normalize atmosphere material alpha to one on the PS3 sky path and make the authored pass-color alpha the ordinary pass-0 fade weight. Remove the WP1139 enable-sentinel requirement. Hardware alpha blending remains disabled for this X8 path; the fragment program writes the completed RGB composition directly.

The cold and warm no-sentinel runs reproduce 209 and 210 colors in the clean sky crop, a monotonic atmosphere-to-fog gradient, and a zero-level transition at the previous hard seam. Both retain all 469 world draws and the populated exterior. The warmed run averages 41.78 simulated FPS. Neither run records a fatal, Cell `ENOMEM`, or `std::bad_alloc` event.

This promotion fixes the atmosphere gradient, not cloud texture. The rejected WP1138 manual cloud candidates remain rejected and must not be inferred as fixed by this change.

## Evidence boundary

This is RPCS3 implementation evidence only. It does not prove the current renderer on physical PS3, broad-world completeness, the physical single-player visible-world gate, or the separately parked TES3MP visible-world gate.
