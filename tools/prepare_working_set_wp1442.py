"""Layer the pressure-aware streamer over the complete retained WP1441 source."""
import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts/diagnostics'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    assert output.is_relative_to(ART) and not output.exists()
    base = ART / 'wp1441-ui-refinement-source-v1'
    shutil.copytree(base, output)
    header = 'platform/ps3/world/ExteriorWorkingSet.hpp'
    shutil.copyfile(ROOT / header, output / header)
    patch = ROOT / 'overlays/openmw-0.51.0/wp1442-working-set.patch'
    command = ['patch', '--batch', '--forward', '-p1', '-d', str(output), '-i', str(patch)]
    subprocess.run(command + ['--dry-run'], check=True)
    subprocess.run(command, check=True)
    rows = {p.relative_to(output).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in output.rglob('*') if p.is_file()}
    (output / 'source-manifest-wp1442.json').write_text(json.dumps(rows, indent=2) + '\n')


if __name__ == '__main__':
    main()
