"""Add bounded first-interior diagnostics to the exact WP1400 retained scene source."""
import difflib
import json
from pathlib import Path
import re

from prepare_map_save_memory_wp1395 import ROOT, digest
from prepare_save_preview_wp1391 import replace

BASE=ROOT/'artifacts/diagnostics/wp1400-menu-focus-nativepack-v1/candidate-identity.json'
BASE_SHA='d585e8ccdeae4de43c0843655adc7a361f752197ccd1f3e1605cc153f06d173d'
AUDIT=ROOT/'reports/renderer/wp1400-menu-focus-native-audit-v1.json'
AUDIT_SHA='661134879b1375476ca06ac98b879c4e924687dfb739397d0b934faf6bc895dc'
SOURCE=Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
OUT=ROOT/'artifacts/diagnostics/wp1402-cell-load-trace-source-v1'
RELATIVES=['apps/openmw/mwworld/scene.cpp']
TARGETS=['apps/openmw/CMakeFiles/openmw-lib.dir/mwworld/scene.cpp.obj']
HELPER=ROOT/'platform/ps3/world/CellLoadTrace.hpp'


def transform(relative, text):
    assert relative == RELATIVES[0]
    text=replace(text, '#include <ppu-lv2.h>', '#include <ppu-lv2.h>\n#include <sys/systime.h>\n#include <platform/ps3/world/CellLoadTrace.hpp>')
    anchor='    void reportPs3SceneClearMemory(const char* stage)'
    helper='''    OpenMWPS3::Diagnostic::CellLoadTrace::Memory samplePs3CellLoadMemory()
    {
        Ps3SceneInsertMemoryInfo kernel {};
        const s32 result = queryPs3SceneInsertMemory(&kernel);
        const struct mallinfo heap = mallinfo();
        return { sysGetSystemTime(), static_cast<int>(result), kernel.available,
            heap.arena, heap.uordblks, heap.fordblks };
    }

    OpenMWPS3::Diagnostic::CellLoadTrace& ps3CellLoadTrace()
    {
        static OpenMWPS3::Diagnostic::CellLoadTrace trace(
            "/dev_hdd0/tmp/openmw_ps3_w1402_cell_load_trace.txt", samplePs3CellLoadMemory);
        return trace;
    }

'''
    text=replace(text, anchor, helper+anchor)
    macros='''#if defined(__PSL1GHT__)
#define PS3_CELL_STAGE(stage) ps3CellLoadTrace().record(stage)
#define PS3_CELL_OBJECT(stage) do { if (ps3CellLoadTrace().active()) \\
    ps3CellLoadTrace().object(stage, pass, sequence, ps3ReferenceIdText(ptr)); } while (false)
#define PS3_CELL_SCOPE OpenMWPS3::Diagnostic::CellLoadTrace::Scope ps3CellScope(ps3CellLoadTrace())
#else
#define PS3_CELL_STAGE(stage) ((void)0)
#define PS3_CELL_OBJECT(stage) ((void)0)
#define PS3_CELL_SCOPE ((void)0)
#endif

'''
    text=replace(text, 'namespace\n{\n    using MWWorld::RotationOrder;', macros+'namespace\n{\n    using MWWorld::RotationOrder;')
    text=replace(text, '            reportPs3SceneInsertMemory(pass, sequence, "begin", ptr);',
        '            PS3_CELL_OBJECT("begin");\n            reportPs3SceneInsertMemory(pass, sequence, "begin", ptr);')
    text=replace(text, '            reportPs3SceneInsertMemory(pass, sequence, event, ptr);',
        '            reportPs3SceneInsertMemory(pass, sequence, event, ptr);\n            PS3_CELL_OBJECT("object_return");')
    text=replace(text, '''            if (mLoadingListener != nullptr)
                mLoadingListener->increaseProgress(1);''', '''            if (mLoadingListener != nullptr)
                mLoadingListener->increaseProgress(1);
            PS3_CELL_OBJECT("progress_return");''')

    def instrument(section_start, section_end, changes):
        nonlocal text
        begin=text.index(section_start); end=text.index(section_end,begin)
        body=text[begin:end]
        for old,new in changes:
            body=replace(body,old,new)
        text=text[:begin]+body+text[end:]

    instrument('    void Scene::changeToInteriorCell(', '    void Scene::changeToExteriorCell(', [
        ('        CellStore& cell = mWorld.getWorldModel().getInterior(cellName);',
         '        PS3_CELL_SCOPE;\n        PS3_CELL_STAGE("interior_lookup_begin");\n        CellStore& cell = mWorld.getWorldModel().getInterior(cellName);\n        PS3_CELL_STAGE("interior_lookup_end");'),
        ('        Loading::ScopedLoad load(loadingListener);', '        PS3_CELL_STAGE("loading_scope_begin");\n        Loading::ScopedLoad load(loadingListener);\n        PS3_CELL_STAGE("loading_scope_ready");'),
        ('        auto navigatorUpdateGuard = mNavigator.makeUpdateGuard();', '        PS3_CELL_STAGE("navigator_guard_begin");\n        auto navigatorUpdateGuard = mNavigator.makeUpdateGuard();\n        PS3_CELL_STAGE("navigator_guard_end");'),
        ('        loadingListener->setProgressRange(cell.count());', '        PS3_CELL_STAGE("progress_range_begin");\n        loadingListener->setProgressRange(cell.count());\n        PS3_CELL_STAGE("progress_range_end");'),
        ('        // Load cell.', '        PS3_CELL_STAGE("navigator_bounds_end");\n        // Load cell.'),
        ('        loadCell(cell, loadingListener, changeEvent, position.asVec3(), navigatorUpdateGuard.get());',
         '        PS3_CELL_STAGE("load_cell_begin");\n        loadCell(cell, loadingListener, changeEvent, position.asVec3(), navigatorUpdateGuard.get());\n        PS3_CELL_STAGE("load_cell_end");'),
        ('        navigatorUpdateGuard.reset();', '        PS3_CELL_STAGE("navigator_release_begin");\n        navigatorUpdateGuard.reset();\n        PS3_CELL_STAGE("navigator_release_end");'),
        ('        changePlayerCell(cell, position, adjustPlayerPos);', '        PS3_CELL_STAGE("player_cell_begin");\n        changePlayerCell(cell, position, adjustPlayerPos);\n        PS3_CELL_STAGE("player_cell_end");'),
        ('        mWorld.adjustSky();', '        mWorld.adjustSky();\n        PS3_CELL_STAGE("fog_sky_end");'),
        ('        MWBase::Environment::get().getWindowManager()->changeCell(mCurrentCell);',
         '        PS3_CELL_STAGE("window_cell_begin");\n        MWBase::Environment::get().getWindowManager()->changeCell(mCurrentCell);\n        PS3_CELL_STAGE("window_cell_end");'),
        ('        MWBase::Environment::get().getWorld()->getPostProcessor()->setExteriorFlag(cell.getCell()->isQuasiExterior());',
         '        MWBase::Environment::get().getWorld()->getPostProcessor()->setExteriorFlag(cell.getCell()->isQuasiExterior());\n        PS3_CELL_STAGE("interior_body_complete");'),
    ])
    instrument('    void Scene::loadCell(', '    void Scene::clear()', [
        ('        // register local scripts', '        PS3_CELL_STAGE("cell_pathgrid_end");\n        // register local scripts'),
        ('        insertCell(cell, loadingListener, position, navigatorUpdateGuard);',
         '        PS3_CELL_STAGE("cell_scripts_respawn_end");\n        insertCell(cell, loadingListener, position, navigatorUpdateGuard);\n        PS3_CELL_STAGE("cell_insert_end");'),
        ('        mRendering.addCell(&cell);', '        PS3_CELL_STAGE("render_cell_begin");\n        mRendering.addCell(&cell);\n        PS3_CELL_STAGE("render_cell_end");'),
        ('        MWBase::Environment::get().getWindowManager()->addCell(&cell);',
         '        PS3_CELL_STAGE("ui_add_cell_begin");\n        MWBase::Environment::get().getWindowManager()->addCell(&cell);\n        PS3_CELL_STAGE("ui_add_cell_end");'),
        ('        if (!cell.isExterior() && !cellVariant.isQuasiExterior())',
         '        PS3_CELL_STAGE("water_setup_end");\n        if (!cell.isExterior() && !cellVariant.isQuasiExterior())'),
        ('        mPreloader->notifyLoaded(&cell);', '        PS3_CELL_STAGE("preloader_notify_begin");\n        mPreloader->notifyLoaded(&cell);\n        PS3_CELL_STAGE("preloader_notify_end");'),
    ])
    instrument('    void Scene::insertCell(', '    void Scene::addObjectToScene(', [
        ('        cell.forEach(insertVisitor);', '        PS3_CELL_STAGE("collect_objects_begin");\n        cell.forEach(insertVisitor);\n        PS3_CELL_STAGE("collect_objects_end");'),
        ('        insertVisitor.insert("rendering",', '        PS3_CELL_STAGE("rendering_pass_begin");\n        insertVisitor.insert("rendering",'),
        ('        insertVisitor.insert("physics",', '        PS3_CELL_STAGE("rendering_pass_end");\n        PS3_CELL_STAGE("physics_pass_begin");\n        insertVisitor.insert("physics",'),
        ('        });\n#if defined(__PSL1GHT__)', '        });\n        PS3_CELL_STAGE("physics_pass_end");\n#if defined(__PSL1GHT__)'),
    ])
    # Calls carry no trailing semicolon; the PS3 macro supplies it. On desktop
    # they disappear completely, preserving preprocessed production tokens.
    text=re.sub(r'^(\s*PS3_CELL_(?:STAGE|OBJECT)\([^\n]*\));$', r'\1', text, flags=re.M)
    text=text.replace('        PS3_CELL_SCOPE;', '        PS3_CELL_SCOPE')
    text=text.replace('#define PS3_CELL_STAGE(stage) ps3CellLoadTrace().record(stage)',
        '#define PS3_CELL_STAGE(stage) ps3CellLoadTrace().record(stage);')
    text=text.replace('} while (false)\n#define PS3_CELL_SCOPE', '} while (false);\n#define PS3_CELL_SCOPE')
    text=text.replace('ps3CellScope(ps3CellLoadTrace())\n#else', 'ps3CellScope(ps3CellLoadTrace());\n#else')
    text=text.replace('#define PS3_CELL_STAGE(stage) ((void)0)', '#define PS3_CELL_STAGE(stage)')
    text=text.replace('#define PS3_CELL_OBJECT(stage) ((void)0)', '#define PS3_CELL_OBJECT(stage)')
    text=text.replace('#define PS3_CELL_SCOPE ((void)0)', '#define PS3_CELL_SCOPE')
    return text


