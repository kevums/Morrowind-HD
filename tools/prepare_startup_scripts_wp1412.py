"""Prepare additive script profiling only after original native units reproduce."""
import difflib
import json
import re
from pathlib import Path

from prepare_map_save_memory_wp1395 import ROOT, digest
from prepare_save_preview_wp1391 import replace

BASE=ROOT/'artifacts/diagnostics/wp1408-leaf-uniform-batch-nativepack-v1/candidate-identity.json'
BASE_SHA='e29a0b7eeff54b8c3779d13471ffe8636ce3f58cca511f02ed60409bc4f61c22'
AUDIT=ROOT/'reports/renderer/wp1408-leaf-uniform-batch-native-audit-v1.json'
AUDIT_SHA='3ecdae5282f69b8a9ff8871e1753ce6f78577c8ea13676f8d59578cd91551c82'
SOURCE=Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
OUT=ROOT/'artifacts/diagnostics/wp1412-startup-scripts-source-v1'
RELATIVES=['apps/openmw/mwworld/worldimp.cpp','apps/openmw/mwscript/scriptmanagerimp.cpp']
TARGETS=['apps/openmw/CMakeFiles/openmw-lib.dir/'+r.removeprefix('apps/openmw/')+'.obj' for r in RELATIVES]
HELPER=ROOT/'platform/ps3/diagnostics/StartupScriptTrace.hpp'


def transform(relative, text):
    include='#if defined(__PSL1GHT__)\n#include <platform/ps3/diagnostics/StartupScriptTrace.hpp>\n#endif\n\n'
    if relative==RELATIVES[0]:
        macros='''#if defined(__PSL1GHT__)
#define PS3_STARTUP_BEGIN { OpenMWPS3::Diagnostic::StartupScriptTrace::Session ps3Startup(OpenMWPS3::Diagnostic::startupScriptTrace());
#define PS3_STARTUP_END ps3Startup.complete(); }
#define PS3_STARTUP_PASS_BEGIN(i) { OpenMWPS3::Diagnostic::startupScriptTrace().setPass((i)+1); OpenMWPS3::Diagnostic::StartupScriptTrace::Span ps3Pass(OpenMWPS3::Diagnostic::startupScriptTrace(), "pass", "none");
#define PS3_STARTUP_PASS_END ps3Pass.complete(); }
#else
#define PS3_STARTUP_BEGIN
#define PS3_STARTUP_END
#define PS3_STARTUP_PASS_BEGIN(i)
#define PS3_STARTUP_PASS_END
#endif

'''
        text=include+macros+text
        text=replace(text, '            for (int i = 0; i < 5; ++i)', '            PS3_STARTUP_BEGIN\n            for (int i = 0; i < 5; ++i)')
        text=replace(text, '                MWBase::Environment::get().getScriptManager()->getGlobalScripts().run();',
            '                PS3_STARTUP_PASS_BEGIN(i)\n                MWBase::Environment::get().getScriptManager()->getGlobalScripts().run();\n                PS3_STARTUP_PASS_END')
        text=replace(text, '            OPENMW_PS3_NEW_GAME_STAGE("startup_scripts_end");',
            '            PS3_STARTUP_END\n            OPENMW_PS3_NEW_GAME_STAGE("startup_scripts_end");')
    else:
        assert relative==RELATIVES[1]
        macros='''#if defined(__PSL1GHT__)
#define PS3_SCRIPT_SPAN(variable, phase) OpenMWPS3::Diagnostic::StartupScriptTrace::Span variable(OpenMWPS3::Diagnostic::startupScriptTrace(), phase, name.is<ESM::StringRefId>() ? name.getRefIdString().c_str() : "non_string");
#define PS3_SCRIPT_DONE(variable, result) variable.complete(result);
#else
#define PS3_SCRIPT_SPAN(variable, phase)
#define PS3_SCRIPT_DONE(variable, result)
#endif

'''
        text=include+macros+text
        for fn,phase,var in [('compile','compile','ps3Compile'),('run','run','ps3Run')]:
            start=text.index('    bool ScriptManager::'+fn+'(')
            end=text.index('\n    }\n',start)+7
            body=text[start:end]
            body=replace(body, '\n    {\n', '\n    {\n        PS3_SCRIPT_SPAN('+var+', "'+phase+'")\n')
            # Return markers distinguish success, ordinary false, and unwinding.
            body=re.sub(r'^( +)(return (true|false);)$',
                lambda m: m[1]+'PS3_SCRIPT_DONE('+var+', '+m[3]+')\n'+m[1]+m[2], body,flags=re.M)
            if fn=='run':
                body=replace(body,'        const auto& target = interpreterContext.getTarget();',
                    '        PS3_SCRIPT_SPAN(ps3Target, "target")\n        const auto& target = interpreterContext.getTarget();\n        PS3_SCRIPT_FINISH(ps3Target)')
                body=replace(body,'                mInterpreter.run(iter->second.mProgram, interpreterContext);',
                    '                PS3_SCRIPT_SPAN(ps3Execute, "execute")\n                mInterpreter.run(iter->second.mProgram, interpreterContext);\n                PS3_SCRIPT_DONE(ps3Execute, true)')
            text=text[:start]+body+text[end:]
        text=text.replace('#define PS3_SCRIPT_DONE(variable, result) variable.complete(result);',
            '#define PS3_SCRIPT_DONE(variable, result) variable.complete(result);\n#define PS3_SCRIPT_FINISH(variable) variable.finish();')
        text=text.replace('#define PS3_SCRIPT_DONE(variable, result)\n',
            '#define PS3_SCRIPT_DONE(variable, result)\n#define PS3_SCRIPT_FINISH(variable)\n')
    return text


