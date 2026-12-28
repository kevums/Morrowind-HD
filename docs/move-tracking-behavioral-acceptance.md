# PS Move hand-tracking behavioral acceptance

Tumble is a user-nominated black-box behavior reference for the quality and
range of PS Move hand tracking. It is not a donor. No executable code, data,
art, shaders, controller tables, or decompiled output may enter this tree.

The OpenMW PS3 implementation must independently satisfy these observable
behaviors:

- preserve all three player-space position axes; reaching toward or away from
  the Eye changes hand depth and is never flattened onto a cursor plane;
- preserve the full normalized controller quaternion, including continuous
  roll and a 180-degree upside-down controller/hand pose;
- allow simultaneous lateral, vertical, depth, and orientation changes;
- keep the displayed hand pose and its interaction-ray origin synchronized;
- predict briefly through optical occlusion, then blend toward the configured
  shoulder anchor instead of freezing indefinitely or teleporting;
- restore optical tracking without changing the selected gameplay profile or
  swapping the configured hands; and
- suppress confidence-sensitive interaction while retaining the ordinary
  trigger/button fallback paths.

Portable tests cover full-depth pose propagation, inverted orientation,
player-space rotation, short optical prediction, loss blending, confidence
gating, and deterministic replay. A later physical-console pass must measure
the usable depth volume, inversion stability, occlusion recovery, calibration
flow, and tracking-to-render latency against recorded behavior. Video may be
used as the first comparison artifact. A legally dumped title may be examined
only if that black-box pass leaves a specific behavior unresolved; license and
key material must not be collected.
