import pathlib
import re
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
RUNNER = ROOT / "scripts" / "run-game-shell-rpcs3-wp705.ps1"


class Wp1034Rpcs3DecoderEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = RUNNER.read_text(encoding="utf-8")

    def test_decoder_choice_is_explicit_for_both_modes(self) -> None:
        self.assertIn("$selectedPpuDecoder = if ($PpuDecoder)", self.text)
        self.assertIn("} elseif ($UsePpuInterpreter) {", self.text)
        self.assertIn("$PpuDecoder\n", self.text)
        self.assertIn("'Interpreter (static)'", self.text)
        self.assertIn("'Recompiler (LLVM)'", self.text)
        self.assertIn("('${prefix}' + $selectedPpuDecoder)", self.text)

    def test_active_config_requires_exactly_one_decoder_field(self) -> None:
        self.assertIn("$ppuDecoderConfigMatches.Count -ne 1", self.text)
        self.assertIn("Expected exactly one PPU Decoder setting", self.text)

    def test_effective_config_is_preserved_and_hashed(self) -> None:
        self.assertIn("'effective-config.yml'", self.text)
        self.assertIn("rpcs3_config_sha256_before", self.text)
        self.assertIn("rpcs3_config_sha256_effective", self.text)
        self.assertIn("effective_config_captured", self.text)

    def test_observed_decoder_comes_from_captured_rpcs3_log(self) -> None:
        self.assertIn("$capturedRpcs3Text", self.text)
        self.assertRegex(
            self.text,
            re.compile(
                r"PPU Decoder:\\s\*\(\?<decoder>.*?capturedRpcs3Text",
                re.DOTALL,
            ),
        )
        self.assertIn("ppu_decoder = $ppuDecoderObserved", self.text)

    def test_result_distinguishes_requested_and_observed_decoder(self) -> None:
        self.assertIn("ppu_decoder_requested = $selectedPpuDecoder", self.text)
        self.assertIn(
            "ppu_decoder_request_honored = $ppuDecoderRequestHonored",
            self.text,
        )
        self.assertIn("ppu_decoder_observation_count", self.text)

    def test_decoder_mismatch_fails_the_base_gate(self) -> None:
        passed = self.text.index("$passed = $sessionFinished")
        result = self.text.index("$result = [ordered]@{")
        gate = self.text[passed:result]
        self.assertIn("-and $ppuDecoderRequestHonored", gate)


if __name__ == "__main__":
    unittest.main()
