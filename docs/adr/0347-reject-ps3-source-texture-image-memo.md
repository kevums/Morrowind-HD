# ADR 0347: Reject PS3 source-texture image memoization

## Status

Rejected; the source overlay was removed from the rolling baseline.

## Context

WP1225 showed 184 image-manager requests across 42 cold distant templates, with 142 cache hits. The dominant longboat generated 43 requests from 10 external `NiSourceTexture` records. Reusing an image by source-texture record pointer appeared to be a low-risk way to avoid repeated path correction and image-cache lookup.

## Decision

WP1226 tested a PS3-only vector scoped to one NIF loader. On the first reference to an external `NiSourceTexture`, it stored the exact `osg::Image` returned by the existing image manager; later references to the same record pointer returned that image. Internal textures and every rendering, filtering, candidate, and quality policy remained unchanged.

The candidate is rejected because identical-config RPCS3 evidence did not show a performance benefit. It reduced image-manager requests from 184 to 89 (51.63%) and recorded 95 memo hits, but image-manager time rose from 59,997 to 69,209 microseconds, OSG conversion rose from 142,768 to 143,812, and combined NIF plus OSG load time rose from 275,986 to 278,395.

## Consequences

The candidate passed ordinary save loading, exterior `(16,4)`, water, stereo/fixed UI, 108 distant instances, the memory floor, and zero fatal lines. This isolates the rejection to performance rather than correctness. The same effective RPCS3 configuration hash was used for both runs.

Repeated image-cache hits are not the material cost. Work should instead target unique image misses/decoding or the independent NIF record-parse cost. The WP1226 binaries and runtime results remain diagnostic evidence, but the source overlay is not present in the active source baseline and no hardware package was created.
