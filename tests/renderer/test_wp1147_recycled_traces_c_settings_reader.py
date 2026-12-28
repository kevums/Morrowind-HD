from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class Wp1147RecycledTracesCSettingsReaderTest(unittest.TestCase):
    def test_runtime_reuses_known_writable_physical_trace_files(self) -> None:
        source = (
            ROOT / "platform/ps3/renderer/GameShellBootstrap.cpp"
        ).read_text(encoding="utf-8")
        self.assertIn("schema=2 build=1147", source)
        self.assertIn("if (variant >= 1149)", source)
        self.assertIn("openmw_ps3_wp951_parse_options_trace.txt", source)
        self.assertIn("openmw_ps3_wp951_exception.txt", source)
        self.assertIn("openmw_ps3_wp665_combined_load.txt", source)
        self.assertIn("recycled_file=wp665", source)

    def test_openmw_reader_uses_c_file_memory_stream_on_ps3(self) -> None:
        patch = (
            ROOT
            / "overlays/openmw-0.51.0/"
            "wp1147-ps3-recycled-traces-c-settings-reader.patch"
        ).read_text(encoding="utf-8")
        self.assertIn('std::fopen(file.c_str(), "rb")', patch)
        self.assertIn("std::fread(nativeData.data()", patch)
        self.assertIn("std::istringstream nativeStream(nativeData)", patch)
        self.assertIn("std::istreambuf_iterator<char>(stream.get())", patch)
        self.assertIn("ParserCFileBytes", patch)
        self.assertIn("OpenMW-WP1147", patch)


if __name__ == "__main__":
    unittest.main()
