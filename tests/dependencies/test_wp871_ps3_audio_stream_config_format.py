from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp871-ps3-audio-stream-config-format.patch"


class Wp871Ps3AudioStreamConfigFormatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = PATCH.read_text(encoding="utf-8")

    def test_psl1ght_printf_uses_supported_unsigned_formats(self) -> None:
        self.assertIn("buffers=%u buffer_bytes=%u queue_bytes=%u", self.patch)
        self.assertIn("static_cast<unsigned>(mBuffers.size())", self.patch)
        self.assertIn("static_cast<unsigned>(mBufferSize)", self.patch)
        self.assertIn("mBuffers.size() * static_cast<std::size_t>(mBufferSize)", self.patch)
        self.assertNotIn("+        std::printf(\"OPENMW_PS3_AUDIO_STREAM_CONFIG schema=1 buffers=%zu", self.patch)


if __name__ == "__main__":
    unittest.main()
