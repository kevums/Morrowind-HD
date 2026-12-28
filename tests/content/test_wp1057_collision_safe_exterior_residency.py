from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/"
    "wp1057-ps3-collision-safe-exterior-residency.patch"
)


class CollisionSafeExteriorResidencyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.added = "\n".join(
            line[1:]
            for line in cls.overlay.splitlines()
            if line.startswith("+") and not line.startswith("+++")
        )

    def test_keeps_nearby_actors_ahead_of_static_references(self) -> None:
        self.assertIn("std::count_if", self.added)
        self.assertIn("if (leftActor != rightActor)", self.overlay)
        self.assertIn("return leftActor", self.overlay)

    def test_restores_radial_order_for_static_collision_support(self) -> None:
        self.assertIn(
            "return distanceSquared(left) < distanceSquared(right)",
            self.overlay,
        )
        self.assertNotIn("leftCorridor < rightCorridor", self.added)
        self.assertNotIn("nearbyActorPositions", self.added)

    def test_runtime_trace_distinguishes_the_policy(self) -> None:
        self.assertIn("corridor_priority=0 radial_priority=1", self.overlay)
        self.assertIn("radial_distance_squared=%.3f", self.overlay)

    def test_keeps_the_existing_sixteen_reference_memory_bound(self) -> None:
        self.assertNotIn("ps3ExteriorMaximumInitialReferences =", self.overlay)
        self.assertNotIn("maximumRetained =", self.overlay)


if __name__ == "__main__":
    unittest.main()
