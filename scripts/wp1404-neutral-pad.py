"""Register an idle test pad; never issue gameplay, menu, or capture commands."""
import argparse
from pathlib import Path
import sys
import time


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stop-file',type=Path,required=True)
    parser.add_argument('--profile-input',type=Path,required=True)
    parser.add_argument('--profile-output',type=Path,required=True)
    parser.add_argument('--command-directory',type=Path,required=True)
    parser.add_argument('--hold-seconds',type=int,required=True)
    args=parser.parse_args()
    assert 120<=args.hold_seconds<=2000
    assert args.command_directory.is_dir() and not list(args.command_directory.iterdir())
    assert not args.stop_file.exists() and not args.profile_output.exists()
    root=Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(root/'.cache/wp1170-vgamepad'))
    sys.path.insert(0,str(root/'tools'))
    import vgamepad as vg
    from prepare_rpcs3_virtual_pad_profile import profile_for_user_index, virtual_pad_user_index
    pad=vg.VX360Gamepad()
    pad.reset(); pad.update()
    index=virtual_pad_user_index(pad)
    with args.profile_output.open('xb') as stream:
        stream.write(profile_for_user_index(args.profile_input.read_bytes(),index))
    print(f'WP1404_NEUTRAL_PAD_READY user_index={index}',flush=True)
    started=time.monotonic()
    try:
        while time.monotonic()-started<args.hold_seconds and not args.stop_file.exists():
            assert not list(args.command_directory.iterdir()), 'This test accepts no commands'
            time.sleep(.1)
    finally:
        pad.reset(); pad.update()
    assert not list(args.command_directory.iterdir())
    print('WP1404_NEUTRAL_PAD_DONE commands=0 guest_reads=0',flush=True)


if __name__=='__main__': main()
