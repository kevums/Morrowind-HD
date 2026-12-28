#!/usr/bin/env python3
"""Audit composition of the unchanged menu/map objects and OSK SDL archive."""
import argparse
import json
from pathlib import Path

from build_additive_fog_candidate_wp1319 import replace_link_input
from build_menu_map_osk_wp1362 import OSK, OSK_SHA
from build_osk_focus_wp1356 import SDL_ARCHIVE, SDL_SHA
from reproduce_native_link_wp1316 import archive_members
from verify_restoration_manifest_wp1316 import digest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native',type=Path,required=True)
    parser.add_argument('--finalize-log',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    assert not args.output.exists()
    checked={}
    def check(path,expected=None):
        p=Path(path).resolve(strict=True); h=digest(p)
        assert expected is None or h==expected,str(p)
        checked[str(p)]=h
        return p
    def read(path,expected=None): return json.loads(check(path,expected).read_bytes())
    native=read(args.native)
    assert native['work_package']=='WP-1362' and native['hardware_candidate']
    assert native['link_passed'] and native['inputs_unchanged'] and not native['changed_inputs']
    assert not native['production_baseline_promoted'] and not native['hardware_package_promoted']
    menu=read(native['menu_native'],native['menu_native_sha256'])
    osk=read(OSK,OSK_SHA)
    assert menu['work_package']=='WP-1361' and native['osk_native_sha256']==OSK_SHA
    for role,identity in (('menu',native['menu_native_sha256']),('osk',OSK_SHA)):
        audit=read(native[role+'_audit'],native[role+'_audit_sha256'])
        assert audit['verification_passed'] and audit['native_identity_sha256']==identity
        for p,h in audit['checked_files_sha256'].items(): check(p,h)
    for p,h in native['watched_input_sha256'].items(): check(p,h)
    for key in ('units','source_identity','source_identity_sha256','engine_applied_copies',
        'protected_original_sha256','retained_ui_header_manifest','retained_ui_header_manifest_sha256'):
        assert native[key]==menu[key]
    assert native['retained_game_objects']==34 and native['rebuilt_game_objects']==0
    assert native['protected_original_sha256']==osk['protected_original_sha256']
    assert len(native['protected_original_sha256'])==45
    member='SDL_PSL1GHTevents.o'
    assert native['sdl_replaced_members']==[member] and native['sdl_retained_members']==147
    original=archive_members(check(SDL_ARCHIVE,SDL_SHA))
    sdl=check(native['sdl_archive'],native['sdl_archive_sha256'])
    assert str(sdl)==osk['sdl_archive'] and native['sdl_archive_sha256']==osk['sdl_archive_sha256']
    assert len(original)==148 and archive_members(sdl)==[
        (n,osk['sdl_objects']['candidate']['sha256'] if n==member else h) for n,h in original]
    command=list(menu['link_command'])
    replace_link_input(command,SDL_ARCHIVE,sdl)
    assert len(native['archives'])==len(menu['archives'])==3
    for before,after in zip(menu['archives'],native['archives']):
        assert before['original']==after['original'] and before['sha256']==after['sha256']
        assert after['baseline_reproduced_exactly'] and after['ordered_members_verified']
        replace_link_input(command,Path(before['path']),Path(after['path']))
    directory=args.native.resolve().parent
    raw=check(directory/'openmw-wp1362-v1-raw.elf',native['raw_sha256'])
    command[command.index('-o')+1]=str(raw)
    assert command==native['link_command']
    check(directory/'SHA256SUMS')
    for line in (directory/'SHA256SUMS').read_text().splitlines():
        h,p=line.split('  ',1); check(p,h)
    final=check(args.finalize_log).read_text()
    assert 'PS3_INLINE_SAVRES_PASS' in final and 'branches=0' in final
    imports=[json.loads(line) for line in final.splitlines() if line.startswith('{') and 'import_count_total' in line]
    assert len(imports)==1 and imports[0]['passed'] and imports[0]['import_count_total']==585
    restored=read(directory/'FULL-RESTORATION-RECHECK.json')
    assert restored['passed'] and len(restored['files'])==39
    check(__file__)
    result=dict(work_package='WP-1362',verification_passed=True,hardware_candidate=True,
        native_evidence=str(args.native.resolve()),native_identity_sha256=digest(args.native),
        files_rehashed=len(checked),protected_originals_unchanged=45,retained_game_objects=34,
        retained_sdl_members=147,controller_reconnect_retained=True,import_count=585,
        eboot_sha256=digest(directory/'EBOOT.BIN'),combined_runtime_accepted=False,
        full_chargen_accepted=False,local_maps_fixed=False,production_baseline_promoted=False,
        hardware_package_promoted=False,checked_files_sha256=checked)
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    print('WP1362_NATIVE_AUDIT_PASS files=%d retained_game_objects=34 retained_sdl_members=147' % len(checked))


if __name__=='__main__':
    main()
