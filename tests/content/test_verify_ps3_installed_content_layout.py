from __future__ import annotations

import json
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import verify_ps3_installed_content_layout as layout  # noqa: E402


class VerifyPs3InstalledContentLayoutTest(unittest.TestCase):
    def make_fixture(self, root: Path) -> tuple[Path, Path, Path, Path, Path]:
        engine = root / "engine"
        (engine / "USRDIR" / "openmw").mkdir(parents=True)
        (engine / "USRDIR" / "EBOOT.BIN").write_bytes(b"engine")
        (engine / "PARAM.SFO").write_bytes(b"engine-sfo")
        (engine / "USRDIR" / "openmw" / "openmw.cfg").write_text(
            'config="?userconfig?"\n'
            "resources=./resources\n"
            "data=./resources/vfs-mw\n",
            encoding="utf-8",
        )
        owner = root / "openmw-goty.cfg"
        owner.write_text(
            'data="/app_home/userdata/openmw/owned-goty-v1/content"\n'
            "fallback-archive=Morrowind.bsa\n"
            "fallback-archive=Tribunal.bsa\n"
            "fallback-archive=Bloodmoon.bsa\n"
            "content=Morrowind.esm\n"
            "content=Tribunal.esm\n"
            "content=Bloodmoon.esm\n",
            encoding="utf-8",
        )
        records = [
            {"path": name, "bytes": index + 10, "sha256": str(index) * 64}
            for index, name in enumerate(
                [
                    "Morrowind.esm",
                    "Morrowind.bsa",
                    "Tribunal.esm",
                    "Tribunal.bsa",
                    "Bloodmoon.esm",
                    "Bloodmoon.bsa",
                ],
                1,
            )
        ]
        lock = root / "lock.json"
        lock.write_text(
            json.dumps(
                {"components": [{"id": "goty", "required_goty_files": records}]}
            ),
            encoding="utf-8",
        )
        data_root = "/USRDIR/userdata/openmw/owned-goty-v1/content"
        lines = [
            "file\t10\t/PARAM.SFO",
            "directory\t0\t/USRDIR",
            "directory\t0\t/USRDIR/config",
            "directory\t0\t/USRDIR/config/openmw",
            f"file\t{owner.stat().st_size}\t/USRDIR/config/openmw/openmw.cfg",
            "directory\t0\t/USRDIR/userdata",
            "directory\t0\t/USRDIR/userdata/openmw",
            "directory\t0\t/USRDIR/userdata/openmw/owned-goty-v1",
            f"directory\t0\t{data_root}",
        ]
        lines.extend(
            f"file\t{record['bytes']}\t{data_root}/{record['path']}"
            for record in records
        )
        inventory = root / "contents.txt"
        inventory.write_text("\n".join(lines) + "\n", encoding="utf-8")
        payload = root / "payload.txt"
        payload_hashes = {
            "/PARAM.SFO": "a" * 64,
            "/USRDIR/config/openmw/openmw.cfg": hashlib.sha256(
                owner.read_bytes()
            ).hexdigest(),
        }
        payload_hashes.update(
            {f"{data_root}/{record['path']}": record["sha256"] for record in records}
        )
        payload.write_text(
            "".join(
                f"{digest}  .{path}\n"
                for path, digest in sorted(payload_hashes.items())
            ),
            encoding="utf-8",
        )
        return engine, inventory, owner, lock, payload

    def test_verifies_composed_engine_and_owned_content_layout(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            fixture = self.make_fixture(Path(temporary))
            result = layout.verify_layout(
                *fixture,
                "/app_home/userdata/openmw/owned-goty-v1/content",
            )
            self.assertTrue(result["verified"])
            self.assertTrue(result["engine_eboot"]["preserved_by_content_overlay"])
            self.assertEqual(result["overlay"]["engine_path_collisions"], ["/PARAM.SFO"])
            self.assertEqual(len(result["owned_data"]["core_files"]), 6)

    def test_rejects_content_overlay_eboot(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            fixture = self.make_fixture(Path(temporary))
            with fixture[1].open("a", encoding="utf-8") as stream:
                stream.write("file\t6\t/USRDIR/EBOOT.BIN\n")
            with self.assertRaisesRegex(layout.LayoutError, "replace EBOOT"):
                layout.verify_layout(
                    *fixture,
                    "/app_home/userdata/openmw/owned-goty-v1/content",
                )

    def test_rejects_wrong_owner_data_path(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            fixture = self.make_fixture(Path(temporary))
            with self.assertRaisesRegex(layout.LayoutError, "does not match"):
                layout.verify_layout(*fixture, "/app_home/wrong")


if __name__ == "__main__":
    unittest.main()
