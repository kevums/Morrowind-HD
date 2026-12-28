from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/"
    "wp1058-ps3-collision-skeleton-residency.patch"
)


class CollisionSkeletonResidencyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.added = "\n".join(
            line[1:]
            for line in cls.overlay.splitlines()
            if line.startswith("+") and not line.startswith("+++")
        )

    def test_prioritizes_only_the_owned_chargen_collision_skeleton(self) -> None:
        for reference_id in (
            "CharGen_ship_trapdoor",
            "CharGenCollision - extra",
            "chargen boat",
            "chargen_plank",
            "ex_de_docks_center",
            "ex_de_docks_end",
        ):
            self.assertIn(reference_id, self.added)
        self.assertNotIn("Furn_De_Rope_06_UNIQUE", self.added)
        self.assertNotIn("Sound_Boat_Creak00", self.added)

    def test_keeps_actors_then_skeleton_then_radial_fallback(self) -> None:
        self.assertIn("if (leftActor != rightActor)", self.overlay)
        self.assertIn("if (leftCollisionSkeleton != rightCollisionSkeleton)", self.added)
        self.assertIn("return leftCollisionSkeleton", self.added)
        self.assertIn("return leftRoute < rightRoute", self.added)
        self.assertIn("return distanceSquared(left) < distanceSquared(right)", self.overlay)

    def test_retains_twenty_instead_of_all_fifty_two_references(self) -> None:
        self.assertIn("ps3ExteriorMaximumInitialReferences = 20", self.added)
        self.assertNotIn("ps3ExteriorMaximumInitialReferences = 52", self.added)

    def test_runtime_trace_names_the_collision_policy(self) -> None:
        self.assertIn("collision_skeleton=%u", self.added)
        self.assertIn("skeleton_priority=1", self.added)
        self.assertIn("route_priority=1 radial_fallback=1", self.added)
        self.assertIn("route_distance_squared=%.3f", self.added)


if __name__ == "__main__":
    unittest.main()
