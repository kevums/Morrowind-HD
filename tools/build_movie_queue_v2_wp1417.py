"""Link the four bounded-movie consumers while preserving the other 48 game fixes."""
import copy
import json
from pathlib import Path
import shutil
import subprocess

from build_additive_fog_candidate_wp1319 import replace_link_input
from build_intro_media_wp1415 import ROOT,digest,write
from control_additive_fog_units_wp1319 import ENGINE,sdk_environment
from reproduce_native_link_wp1316 import archive_members

BASE=ROOT/'artifacts/diagnostics/wp1416-intro-game-nativepack-v1'
OUT=ROOT/'artifacts/diagnostics/wp1417-movie-queue-nativepack-v2'
SCRATCH=Path('/home/kevums/.cache/openmw-ps3/wp1417-movie-queue-link-v2')
COMPILED=ROOT/'artifacts/diagnostics/wp1417-movie-queue-native-objects-v2/compiler-result.json'


def main():
    assert not OUT.exists() and not SCRATCH.exists()
    checked={}
    def watch(p,h=None):
        p=Path(p).resolve(strict=True);v=checked.get(str(p)) or digest(p)
        assert h is None or h==v,str(p);checked[str(p)]=v;return p
    def read(p,h=None):return json.loads(watch(p,h).read_bytes())
    base=read(BASE/'candidate-identity.json','a1a8e1c90f7ef53de515331fdd3228810fab68bcb86222bdc1aa2b4b575e6575')
    compiled=read(COMPILED)
    for key in ('header_consumer_census_complete','original_controls_reproduced','all_consumers_compiled','source_restored','inputs_unchanged'):
        assert compiled[key],key
    assert not compiled['changed_inputs'] and len(compiled['units'])==4
    for p,h in compiled['checked_files_sha256'].items():watch(p,h)
    header_copy=COMPILED.parent/'candidate/extern/osg-ffmpeg-videoplayer/include/osg-ffmpeg-videoplayer/videostate.hpp'
    watch(header_copy,compiled['candidate_header_sha256'])
    units=copy.deepcopy(base['units'])+copy.deepcopy(compiled['units'])
    assert len(units)==52 and len({u['target'] for u in units})==52
    for u in units:watch(u['candidate_object'],u['candidate_sha256'])
    command=list(base['link_command']);ar=watch(Path(command[0]).with_name('ppu-ar'))
    OUT.mkdir(parents=True);SCRATCH.mkdir(parents=True)
    report=copy.deepcopy(base)
    report.update(work_package='WP-1417',parent_identity=str(BASE/'candidate-identity.json'),
        parent_identity_sha256=digest(BASE/'candidate-identity.json'),compiler_result=str(COMPILED),
        compiler_result_sha256=digest(COMPILED),units=units,objects=compiled['objects'],archives=[],
        rebuilt_game_objects=4,retained_game_objects=48,engine_sources_changed=True,
        source_restored=True,all_consumers_compiled=True,link_passed=False,runtime_tested=False,
        control_reproduced_exactly=False,full_control_relink_performed=False,
        control_objects_reproduced_exactly=True,ps3_queued_frames=2,ps3_display_slots=1,
        intro_rgba_queue_ceiling_bytes=3686400,desktop_queued_frames=50)
    # The previous link control belongs to WP1416, not this candidate.
    for key in ('control_link_command','control_sha256'):report.pop(key,None)
    report['engine_applied_copies'][compiled['header']]=dict(path=str(header_copy),sha256=digest(header_copy))
    all_archives=list(base['archives'])+[dict(original=str(ENGINE/'extern/osg-ffmpeg-videoplayer/libosg-ffmpeg-videoplayer.a'),
        path='extern/osg-ffmpeg-videoplayer/libosg-ffmpeg-videoplayer.a',sha256=digest(ENGINE/'extern/osg-ffmpeg-videoplayer/libosg-ffmpeg-videoplayer.a'))]
    scratch_files=[]
    try:
        for old in all_archives:
            origin=watch(old['original']);members=archive_members(origin)
            prior=[u for u in base['units'] if u['archive']==str(origin)]
            additions=[u for u in compiled['units'] if u['archive']==str(origin)]
            selected=prior+additions;replacements={Path(u['candidate_object']).name:u for u in selected}
            assert len(replacements)==len(selected)
            for n,u in replacements.items():
                assert members.count((n,u['original_sha256']))==1
                assert next(h for name,h in members if name==n)==u['original_sha256']
            archive=SCRATCH/(('movie-' if 'osg-ffmpeg' in str(origin) else '')+Path(old['path']).name)
            shutil.copyfile(origin,archive);scratch_files.append(archive)
            if prior:subprocess.run([str(ar),'rD',str(archive)]+[u['candidate_object'] for u in prior],check=True)
            assert digest(archive)==old['sha256'],'Retained archive no longer reproduces'
            if additions:subprocess.run([str(ar),'rD',str(archive)]+[u['candidate_object'] for u in additions],check=True)
            assert archive_members(archive)==[(n,replacements[n]['candidate_sha256'] if n in replacements and h==replacements[n]['original_sha256'] else h) for n,h in members]
            report['archives'].append(dict(original=str(origin),path=str(archive),sha256=digest(archive),
                member_count=len(members),ordered_members_verified=True,replaced_members=sorted(replacements),
                baseline_control_reproduced_exactly=True,baseline_control_sha256=old['sha256'],
                added_replacement_members=[Path(u['candidate_object']).name for u in additions]))
            assert command.count(old['path'])==1,old['path']
            command[command.index(old['path'])]=str(archive)
        raw=OUT/'openmw-wp1417-v2-raw.elf';temporary=SCRATCH/raw.name;scratch_files.append(temporary)
        command[command.index('-o')+1]=str(temporary)
        report['executed_link_command']=list(command)
        # Link on the Linux filesystem, then copy the completed ELF once.
        print('WP1417_LINK_BEGIN rebuilt=4 retained=48 archive_controls_exact=4',flush=True)
        subprocess.run(command,cwd=ENGINE,env=sdk_environment(command),check=True)
        shutil.copyfile(temporary,raw);assert digest(raw)==digest(temporary)
        command[command.index('-o')+1]=str(raw);report['link_command']=command
        symbols=subprocess.check_output([str(Path(command[0]).with_name('ppu-nm')),'-C',str(raw)],text=True).splitlines()
        for key in ('clear_context','save_preview_binding','startup_trace','reference_cache'):
            suffix=base['shared_'+key+'_symbol'].split(maxsplit=2)[-1]
            found=[s for s in symbols if s.split(maxsplit=2)[-1]==suffix]
            assert len(found)==1 and found[0].split()[1]!='U'
            report['shared_'+key+'_symbol']=found[0];report['shared_'+key+'_verified']=True
        assert any(s.endswith(' ff_binkaudio_rdft_decoder') for s in symbols)
        report.update(link_passed=True,raw_sha256=digest(raw),raw_bytes=raw.stat().st_size)
        for n in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS','TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):
            shutil.copyfile(watch(BASE/n),OUT/n)
    finally:
        report['changed_inputs']=[p for p,h in checked.items() if digest(p)!=h]
        report['inputs_unchanged']=not report['changed_inputs'];report['watched_input_sha256']=checked
        write(OUT/'candidate-identity.json',report)
    assert report['inputs_unchanged'] and report['link_passed']
    for p in scratch_files:
        assert p.resolve().parent==SCRATCH.resolve();p.unlink()
    SCRATCH.rmdir()
    print('WP1417_LINK_PASS sha256='+report['raw_sha256'],flush=True)


if __name__=='__main__':main()