def main():
    assert not OUT.exists() and digest(BASE)==BASE_SHA and digest(AUDIT)==AUDIT_SHA
    control_path=ROOT/'artifacts/diagnostics/wp1412-startup-scripts-control-v1/control-result.json'
    control=json.loads(control_path.read_bytes())
    assert all(control[k] for k in ('all_controls_reproduced','source_restored','inputs_unchanged'))
    files=[]; patches=[]
    for relative in RELATIVES:
        original=Path(control['retained_source_copies'][relative]['path'])
        assert digest(original)==control['retained_source_copies'][relative]['sha256']
        before=original.read_text(); after=transform(relative,before)
        row=dict(relative=relative,original=str(original),original_sha256=digest(original))
        for role,text in [('control',before),('candidate',after)]:
            p=OUT/role/relative; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(text.encode())
            row[role]=str(p); row[role+'_sha256']=digest(p)
        files.append(row)
        patches.append(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/'+relative,tofile='b/'+relative)))
    patch=ROOT/'overlays/openmw-0.51.0/wp1412-ps3-startup-scripts.patch'; assert not patch.exists()
    patch.write_bytes(''.join(patches).encode())
    retained=OUT/'helper/StartupScriptTrace.hpp'; retained.parent.mkdir(); retained.write_bytes(HELPER.read_bytes())
    manifest=dict(work_package='WP-1412',baseline=str(BASE),baseline_sha256=BASE_SHA,
        baseline_audit=str(AUDIT),baseline_audit_sha256=AUDIT_SHA,files=files,
        control_result=str(control_path),control_result_sha256=digest(control_path),
        patches=[dict(path=str(patch),sha256=digest(patch))],helper=str(HELPER),helper_sha256=digest(HELPER),retained_helper=str(retained),
        preparer=str(Path(__file__).resolve()),preparer_sha256=digest(__file__),
        class_layout_unchanged=True,gameplay_operations_retained=True,native_game_compiled=False,
        runtime_tested=False,hardware_freeze_resolved=False)
    (OUT/'source-manifest.json').write_bytes((json.dumps(manifest,indent=2)+'\n').encode())
    print('WP1412_SOURCE_PREPARED units=2 startup_only=1')


if __name__=='__main__': main()
