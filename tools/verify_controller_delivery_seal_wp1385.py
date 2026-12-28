"""Rehash the signed delivery, visual evidence, retry derivation and frozen inputs."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    output = ROOT/'reports/input/wp1385-delivery-seal-v1.json'
    assert not output.exists()
    checked = {}

    def watch(name, expected=None):
        name = str(name).replace('\\','/')
        if name.startswith('/mnt/f/'):
            name = 'F:/'+name[len('/mnt/f/'):]
        path = Path(name)
        if not path.is_absolute():
            path = ROOT/path
        path = path.resolve(strict=True)
        assert path.is_relative_to(ROOT)
        data = path.read_bytes()
        value = hashlib.sha256(data).hexdigest()
        assert expected is None or value == expected, str(path)
        checked[path.relative_to(ROOT).as_posix()] = value
        return data

    audit = json.loads(watch('reports/input/wp1385-hardware-package.json'))
    visual = json.loads(watch('reports/input/wp1385-new-game-visual-v1.json'))
    review = json.loads(watch('reports/input/wp1385-new-game-review-v1.json'))
    retry = json.loads(watch('reports/input/wp1385-retry-tool-derivation-v1.json'))
    assert audit['raw_package_verified'] and audit['source_and_package_stage_unchanged']
    assert visual['framebuffer_inspected'] and visual['starting_ship_visible']
    assert review['closed_and_audited'] and review['helper_completion_rechecked']
    assert not audit['original_runner_passed'] and not review['original_runner_passed']
    assert audit['original_emulator_checks_passed'] == review['original_checks_passed'] == 49
    assert not audit['hardware_freeze_resolved'] and not audit['hardware_fps_verified']
    assert not audit['stereo_retested_on_this_image']
    for record in (audit,visual,review):
        for name,value in record['checked_files_sha256'].items():
            watch(name,value)
    watch(audit['final_package'],audit['final_package_sha256'])
    assert retry['passed'] and not retry['original_runtime_result_modified']
    assert not retry['original_tools_modified']
    for target,value in retry['outputs_sha256'].items():
        changes = [c for c in retry['replacements'] if c['target'] == target]
        source = changes[0]['source']
        text = watch(source,retry['sources_sha256'][source]).decode().replace('\r\n','\n')
        for row in changes:
            assert text.count(row['old']) == row['count']
            text = text.replace(row['old'],row['new'])
        assert text.encode() == watch(target,value)
    watch('tools/derive_controller_retry_review_wp1385.py',retry['deriver_sha256'])
    inputs = json.loads(watch('reports/input/wp1385-new-game-inputs-v1.json'))
    for name,value in inputs.items():
        watch(name,value)
    watch(__file__)
    result = dict(work_package='WP-1385',passed=True,version='02.47',
        package_sha256=audit['final_package_sha256'],package_bytes=audit['final_package_bytes'],
        visual_and_package_evidence_rehashed=True,original_runtime_failure_preserved=True,
        retry_tools_reconstructed=3,frozen_inputs_unchanged=len(inputs),
        hardware_freeze_resolved=False,physical_ps3_evidence=False,
        production_baseline_promoted=False,checked_files_sha256=checked)
    output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps({k:v for k,v in result.items() if k != 'checked_files_sha256'},indent=2))


if __name__ == '__main__':
    main()
