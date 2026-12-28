#!/usr/bin/env python3
"""Extract byte-counted shader definitions only from audited CLOSED evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import re


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assessment', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    assessment = json.loads(args.assessment.read_bytes())
    assert assessment['restored_and_audited']
    checked = assessment['checked_files_sha256']
    for p, expected in checked.items():
        assert sha(Path(p)) == expected, p
    evidence = Path(assessment['evidence'])
    audit = json.loads((evidence / 'post-run-payload-audit.json').read_bytes())
    runner = json.loads((evidence / 'wp1310-runner-result.json').read_bytes())
    assert audit['selected_rpcs3_stopped'] and audit['passed']
    assert runner['runtime_stopped'] and runner['input_state_restored']
    assert runner['expected_eboot_sha256'] == assessment['eboot_sha256']
    tty = (evidence / 'TTY.log').read_bytes()
    marker = b'OPENMW_PS3_LOCAL_MAP_SHADER_SOURCE_BEGIN'
    pattern = re.compile(rb'^' + marker + rb' sha=([0-9a-f]{64}) index=(\d+) type=(\d+) bytes=(\d+) complete=([01])\r?\n', re.M)
    matches = list(pattern.finditer(tty))
    assert len(matches) == tty.count(marker), 'Unrecognized source record'
    assert len(matches) <= 64
    total = 0
    entries = []
    output = args.output_root.resolve()
    assert not output.exists()
    # Validate every framing boundary before creating any extracted files.
    for match in matches:
        permutation, index, stage, count, complete = match.groups()
        count = int(count)
        total += count
        assert total <= 1024 * 1024
        end = match.end() + count
        assert tty[end:].startswith(b'\nOPENMW_PS3_LOCAL_MAP_SHADER_SOURCE_END'), 'Interleaved or truncated shader record'
        source = tty[match.end():end]
        name = '%s-%s-%s.glsl' % (permutation.decode(), index.decode(), stage.decode())
        assert name not in {row[0] for row in entries}, 'Duplicate shader slot'
        entries.append((name, source, dict(permutation_sha256=permutation.decode(), index=int(index),
            stage=int(stage), bytes=count, complete=complete == b'1', source_sha256=hashlib.sha256(source).hexdigest())))
    output.mkdir(parents=True)
    rows = []
    for name, source, row in entries:
        path = output / name
        path.write_bytes(source)
        row['path'] = str(path)
        rows.append(row)
    report = dict(work_package='WP-1364', closed_and_audited=True,
        assessment=str(args.assessment.resolve()), assessment_sha256=sha(args.assessment),
        eboot_sha256=assessment['eboot_sha256'], tty_sha256=sha(evidence / 'TTY.log'),
        source_records=len(rows), source_bytes=total, shaders=rows, render_acceptance=False)
    (output / 'result.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print('WP1364_CLOSED_SHADER_EXTRACTION records=%d bytes=%d' % (len(rows), total))


if __name__ == '__main__':
    main()
