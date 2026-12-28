from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = (
    ROOT
    / "overlays"
    / "openscenegraph-3.6.5"
    / "wp590-guard-null-fbo-status-query.patch"
)


class Wp590FirstRenderBoundaryEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")

    def test_osg_error_report_does_not_call_a_null_fbo_entry_point(self) -> None:
        self.assertIn("diff --git a/src/osgUtil/RenderStage.cpp", self.overlay)
        self.assertIn("if ( ext && ext->glCheckFramebufferStatus )", self.overlay)
        self.assertEqual(
            self.overlay.count(
                "ext->glCheckFramebufferStatus(GL_FRAMEBUFFER_EXT)"
            ),
            1,
        )
        self.assertIn("optional status-query entry point is null", self.overlay)


if __name__ == "__main__":
    unittest.main()
