"""Check actual dialog admission boundaries and retain the native JPEG bootstrap."""
import json
from pathlib import Path
import re
import subprocess

from prepare_save_preview_budget_v3_wp1422 import ROOT, OUT as SOURCE, DIALOG, digest

OUT = ROOT/'artifacts/diagnostics/wp1422-save-preview-budget-edges-v3'
HOST = ROOT/'artifacts/diagnostics/wp1422-save-preview-budget-host-v3'


def main():
    assert not OUT.exists(); OUT.mkdir(parents=True)
    (OUT/'used-checker.py').write_bytes(Path(__file__).read_bytes())
    checked = {}
    def watch(p, expected=None):
        p = Path(p).resolve(strict=True); h = digest(p)
        assert expected is None or h == expected, str(p)
        checked[str(p)] = h; return p
    host = json.loads(watch(HOST/'result.json').read_bytes())
    assert host['host_tests_passed'] and host['asan_ubsan']
    for p, h in host['checked_files_sha256'].items(): watch(p, h)
    old = watch(ROOT/'tests/renderer/save_preview_dialog_wp1391.cpp').read_text()
    assert old.count('bool canAllocateSavePreview(const char*, unsigned) { return allowed; }') == 1
    text = old.replace('#include <cassert>', '#include <cassert>\n#include "platform/ps3/renderer/SavePreviewMemory.hpp"')
    text = text.replace('bool canAllocateSavePreview(const char*, unsigned) { return allowed; }', '''unsigned available = 16 * 1024 * 1024;
    int queryResult = 0;
    bool canAllocateSavePreview(const char*, unsigned additional)
    { return allowed && admitSavePreviewMemory(queryResult, available, additional); }''')
    marker = '    std::puts("WP1391_ACTUAL_DIALOG_BODY_PASS'
    assert text.count(marker) == 1
    text = text.replace(marker, '''    dialog.slot.mProfile.mScreenshot = original;
    using namespace OpenMWPS3::Renderer;
    available = 8757248;
    dialog.display();
#if WP1422_CANDIDATE
    assert(dialog.widget.bound && dialog.mScreenshotTexture);
    constexpr unsigned budget = OpenMWPS3::OSG::SavePreviewDecodeAdmissionBytes;
#else
    assert(!dialog.widget.bound && !dialog.mScreenshotTexture);
    constexpr unsigned budget = 1024 * 1024;
#endif
    available = SavePreviewReserve + budget;
    dialog.display(); assert(dialog.widget.bound && dialog.mScreenshotTexture);
    --available;
    dialog.display(); assert(!dialog.widget.bound && !dialog.mScreenshotTexture);
    available = 16 * 1024 * 1024; queryResult = -1;
    dialog.display(); assert(!dialog.widget.bound && !dialog.mScreenshotTexture);
    queryResult = 0;
    dialog.display(); assert(dialog.widget.bound && dialog.mScreenshotTexture);
    assert(dialog.slot.mProfile.mScreenshot == original && dialog.mCurrentSlot == &dialog.slot);
    std::puts("WP1422_DIALOG_BOUNDARIES_PASS observed_memory_exact_threshold_query_error_recovery");
''' + marker)
    test = OUT/'actual-dialog-boundaries.cpp'; test.write_text(text); watch(test)
    runs = []
    for role in ('control', 'candidate'):
        binary = OUT/(role+'-dialog')
        command = ['g++', '-std=c++20', '-g', '-O1', '-Wall', '-Wextra', '-Werror',
            '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-I'+str(HOST/role), '-I'+str(ROOT),
            '-DWP1422_CANDIDATE='+str(int(role == 'candidate')),
            '-DWP1391_DIALOG_BODY="'+str(HOST/role/'dialog.inc')+'"', str(test), '-ljpeg', '-o', str(binary)]
        for command in (command, [str(binary), str(ROOT/'reports/runtime/wp1419-intro-route-0001/save-preview-1.jpg')]):
            p = subprocess.run(command, text=True, capture_output=True)
            runs.append(dict(command=command, exit_code=p.returncode, stdout=p.stdout, stderr=p.stderr))
            (OUT/'runs.json').write_text(json.dumps(runs, indent=2)+'\n')
            assert p.returncode == 0 and not p.stderr, runs[-1]
    sdk = Path('/home/kevums/.local/ps3dev-gcc13-wp1064-os')
    library = watch(sdk/'portlibs/ppu/lib/libjpeg.a', '38fb5758f07463b12bb4e80e638aac0fd27028962a3164e07df37d05ef94099d')
    objdump = watch(sdk/'ppu/bin/ppu-objdump')
    bootstrap = {}
    for name in ('jpeg_CreateDecompress', 'jinit_memory_mgr', 'jinit_marker_reader', 'jinit_input_controller',
                 'alloc_small', 'jpeg_get_small', 'jpeg_mem_init', 'self_destruct'):
        result = subprocess.check_output([str(objdump), '-dr', '--disassemble=.'+name, str(library)], text=True)
        begin = result.index('<.'+name+'>:')
        end = result.find('\n\n', begin)
        assert end > begin
        bootstrap[name] = result[begin:end]+'\n'
        p = OUT/(name+'.ppu.txt'); p.write_text(bootstrap[name]); watch(p)
    # Native creation is independent of JPEG input. These are the bootstrap
    # object requests before the replacement manager is installed.
    assert 'R_PPC64_REL24\tjinit_memory_mgr' in bootstrap['jpeg_CreateDecompress']
    assert 'R_PPC64_REL24\tjinit_marker_reader' in bootstrap['jpeg_CreateDecompress']
    assert 'R_PPC64_REL24\tjinit_input_controller' in bootstrap['jpeg_CreateDecompress']
    assert re.search(r'li\s+r4,168', bootstrap['jinit_memory_mgr'])
    assert re.search(r'li\s+r5,264', bootstrap['jinit_marker_reader'])
    assert re.search(r'li\s+r5,48', bootstrap['jinit_input_controller'])
    assert 'R_PPC64_REL24\tmalloc' in bootstrap['jpeg_get_small']
    watch(__file__)
    result = dict(work_package='WP-1422', passed=True, actual_dialog_body=True,
        control_rejects_observed_memory=True, candidate_publishes_at_observed_memory=True,
        threshold_query_failure_and_recovery=True, reserve_bytes=8388608,
        modeled_kernel_and_osg=True, native_jpeg_bootstrap_instructions_retained=True,
        native_jpeg_bootstrap_object_requests=[168, 264, 48],
        native_bootstrap_includes_pool_slop_and_allocator_overhead=True,
        native_peak_memory_measured=False, runtime_tested=False, runs=runs, checked_files_sha256=checked)
    (OUT/'result.json').write_text(json.dumps(result, indent=2)+'\n')
    print('WP1422_EDGES_PASS actual_dialog_memory_boundaries=1 native_bootstrap_retained=1')


if __name__ == '__main__': main()
