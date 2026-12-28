"""Codex's host test of the compact queue (splitscreen/perf/lab/prefix/test.py) on the shipped renderer text (WSL).

  python3 -B claude/v537/queue/test.py [--sanitize]
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / 'splitscreen'), str(ROOT / 'splitscreen/perf')]
import fit
from hashlib import sha256
from lab.prefix import test, typed
from perf.queue import compact


def main():
    text = fit.SHIPPED.read_bytes().decode()
    middle, code = fit.both(text)
    for name in ('submitRouted', 'submitUi'):
        assert compact.method(code, name) == compact.method(middle, name)
    for check, bad in [(fit.transform, code), (fit.transform, text + '\n'),
                       (typed.audit, code + '\n mDeferredStereoUiPackets[53];'),
                       (typed.audit, code.replace('index < typedCount;', 'index < packetCount;')),
                       (typed.audit, code.replace('if (index < CompactQueue::Prefix)', 'if (true)')),
                       (typed.audit, code.replace('claudeTraceStage("ui");', 'test(packet.material);'))]:
        try:
            check(bad)
        except ValueError:
            continue
        raise AssertionError('a broken text was accepted')
    print('Source checked', sha256(code.encode()).hexdigest(), flush=True)
    test.host(test.fixture(code), '--sanitize' in sys.argv)


if __name__ == '__main__':
    assert __debug__
    main()
