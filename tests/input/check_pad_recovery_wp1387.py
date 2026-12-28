"""Check bounded host sharing-error handling and command-prefix preservation."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('recovery', ROOT/'scripts/wp1387-vgamepad-recovery.py')
recovery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recovery)


class Source:
    def __init__(self, failures): self.failures, self.calls = failures, 0
    def read_bytes(self):
        self.calls += 1
        if self.calls <= self.failures: raise PermissionError('injected sharing conflict')
        return b'command'


with patch.object(recovery.time, 'sleep'):
    source = Source(2)
    assert recovery.read_host_command(source, 4) == b'command' and source.calls == 3
    source = Source(20)
    try: recovery.read_host_command(source, 4)
    except PermissionError: pass
    else: raise AssertionError('Persistent access failure accepted')
    assert source.calls == 4
with tempfile.TemporaryDirectory(prefix='wp1387-pad-') as directory:
    root = Path(directory)
    raw = json.dumps(dict(sequence=1, kind='button')).encode()
    (root/'0001.json').write_bytes(raw)
    receipt = dict(sequence=1, command_sha256=hashlib.sha256(raw).hexdigest(),
                   axes_neutral_after=True, guest_log_read=False)
    (root/'0001.done.json').write_text(json.dumps(receipt))
    assert recovery.completed_prefix(root, 1) == 1
    (root/'0001.json').write_bytes(raw+b' ')
    try: recovery.completed_prefix(root, 1)
    except AssertionError: pass
    else: raise AssertionError('Changed completed command accepted')
print('WP1387_PAD_RECOVERY_TEST_PASS transient_retry persistent_denial prefix_integrity no_replay')
