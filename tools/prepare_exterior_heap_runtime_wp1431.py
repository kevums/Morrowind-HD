"""Derive the candidate runner without altering the active baseline session."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def main():
    pairs = [
        ('tools/prepare_transition_selection_wp1431.py', 'tools/prepare_exterior_heap_selection_wp1431.py'),
        ('scripts/run-transition-reproduction-rpcs3-wp1431.ps1', 'scripts/run-exterior-heap-rpcs3-wp1431.ps1'),
        ('scripts/invoke-transition-reproduction-wp1431.ps1', 'scripts/invoke-exterior-heap-wp1431.ps1'),
    ]
    receipts = []
    for source, target in pairs:
        src, dst = ROOT/source, ROOT/target
        assert not dst.exists()
        text = src.read_text()
        if source.startswith('tools/'):
            text = text.replace('W1430', 'W1431')
        elif '/run-' in source:
            text = text.replace('1430', '1431')
            text = text.replace('wp1431-owner-save-v1', 'wp1430-owner-save-v1')
            text = text.replace('prepare_transition_selection_wp1431.py', 'prepare_exterior_heap_selection_wp1431.py')
            text = text.replace('WP-1431-TRANSITION-REPRODUCTION', 'WP-1431-EXTERIOR-HEAP')
            text = text.replace('wp1431-transition-result.json', 'wp1431-exterior-heap-result.json')
        else:
            text = text.replace('transition-reproduction', 'exterior-heap')
            text = text.replace('wp1431-transition-session', 'wp1431-exterior-heap-session')
            text = text.replace('WP1431 actual repeated door transitions on WP1430', 'WP1431 heap admission repeated door transitions')
            text = text.replace('wp1430-exterior-recovery-hardware-v1', 'wp1431-exterior-heap-fixture-v1')
            text = text.replace('wp1430-exterior-recovery', 'wp1431-exterior-heap')
        dst.write_bytes(text.encode())
        receipts.append(dict(source=source, source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
            target=target, target_sha256=hashlib.sha256(dst.read_bytes()).hexdigest()))
    report = ROOT/'reports/input/wp1431-candidate-runtime-derivation-v1.json'
    assert not report.exists()
    report.write_bytes((json.dumps(receipts, indent=2)+'\n').encode())
    print('WP1431_CANDIDATE_RUNTIME_READY')

if __name__ == '__main__': main()
