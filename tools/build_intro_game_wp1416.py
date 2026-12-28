"""Relink the retained game with the verified Bink RDFT libraries only."""
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess

from build_additive_fog_candidate_wp1319 import replace_link_input
from build_intro_media_wp1415 import ROOT, WORK, NATIVE, LIBS, digest, write
from control_additive_fog_units_wp1319 import ENGINE, sdk_environment
from reproduce_native_link_wp1316 import archive_members

BASE = ROOT/'artifacts/diagnostics/wp1413-startup-ref-cache-nativepack-v1'
OUT = ROOT/'artifacts/diagnostics/wp1416-intro-game-nativepack-v1'
SCRATCH = Path('/home/kevums/.cache/openmw-ps3/wp1416-intro-game-link-v1')


def main():
    assert not OUT.exists() and not SCRATCH.exists()
    checked = {}
    def watch(p, h=None):
        p = Path(p).resolve(strict=True)
        actual = checked.get(str(p)) or digest(p)
        assert h is None or h == actual, str(p)
        checked[str(p)] = actual
        return p
    def read(p, h=None): return json.loads(watch(p, h).read_bytes())
    base_path = BASE/'candidate-identity.json'
    base = read(base_path, 'ed1f551e126f5518f5b4e4ad83eaad3704310a225bb2c531bdf85063e7550c3f')
    audit = read(ROOT/'reports/renderer/wp1413-startup-ref-cache-native-audit-v1.json')
    assert audit['verification_passed'] and audit['native_identity_sha256'] == digest(base_path)
    for p,h in audit['checked_files_sha256'].items(): watch(p,h)
    media = read(ROOT/'reports/input/wp1415-native-media-audit-v1.json')
    assert media['audit_passed'] and media['native_decoding_passed'] and media['library_bss_unchanged']
    built = read(WORK/'build-ppu-result.json')
    assert built['rdfT_enabled']
    old_headers = NATIVE/'prefix-ppu/include'
    new_headers = WORK/'prefix-ppu/include'
    headers = {str(p.relative_to(old_headers)):digest(p) for p in old_headers.rglob('*') if p.is_file()}
    assert headers == {str(p.relative_to(new_headers)):digest(p) for p in new_headers.rglob('*') if p.is_file()}
    for n,h in headers.items(): watch(old_headers/n,h); watch(new_headers/n,h)
    assert len(base['units']) == 48
    for u in base['units']: watch(u['candidate_object'],u['candidate_sha256'])
    OUT.mkdir(parents=True); SCRATCH.mkdir(parents=True)
    report = copy.deepcopy(base)
    report.update(work_package='WP-1416', parent_identity=str(base_path), parent_identity_sha256=digest(base_path),
        rebuilt_game_objects=0, retained_game_objects=48, engine_sources_changed=False,
        ffmpeg_headers_identical=True, ffmpeg_header_count=len(headers), archives=[], ffmpeg_replacements=[],
        link_passed=False, runtime_tested=False, hardware_freeze_resolved=False)
    command = list(base['link_command'])
    ar = watch(Path(command[0]).with_name('ppu-ar'))
    try:
        for old in base['archives']:
            origin = watch(old['original'])
            members = archive_members(origin)
            units = [u for u in base['units'] if u['archive'] == str(origin)]
            replacements = {Path(u['candidate_object']).name:u for u in units}
            assert len(replacements) == len(units)
            for n,u in replacements.items():
                assert members.count((n,u['original_sha256'])) == 1
                assert next(h for name,h in members if name == n) == u['original_sha256']
            archive = SCRATCH/Path(old['path']).name
            shutil.copyfile(origin,archive)
            subprocess.run([str(ar),'rD',str(archive)]+[u['candidate_object'] for u in units],check=True)
            assert archive_members(archive) == [(n,replacements[n]['candidate_sha256'] if n in replacements and h == replacements[n]['original_sha256'] else h) for n,h in members]
            assert digest(archive) == old['sha256'], 'Retained archive must reproduce exactly'
            report['archives'].append(dict(original=str(origin),path=str(archive),sha256=digest(archive),
                member_count=len(members),replaced_members=sorted(replacements),ordered_members_verified=True,
                baseline_reproduced_exactly=True))
            replace_link_input(command,Path(old['path']),archive)
        control = OUT/'openmw-wp1416-control-raw.elf'
        command[command.index('-o')+1] = str(control)
        env = sdk_environment(command)
        print('WP1416_CONTROL_LINK_BEGIN retained_objects=48',flush=True)
        subprocess.run(command,cwd=ENGINE,env=env,check=True)
        assert digest(control) == base['raw_sha256'], 'Control relink changed'
        report.update(control_reproduced_exactly=True,control_sha256=digest(control),control_link_command=list(command))
        # Keep the exact old ELF via hardlink instead of another identical copy.
        control.unlink(); os.link(BASE/'openmw-wp1413-v1-raw.elf',control)
        for lib in LIBS:
            old = NATIVE/f'prefix-ppu/lib/lib{lib}.a'; new = WORK/f'prefix-ppu/lib/lib{lib}.a'
            watch(old,media['checked_files_sha256'][str(old)]);watch(new,media['checked_files_sha256'][str(new)])
            replace_link_input(command,old,new)
            report['ffmpeg_replacements'].append(dict(old=str(old),old_sha256=digest(old),path=str(new),sha256=digest(new)))
        raw = OUT/'openmw-wp1416-v1-raw.elf'
        command[command.index('-o')+1] = str(raw)
        report['link_command'] = command
        print('WP1416_CANDIDATE_LINK_BEGIN library_replacements=5',flush=True)
        subprocess.run(command,cwd=ENGINE,env=env,check=True)
        symbols = subprocess.check_output([str(Path(command[0]).with_name('ppu-nm')),'-C',str(raw)],text=True).splitlines()
        for key in ('clear_context','save_preview_binding','startup_trace','reference_cache'):
            original = base['shared_'+key+'_symbol'].split(maxsplit=2)[-1]
            found = [s for s in symbols if s.split(maxsplit=2)[-1] == original]
            assert len(found) == 1 and found[0].split()[1] != 'U'
            report['shared_'+key+'_symbol'] = found[0]
            report['shared_'+key+'_verified'] = True
        assert any(s.endswith(' ff_binkaudio_rdft_decoder') for s in symbols)
        size = subprocess.check_output([str(Path(command[0]).with_name('ppu-size')),str(raw)],text=True)
        (OUT/'ppu-size.txt').write_text(size)
        report.update(link_passed=True,raw_sha256=digest(raw),raw_bytes=raw.stat().st_size,bink_rdft_linked=True)
        for n in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS','TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):
            shutil.copyfile(watch(BASE/n),OUT/n)
    finally:
        report['changed_inputs'] = [p for p,h in checked.items() if digest(p) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        report['watched_input_sha256'] = checked
        write(OUT/'candidate-identity.json',report)
    assert report['inputs_unchanged'] and report['link_passed']
    for row in report['archives']:
        p=Path(row['path']).resolve(strict=True); assert p.parent == SCRATCH.resolve()
        p.unlink()
    SCRATCH.rmdir()
    print('WP1416_GAME_LINK_PASS sha256='+report['raw_sha256'],flush=True)


if __name__ == '__main__': main()
