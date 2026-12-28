"""Review a closed, zero-input stereo run; keep hardware and visual claims separate."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

from PIL import Image
from analyze_ps3_stereo_ppm import read_p6, split_side_by_side
from assess_map_menu_wp1355 import records
from write_ps3_pregame_display_record_wp1209 import validate_record


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(); assert not args.output.exists()
    root=Path(__file__).resolve().parents[1]
    evidence=args.evidence.resolve(strict=True)
    checked={}
    def watch(path,expected=None):
        path=Path(path).resolve(strict=True); raw=path.read_bytes()
        h=hashlib.sha256(raw).hexdigest(); assert expected is None or h==expected,str(path)
        checked[str(path)]=h; return raw
    def read(name): return watch(evidence/name).decode('utf-8-sig')
    closure=json.loads(read('host-closure.json'))
    assert closure['owned_processes_stopped'] and closure['exclusive_lease_probe_passed']
    assert not closure['rpcs3_running'] and closure['guest_logs_read_only_after_exit']
    audit=json.loads(read('post-run-payload-audit.json'))
    scoped=json.loads(read('wp1404-composition-smoke-result.json'))
    base=json.loads(read('result.json'))
    assert audit['selected_rpcs3_stopped'] and (audit['payload_count'],audit['owner_count'])==(402,6)
    frozen=json.loads(watch(root/'reports/input/wp1404-composition-runtime-inputs-v2.json'))
    for path,h in frozen.items(): watch(path,h)
    for copy,relative in (('executed-runner.ps1','scripts/run-composition-smoke-v2-rpcs3-wp1404.ps1'),
        ('executed-helper.py','scripts/wp1404-neutral-pad.py'),
        ('executed-base-runner.ps1','scripts/run-game-shell-rpcs3-wp1370.ps1')):
        assert watch(evidence/copy)==watch(root/relative)
    loop=read('executed-base-runner.ps1').split('while (-not $process.HasExited',1)[1].split('$timedOut =',1)[0]
    assert not re.search(r'Get-Content|ReadAll|ReadToEnd|OpenRead',loop)
    helper_source=read('executed-helper.py')
    assert not re.search(r'press_button|joystick\(|trigger\(|capture_ready',helper_source)
    helper=read('vgamepad.out'); helper_error=read('vgamepad.err')
    commands=list((evidence/'commands').iterdir())
    native=json.loads(read('native-audit.json'))
    boot=json.loads(read('boot-isolation.json'))
    fixture=json.loads(read('fixture-stage-identity.json'))
    assert native['verification_passed'] and native['native_identity_sha256']==boot['native_identity_sha256']==fixture['native_identity_sha256']
    assert scoped['eboot_sha256']==base['eboot_sha256']==fixture['eboot_sha256']=='036bf3529897c5a80e8e5d9525b686a2b528df8d084a9929bc14f98b2f5fcf66'
    selection=watch(evidence/'selected-INPUTCFG'); validate_record(selection)
    profile=scoped['display_profile']; assert profile in (0,1,2,3,4)
    assert selection[8:12]==bytes((profile<<2,21,1,64))
    watch(evidence/'selected-PARAM.SFO'); read('effective-config.yml')
    derived=json.loads(watch(root/'reports/input/wp1404-runtime-tool-derivation-v2.json'))
    for row in derived['derivations']:
        text=watch(root/row['source'],row['source_sha256']).decode().replace('\r\n','\n')
        for change in row['changes']:
            assert text.count(change['old'])==change['count']
            text=text.replace(change['old'],change['new'])
        assert watch(root/row['output'],row['output_sha256'])==text.encode()
    tty=read('TTY.log'); read('RPCS3.log')
    gpu=records(read('openmw_ps3_w1374_gpu_progress.txt'),'OPENMW_PS3_FIRST_FRAME_GPU')
    complete=[r for r in gpu if r['event']=='flip_complete']
    first_flip=bool(complete) and all(int(r['queued_value'])>0 and
        r['command_observed']==r['backend_observed']==r['queued_value'] for r in complete)
    waits=records(read('openmw_ps3_w1372_rsx_wait_trace.txt'),'OPENMW_PS3_RSX_WAIT')
    targets=records(tty,'OPENMW_PS3_STEREO_TARGETS')
    dimensions={0:(1280,720),1:(1920,1080),2:(1280,1470),3:(1280,720),4:(1920,1080)}[profile]
    target_ok=not targets if profile<2 else bool(targets) and all(
        r['profile']==str(profile) and r['mode']==str(profile-1) and r['targets']=='2' and
        r['surface']==f'{dimensions[0]}x{dimensions[1]}' and r['depth_step']=='10' and
        r['eye']==('960x1080' if profile==4 else '1280x720') for r in targets)
    images=[]; missing=[]
    for marker_name,ppm_name in [('openmw_ps3_wp1298_nearby_readback.txt','openmw_ps3_wp1298_nearby_frame.ppm')]+[
        (f'openmw_ps3_wp1324_later_{n}.txt',f'openmw_ps3_wp1324_later_{n}.ppm') for n in (1,2,3)]:
        if not (evidence/ppm_name).is_file() or not (evidence/marker_name).is_file():
            missing.append(ppm_name); continue
        marker,=records(read(marker_name),'OPENMW_PS3_NATIVE_WORLD_READBACK')
        raw=watch(evidence/ppm_name); width,height,pixels=read_p6(evidence/ppm_name)
        assert len(raw)==int(marker['image_bytes']) and marker['image_written']=='1'
        fnv=1469598103934665603
        for byte in pixels: fnv=((fnv^byte)*1099511628211)&0xffffffffffffffff
        assert f'{fnv:016x}'==marker['image_hash']
        png=(evidence/ppm_name).with_suffix('.verified.png'); assert not png.exists()
        Image.frombytes('RGB',(width,height),pixels).save(png)
        with Image.open(png) as image: assert image.mode=='RGB' and image.size==(width,height) and image.tobytes()==pixels
        watch(png)
        eyes=[pixels]; gap_ok=None
        if profile==2 and (width,height)==(1280,1470):
            row_bytes=width*3
            eyes=[pixels[:720*row_bytes],pixels[750*row_bytes:]]
            gap_ok=not any(pixels[720*row_bytes:750*row_bytes])
        elif profile==4 and (width,height)==(1920,1080): eyes=list(split_side_by_side(width,height,pixels))
        metrics=[]
        for eye in eyes:
            colors=Counter(zip(eye[0::3],eye[1::3],eye[2::3])); total=len(eye)//3
            metrics.append(dict(pixels=total,unique_colors=len(colors),nonblack=total-colors[(0,0,0)],
                initial_clear_pixels=colors[(32,64,255)],dominant_fraction=colors.most_common(1)[0][1]/total))
        eye_difference=None
        if len(eyes)==2:
            eye_difference=sum(a!=b for a,b in zip(zip(eyes[0][0::3],eyes[0][1::3],eyes[0][2::3]),
                zip(eyes[1][0::3],eyes[1][1::3],eyes[1][2::3])))
        images.append(dict(ppm=ppm_name,png=str(png),png_sha256=checked[str(png.resolve())],
            width=width,height=height,marker=marker,fnv_verified=True,lossless_conversion_verified=True,
            eyes=metrics,frame_packed_gap_black=gap_ok,corresponding_eye_pixels_different=eye_difference))
    errors=[line for line in tty.splitlines() if any(token in line for token in
        ('UI_STAGING_OOM','UI_REJECT','UI_FAILURE','MyGUI fatal error','Error in frame','Failed to load saved game'))]
    checks=dict(scoped['checks'])
    checks.update(independent_payload_owner_audit=audit['passed'],zero_input_helper=not helper_error and not commands
        and 'WP1404_NEUTRAL_PAD_DONE commands=0 guest_reads=0' in helper,
        first_flip_completed=first_flip,stereo_targets_match=target_ok,
        four_automatic_frames=len(images)==4 and not missing,
        frame_dimensions=bool(images) and all((r['width'],r['height'])==dimensions for r in images),
        nonblank_eyes=bool(images) and all(e['unique_colors']>128 and e['nonblack']>e['pixels']//10
            for r in images for e in r['eyes']),
        frame_packed_gap=profile!=2 or bool(images) and all(r['frame_packed_gap_black'] for r in images),
        no_render_errors=not errors,closed_observation=base['host_observation_completed'] and not base['live_guest_log_reads'])
    watch(__file__)
    result=dict(work_package='WP-1404-COMPOSITION-SMOKE',evidence=str(evidence),closed_and_audited=True,
        display_profile=profile,elapsed_seconds=base['elapsed_seconds'],commands=0,checks=checks,
        failed_checks=[k for k,v in checks.items() if not v],smoke_checks_passed=all(checks.values()),
        generic_session_gate_passed=base['passed'],first_frame_gpu=complete,rsx_waits=waits,
        stereo_targets=targets,images=images,missing_captures=missing,render_errors=errors,
        visual_inspection_completed=False,physical_ps3_evidence=False,hardware_freeze_resolved=False,
        performance_target_verified=False,eye_alternation_verified=False,gameplay_validated=False,
        source_derivation_reconstructed=True,checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1404_CLOSED_RENDER_REVIEW passed='+str(result['smoke_checks_passed'])+
        ' images='+str(len(images))+' failures='+','.join(result['failed_checks']))


if __name__=='__main__': main()
