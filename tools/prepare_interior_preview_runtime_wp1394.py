"""Freeze an ordinary interior save-preview experiment using audited WP1392."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    previous = ROOT/'reports/input/wp1393-save-preview-review-v1.json'
    assert digest(previous) == 'cfe10c23e634ebbb3fdd8e26f4a82bb6d38029ed2449763a757f2470fc2dd5ee'
    report = json.loads(previous.read_bytes())
    assert report['ordinary_save_reload_observed'] and report['runtime_state'] == 'closed'
    assert not report['save_preview_pixels_verified']
    payload = ROOT/'artifacts/diagnostics/wp1393-save-preview-payload-v1'
    assert digest(payload/'PAYLOAD-SHA256SUMS') == 'fdbc4a21b7d128b8f4f62821ad1f393a33eb7fb2d969218f0f3b8e30facd9314'
    identity = json.loads((payload/'result.json').read_bytes())
    assert identity['eboot_sha256'] == '9da100095f3428ba6acf8fe1283adcf66660132ab37c958c3749af26668bf23d'
    for line in (payload/'PAYLOAD-SHA256SUMS').read_text().splitlines():
        expected, name = line.split('  ./', 1)
        assert digest(payload/'stage'/name) == expected
    assert digest(identity['save_fixture']) == identity['save_fixture_sha256']
    derivations = []

    def derive(source, output, changes):
        text = (ROOT/source).read_text()
        edits = []
        for old, new, expected in changes:
            count = text.count(old)
            assert count > 0 and (expected is None or count == expected), (old, count, expected)
            text = text.replace(old, new)
            edits.append(dict(old=old, new=new, count=count))
        target = ROOT/output
        assert not target.exists()
        target.write_bytes(text.encode())
        if output.endswith('.py'):
            ast.parse(text)
        derivations.append(dict(source=source, source_sha256=digest(ROOT/source),
            output=output, output_sha256=digest(target), changes=edits))

    derive('scripts/wp1393-vgamepad-ui.py', 'scripts/wp1394-vgamepad-ui.py', [('WP1393', 'WP1394', None)])
    derive('scripts/run-save-preview-rpcs3-wp1393.ps1', 'scripts/run-interior-preview-rpcs3-wp1394.ps1', [
        ('WP1393', 'WP1394', None), ('WP-1393', 'WP-1394', None),
        ('wp1393-vgamepad-ui.py', 'wp1394-vgamepad-ui.py', 2),
        ('wp1393-save-preview-result.json', 'wp1394-interior-preview-result.json', 1),
        ('WP-1394-RELOAD-RPCS3', 'WP-1394-INTERIOR-PREVIEW-RPCS3', 1),
        ('phase=focus_seed name=newgame', 'phase=focus_seed name=loadgame', 1),
        ("    screenshot_handled = $tty -match 'SAVE_PREVIEW_IMAGE schema=1 ' -or $tty -match 'SAVE_SCREENSHOT_POLICY schema=1 [^\\r\\n]*skip=1'",
         "    interior_transition_observed = $tty -match 'Changing to interior'\n"
         "    native_save_capture_admitted = $tty -match 'SAVE_PREVIEW_CAPTURE schema=1 source=1280x720 output=518x266 '\n"
         "    native_save_image_captured = $tty -match 'SAVE_PREVIEW_IMAGE schema=1 width=518 height=266 captured=1'\n"
         "    new_preview_decoded = $tty -match 'SAVE_PREVIEW_DECODE schema=1 decoded=1 width=259 height=133 bytes=(?!14069(?:\\s|$))[1-9][0-9]*'", 1),
        ('# The ordinary native session and save-preview reload gates are both required.',
         '# The native session, interior transition and admitted preview capture are all required.', 1)])
    derived = ROOT/'reports/input/wp1394-interior-preview-tool-derivation-v1.json'
    assert not derived.exists()
    derived.write_bytes((json.dumps(dict(work_package='WP-1394', derivations=derivations), indent=2)+'\n').encode())
    paths = {str(ROOT/row[key]) for row in derivations for key in ('source', 'output')}
    paths |= {str(path) for path in (previous, derived, payload/'PAYLOAD-SHA256SUMS', payload/'result.json',
        payload/'stage/USRDIR/EBOOT.BIN', Path(identity['save_fixture']))}
    paths |= {str(ROOT/name) for name in (
        'tools/prepare_interior_preview_runtime_wp1394.py',
        'scripts/invoke-shared-rpcs3.ps1', 'scripts/rpcs3-process-guard.ps1',
        'scripts/run-native-session-rpcs3-wp1390.ps1', 'tools/prepare_save_preview_selection_wp1393.py',
        'tools/prepare_rpcs3_virtual_pad_profile.py', 'tools/write_ps3_pregame_display_record_wp1209.py',
        'tools/send_pad_command_wp1370.py', 'tools/capture_rpcs3_printwindow_wp1370.py',
        'reports/renderer/wp1392-save-preview-native-audit-v1.json',
        'artifacts/diagnostics/wp1392-save-preview-isolated-nativepack-v1/boot-isolation.json')}
    frozen = ROOT/'reports/input/wp1394-interior-preview-inputs-v1.json'
    assert not frozen.exists()
    frozen.write_bytes((json.dumps({path:digest(path) for path in sorted(paths)}, indent=2)+'\n').encode())
    print('WP1394_PREPARED reused_payload=398 native_changes=0 frozen_inputs='+str(len(paths)))


if __name__ == '__main__':
    main()
