from __future__ import annotations

import argparse
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import verify_ps3_raw_pkg  # noqa: E402


class VerifyPs3RawPkgTest(unittest.TestCase):
    def test_safe_package_path(self) -> None:
        self.assertEqual(
            verify_ps3_raw_pkg.safe_package_path(
                "/USRDIR/userdata/openmw/owned-goty-v1/content/Morrowind.esm"
            ),
            "/USRDIR/userdata/openmw/owned-goty-v1/content/Morrowind.esm",
        )
        for unsafe in ("USRDIR/file", "/USRDIR/../file", "", "relative"):
            with self.subTest(path=unsafe):
                with self.assertRaisesRegex(ValueError, "unsafe package path"):
                    verify_ps3_raw_pkg.safe_package_path(unsafe)

    def test_canonical_package_path_normalizes_raw_pkg_names(self) -> None:
        self.assertEqual(
            verify_ps3_raw_pkg.canonical_package_path("PARAM.SFO"),
            "/PARAM.SFO",
        )
        self.assertEqual(
            verify_ps3_raw_pkg.canonical_package_path("/USRDIR/config/openmw"),
            "/USRDIR/config/openmw",
        )
        for unsafe in ("../PARAM.SFO", "USRDIR/../PARAM.SFO", ""):
            with self.subTest(path=unsafe):
                with self.assertRaisesRegex(ValueError, "unsafe package path"):
                    verify_ps3_raw_pkg.canonical_package_path(unsafe)

    def test_expected_and_forbidden_inventory(self) -> None:
        paths = {"/PARAM.SFO", "/USRDIR/config/openmw/openmw.cfg"}
        verify_ps3_raw_pkg.verify_expectations(
            paths, ["/PARAM.SFO"], ["/USRDIR/EBOOT.BIN"]
        )
        with self.assertRaisesRegex(ValueError, "missing expected"):
            verify_ps3_raw_pkg.verify_expectations(
                paths, ["/missing"], ["/USRDIR/EBOOT.BIN"]
            )
        with self.assertRaisesRegex(ValueError, "forbidden"):
            verify_ps3_raw_pkg.verify_expectations(
                paths | {"/USRDIR/EBOOT.BIN"},
                ["/PARAM.SFO"],
                ["/USRDIR/EBOOT.BIN"],
            )
        with self.assertRaisesRegex(ValueError, "unsafe package path"):
            verify_ps3_raw_pkg.verify_expectations(
                paths, ["/PARAM.SFO"], ["USRDIR/EBOOT.BIN"]
            )

    def test_expected_file_prefix_parser(self) -> None:
        expected_sha256 = (
            "2e1188928bc2fd931f28f1178f66f6f0"
            "277f611c266027fb7fa07d93b23bce7c"
        )
        self.assertEqual(
            verify_ps3_raw_pkg.parse_expected_file_prefix(
                f"/USRDIR/EBOOT.BIN=18562048:{expected_sha256.upper()}"
            ),
            ("/USRDIR/EBOOT.BIN", 18562048, expected_sha256),
        )
        self.assertEqual(
            verify_ps3_raw_pkg.parse_expected_file_prefix(
                f"USRDIR/EBOOT.BIN=18562048:{expected_sha256}"
            )[0],
            "/USRDIR/EBOOT.BIN",
        )

        invalid = (
            "/USRDIR/EBOOT.BIN",
            "/USRDIR/EBOOT.BIN=18562048",
            f"/USRDIR/../EBOOT.BIN=18562048:{expected_sha256}",
            f"/USRDIR/EBOOT.BIN=0:{expected_sha256}",
            f"/USRDIR/EBOOT.BIN=-1:{expected_sha256}",
            f"/USRDIR/EBOOT.BIN=bytes:{expected_sha256}",
            "/USRDIR/EBOOT.BIN=1:not-a-sha256",
        )
        for value in invalid:
            with self.subTest(value=value):
                with self.assertRaises(argparse.ArgumentTypeError):
                    verify_ps3_raw_pkg.parse_expected_file_prefix(value)


if __name__ == "__main__":
    unittest.main()
