"""Reproduce the linked PS3 PNG error object, then bound its message copy."""
import difflib
from contextlib import chdir
import json
from pathlib import Path
import shutil
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import sdk_environment
from prepare_map_save_memory_wp1395 import ROOT, digest
from reproduce_native_link_wp1316 import archive_members

PNG=Path('/home/kevums/ps3dev-src/ps3toolchain/build/ps3libraries/build/libpng-1.4.4')
BUILD=Path('/home/kevums/.cache/openmw-ps3/wp550-libpng-minimal-toc/build')
SDK=Path('/home/kevums/.local/ps3dev-gcc13-da9c7f75')
ARCHIVE=BUILD.parent/'prefix/lib/libpng.a'
OUT=ROOT/'artifacts/diagnostics/wp1396-png-error-native-v2'


def main():
    assert not OUT.exists()
    checked={}
    def watch(p,expected=None):
        p=Path(p).resolve(strict=True); h=digest(p)
        assert expected is None or h==expected,str(p)
        checked[str(p)]=h
        return p
    source=watch(PNG/'pngerror.c')
    original=watch(BUILD/'libpng14_la-pngerror.o')
    archive=watch(ARCHIVE)
    members=archive_members(archive)
    assert [h for n,h in members if n==original.name]==[digest(original)]
    for name in ('Makefile','config.h','libpng14_la-pngerror.lo'):
        watch(BUILD/name)
    cc=watch(SDK/'ppu/bin/powerpc64-ps3-elf-gcc')
    ar=watch(SDK/'ppu/bin/ppu-ar')
    out_source=OUT/'candidate/pngerror.c'
    out_source.parent.mkdir(parents=True)
    before=source.read_text()
    old="""      png_memcpy(buffer + iout, error_message, PNG_MAX_ERROR_TEXT);
      buffer[iout + PNG_MAX_ERROR_TEXT - 1] = '\\0';"""
    new="""      iin = 0;
      while (iin < PNG_MAX_ERROR_TEXT - 1 && error_message[iin] != '\\0')
      {
         buffer[iout++] = error_message[iin++];
      }
      buffer[iout] = '\\0';"""
    assert before.count(old)==1
    after=before.replace(old,new)
    out_source.write_bytes(after.encode())
    control=OUT/'control/pngerror.c'; control.parent.mkdir()
    control.write_bytes(source.read_bytes())
    patch=ROOT/'overlays/libpng-1.4.4/wp1396-error-text-bound.patch'
    patch.parent.mkdir(parents=True,exist_ok=True)
    patch_bytes=''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),
        fromfile='a/pngerror.c',tofile='b/pngerror.c')).encode()
    if patch.exists(): assert patch.read_bytes()==patch_bytes
    else: patch.write_bytes(patch_bytes)
    watch(patch); watch(out_source); watch(control); watch(__file__)
    includes=['-I'+str(SDK/'ppu/include'),'-I'+str(SDK/'portlibs/ppu/include')]
    flags=['-DHAVE_CONFIG_H','-I.','-I'+str(PNG),'-DPNG_CONFIGURE_LIBPNG',*includes,
           '-O2','-mcpu=cell','-mhard-float','-mminimal-toc',*includes]
    report=dict(work_package='WP-1396',source=str(source),source_sha256=digest(source),
        candidate_source=str(out_source),candidate_source_sha256=digest(out_source),
        control_source=str(control),control_source_sha256=digest(control),patch=str(patch),patch_sha256=digest(patch),
        original_archive=str(archive),original_link_path=str(ARCHIVE),original_archive_sha256=digest(archive),
        original_object=str(original),original_object_sha256=digest(original),objects={},
        control_reproduced=False,candidate_compiled=False,archive_verified=False,inputs_unchanged=False,
        source_modified_in_place=False,full_game_linked=False,runtime_tested=False)
    def save(): (OUT/'result.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
    try:
        for role,src in (('control',source),('candidate',out_source)):
            obj=OUT/role/original.name
            command=[str(cc),*flags,'-MD','-MF',str(obj)+'.d','-MT',str(obj),'-c',str(src),'-o',str(obj)]
            print('WP1396_PNG_ERROR_COMPILE_BEGIN variant='+role,flush=True)
            subprocess.run(command,cwd=BUILD,env=sdk_environment(command),check=True)
            with chdir(BUILD):
                dependencies={p:digest(watch(p)) for p in compiled_dependencies(obj)}
            if role=='control':
                assert digest(obj)==digest(original),'PNG error control does not reproduce'
                report['control_reproduced']=True
            else:
                assert digest(obj)!=digest(original)
                old_deps=report['objects']['control']['dependency_sha256']
                assert set(dependencies)-set(old_deps)=={str(out_source)}
                assert set(old_deps)-set(dependencies)=={str(source)}
                assert all(dependencies[p]==h for p,h in old_deps.items() if p!=str(source))
                report['candidate_compiled']=True
            report['objects'][role]=dict(object=str(obj),sha256=digest(obj),compile_command=command,
                dependency_sha256=dependencies,dependency_file_sha256=digest(str(obj)+'.d'))
            save()
            print('WP1396_PNG_ERROR_COMPILE_PASS variant='+role,flush=True)
        candidate=OUT/'libpng.a'
        shutil.copyfile(archive,candidate)
        subprocess.run([str(ar),'rD',str(candidate),report['objects']['candidate']['object']],check=True)
        expected=[(n,report['objects']['candidate']['sha256'] if n==original.name else h) for n,h in members]
        assert archive_members(candidate)==expected
        report.update(archive_verified=True,candidate_archive=str(candidate),candidate_archive_sha256=digest(candidate),
            retained_members=len(members)-1,replaced_member=original.name)
    except BaseException as error:
        report['error']=repr(error)
        raise
    finally:
        report['changed_inputs']=[p for p,h in checked.items() if digest(p)!=h]
        report['inputs_unchanged']=not report['changed_inputs']
        report['checked_files_sha256']=checked
        save()
    assert report['inputs_unchanged']
    print('WP1396_PNG_ERROR_NATIVE_PASS retained_members='+str(report['retained_members']),flush=True)


if __name__=='__main__': main()
