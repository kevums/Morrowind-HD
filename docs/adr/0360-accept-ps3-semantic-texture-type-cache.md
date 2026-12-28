# ADR 0360: Accept PS3 semantic texture-type cache

## Status

Accepted into the rolling source baseline. No hardware update package is created.

## Context

WP1238 measured 2,681 microseconds across 184 allocations and generic `shareAttribute` lookups for semantic `TextureType` attributes. The attribute contains only its semantic name, and the loader's common PS3 path uses nine known names.

WP1239 creates one immutable attribute for each known name and retains the original generic path for unknown names. It does not share mutable `Texture2D` objects or change images, wrap modes, state binding, candidate selection, or visual quality.

The first candidate executable omitted the WP1228 image timing and WP1231 prebuffer marker present in the control executable. Its run is retained but excluded from performance comparison. The v2 executable restores the same instrumentation layers as the WP1231 control.

## Evidence

The three control-matched candidate graph totals were 74,652, 87,055, and 74,044 microseconds. Their 74,652-microsecond median is 4.13% below the WP1231 median of 77,864 microseconds. Two of three runs improved. The 3,212-microsecond median reduction is directionally consistent with WP1238's 2,681-microsecond allocation/share slice.

The whole OSG median regressed because image-manager time rose from the WP1231 median of 56,779 microseconds to 65,947 microseconds. That variance is outside the patch's path, so it is not used to reject or promote the graph-only change.

All three candidate runs executed the cache marker once, prebuffered all 42 templates, retained all 108 distant instances, passed compact-water, fixed-UI stereo, direct-save-read, and memory-floor gates, and reported zero fatal lines. The minimum available memory across the series was 14,065,664 bytes against a 12,582,912-byte floor.

## Decision

Promote the PS3 semantic `TextureType` cache on top of WP1231. Keep the fallback for unknown semantic names and keep `Texture2D` ownership unchanged.

Remove all timing overlays from the active source. WP1239 becomes the rolling production source baseline for subsequent distant-object and water optimization work.

## Hardware boundary

RPCS3 establishes relative code-path and correctness evidence, not physical frame-packed presentation. WP1214 has no software mouse. WP1216 remains the first/current cursor-enabled hardware package and the prerequisite for resumed physical stereo testing.
