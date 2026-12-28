"""Prepare a bounded negative-reference filter from reproduced native controls."""
import difflib
import json
from pathlib import Path
from prepare_map_save_memory_wp1395 import ROOT, digest
from prepare_save_preview_wp1391 import replace

BASE=ROOT/'artifacts/diagnostics/wp1412-startup-scripts-nativepack-v2/candidate-identity.json'
BASE_SHA='27f172f18a9d514939d54bb4fca345c5e173eba9386705f136c53c5968c916a1'
AUDIT=ROOT/'reports/renderer/wp1412-startup-scripts-native-audit-v1.json'
AUDIT_SHA='0d29aa416fe1241a85110ca873d47cf71496d686fb8d03c436b2b31d417200dd'
SOURCE=Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
OUT=ROOT/'artifacts/diagnostics/wp1413-startup-ref-cache-source-v1'
RELATIVES=['apps/openmw/mwworld/worldimp.cpp','apps/openmw/mwworld/worldmodel.cpp','components/esm3/loadcell.cpp']
TARGETS=['apps/openmw/CMakeFiles/openmw-lib.dir/mwworld/worldimp.cpp.obj',
         'apps/openmw/CMakeFiles/openmw-lib.dir/mwworld/worldmodel.cpp.obj',
         'components/CMakeFiles/components.dir/esm3/loadcell.cpp.obj']
HELPER=ROOT/'platform/ps3/world/StartupReferenceCache.hpp'


def transform(relative,text):
    if relative==RELATIVES[0]:
        text='''#if defined(__PSL1GHT__)
#include <platform/ps3/world/StartupReferenceCache.hpp>
#define PS3_REF_CACHE_BEGIN { OpenMWPS3::World::StartupReferenceCache::Scope ps3RefCache(OpenMWPS3::World::startupReferenceCache());
#define PS3_REF_CACHE_END }
#else
#define PS3_REF_CACHE_BEGIN
#define PS3_REF_CACHE_END
#endif

'''+text
        text=replace(text,'            PS3_STARTUP_BEGIN\n','            PS3_REF_CACHE_BEGIN\n            PS3_STARTUP_BEGIN\n')
        text=replace(text,'            PS3_STARTUP_END\n','            PS3_STARTUP_END\n            PS3_REF_CACHE_END\n')
    elif relative==RELATIVES[1]:
        text=replace(text,'#include <ppu-lv2.h>','#include <ppu-lv2.h>\n#include <platform/ps3/world/StartupReferenceCache.hpp>')
        start=text.index('        bool containsRefIdWithoutCaching(');end=text.index('\n#endif',start)
        body=text[start:end]
        begin='''            const auto* stringId = id.getIf<ESM::StringRefId>();
            OpenMWPS3::World::StartupReferenceCache::Probe filter(
                OpenMWPS3::World::startupReferenceCache(), &cell, cell.mContextList.data(),
                cell.mContextList.size(), stringId ? std::string_view(stringId->getValue()) : std::string_view(),
                stringId != nullptr);
            if (!filter.definitelyAbsent())
            {
'''
        body=replace(body,'            for (std::size_t context = 0;',begin+'            for (std::size_t context = 0;')
        body=replace(body,'                    Log(Debug::Error) << "An error occurred probing references for cell "',
            '                    filter.failed();\n                    Log(Debug::Error) << "An error occurred probing references for cell "')
        body=replace(body,'            for (const auto& [ref, deleted] : cell.mLeasedRefs)',
            '            filter.complete();\n            }\n\n            for (const auto& [ref, deleted] : cell.mLeasedRefs)')
        text=text[:start]+body+text[end:]
    else:
        assert relative==RELATIVES[2]
        text='''#if defined(__PSL1GHT__)
#include <platform/ps3/world/StartupReferenceCache.hpp>
#define PS3_REF_NAME(view) OpenMWPS3::World::startupReferenceCache().observe(view)
#else
#define PS3_REF_NAME(view) view
#endif

'''+text
        text=replace(text,'            matches = id == esm.getHStringView();',
            '            matches = id == PS3_REF_NAME(esm.getHStringView());')
    return text


def main():
    assert not OUT.exists() and digest(BASE)==BASE_SHA and digest(AUDIT)==AUDIT_SHA
    control_path=ROOT/'artifacts/diagnostics/wp1413-startup-ref-cache-control-v1/control-result.json'
    control=json.loads(control_path.read_bytes())
    assert all(control[k] for k in ('all_controls_reproduced','source_restored','inputs_unchanged'))
    files=[];patches=[]
    for relative in RELATIVES:
        source=Path(control['retained_source_copies'][relative]['path'])
        assert digest(source)==control['retained_source_copies'][relative]['sha256']
        before=source.read_text();after=transform(relative,before)
        row=dict(relative=relative,original=str(source),original_sha256=digest(source))
        for role,text in [('control',before),('candidate',after)]:
            p=OUT/role/relative;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(text.encode())
            row[role]=str(p);row[role+'_sha256']=digest(p)
        files.append(row)
        patches.append(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/'+relative,tofile='b/'+relative)))
    patch=ROOT/'overlays/openmw-0.51.0/wp1413-ps3-startup-ref-cache.patch';assert not patch.exists()
    patch.write_bytes(''.join(patches).encode())
    retained=OUT/'helper/StartupReferenceCache.hpp';retained.parent.mkdir();retained.write_bytes(HELPER.read_bytes())
    manifest=dict(work_package='WP-1413',baseline=str(BASE),baseline_sha256=BASE_SHA,
        baseline_audit=str(AUDIT),baseline_audit_sha256=AUDIT_SHA,files=files,
        control_result=str(control_path),control_result_sha256=digest(control_path),
        patches=[dict(path=str(patch),sha256=digest(patch))],helper=str(HELPER),helper_sha256=digest(HELPER),retained_helper=str(retained),
        preparer=str(Path(__file__).resolve()),preparer_sha256=digest(__file__),
        class_layout_unchanged=True,native_game_compiled=False,runtime_tested=False,hardware_freeze_resolved=False)
    (OUT/'source-manifest.json').write_bytes((json.dumps(manifest,indent=2)+'\n').encode())
    print('WP1413_SOURCE_PREPARED units=3 bounded_negative_filter=1')


if __name__=='__main__':main()