def main():
    assert not OUT.exists() and digest(BASE)==BASE_SHA and digest(AUDIT)==AUDIT_SHA
    base=json.loads(BASE.read_bytes())
    row=base['engine_applied_copies'][str(SOURCE/RELATIVES[0])]
    original=Path(row['path']); assert digest(original)==row['sha256']
    before=original.read_text(); after=transform(RELATIVES[0],before)
    result=dict(relative=RELATIVES[0],original=str(original),original_sha256=digest(original))
    for role,text in (('control',before),('candidate',after)):
        path=OUT/role/RELATIVES[0]; path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(text.encode())
        result[role]=str(path); result[role+'_sha256']=digest(path)
    patch=ROOT/'overlays/openmw-0.51.0/wp1402-ps3-cell-load-trace.patch'; assert not patch.exists()
    patch.write_bytes(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),
        fromfile='a/'+RELATIVES[0],tofile='b/'+RELATIVES[0])).encode())
    retained_helper=OUT/'helper/CellLoadTrace.hpp'
    retained_helper.parent.mkdir(); retained_helper.write_bytes(HELPER.read_bytes())
    manifest=dict(work_package='WP-1402',baseline=str(BASE),baseline_sha256=BASE_SHA,
        baseline_audit=str(AUDIT),baseline_audit_sha256=AUDIT_SHA,files=[result],
        patches=[dict(path=str(patch),sha256=digest(patch))],
        helper=str(HELPER),helper_sha256=digest(HELPER),
        retained_helper=str(retained_helper),
        preparer=str(Path(__file__).resolve()),preparer_sha256=digest(__file__),
        class_layout_unchanged=True,gameplay_operations_retained=True,
        native_game_compiled=False,runtime_tested=False,hardware_freeze_resolved=False)
    (OUT/'source-manifest.json').write_bytes((json.dumps(manifest,indent=2)+'\n').encode())
    print('WP1402_SOURCE_PREPARED units=1 first_interior_only=1')


if __name__=='__main__': main()
