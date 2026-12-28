"""Use the retained native main-menu source and preserve its class ABI."""
import difflib
import json
from pathlib import Path

from prepare_map_save_memory_wp1395 import ROOT, digest
from prepare_save_preview_wp1391 import replace

BASE=ROOT/'artifacts/diagnostics/wp1398-save-preview-lifetime-nativepack-v1/candidate-identity.json'
BASE_SHA='670aa6d17c8e3af3c5fc239a0d846cce1ff10f636b36c0ca2bc3c72d88f48b13'
AUDIT=ROOT/'reports/renderer/wp1398-save-preview-lifetime-native-audit-v1.json'
AUDIT_SHA='491410f0ed33cd00a0f177265162c0428bea7124eb3ebac75f34a131bafa8d88'
SOURCE=Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
OUT=ROOT/'artifacts/diagnostics/wp1400-menu-focus-source-v1'
RELATIVES=['apps/openmw/mwgui/mainmenu.cpp']
TARGETS=['apps/openmw/CMakeFiles/openmw-lib.dir/mwgui/mainmenu.cpp.obj']


def transform(relative,text):
    assert relative==RELATIVES[0]
    text=replace(text,'''            std::size_t next = direction > 0 ? 0 : visible.size() - 1;
            for (std::size_t i = 0; i < visible.size(); ++i)''','''            // Modal closure, pause restoration and keyboard input can change
            // MyGUI focus after updateMenu seeds the PS3 navigation name.
            // Follow the same focused widget that Cross/Space activates.
            const MyGUI::Widget* focus = MyGUI::InputManager::getInstance().getKeyFocusWidget();
            std::size_t next = direction > 0 ? 0 : visible.size() - 1;
            for (std::size_t i = 0; i < visible.size(); ++i)''')
    return replace(text,'if (visible[i].first == mPs3ControllerFocus)','if (visible[i].second == focus)')


def main():
    assert not OUT.exists()
    assert digest(BASE)==BASE_SHA and digest(AUDIT)==AUDIT_SHA
    base,audit=[json.loads(p.read_bytes()) for p in (BASE,AUDIT)]
    assert audit['verification_passed'] and audit['native_identity_sha256']==BASE_SHA
    relative=RELATIVES[0]; row=base['engine_applied_copies'][str(SOURCE/relative)]
    original=Path(row['path']); assert digest(original)==row['sha256']
    before=original.read_text(); after=transform(relative,before)
    result=dict(relative=relative,original=str(original),original_sha256=digest(original))
    for role,text in (('control',before),('candidate',after)):
        p=OUT/role/relative; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(text.encode())
        result[role]=str(p); result[role+'_sha256']=digest(p)
    patch=ROOT/'overlays/openmw-0.51.0/wp1400-ps3-menu-focus.patch'; assert not patch.exists()
    patch.write_bytes(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),
        fromfile='a/'+relative,tofile='b/'+relative)).encode())
    manifest=dict(work_package='WP-1400',baseline=str(BASE),baseline_sha256=BASE_SHA,
        baseline_audit=str(AUDIT),baseline_audit_sha256=AUDIT_SHA,files=[result],
        patches=[dict(path=str(patch),sha256=digest(patch))],
        preparer=str(Path(__file__).resolve()),preparer_sha256=digest(__file__),
        class_layout_unchanged=True,keyboard_mouse_path_changed=False,
        native_game_compiled=False,runtime_tested=False,hardware_freeze_resolved=False)
    (OUT/'source-manifest.json').write_bytes((json.dumps(manifest,indent=2)+'\n').encode())
    print('WP1400_SOURCE_PREPARED units=1 class_layout_unchanged=1')


if __name__=='__main__': main()
