"""Check both missing-codec/transform controls, full intro audio, and existing media."""
import json
from pathlib import Path
import subprocess

from build_intro_media_wp1415 import ROOT,WORK,digest,write
from prepare_intro_contract_wp1415 import OUT


def records(text,tag):
    return [dict(x.split('=',1) for x in line.split()[1:])
        for line in text.splitlines() if line.startswith(tag+' ')]


def main():
    report=ROOT/'reports/input/wp1415-host-media-v1.json';assert not report.exists()
    build=json.loads((OUT/'contract-build.json').read_bytes())
    commands={row['mode']:row for row in build['commands']};results={}
    checked={str(OUT/'contract-build.json'):digest(OUT/'contract-build.json')}
    for name,mode,args,expected in (('control','control',[],1),('guard-control','guard-control',[],1),
        ('candidate','host',[],0),('full-video','host',['--full-video'],0)):
        exe=OUT/mode;assert digest(exe)==commands[mode]['sha256'];checked[str(exe)]=digest(exe)
        log=OUT/(name+'.txt');assert not log.exists()
        result=subprocess.run([str(exe),*args],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        log.write_bytes(result.stdout);checked[str(log)]=digest(log)
        text=result.stdout.decode();print(text,flush=True)
        assert result.returncode==expected,(name,result.returncode)
        registry=records(text,'WP1415_REGISTRY');assert len(registry)==1 and registry[0]['version']=='1'
        media={r['name']:r for r in records(text,'WP1415_MEDIA')};assert set(media)=={'intro','dct','mp3','wav'}
        for label in ('dct','mp3','wav'):assert media[label]['passed']=='1'
        transforms=records(text,'WP1415_TRANSFORM');assert len(transforms)==7
        if expected==0:
            assert registry[0]['rdft']=='1' and all(r['valid']=='1' for r in transforms)
            assert media['intro']['passed']=='1' and media['intro']['eof']=='1'
            assert 'OPENMW_PS3_WP1415_MEDIA_END failures=0' in text
        else:
            assert media['intro']['passed']=='0'
            assert registry[0]['rdft']==('0' if name=='control' else '1')
            failed=[r for r in transforms if r['valid']!='1']
            assert len(failed)==1 and failed[0]['length']=='4096' and failed[0]['inverse']=='1'
            assert failed[0]['expected']=='1' and failed[0]['status']=='-22'
        results[name]=dict(exit_code=result.returncode,registry=registry[0],media=media,transforms=transforms)
    candidate=results['candidate']['media'];full=results['full-video']['media']
    assert candidate['intro']['frames']=='30' and full['intro']['frames']=='1678'
    for field in ('audio_frames','audio_samples','nonzero','abs_sum','audio_hash','eof'):
        assert candidate['intro'][field]==full['intro'][field],field
    for label in ('dct','mp3','wav'):
        for name in results:assert results[name]['media'][label]==candidate[label],(name,label)
    checked[str(Path(__file__).resolve())]=digest(__file__)
    value=dict(work_package='WP-1415',controls_reproduce_two_gaps=True,candidate_host_passed=True,
        full_host_intro_video_frames=1678,full_host_intro_audio_verified=True,
        prior_media_results_identical=True,results=results,engine_playback_tested=False,
        physical_ps3_tested=False,checked_files_sha256=checked)
    write(report,value);print('WP1415_HOST_MEDIA_PASS full_intro_frames=1678 controls=2 regressions=0')


if __name__=='__main__':main()
