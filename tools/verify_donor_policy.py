#!/usr/bin/env python3
"""Verify WP-090 donor pins, drift, and reuse-policy invariants."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git(root: Path, *arguments: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *arguments],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    return result.stdout.strip()


def local_snapshot_hashes(repository: Path) -> dict[str, str]:
    snapshot = json.loads(
        (repository / "reports" / "quake2-ps3" / "reuse_candidate_manifest.json").read_text(encoding="utf-8")
    )
    result: dict[str, str] = {}
    for candidate in snapshot["candidates"]:
        source_hash = candidate.get("source_sha256")
        if source_hash:
            result[str(candidate["source_path"])] = str(source_hash)
        for name, value in candidate.get("source_sha256_by_file", {}).items():
            result[f"{str(candidate['source_path']).rstrip('/')}/{name}"] = str(value)
    return result


def verify_public(policy: dict[str, Any], public_root: Path) -> list[str]:
    problems: list[str] = []
    expected = policy["sources"]["public"]
    actual_commit = git(public_root, "rev-parse", "HEAD")
    actual_tree = git(public_root, "rev-parse", "HEAD^{tree}")
    if actual_commit != expected["commit"]:
        problems.append(f"public commit mismatch: expected {expected['commit']}, got {actual_commit}")
    if actual_tree != expected["tree"]:
        problems.append(f"public tree mismatch: expected {expected['tree']}, got {actual_tree}")
    license_hash = sha256(public_root / "LICENSE")
    if license_hash != expected["license_file_sha256"]:
        problems.append("public LICENSE hash mismatch")
    for component in policy["components"]:
        if component["source"] != "public":
            continue
        source_path = public_root / component["source_path"]
        if "source_sha256" in component and sha256(source_path) != component["source_sha256"]:
            problems.append(f"public source hash mismatch: {component['id']}")
        if "source_tree" in component:
            actual = git(public_root, "rev-parse", f"HEAD:{component['source_path'].rstrip('/')}")
            if actual != component["source_tree"]:
                problems.append(f"public subtree mismatch: {component['id']}")
    return problems


def inspect_local(policy: dict[str, Any], repository: Path, local_root: Path) -> tuple[list[str], list[dict[str, Any]]]:
    problems: list[str] = []
    drift: list[dict[str, Any]] = []
    expected_commit = policy["sources"]["local"]["commit"]
    actual_commit = git(local_root, "rev-parse", "HEAD")
    if actual_commit != expected_commit:
        problems.append(f"local ancestor mismatch: expected {expected_commit}, got {actual_commit}")

    snapshot_hashes = local_snapshot_hashes(repository)
    for relative, audited_hash in sorted(snapshot_hashes.items()):
        path = local_root / relative
        if not path.is_file():
            drift.append({"path": relative, "audited_sha256": audited_hash, "status": "missing"})
            continue
        current_hash = sha256(path)
        drift.append(
            {
                "path": relative,
                "audited_sha256": audited_hash,
                "current_sha256": current_hash,
                "status": "matches_snapshot" if current_hash == audited_hash else "drifted_since_snapshot",
            }
        )
    return problems, drift


def verify_policy_invariants(policy: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    allowed = set(policy["policy"]["allowed_dispositions"])
    for component in policy["components"]:
        disposition = component["disposition"]
        if disposition not in allowed:
            problems.append(f"invalid disposition {disposition}: {component['id']}")
        if component["source"] == "local" and disposition not in {"concept_only", "do_not_reuse"}:
            problems.append(f"local component exceeds concept-only ceiling: {component['id']}")
        if disposition == "attributed_copy":
            problems.append(f"attributed copy is not authorized in WP-090: {component['id']}")
    if policy["policy"]["literal_copy_allowed"]:
        problems.append("WP-090 must not authorize literal copying")
    return problems


def write_markdown(report: dict[str, Any], path: Path) -> None:
    lines = [
        "# WP-090 Donor Policy Verification",
        "",
        f"Status: `{report['status']}`",
        f"Public donor: `{report['public']['commit']}`",
        f"Local ancestor: `{report['local']['commit']}`",
        "",
        "## Dispositions",
        "",
        "| Component | Source | Disposition | Destination |",
        "|---|---|---|---|",
    ]
    for component in report["components"]:
        lines.append(
            f"| `{component['id']}` | `{component['source']}` | `{component['disposition']}` | {component['destination']} |"
        )
    lines.extend(["", "## Local snapshot drift", "", "| Path | Status |", "|---|---|"])
    for item in report["local"]["snapshot_drift"]:
        lines.append(f"| `{item['path']}` | `{item['status']}` |")
    lines.extend(
        [
            "",
            "## Enforcement result",
            "",
            "No literal copy is authorized. Public direct-RSX initialization/present behavior may be reimplemented",
            "clean-room against platform APIs. Public shader packaging is concept-only; public heuristic upload reuse",
            "and the Quake frontend are prohibited. The mutable local tree is capped at concept-only, with local shaders",
            "and Move code explicitly marked do-not-reuse. Drift does not update or invalidate the WP-015 snapshot; it",
            "demonstrates why exact hashes, independent requirements, and original implementation tests are required.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    repository = Path(__file__).resolve().parents[1]
    parser.add_argument("--policy", type=Path, default=repository / "config" / "donor-policy.json")
    parser.add_argument("--public-root", type=Path, required=True)
    parser.add_argument("--local-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=repository / "reports" / "donors")
    args = parser.parse_args()

    policy = json.loads(args.policy.read_text(encoding="utf-8"))
    problems = verify_policy_invariants(policy)
    problems.extend(verify_public(policy, args.public_root.resolve()))
    local_problems, drift = inspect_local(policy, repository, args.local_root.resolve())
    problems.extend(local_problems)
    report: dict[str, Any] = {
        "schema_version": 1,
        "work_package": "WP-090",
        "status": "verified" if not problems else "failed",
        "public": {
            "commit": policy["sources"]["public"]["commit"],
            "tree": policy["sources"]["public"]["tree"],
            "verification": "exact_commit_tree_license_and_component_pins",
        },
        "local": {
            "commit": policy["sources"]["local"]["commit"],
            "reuse_ceiling": policy["sources"]["local"]["reuse_ceiling"],
            "snapshot_drift": drift,
        },
        "components": [
            {
                "id": item["id"],
                "source": item["source"],
                "disposition": item["disposition"],
                "destination": item["destination"],
            }
            for item in policy["components"]
        ],
        "problems": problems,
    }

    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    json_path = output / "donor-policy-verification.json"
    markdown_path = output / "donor-policy-verification.md"
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    write_markdown(report, markdown_path)
    print(f"Wrote {json_path}")
    print(f"Wrote {markdown_path}")
    print(f"status={report['status']} local_drift={sum(item['status'] != 'matches_snapshot' for item in drift)}")
    for problem in problems:
        print(f"ERROR: {problem}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
