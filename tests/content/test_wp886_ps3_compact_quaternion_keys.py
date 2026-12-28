from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays" / "openmw-0.51.0" / "wp886-ps3-compact-quaternion-keys.patch"


class Ps3CompactQuaternionKeysPatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = PATCH.read_text(encoding="utf-8")

    def test_specialization_is_ps3_only(self) -> None:
        self.assertIn("#if defined(__PSL1GHT__)", self.text)
        self.assertIn("struct KeyT<osg::Quat>", self.text)
        self.assertIn("osg::Quat mValue;", self.text)

    def test_quaternion_specialization_omits_unused_tangents(self) -> None:
        specialization = self.text.split("struct KeyT<osg::Quat>", 1)[1].split("};", 1)[0]
        self.assertNotIn("mInTan", specialization)
        self.assertNotIn("mOutTan", specialization)

    def test_tcb_construction_accepts_compact_quaternion_key(self) -> None:
        self.assertIn("if constexpr (std::is_same_v<T, osg::Quat>)", self.text)
        self.assertIn("KeyType{ std::move(tcbKey.mValue) }", self.text)
        self.assertIn("std::move(tcbKey.mInTan)", self.text)


if __name__ == "__main__":
    unittest.main()
