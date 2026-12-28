#!/usr/bin/env python3
"""Tests for the deterministic user-owned PS3 content pipeline."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import ps3_content_tool as content_tool  # noqa: E402


def component(
    component_id: str,
    *,
    kind: str,
    layer: int,
    content_mode: str,
    content: list[str] | None,
) -> dict[str, object]:
    return {
        "id": component_id,
        "display_name": component_id.replace("_", " ").title(),
        "kind": kind,
        "required": True,
        "layer": layer,
        "distribution": "user_supplied_only",
        "content_mode": content_mode,
        "content": content,
    }


def write_profile(path: Path, components: list[dict[str, object]]) -> None:
    profile = {
        "schema_version": 1,
        "profile_id": "synthetic-complete-v1",
        "layout_version": 1,
        "description": "synthetic test only",
        "fallback_archives": [
            "Morrowind.bsa",
            "Tribunal.bsa",
            "Bloodmoon.bsa",
        ],
        "components": components,
    }
    path.write_text(json.dumps(profile, indent=2) + "\n", encoding="utf-8")


def write_goty(install_root: Path) -> Path:
    data_files = install_root / "Data Files"
    data_files.mkdir(parents=True)
    for index, name in enumerate(content_tool.GOTY_REQUIRED_FILES):
        (data_files / name).write_bytes(f"synthetic-{index}-{name}".encode("ascii"))
    return data_files


def complete_components() -> list[dict[str, object]]:
    return [
        component(
            "goty",
            kind="goty",
            layer=0,
            content_mode="explicit",
            content=["Morrowind.esm", "Tribunal.esm", "Bloodmoon.esm"],
        ),
        component(
            "test_mod",
            kind="mod",
            layer=10,
            content_mode="explicit",
            content=["Example.esp"],
        ),
    ]


class Ps3ContentToolTest(unittest.TestCase):
    def test_certified_profile_reports_missing_mods_without_source_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            temp = Path(temporary)
            install = temp / "Morrowind"
            write_goty(install)
            report, _, _ = content_tool.build_audit(
                ROOT / "config" / "content-profile-v1.json",
                [f"goty={install}"],
            )

            encoded = json.dumps(report, sort_keys=True)
            self.assertFalse(report["release_ready"])
            self.assertEqual(
                report["content_order"],
                ["Morrowind.esm", "Tribunal.esm", "Bloodmoon.esm"],
            )
            self.assertEqual(len(report["missing_required_components"]), 5)
            self.assertEqual(len(report["unresolved_content_order_components"]), 5)
            self.assertNotIn(str(temp), encoded)
            goty = report["components"][0]
            self.assertTrue(goty["present"])
            self.assertEqual(len(goty["required_goty_files"]), 6)
            self.assertTrue(all(item["sha256"] for item in goty["required_goty_files"]))

    def test_rejects_missing_expansion_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            install = Path(temporary) / "Morrowind"
            data_files = write_goty(install)
            (data_files / "Bloodmoon.bsa").unlink()
            with self.assertRaisesRegex(
                content_tool.ContentToolError, "Bloodmoon.bsa"
            ):
                content_tool.build_audit(
                    ROOT / "config" / "content-profile-v1.json",
                    [f"goty={install}"],
                )

    def test_rejects_unsafe_mod_payload(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            temp = Path(temporary)
            profile = temp / "profile.json"
            write_profile(profile, complete_components())
            install = temp / "Morrowind"
            write_goty(install)
            mod = temp / "mod"
            mod.mkdir()
            (mod / "Example.esp").write_bytes(b"plugin")
            (mod / "installer.exe").write_bytes(b"not-content")

            with self.assertRaisesRegex(content_tool.ContentToolError, "blocked"):
                content_tool.build_audit(
                    profile, [f"goty={install}", f"test_mod={mod}"]
                )

    def test_profile_rejects_ambiguous_layers_and_unreviewed_content_value(self) -> None:
        components = complete_components()
        components[1]["layer"] = 0
        with self.assertRaisesRegex(content_tool.ContentToolError, "duplicate.*layer"):
            content_tool.validate_profile(
                {
                    "schema_version": 1,
                    "profile_id": "bad",
                    "layout_version": 1,
                    "fallback_archives": ["Morrowind.bsa"],
                    "components": components,
                }
            )

        components = complete_components()
        components[1]["content_mode"] = "review_required"
        with self.assertRaisesRegex(content_tool.ContentToolError, "must be null"):
            content_tool.validate_profile(
                {
                    "schema_version": 1,
                    "profile_id": "bad",
                    "layout_version": 1,
                    "fallback_archives": ["Morrowind.bsa"],
                    "components": components,
                }
            )

    def test_complete_lock_stages_override_and_verifies(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            temp = Path(temporary)
            profile = temp / "profile.json"
            write_profile(profile, complete_components())
            install = temp / "Morrowind"
            data_files = write_goty(install)
            (data_files / "Textures").mkdir()
            (data_files / "Textures" / "shared.dds").write_bytes(b"base")
            mod = temp / "mod"
            (mod / "textures").mkdir(parents=True)
            (mod / "Example.esp").write_bytes(b"plugin")
            (mod / "textures" / "SHARED.dds").write_bytes(b"override")

            sources = [f"goty={install}", f"test_mod={mod}"]
            lock, _, _ = content_tool.build_audit(profile, sources)
            self.assertTrue(lock["release_ready"])
            lock_path = temp / "content-lock.json"
            content_tool.write_json(lock_path, lock)
            stage = temp / "stage"
            manifest = content_tool.stage_content(profile, lock_path, sources, stage)

            self.assertEqual(len(manifest["overrides"]), 1)
            self.assertEqual(
                (stage / "content" / "textures" / "SHARED.dds").read_bytes(),
                b"override",
            )
            staged_paths = {
                path.relative_to(stage / "content").as_posix()
                for path in (stage / "content").rglob("*")
                if path.is_file()
            }
            self.assertIn("textures/SHARED.dds", staged_paths)
            self.assertNotIn("Textures/shared.dds", staged_paths)
            self.assertEqual(
                (stage / "openmw.cfg").read_text(encoding="utf-8").splitlines(),
                [
                    'data="content"',
                    "fallback-archive=Morrowind.bsa",
                    "fallback-archive=Tribunal.bsa",
                    "fallback-archive=Bloodmoon.bsa",
                    "content=Morrowind.esm",
                    "content=Tribunal.esm",
                    "content=Bloodmoon.esm",
                    "content=Example.esp",
                ],
            )
            verification = content_tool.verify_stage(stage)
            self.assertTrue(verification["verified"])
            self.assertEqual(verification["files"], 8)

    def test_verify_detects_tampering(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            temp = Path(temporary)
            profile = temp / "profile.json"
            write_profile(profile, complete_components())
            install = temp / "Morrowind"
            write_goty(install)
            mod = temp / "mod"
            mod.mkdir()
            (mod / "Example.esp").write_bytes(b"plugin")
            sources = [f"goty={install}", f"test_mod={mod}"]
            lock, _, _ = content_tool.build_audit(profile, sources)
            lock_path = temp / "lock.json"
            content_tool.write_json(lock_path, lock)
            stage = temp / "stage"
            content_tool.stage_content(profile, lock_path, sources, stage)
            (stage / "content" / "Example.esp").write_bytes(b"tampered")

            with self.assertRaisesRegex(content_tool.ContentToolError, "changed"):
                content_tool.verify_stage(stage)

    def test_stage_rejects_source_change_after_lock(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            temp = Path(temporary)
            profile = temp / "profile.json"
            write_profile(profile, complete_components())
            install = temp / "Morrowind"
            write_goty(install)
            mod = temp / "mod"
            mod.mkdir()
            plugin = mod / "Example.esp"
            plugin.write_bytes(b"plugin-v1")
            sources = [f"goty={install}", f"test_mod={mod}"]
            lock, _, _ = content_tool.build_audit(profile, sources)
            lock_path = temp / "lock.json"
            content_tool.write_json(lock_path, lock)
            plugin.write_bytes(b"plugin-v2")

            with self.assertRaisesRegex(content_tool.ContentToolError, "changed after lock"):
                content_tool.stage_content(
                    profile, lock_path, sources, temp / "stage"
                )

    def test_ps3_absolute_data_path_is_manifested_and_verified(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            temp = Path(temporary)
            profile = temp / "profile.json"
            write_profile(profile, complete_components())
            install = temp / "Morrowind"
            write_goty(install)
            mod = temp / "mod"
            mod.mkdir()
            (mod / "Example.esp").write_bytes(b"plugin")
            sources = [f"goty={install}", f"test_mod={mod}"]
            lock, _, _ = content_tool.build_audit(profile, sources)
            lock_path = temp / "lock.json"
            content_tool.write_json(lock_path, lock)
            stage = temp / "stage"
            manifest = content_tool.stage_content(
                profile,
                lock_path,
                sources,
                stage,
                data_path="/app_home/userdata/openmw/data",
            )

            self.assertEqual(
                manifest["data_path"], "/app_home/userdata/openmw/data"
            )
            self.assertEqual(
                (stage / "openmw.cfg").read_text(encoding="utf-8").splitlines()[0],
                'data="/app_home/userdata/openmw/data"',
            )
            self.assertTrue(content_tool.verify_stage(stage)["verified"])

    def test_config_data_path_rejects_injection_and_parent_traversal(self) -> None:
        for unsafe in ('bad"path', "bad\\path", "bad\npath", "../outside"):
            with self.subTest(path=unsafe):
                with self.assertRaisesRegex(
                    content_tool.ContentToolError, "config data path"
                ):
                    content_tool.validate_config_data_path(unsafe)

    def test_stage_rejects_incomplete_certified_lock(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            temp = Path(temporary)
            install = temp / "Morrowind"
            write_goty(install)
            profile = ROOT / "config" / "content-profile-v1.json"
            sources = [f"goty={install}"]
            lock, _, _ = content_tool.build_audit(profile, sources)
            lock_path = temp / "lock.json"
            content_tool.write_json(lock_path, lock)

            with self.assertRaisesRegex(content_tool.ContentToolError, "incomplete"):
                content_tool.stage_content(
                    profile, lock_path, sources, temp / "stage"
                )

    def test_manifest_paths_cannot_escape_stage(self) -> None:
        for unsafe in ("../outside", "/absolute", r"C:\outside", "bad:name"):
            with self.subTest(path=unsafe):
                with self.assertRaisesRegex(content_tool.ContentToolError, "unsafe"):
                    content_tool._safe_manifest_path(unsafe)


if __name__ == "__main__":
    unittest.main()
