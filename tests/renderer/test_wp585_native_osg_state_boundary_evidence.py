from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
BOUNDARY = ROOT / "platform" / "ps3" / "renderer" / "LegacyGlRsxBoundary.cpp"
OVERLAY = (
    ROOT
    / "overlays"
    / "openscenegraph-3.6.5"
    / "wp585-native-osg-state-skip-legacy-apply.patch"
)
REPORT = ROOT / "reports" / "dependencies" / "wp585-native-osg-state-boundary.md"


class Wp585NativeOsgStateBoundaryEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.boundary = BOUNDARY.read_text(encoding="utf-8")
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.report = REPORT.read_text(encoding="utf-8")

    def test_native_osg_apply_guards_are_ps3_only(self) -> None:
        self.assertIn("diff --git a/src/osg/Material.cpp", self.overlay)
        self.assertIn("void Material::apply", self.overlay)
        self.assertIn("diff --git a/src/osg/Program.cpp", self.overlay)
        self.assertIn("void Program::apply", self.overlay)
        self.assertIn("diff --git a/src/osg/Texture2D.cpp", self.overlay)
        self.assertIn("void Texture2D::apply", self.overlay)
        self.assertIn("diff --git a/src/osg/State.cpp", self.overlay)
        self.assertIn("diff --git a/src/osg/VertexArrayState.cpp", self.overlay)
        self.assertIn("struct VertexAttribArrayDispatch", self.overlay)
        self.assertEqual(self.overlay.count("#if defined(__PSL1GHT__)"), 10)
        self.assertIn("State::Color has no callable", self.overlay)
        self.assertIn("_isVertexArrayObjectSupported = false", self.overlay)
        self.assertIn("_isVertexBufferObjectSupported = false", self.overlay)
        self.assertIn("vertex-attrib extension entries are not callable", self.overlay)
        self.assertIn("finite RSX shader", self.overlay)
        self.assertIn("native\n+    // RSX resources", self.overlay)

    def test_capability_queries_match_the_native_feature_set(self) -> None:
        self.assertIn("constexpr GLenum MaxTexture3DSize = 0x8073", self.boundary)
        self.assertIn("constexpr GLenum MaxArrayTextureLayers = 0x88ff", self.boundary)
        self.assertIn("case MaxTexture3DSize: *output = 0; return;", self.boundary)
        self.assertIn("case MaxArrayTextureLayers: *output = 0; return;", self.boundary)
        self.assertNotIn("OPENMW_PS3_LEGACY_GL_ERROR", self.boundary)
        self.assertNotIn("OPENMW_PS3_LEGACY_GL_CALLER", self.boundary)

    def test_evidence_keeps_diagnostic_and_production_claims_separate(self) -> None:
        self.assertIn("fatal_lines=0", self.report)
        self.assertIn("OPENMW_PS3_PREGAME_AUTOMATION=OFF", self.report)
        self.assertIn("intended user-driven production boundary", self.report)
        self.assertIn("does not yet prove a presented", self.report)


if __name__ == "__main__":
    unittest.main()
