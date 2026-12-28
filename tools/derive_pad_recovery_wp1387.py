"""Derive a resumable host-pad helper without changing the sealed runtime tools."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    source = ROOT/'scripts/wp1387-vgamepad-ui.py'
    output = ROOT/'scripts/wp1387-vgamepad-recovery.py'
    text = source.read_text()

    def replace(before, after):
        nonlocal text
        assert text.count(before) == 1, before
        text = text.replace(before, after)

    replace('\ndef main():', '''
def read_host_command(path, attempts=40):
    # Windows scanners may briefly hold a newly renamed queue file. Only retry
    # access/sharing denial; malformed commands and other I/O failures remain fatal.
    for attempt in range(attempts):
        try:
            return path.read_bytes()
        except PermissionError:
            if attempt + 1 == attempts:
                raise
            time.sleep(.05)


def completed_prefix(directory, count):
    for sequence in range(1, count + 1):
        raw = read_host_command(directory/f'{sequence:04d}.json')
        command = json.loads(raw)
        receipt = json.loads(read_host_command(directory/f'{sequence:04d}.done.json'))
        assert command['sequence'] == receipt['sequence'] == sequence
        assert receipt['command_sha256'] == hashlib.sha256(raw).hexdigest()
        assert receipt['axes_neutral_after'] and not receipt['guest_log_read']
        assert command['kind'] in {'button', 'axes', 'trigger'}
    assert not (directory/f'{count+1:04d}.done.json').exists()
    return count


def main():''')
    replace("    args = parser.parse_args()", "    parser.add_argument('--resume-after', type=int, required=True)\n    args = parser.parse_args()\n    assert args.resume_after > 0")
    replace("    with args.profile_output.open('xb') as stream:\n        stream.write(profile_for_user_index(args.profile_input.read_bytes(), index))",
            "    assert args.profile_output.read_bytes() == profile_for_user_index(args.profile_input.read_bytes(), index), 'Reconnect acquired a different slot; profile must not be rewritten live'")
    replace("    sequence = 0", "    sequence = completed_prefix(args.command_directory, args.resume_after)\n    print(f'WP1387_RECOVERY_READY resumed_after={sequence} clock_epoch=recovery', flush=True)\n    time.sleep(3)")
    replace('                raw = command_path.read_bytes()', '                raw = read_host_command(command_path)')
    replace('                    axes_neutral_after=True, guest_log_read=False)', "                    axes_neutral_after=True, guest_log_read=False, helper_epoch='recovery')")
    assert not output.exists()
    output.write_bytes(text.encode())
    report = dict(work_package='WP-1387', source=str(source.relative_to(ROOT)),
                  source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                  output=str(output.relative_to(ROOT)), output_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
                  reason='Original helper terminated on PermissionError reading pending command 0015 before dispatch.',
                  existing_profile_read_only=True, completed_commands_replayed=False,
                  receipt_clock_epoch='New monotonic epoch explicitly labeled recovery',
                  max_command_read_retry_seconds=1.95)
    path = ROOT/'reports/input/wp1387-pad-recovery-derivation.json'
    with path.open('xb') as stream:
        stream.write((json.dumps(report, indent=2)+'\n').encode())
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
