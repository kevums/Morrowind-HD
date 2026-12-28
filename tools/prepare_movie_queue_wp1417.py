"""Audit the codec-only game link and prepare an owner-content runtime fixture."""
import json
import os
from pathlib import Path
import re
import subprocess

from build_intro_media_wp1415 import ROOT, SDK, digest, write
from build_movie_queue_v2_wp1417 import BASE, OUT
from patch_menu_upgrade_isolation_wp1292 import executable_ranges


def main():
    checked = {}
    def watch(p,h=None):
        p=Path(p).resolve(strict=True);actual=digest(p)
        assert h is None or h==actual,str(p)
        checked[str(p)]=actual;return p
    def read(p,h=None):return json.loads(watch(p,h).read_bytes())
    native_path=OUT/'candidate-identity.json';native=read(native_path)
    parent=read(native['parent_identity'],native['parent_identity_sha256'])
    assert native['link_passed'] and native['inputs_unchanged'] and not native['changed_inputs']
    assert native['control_objects_reproduced_exactly'] and not native['full_control_relink_performed']
    assert (native['rebuilt_game_objects'],native['retained_game_objects'])==(4,48)
    compiled=read(native['compiler_result'],native['compiler_result_sha256'])
    assert compiled['original_controls_reproduced'] and compiled['all_consumers_compiled'] and compiled['source_restored']
    assert native['units']==parent['units']+compiled['units']
    assert native['retained_root_controls']==parent['retained_root_controls']
    assert native['ffmpeg_replacements']==parent['ffmpeg_replacements']
    for unit in native['units']:watch(unit['candidate_object'],unit['candidate_sha256'])
    for row in compiled['objects'].values():
        watch(row['control']['object'],row['original_sha256'])
        watch(row['candidate']['object'],row['candidate']['sha256'])
    watch(compiled['header'],compiled['original_header_sha256'])
    header=native['engine_applied_copies'][compiled['header']]
    watch(header['path'],compiled['candidate_header_sha256'])
    expected=dict(parent['engine_applied_copies']);expected[compiled['header']]=header
    assert native['engine_applied_copies']==expected
    assert '#define VIDEO_PICTURE_QUEUE_SIZE 2' in Path(header['path']).read_text()
    command=list(parent['link_command'])
    for old,current in zip(parent['archives'],native['archives']):
        assert old['original']==current['original'] and current['baseline_control_sha256']==old['sha256']
        assert current['ordered_members_verified'] and current['baseline_control_reproduced_exactly']
        assert command.count(old['path'])==1;command[command.index(old['path'])]=current['path']
    movie=native['archives'][-1]
    assert len(native['archives'])==4 and movie['baseline_control_reproduced_exactly']
    old_movie='extern/osg-ffmpeg-videoplayer/libosg-ffmpeg-videoplayer.a'
    assert command.count(old_movie)==1;command[command.index(old_movie)]=movie['path']
    command[command.index('-o')+1]=str(OUT/'openmw-wp1417-v2-raw.elf')
    assert command==native['link_command']
    for row in native['ffmpeg_replacements']:watch(row['path'],row['sha256'])
    raw=watch(OUT/'openmw-wp1417-v2-raw.elf',native['raw_sha256'])
    linked=watch(OUT/'openmw-wp1417-v2-linked.elf')
    imports=json.loads(subprocess.check_output(['python3',str(ROOT/'tools/verify_ps3_linked_elf_import_table.py'),str(linked)]))
    assert imports['passed'] and imports['import_count_total']==585
    final=watch(OUT/'finalize.log').read_text()
    assert 'PS3_INLINE_SAVRES_PASS' in final and 'branches=0' in final
    restored=read(OUT/'FULL-RESTORATION-RECHECK.json');assert restored['passed']
    size_text=subprocess.check_output([str(SDK/'ppu/bin/ppu-size'),str(BASE/'openmw-wp1416-v1-raw.elf'),str(raw)],text=True)
    (OUT/'size-comparison.txt').write_text(size_text)
    sizes=[list(map(int,s.split()[:3])) for s in size_text.splitlines()[1:]]
    assert len(sizes)==2
    audit=dict(work_package='WP-1417',verification_passed=True,native_identity_sha256=digest(native_path),
        linked_sha256=digest(linked),raw_sha256=digest(raw),eboot_sha256=digest(OUT/'EBOOT.BIN'),
        control_objects_reproduced_exactly=True,full_control_relink_performed=False,rebuilt_game_objects=4,retained_game_objects=48,
        source_restored=True,ps3_queued_frames=2,intro_rgba_queue_ceiling_bytes=3686400,
        bink_rdft_linked=True,ffmpeg_headers_identical=True,import_count=585,
        size_parent=dict(zip(('text','data','bss'),sizes[0])),size_candidate=dict(zip(('text','data','bss'),sizes[1])),
        runtime_tested=False,physical_ps3_evidence=False,hardware_freeze_resolved=False,checked_files_sha256=checked)
    audit_path=ROOT/'reports/renderer/wp1417-movie-queue-native-audit-v1.json';assert not audit_path.exists();write(audit_path,audit)
    iso=ROOT/'artifacts/diagnostics/wp1417-movie-queue-isolated-nativepack-v1';assert not iso.exists()
    boot=read(ROOT/'artifacts/diagnostics/wp1369-preview-isolated-nativepack-v1/boot-isolation.json')
    before=linked.read_bytes();after=before;code=executable_ranges(before);replacements=[]
    probes=set(re.findall(rb'/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp[0-9]+[-a-zA-Z0-9_]*\.enabled(?=\x00)',before))
    assert len(probes)==boot['compiled_absolute_probe_count']==148
    for change in boot['replacements']:
        destination=change['new'].replace('1369','1417')
        old,new=change['old'].encode()+b'\0',destination.encode()+b'\0'
        assert len(old)==len(new) and old!=new and new not in after
        offsets=[m.start() for m in re.finditer(re.escape(old),after)]
        assert len(offsets)==len(change['offsets'])
        assert all(not(offset<b and offset+len(old)>a) for offset in offsets for a,b in code)
        after=after.replace(old,new);replacements.append(dict(old=change['old'],new=destination,offsets=offsets))
    assert len(replacements)==152 and len(before)==len(after) and len(code)==5
    assert all(before[a:b]==after[a:b] for a,b in code)
    iso.mkdir();isolated=iso/'openmw-wp1417-runtime-linked.elf';isolated.write_bytes(after)
    subprocess.run(['python3',str(ROOT/'tools/verify_ps3_linked_elf_import_table.py'),str(isolated)],check=True)
    subprocess.run([str(SDK/'bin/make_self_npdrm'),str(isolated),str(iso/'EBOOT.BIN'),'UP0001-OMWP00010_00-0000000000000000'],check=True)
    boot.update(work_package='WP-1417-RUNTIME-ISOLATION',source_sha256=digest(linked),linked_sha256=digest(isolated),
        bytes=len(after),replacements=replacements,native_identity_sha256=digest(native_path),native_audit_sha256=digest(audit_path),
        fresh_profile='OPENMWPS3-W1417',hardware_freeze_resolved=False,hardware_package_promoted=False,isolation_tool_sha256=digest(__file__))
    write(iso/'boot-isolation.json',boot)
    source=ROOT/'artifacts/diagnostics/wp1414-new-game-cache-hardware-v1'
    identity=read(source/'result.json')
    manifest=watch(source/'PAYLOAD-SHA256SUMS',identity['payload_manifest_sha256']).read_text()
    fixture=ROOT/'artifacts/diagnostics/wp1417-movie-queue-fixture-v1';assert not fixture.exists();fixture.mkdir()
    eboot=(iso/'EBOOT.BIN').read_bytes();rows=[];changed=[]
    for line in manifest.splitlines():
        h,relative=line.split('  ./',1);src=watch(source/'stage'/relative,h)
        dst=fixture/'stage'/relative;dst.parent.mkdir(parents=True,exist_ok=True)
        if relative=='USRDIR/EBOOT.BIN':dst.write_bytes(eboot);changed.append(relative)
        elif relative=='USRDIR/openmw/openmw.cfg':
            config=src.read_text();old='fallback=Movies_New_Game,new_game.webm'
            data='data="/dev_hdd0/game/OMWP00010/USRDIR/userdata/openmw/owned-goty-v1/content"'
            assert config.count(old)==config.count(data)==1
            config=config.replace(old,'fallback=Movies_New_Game,mw_intro.bik')
            config=config.replace(data,data+'\ndata="/dev_hdd0/game/OMWP00010/USRDIR/userdata/openmw/owned-goty-v1/media"')
            dst.write_bytes(config.encode());changed.append(relative)
        else:os.link(src,dst)
        rows.append(digest(dst)+'  ./'+relative)
    assert len(rows)==398 and set(changed)=={'USRDIR/EBOOT.BIN','USRDIR/openmw/openmw.cfg'}
    mf=fixture/'PAYLOAD-SHA256SUMS';mf.write_bytes(('\n'.join(rows)+'\n').encode())
    identity.update(work_package='WP-1417-TEST-FIXTURE',native_identity_sha256=digest(native_path),
        eboot_sha256=digest(iso/'EBOOT.BIN'),fresh_profile='OPENMWPS3-W1417',payload_manifest_sha256=digest(mf),
        diagnostic_only=True,test_fixture_only=True,hardware_package_created=False,hardware_package_promoted=False,
        baseline_stage=str(source),changed_payloads=changed,owner_movie_files_in_payload=False)
    write(fixture/'result.json',identity)
    print('WP1417_FIXTURE_READY retained=396 changed=2 imports=585 owner_movies_in_package=0',flush=True)


if __name__=='__main__':main()
