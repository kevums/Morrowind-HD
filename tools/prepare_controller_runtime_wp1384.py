"""Derive sealed control/candidate runners from the established observation harness."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'artifacts/diagnostics/wp1384-controller-release-tools-v1'


def main():
    OUT.mkdir(exist_ok=False)
    inputs, outputs, changes = {}, {}, []

    def read(relative):
        data = (ROOT/relative).read_bytes()
        inputs[relative] = hashlib.sha256(data).hexdigest()
        return data.decode().replace('\r\n','\n')

    def replace(text, old, new, count=1):
        assert text.count(old) == count, (old, text.count(old), count)
        changes.append(dict(old=old, new=new, count=count))
        return text.replace(old, new)

    def write(name, text):
        data = text.encode()
        (OUT/name).write_bytes(data)
        outputs[name] = hashlib.sha256(data).hexdigest()

    helper = read('scripts/wp1373-vgamepad-ui.py')
    helper = replace(helper, "Path(__file__).resolve().parents[1]", 'Path(__file__).resolve().parents[3]', 2)
    helper = replace(helper, '    import vgamepad as vg', '    from controller_chord_wp1384 import apply_chord\n    import vgamepad as vg')
    helper = replace(helper, "assert kind in {'button', 'axes', 'trigger', 'capture', 'finish'}", "assert kind in {'button', 'axes', 'trigger', 'stick_button', 'capture', 'finish'}")
    helper = replace(helper, "'duration_ms','note'}", "'duration_ms','lead_ms','note'}")
    helper = replace(helper, "                if kind in {'button','axes','trigger'}:", "                phases = []\n                if kind == 'stick_button':\n                    phases = apply_chord(pad, buttons, command, wait_milliseconds, args.stop_file.exists, time.monotonic)\n                elif kind in {'button','axes','trigger'}:")
    helper = replace(helper, 'axes_neutral_after=True, guest_log_read=False)', 'axes_neutral_after=True, guest_log_read=False, phases=phases)')
    write('vgamepad.py', helper)

    sender = read('tools/send_pad_command_wp1370.py')
    sender = replace(sender, "choices=['button','axes','trigger','capture','finish']", "choices=['button','axes','trigger','stick_button','capture','finish']")
    sender = replace(sender, "    parser.add_argument('--ms',", "    parser.add_argument('--lead-ms', type=int, default=1500)\n    parser.add_argument('--ms',")
    sender = replace(sender, "Path(__file__).resolve().parents[1]", 'Path(__file__).resolve().parents[3]')
    sender = replace(sender, "    target = directory/f'{sequence:04d}.json'", "    if args.kind == 'stick_button':\n        import sys\n        sys.path.insert(0, str(root.parent.parent/'tools'))\n        from controller_chord_wp1384 import validate_chord\n        command.update(axes=args.axes, button=args.button, lead_ms=args.lead_ms, duration_ms=args.ms)\n        validate_chord(command)\n    target = directory/f'{sequence:04d}.json'")
    write('send_pad.py', sender)

    base = read('scripts/run-main-scene-clear-rpcs3-wp1379.ps1')
    stager = read('scripts/stage-main-scene-clear-wp1379.ps1')
    boot = read('tools/prepare_boot_selection_wp1379.py')
    # Copies live in a fresh diagnostics folder; all shared scripts still resolve
    # to the repository scripts directory. Product binaries are never altered.
    for variant, version in [('control','1379'), ('candidate','1383')]:
        text = base.replace('1379',version)
        text = replace(text, "$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))", "$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../..'))\n$sharedScripts = Join-Path $root 'scripts'")
        text = text.replace("Join-Path $PSScriptRoot '", "Join-Path $sharedScripts '")
        text = replace(text, "Join-Path $sharedScripts '../../..'", "Join-Path $PSScriptRoot '../../..'")
        text = replace(text, "Join-Path $sharedScripts 'wp1373-vgamepad-ui.py'", "Join-Path $PSScriptRoot 'vgamepad.py'", 2)
        text = replace(text, f"Join-Path $root 'tools/prepare_boot_selection_wp{version}.py'", f"Join-Path $PSScriptRoot 'boot-{variant}.py'")
        text = replace(text, 'movement_requested=$false', 'movement_requested=$true')
        text = replace(text, f"work_package='WP-{version}-MAIN-SCENE-CLEAR'", f"work_package='WP-1384-STICK-RELEASE-{variant.upper()}'")
        text = replace(text, f"'wp{version}-main-scene-clear-result.json'", "'wp1384-controller-runtime-result.json'")
        write(f'run-{variant}.ps1', text)
        selection = boot.replace('1379',version)
        selection = replace(selection, 'from write_ps3_pregame', "import sys\nsys.path.insert(0, str(Path(__file__).resolve().parents[3]/'tools'))\nfrom write_ps3_pregame")
        write(f'boot-{variant}.py', selection)
        if variant == 'candidate':
            stage = stager.replace('1379','1383')
            stage = replace(stage, "Join-Path $PSScriptRoot '..'", "Join-Path $PSScriptRoot '../../..'")
            stage = replace(stage, 'wp1383-main-scene-isolated-nativepack-v1', 'wp1383-controller-release-isolated-nativepack-v1')
            stage = replace(stage, 'wp1383-main-scene-native-audit-v1.json', 'wp1383-controller-release-native-audit-v1.json')
            stage = replace(stage, 'Explicit per-eye main-scene clear candidate over v2.45', 'Controller release candidate over unchanged saved-scene fixture')
            write('stage-candidate.ps1', stage)
    read('tools/controller_chord_wp1384.py')
    report = dict(work_package='WP-1384', inputs=inputs, outputs=outputs,
                  counted_replacements=changes, runtime_tested=False)
    (OUT/'derivation.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print(json.dumps(dict(passed=True, outputs=len(outputs), output=str(OUT))))


if __name__ == '__main__':
    main()
