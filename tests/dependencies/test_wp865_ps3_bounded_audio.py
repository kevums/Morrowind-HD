from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp865Ps3BoundedAudioTest(unittest.TestCase):
    def test_efx_suppression_is_ps3_only_and_basic_openal_remains(self) -> None:
        patch = (
            ROOT
            / "overlays"
            / "openmw-0.51.0"
            / "wp865-ps3-bounded-audio.patch"
        ).read_text(encoding="utf-8")
        self.assertIn("#ifdef __PSL1GHT__", patch)
        self.assertIn("ALC.EXT_EFX = false", patch)
        self.assertIn(
            'ALC.EXT_EFX = alcIsExtensionPresent(mDevice, "ALC_EXT_EFX")',
            patch,
        )
        self.assertNotIn("alcOpenDevice", patch)
        self.assertNotIn("alGenSources", patch)


if __name__ == "__main__":
    unittest.main()
