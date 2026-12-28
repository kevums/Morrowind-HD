"""Execute the full retained/candidate controller handler with modeled GUI services."""
import json
from pathlib import Path
import re
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies
from prepare_menu_focus_wp1400 import ROOT, SOURCE, OUT as INPUT, transform, digest


def main():
    out=ROOT/'artifacts/diagnostics/wp1400-menu-focus-host-v1'; assert not out.exists()
    checked={}
    def watch(path,expected=None):
        path=Path(path).resolve(strict=True); value=digest(path)
        assert expected is None or value==expected,str(path)
        checked[str(path)]=value; return path
    manifest_path=watch(INPUT/'source-manifest.json'); manifest=json.loads(manifest_path.read_bytes())
    row=manifest['files'][0]
    texts={role:watch(row[role],row[role+'_sha256']).read_text() for role in ('control','candidate')}
    assert transform(row['relative'],texts['control'])==texts['candidate']
    desktop=[]
    for text in texts.values():
        stripped=re.sub(r'^\s*#\s*include[^\n]*$','',text,flags=re.M)
        desktop.append(subprocess.run(['g++','-E','-P','-x','c++','-'],input=stripped,
            text=True,capture_output=True,check=True).stdout)
    assert desktop[0]==desktop[1]
    out.mkdir(parents=True)
    test=watch(ROOT/'tests/input/menu_focus_wp1400.cpp')
    (out/'used-test-source.cpp').write_bytes(test.read_bytes())
    (out/'used-checker.py').write_bytes(Path(__file__).read_bytes())
    # Record the local engine integration contract separately from the modeled host services.
    keyboard=watch(SOURCE/'apps/openmw/mwgui/keyboardnavigation.cpp').read_text()
    restore=keyboard.split('void KeyboardNavigation::restoreFocus(int mode)',1)[1].split('void KeyboardNavigation::_unlinkWidget',1)[0]
    assert 'setKeyFocusWidget(found->second)' in restore
    manager=watch(ROOT/'artifacts/diagnostics/wp1375-new-game-source-v2/candidate/apps/openmw/mwgui/windowmanagerimp.cpp').read_text()
    push=manager.split('void WindowManager::pushGuiMode(',1)[1].split('void WindowManager::popGuiMode(',1)[0]
    assert push.index('mGuiModeStates[mode].update(true)')<push.index('mKeyboardNavigation->restoreFocus(mode)')
    runs=[]
    for role,text in texts.items():
        directory=out/role; directory.mkdir()
        body=text.split('    bool MainMenu::onControllerButtonEvent(',1)[1].split('    void MainMenu::showBackground',1)[0]
        body='    bool MainMenu::onControllerButtonEvent('+body
        include=directory/'controller.inc'; include.write_bytes(body.encode()); watch(include)
        obj=directory/'test.o'; executable=directory/'test'
        command=['g++','-std=c++20','-O1','-g','-Wall','-Wextra','-Werror',
            '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-D__PSL1GHT__',
            '-DWP1400_CONTROLLER_BODY="'+str(include)+'"','-MD','-MF',str(obj)+'.d',
            '-c',str(test),'-o',str(obj)]
        subprocess.run(command,check=True)
        link=['g++','-fsanitize=address,undefined','-no-pie',str(obj),'-o',str(executable)]
        subprocess.run(link,check=True)
        run=subprocess.run([str(executable),role],capture_output=True,text=True)
        (directory/'stdout.txt').write_text(run.stdout); (directory/'stderr.txt').write_text(run.stderr)
        assert run.returncode==0 and not run.stderr,(run.returncode,run.stdout,run.stderr)
        assert 'WP1400_MENU_FOCUS_HOST_PASS variant='+role in run.stdout
        print(run.stdout,end='',flush=True)
        for p in compiled_dependencies(obj): watch(p)
        for p in directory.iterdir(): watch(p)
        runs.append(dict(role=role,compile_command=command,link_command=link,stdout=run.stdout))
    for p in out.iterdir():
        if p.is_file(): watch(p)
    watch(__file__)
    result=dict(work_package='WP-1400',source_manifest=str(manifest_path),source_manifest_sha256=digest(manifest_path),
        host_tests_passed=True,asan_ubsan=True,actual_controller_handler_tested=True,
        control_restored_focus_mismatch_reproduced=True,candidate_restored_focus_navigation_correct=True,
        desktop_preprocessed_tokens_unchanged=True,class_layout_unchanged=True,
        gui_focus_services_modeled=True,full_gui_rendering_tested=False,physical_ps3_tested=False,
        runs=runs,checked_files_sha256=checked)
    (out/'result.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())


if __name__=='__main__': main()
