"""Apply the exported candidate patches to isolated copies of retained baselines."""
from pathlib import Path
import hashlib
import json
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts/diagnostics'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    exported = json.loads((ROOT / 'reports/input/wp1444-exported-source.json').read_text())
    identity = json.loads((ART / 'wp1444-traversal-nativepack-v19/candidate-identity.json').read_text())
    additions = {'platform/ps3/world/' + name for name in
                 ('ExteriorTraversal.hpp', 'HeapGrowthGuard.cpp', 'HeapGrowthGuard.hpp')}
    checks = []
    with tempfile.TemporaryDirectory(prefix='wp1444-patch-verify-') as temporary:
        work = Path(temporary)
        for row in exported['files']:
            target = work / row['path']
            target.parent.mkdir(parents=True, exist_ok=True)
            if row['path'] not in additions:
                target.write_text(Path(row['baseline']).read_text())
        patch = ROOT / 'overlays/openmw-0.51.0/wp1444-traversal.patch'
        assert digest(patch) == exported['patch_sha256']
        result = subprocess.run(['patch', '-p1', '--fuzz=0', '--batch', '-i', str(patch)],
                                cwd=work, text=True, capture_output=True, check=True)
        for row in exported['files']:
            expected = ART / 'wp1444-traversal-source-v16' / row['path']
            assert digest(expected) == row['candidate_sha256']
            assert (work / row['path']).read_text() == expected.read_text(), row['path']
            checks.append(row['path'])
        native = identity['selected_ui_items']['native']['units']
        control = Path(next(row['source'] for row in native if row['name'] == 'control'))
        candidate = Path(next(row['source'] for row in native if row['name'] == 'candidate'))
        target = work / 'MyGUIEngine/src/MyGUI_RenderItem.cpp'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(control.read_text())
        ui_patch = ROOT / 'overlays/mygui/wp1444-hidden-ui-vertices.patch'
        assert digest(ui_patch) == exported['mygui_patch_sha256']
        ui_result = subprocess.run(['patch', '-p1', '--fuzz=0', '--batch', '-i', str(ui_patch)],
                                   cwd=work, text=True, capture_output=True, check=True)
        assert target.read_text() == candidate.read_text()
        checks.append('MyGUIEngine/src/MyGUI_RenderItem.cpp')
    report = dict(passed=True, compared_normalized_text=True, fuzz=0, files=checks,
                  engine_patch_output=result.stdout, mygui_patch_output=ui_result.stdout,
                  eboot_sha256=identity['eboot_sha256'], hardware_qualified=False)
    (ROOT / 'reports/input/wp1444-exported-source-verification.json').write_text(
        json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
