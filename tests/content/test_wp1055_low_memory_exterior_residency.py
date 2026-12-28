from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/"
    "wp1055-ps3-low-memory-exterior-residency.patch"
)
BASELINE_TTY = ROOT / (
    "reports/runtime/"
    "wp1055-owned-goty-canonical-race-traversal-rpcs3-0016/TTY.log"
)


class LowMemoryExteriorResidencyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.baseline = BASELINE_TTY.read_text(encoding="utf-8")

    def test_baseline_exterior_working_set_exhausts_chargen_memory(self) -> None:
        self.assertIn(
            "residents=52 dormant=264 dynamic=1",
            self.baseline,
        )
        self.assertIn(
            "Error: Failed to create chargen window: std::bad_alloc",
            self.baseline,
        )

    def test_initial_exterior_set_keeps_sixteen_quest_corridor_references(self) -> None:
        self.assertIn(
            "ps3ExteriorMinimumInitialReferences = 8",
            self.overlay,
        )
        self.assertIn(
            "ps3ExteriorMaximumInitialReferences = 16",
            self.overlay,
        )
        self.assertIn("std::min(\n+            std::max(firstOutsideRadius", self.overlay)
        self.assertIn(
            "maximum=%u nearby_actors=%u corridor_priority=1 radial=%u retained=%u",
            self.overlay,
        )

    def test_nearby_actors_are_prioritized_before_static_distance(self) -> None:
        self.assertIn("ptr.getClass().isActor()", self.overlay)
        self.assertIn("distanceSquared(ptr) <= radiusSquared", self.overlay)
        self.assertIn("if (leftActor != rightActor)", self.overlay)
        self.assertIn("return leftActor", self.overlay)
        self.assertIn("if (leftWithinRadius != rightWithinRadius)", self.overlay)
        self.assertIn("return leftWithinRadius", self.overlay)
        self.assertIn("nearbyActorPositions", self.overlay)
        self.assertIn("corridorDistanceSquared", self.overlay)
        self.assertIn("leftCorridor < rightCorridor", self.overlay)
        self.assertIn(
            "OPENMW_PS3_EXTERIOR_INITIAL_REFERENCE_RETAINED schema=1", self.overlay
        )
        self.assertIn("ps3ReferenceIdText(retainedPtr)", self.overlay)

    def test_dynamic_activation_preserves_eight_mib_user_memory_reserve(self) -> None:
        self.assertIn(
            "ps3ExteriorActivationMemoryFloorBytes = 8u * 1024u * 1024u",
            self.overlay,
        )
        self.assertIn("ps3ExteriorActivationsPerUpdate = 1", self.overlay)


if __name__ == "__main__":
    unittest.main()
