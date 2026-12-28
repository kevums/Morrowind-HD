# ADR 0358: Target PS3 texture-property state setup

## Status

Accepted. Keep WP1231 as the production baseline and split the non-image texture-property path before selecting a quality-neutral implementation. No hardware update package is created.

## Context

WP1232 attributed 21,266 microseconds of its run to node-property work after subtracting nested image loading. WP1237 classifies every property dispatch in the same fixed 42-template distant-object corpus without changing the candidate set or visual policy.

The first WP1237 image is invalid as a measurement: its zero-context insertion landed inside the `NiStencilProperty` case, which this corpus never executed. Its all-zero category result is retained as failed probe evidence. The corrected v2 patch uses surrounding function context and places the hook immediately before the actual property switch.

## Findings

The corrected run accounted for all 438 dispatches: 184 texturing, 229 no-op, and 25 depth properties. No stencil, wireframe, fog, Bethesda-shader, or unknown properties occurred.

Texturing consumed 86,170 of 87,478 categorized microseconds, or 98.50%. The image manager was nested inside that work for 62,149 microseconds. Subtracting it leaves 24,021 microseconds of texture-property setup, which is 89.82% of the 26,745-microsecond outer property remainder after the same subtraction. No-op and depth properties together used only 1,308 microseconds.

The dominant `ex_longboat02` model showed the same shape: 43 texturing properties used 25,523 microseconds, of which 20,252 were nested image work, leaving 5,271 microseconds. Its 44 no-op and one depth properties used only 106 microseconds.

## Decision

Do not optimize generic property dispatch or the no-op cases. Split texture-property setup into texture object construction/configuration, `StateSet` texture binding, `TextureType` allocation/sharing/binding, bound-texture bookkeeping, and controller setup. Use that measurement to choose the largest quality-neutral production change.

Remove the WP1228, WP1232, and WP1237 timing overlays after measurement. WP1231 remains the active rolling source baseline.

## Hardware boundary

RPCS3 establishes code-path and correctness evidence, not physical frame-packed presentation. WP1214 has no software mouse. WP1216 remains the first/current cursor-enabled hardware package and the prerequisite for resumed physical stereo testing.
