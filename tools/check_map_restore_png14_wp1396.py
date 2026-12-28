"""Run the restore corpus with libpng 1.4.4, the version linked into PS3."""
import json
import os
from pathlib import Path
import subprocess

from check_map_save_memory_wp1395 import OSG
from compile_native_world_unit_wp1317 import compiled_dependencies
from prepare_map_save_memory_wp1395 import ROOT, digest

PNG = Path('/home/kevums/ps3dev-src/ps3toolchain/build/ps3libraries/build/libpng-1.4.4')
OUT = ROOT/'artifacts/diagnostics/wp1396-map-restore-png14-host-v4'
BUILD = Path('/home/kevums/.cache/openmw-ps3/wp1396-map-restore-png14-host-v4')


def main():
    assert not OUT.exists() and not BUILD.exists()
    OUT.mkdir(parents=True); BUILD.mkdir()
    checked={}
    def watch(p,expected=None):
        p=Path(p).resolve(strict=True); h=digest(p)
        assert expected is None or h==expected,str(p)
        checked[str(p)]=h
        return p
    host_path=watch(ROOT/'artifacts/diagnostics/wp1396-map-restore-host-v5/result.json')
    host=json.loads(host_path.read_bytes())
    assert host['host_tests_passed'] and host['asan_ubsan']
    for p,h in host['checked_files_sha256'].items(): watch(p,h)
    for pattern in ('png*.c','png*.h','configure','Makefile.in','config.h.in'):
        for p in PNG.glob(pattern): watch(p)
    sdk=Path('/home/kevums/.local/ps3dev-gcc13-wp1064-os/portlibs/ppu/include')
    for name in ('png.h','pngconf.h'):
        watch(sdk/name,digest(PNG/name))
    env=dict(os.environ)
    env.update(CC='gcc',CFLAGS='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-pie',
        LDFLAGS='-fsanitize=address,undefined -no-pie')
    print('WP1396_PNG14_BUILD_BEGIN',flush=True)
    configure=[str(PNG/'configure'),'--disable-shared','--enable-static']
    for name,command in (('configure',configure),('build',['make','-j2','libpng14.la'])):
        result=subprocess.run(command,cwd=BUILD,env=env,text=True,capture_output=True)
        (OUT/(name+'.stdout.txt')).write_text(result.stdout)
        (OUT/(name+'.stderr.txt')).write_text(result.stderr)
        assert result.returncode==0,(name,result.stderr[-3000:])
    fix_path=watch(ROOT/'artifacts/diagnostics/wp1396-png-error-native-v2/result.json')
    fix=json.loads(fix_path.read_bytes())
    assert all(fix[k] for k in ('control_reproduced','candidate_compiled','archive_verified','inputs_unchanged'))
    for p,h in fix['checked_files_sha256'].items(): watch(p,h)
    fixed_source=watch(fix['candidate_source'],fix['candidate_source_sha256'])
    error_object=OUT/'libpng14_la-pngerror.o'
    error_command=['gcc','-DHAVE_CONFIG_H','-DPNG_CONFIGURE_LIBPNG','-I'+str(BUILD),'-I'+str(PNG),
        '-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie',
        '-MD','-MF',str(error_object)+'.d','-c',str(fixed_source),'-o',str(error_object)]
    subprocess.run(error_command,check=True)
    subprocess.run(['ar','rD',str(BUILD/'.libs/libpng14.a'),str(error_object)],check=True)
    for p in compiled_dependencies(error_object): watch(p)
    watch(error_object); watch(Path(str(error_object)+'.d'))
    lib=watch(BUILD/'.libs/libpng14.a')
    print('WP1396_PNG14_BUILD_PASS',flush=True)
    compiler=host['compiler_runs'][0]['compile_command']
    base_flags=compiler[1:compiler.index(next(a for a in compiler if a.startswith('-DWP1396_')))]
    # libpng 1.4's Linux include-order check predates C++ <csetjmp>. Both
    # application and library use the same glibc setjmp.h in this host build.
    # Its documented bypass is application-only; never pass it to libpng C.
    base_flags[0:0]=['-I'+str(PNG),'-DPNG_SKIP_SETJMP_CHECK=1']
    plugin_source=watch(OSG/'source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/src/osgPlugins/png/ReaderWriterPNG.cpp')
    plugin=OUT/'ReaderWriterPNG.o'
    plugin_command=['g++',*base_flags,'-DOSG_LIBRARY_STATIC','-MD','-MF',str(plugin)+'.d',
        '-c',str(plugin_source),'-o',str(plugin)]
    subprocess.run(plugin_command,check=True)
    for p in compiled_dependencies(plugin): watch(p)
    runs=[]
    for row in host['compiler_runs']:
        role=row['variant']; directory=OUT/role; directory.mkdir()
        obj=directory/'test.o'; exe=directory/'test'
        command=list(row['compile_command']); command[1:1]=['-I'+str(PNG),'-DPNG_SKIP_SETJMP_CHECK=1']
        command[command.index('-o')+1]=str(obj)
        command[command.index('-MF')+1]=str(obj)+'.d'
        subprocess.run(command,check=True)
        libraries=[OSG/'build-host/lib'/('lib'+name+'.a') for name in ('osgDB','osg','OpenThreads')]
        link=['g++','-fsanitize=address,undefined','-no-pie',str(obj),str(plugin),*map(str,libraries),
              str(lib),'-lz','-lGL','-pthread','-ldl','-o',str(exe)]
        subprocess.run(link,check=True)
        command_run=[str(exe),role,str(ROOT/'artifacts/diagnostics/wp1395-map-save-fixtures-v1/interior-map.png'),
            str(ROOT/'artifacts/diagnostics/wp1395-map-save-fixtures-v1/interior-map-bottom-up.rgba')]
        result=subprocess.run(command_run,text=True,capture_output=True)
        (directory/'stdout.txt').write_text(result.stdout)
        (directory/'stderr.txt').write_text(result.stderr)
        assert result.returncode==0 and not result.stderr,(role,result.returncode,result.stdout,result.stderr)
        assert 'libpng=1.4.4' in result.stdout
        print(result.stdout,end='',flush=True)
        for p in compiled_dependencies(obj): watch(p)
        for p in directory.iterdir(): watch(p)
        runs.append(dict(variant=role,compile_command=command,link_command=link,run_command=command_run,output=result.stdout))
    for p in (plugin,Path(str(plugin)+'.d'),BUILD/'config.h',BUILD/'Makefile',Path(__file__)):
        watch(p)
    assert all(digest(p)==h for p,h in checked.items())
    result=dict(work_package='WP-1396',version_compatibility_passed=True,libpng_version='1.4.4',
        source_headers_match_ps3=True,asan_ubsan=True,real_osg_png_plugin_recompiled=True,
        host_glibc_setjmp_include_order_bypass=True,
        png_error_copy_bound_fixed=True,native_codec_result=str(fix_path),native_codec_result_sha256=digest(fix_path),
        error_object_compile_command=error_command,
        host_result=str(host_path),host_result_sha256=digest(host_path),configure_command=configure,
        plugin_compile_command=plugin_command,compiler_runs=runs,native_runtime_tested=False,
        checked_files_sha256=checked)
    (OUT/'result.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1396_PNG14_HOST_VERIFIED files='+str(len(checked)),flush=True)


if __name__=='__main__': main()
