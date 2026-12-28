#!/usr/bin/env python3
"""Combine the audited menu/map objects and audited ordinary-name-entry SDL."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess

from build_additive_fog_candidate_wp1319 import replace_link_input, verify
from build_osk_focus_wp1356 import SDL_ARCHIVE, SDL_SHA
from control_additive_fog_units_wp1319 import ROOT, ENGINE, sdk_environment
from reproduce_native_link_wp1316 import archive_members
from verify_restoration_manifest_wp1316 import digest

OSK = ROOT / 'artifacts/diagnostics/wp1356-osk-focus-nativepack-v1/candidate-identity.json'
OSK_SHA = 'd8af5df56b48509e458e9e442b061b25a47653f4fbf71ebc30b2e18ebdd418bc'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--menu-native', type=Path, required=True)
    parser.add_argument('--menu-audit', type=Path, required=True)
    parser.add_argument('--osk-audit', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--archive-scratch-root', type=Path)
    args = parser.parse_args()
    output = args.output_root.resolve()
    assert not output.exists()
    scratch_root = args.archive_scratch_root.resolve() if args.archive_scratch_root else output
    assert not scratch_root.exists()
    watched = {}
    def watch(path, expected=None):
        p=Path(path).resolve(strict=True); h=digest(p)
        assert expected is None or h == expected, str(p)
        watched[str(p)]=h
        return p
    def read(path, expected=None): return json.loads(watch(path,expected).read_bytes())
    menu=read(args.menu_native)
    assert menu['work_package']=='WP-1361' and menu['link_passed'] and menu['inputs_unchanged']
    osk=read(OSK,OSK_SHA)
    for p,identity in ((args.menu_audit,digest(args.menu_native)),(args.osk_audit,OSK_SHA)):
        audit=read(p)
        assert audit['verification_passed'] and audit['native_identity_sha256']==identity
        for path,h in audit['checked_files_sha256'].items(): watch(path,h)
    assert menu['protected_original_sha256']==osk['protected_original_sha256']
    assert len(menu['units'])==34 and len(osk['units'])==34
    assert osk['controller_reconnect_retained'] and osk['sdl_control_reproduced']
    original=archive_members(watch(SDL_ARCHIVE,SDL_SHA))
    archive=watch(osk['sdl_archive'],osk['sdl_archive_sha256'])
    member='SDL_PSL1GHTevents.o'
    assert osk['sdl_replaced_members']==[member] and osk['sdl_retained_members']==147
    assert len(original)==148
    assert archive_members(archive)==[(n,osk['sdl_objects']['candidate']['sha256'] if n==member else h) for n,h in original]
    watch(__file__)
    output.mkdir(parents=True)
    if scratch_root != output:
        scratch_root.mkdir(parents=True)
    inherited=('units','source_identity','source_identity_sha256','engine_applied_copies','protected_original_sha256',
        'retained_ui_header_manifest','retained_ui_header_manifest_sha256')
    report={k:copy.deepcopy(menu[k]) for k in inherited}
    report.update(work_package='WP-1362',hardware_candidate=True,
        menu_native=str(args.menu_native.resolve()),menu_native_sha256=digest(args.menu_native),
        osk_native=str(OSK),osk_native_sha256=OSK_SHA,menu_audit=str(args.menu_audit.resolve()),
        menu_audit_sha256=digest(args.menu_audit),osk_audit=str(args.osk_audit.resolve()),osk_audit_sha256=digest(args.osk_audit),
        sdl_archive=str(archive),sdl_archive_sha256=digest(archive),sdl_replaced_members=[member],sdl_retained_members=147,
        retained_game_objects=34,rebuilt_game_objects=0,controller_reconnect_retained=True,
        archives=[],link_passed=False,inputs_unchanged=False,production_baseline_promoted=False,
        hardware_package_promoted=False,combined_runtime_accepted=False,full_chargen_accepted=False,local_maps_fixed=False)
    command=list(menu['link_command'])
    replace_link_input(command,SDL_ARCHIVE,archive)
    ar=Path(command[0]).with_name('ppu-ar')
    scratch=[]
    try:
        for before in menu['archives']:
            origin=Path(before['original'])
            units=[u for u in menu['units'] if u['archive']==str(origin)]
            changed={Path(u['candidate_object']).name:u for u in units}
            members=archive_members(origin)
            assert len(changed)==len(units)
            for name,u in changed.items():
                assert [h for n,h in members if n==name]==[u['original_sha256']]
                watch(u['candidate_object'],u['candidate_sha256'])
            rebuilt=scratch_root/Path(before['path']).name
            shutil.copyfile(origin,rebuilt); scratch.append(rebuilt)
            subprocess.run([str(ar),'rD',str(rebuilt)]+[u['candidate_object'] for u in units],check=True)
            assert archive_members(rebuilt)==[(n,changed[n]['candidate_sha256'] if n in changed else h) for n,h in members]
            assert digest(rebuilt)==before['sha256']
            report['archives'].append(dict(original=str(origin),path=str(rebuilt),sha256=digest(rebuilt),
                baseline_reproduced_exactly=True,ordered_members_verified=True))
            replace_link_input(command,Path(before['path']),rebuilt)
        raw=output/'openmw-wp1362-v1-raw.elf'
        command[command.index('-o')+1]=str(raw)
        report['link_command']=command
        verify(watched)
        print('WP1362_NATIVE_LINK_BEGIN retained_game_objects=34 retained_sdl_members=147',flush=True)
        subprocess.run(command,cwd=ENGINE,env=sdk_environment(command),check=True)
        report.update(link_passed=True,raw_sha256=digest(raw),raw_bytes=raw.stat().st_size)
        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS','TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):
            shutil.copyfile(args.menu_native.resolve().parent/name,output/name)
    finally:
        report['changed_inputs']=[p for p,h in watched.items() if digest(Path(p))!=h]
        report['inputs_unchanged']=not report['changed_inputs']
        report['watched_input_sha256']=watched
        (output/'candidate-identity.json').write_text(json.dumps(report,indent=2)+'\n')
    assert report['inputs_unchanged']
    for p in scratch:
        assert p.parent==scratch_root
        p.unlink()
    if scratch_root != output:
        scratch_root.rmdir()
    print('WP1362_NATIVE_LINK_PASS sha256='+report['raw_sha256'],flush=True)


if __name__=='__main__':
    main()
