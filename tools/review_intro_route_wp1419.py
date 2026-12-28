"""Check the closed shipped-intro route, retaining any original runner failure."""
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import subprocess

from PIL import Image
from assess_map_menu_wp1355 import records
from analyze_ps3_stereo_ppm import read_p6
from assess_tutorial_recovery_wp1387 import save_summary

ROOT=Path(__file__).resolve().parents[1]
E=ROOT/'reports/runtime/wp1419-intro-route-0001'
LIVE=ROOT/'artifacts/diagnostics/wp1419-intro-route-live-0001'
PAYLOAD=ROOT/'artifacts/diagnostics/wp1418-new-game-intro-hardware-v1'


def main():
    assert 'rpcs3.exe' not in subprocess.check_output(['tasklist','/FI','IMAGENAME eq rpcs3.exe','/NH'],text=True).lower()
    target=ROOT/'reports/input/wp1419-intro-route-review-v1.json';assert not target.exists()
    checked={}
    def read(p,h=None):
        p=Path(p).resolve(strict=True);raw=p.read_bytes();actual=hashlib.sha256(raw).hexdigest()
        assert h is None or h==actual,str(p);checked[str(p)]=actual;return raw
    def load(p,h=None):return json.loads(read(p,h))
    closure=load(E/'host-closure.json')
    assert closure['owned_processes_stopped'] and closure['exclusive_lease_probe_passed'] and not closure['rpcs3_running']
    frozen=load(ROOT/'reports/input/wp1419-intro-route-inputs-v1.json')
    for p,h in frozen.items():read(ROOT/p,h)
    derivation=load(ROOT/'reports/input/wp1419-intro-route-derivation-v1.json')
    for row in derivation['derivations']:
        text=read(ROOT/row['source'],row['source_sha256']).decode().replace('\r\n','\n')
        for c in row['changes']:
            assert text.count(c['old'])==c['count'];text=text.replace(c['old'],c['new'])
        assert text.encode()==read(ROOT/row['output'],row['output_sha256'])
    for copy,source in [('executed-runner.ps1','scripts/run-intro-route-rpcs3-wp1419.ps1'),
        ('executed-helper.py','scripts/wp1390-vgamepad-ui.py'),
        ('executed-base-runner.ps1','scripts/run-native-session-rpcs3-wp1390.ps1')]:
        assert read(E/copy)==read(ROOT/source)
    scoped=load(E/'wp1419-intro-route-result.json');base=load(E/'result.json')
    identity=load(E/'hardware-stage-identity.json')
    assert scoped['eboot_sha256']==base['eboot_sha256']==identity['eboot_sha256']=='88d5f3de811b7309a1afdeb6e494d85b4facb7d7dc1205e6994b51d51b264866'
    audit=load(E/'post-run-payload-audit.json');assert audit['passed'] and audit['selected_rpcs3_stopped']
    assert len(audit['payloads'])==399 and len(audit['owner_files'])==6
    for row in audit['payloads']:
        assert row['passed'];read(PAYLOAD/'stage'/row['path'],row['package_sha256']);read(LIVE/'stage'/row['path'],row['runtime_sha256'])
    for row in audit['owner_files']:
        assert row['passed'];read(ROOT.parent/'Morrowind/Data Files'/row['path'],row['actual_sha256'])
    assert all(row['passed'] for row in load(E/'owner-movie-audit.json'))
    tty=read(E/'TTY.log').decode('utf-8-sig',errors='replace')
    rpc=read(E/'RPCS3.log').decode('utf-8-sig',errors='replace')
    progress=records(read(E/'openmw_ps3_w1375_new_game_trace.txt').decode(),'OPENMW_PS3_NEW_GAME_PROGRESS')
    assert progress==records(tty,'OPENMW_PS3_NEW_GAME_PROGRESS')
    assert len(progress)==40 and [int(r['sequence']) for r in progress]==list(range(1,41))
    times={r['stage']:int(r['sampled_us'])/1e6 for r in progress}
    duration=times['video_play_end']-times['video_play_begin']
    name=records(tty,'OPENMW_PS3_WP1054_CHARGEN')
    chargen=records(tty,'OPENMW_PS3_WP1181_CHARGEN')
    actual_name=any(r.get('stage')=='name_committed' and r.get('bytes')=='1' for r in name)
    actual_advance=any(r.get('stage')=='name_stage_advanced' and r.get('creation_stage')=='1' for r in name)
    actual_review=any(r.get('stage')=='review_accepted' for r in chargen)
    correction=load(ROOT/'reports/input/wp1419-marker-check-correction-plan-v1.json')
    assert correction['identified_before_first_controller_command']
    original_failures=[k for k,v in scoped['checks'].items() if not v]
    corrected=dict(scoped['checks'])
    # Correct exact token boundaries documented before the first controller action.
    # The original executing runner and its result remain unchanged.
    corrected['ordinary_name_committed']=actual_name
    corrected['review_accepted']=actual_review
    commands=sorted((E/'commands').glob('[0-9][0-9][0-9][0-9].json'))
    receipts=[]
    for sequence,p in enumerate(commands,1):
        raw=read(p);command=json.loads(raw);receipt=load(p.with_name(p.stem+'.done.json'))
        assert command['sequence']==receipt['sequence']==sequence
        assert receipt['command_sha256']==hashlib.sha256(raw).hexdigest()
        assert receipt['axes_neutral_after'] and not receipt['guest_log_read']
        assert receipt['kind']==command['kind'] and receipt['duration_ms']==command.get('duration_ms',0)
        receipts.append(receipt)
    helper=read(E/'vgamepad.out').decode();assert not read(E/'vgamepad.err').strip()
    logged=[json.loads(line.split(' ',1)[1]) for line in helper.splitlines() if line.startswith('WP1390_COMMAND_DONE ')]
    assert logged==receipts
    host_images=[]
    for p in sorted(E.glob('host-[0-9][0-9][0-9][0-9].json')):
        v=load(p);read(v['png'],v['png_sha256'])
        assert not v['guest_log_read'] and not v['guest_memory_read'];host_images.append(v)
    saves=[]
    for p in sorted((LIVE/'stage/USRDIR/userdata/openmw/saves').rglob('*.omwsave')):
        raw=read(p);summary=save_summary(raw);cursor=0;jpegs=[]
        while cursor<len(raw):
            tag,size,_,_=struct.unpack_from('<4sIII',raw,cursor);end=cursor+16+size
            assert end<=len(raw)
            if tag==b'SAVE':
                sub=cursor+16
                while sub<end:
                    key,length=struct.unpack_from('<4sI',raw,sub);value=raw[sub+8:sub+8+length]
                    assert sub+8+length<=end
                    if key==b'SCRN':jpegs.append(value)
                    sub+=8+length
            cursor=end
        assert len(jpegs)==1
        with Image.open(io.BytesIO(jpegs[0])) as im:
            im.load();assert im.format=='JPEG' and im.size==(518,266)
            assert any(hi>0 for lo,hi in im.convert('RGB').getextrema())
        jpeg_path=E/('save-preview-'+str(len(saves)+1)+'.jpg');assert not jpeg_path.exists();jpeg_path.write_bytes(jpegs[0]);read(jpeg_path)
        saves.append(dict(path=str(p),sha256=hashlib.sha256(raw).hexdigest(),summary=summary,preview=str(jpeg_path)))
    ppm=E/'openmw_ps3_wp1182_post_chargen_visible_ui_frame.ppm';read(ppm)
    width,height,pixels=read_p6(ppm);assert (width,height)==(1280,720)
    fnv=1469598103934665603
    for byte in pixels:fnv=((fnv^byte)*1099511628211)&0xffffffffffffffff
    markers=records(read(E/'openmw_ps3_wp1182_post_chargen_visible_ui_readback.txt').decode(),'OPENMW_PS3_NATIVE_WORLD_READBACK')
    assert len(markers)==1 and int(markers[0]['image_hash'],16)==fnv and markers[0]['image_written']=='1'
    png=E/'final-route-native.png';assert not png.exists();Image.frombytes('RGB',(width,height),pixels).save(png);read(png)
    checks=dict(corrected_scoped_checks=all(corrected.values()),native_base_session_passed=base['passed'],
        no_live_guest_reads=not base['live_guest_log_reads'],movie_mapping='owned-goty-v1/media/Video/mw_intro.bik' in rpc,
        full_intro_duration=55<=duration<=75,name_and_stage=actual_name and actual_advance,
        review_accepted=actual_review,one_fresh_save=len(saves)==1,
        owned_host_observations=bool(host_images),one_reload=len(re.findall(r'Reading save file [^\r\n]+\.omwsave',tty))==1,
        no_movie_or_ui_allocation_failure=not re.search(r'av_image_alloc failed|UI_STAGING_OOM|Fatal error:|CELL_ENOMEM',tty),
        all_commands_receipted=bool(receipts),no_internal_chargen_automation='OSK_AUTOCOMMIT' not in tty and 'CHARGEN_COMPLETION_ACTION' not in tty)
    result=dict(work_package='WP-1419',eboot_sha256=identity['eboot_sha256'],passed=all(checks.values()),checks=checks,
        original_runner_passed=scoped['passed'],original_runner_failed_checks=original_failures,
        corrected_failed_checks=[k for k,v in corrected.items() if not v],video_play_seconds=duration,
        controller_commands=len(commands),host_observations=len(host_images),saves=saves,native_image=str(png),
        native_image_sha256=hashlib.sha256(png.read_bytes()).hexdigest(),native_framebuffer_fnv=f'{fnv:016x}',
        physical_ps3_tested=False,hardware_freeze_resolved=False,current_stereo_retested=False,
        audible_output_verified=False,av_sync_verified=False,fps_established=False,checked_files_sha256=checked)
    target.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps({k:v for k,v in result.items() if k not in ('checked_files_sha256','saves')},indent=2))


if __name__=='__main__':main()
