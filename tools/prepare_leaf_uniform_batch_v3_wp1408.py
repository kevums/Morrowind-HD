"""Prepare a per-leaf live-uniform table against the retained current renderer."""
import difflib
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
NAME = 'platform/ps3/osg/OsgRenderLeafBridge.cpp'
NAMES = ('pass', 'opacity', 'PointLightIndex', 'PointLightCount', 'LightBuffer',
         'maximumShadowMapDistance', 'shadowFadeStart', 'emissiveMult', 'specStrength',
         'alphaRef', 'openmwPs3StereoEye', 'ps3OpaqueDepthTextureUnit',
         'shadowTexture0', 'shadowTexture1', 'shadowTexture2',
         'shadowSpaceMatrix0', 'shadowSpaceMatrix1', 'shadowSpaceMatrix2')


def declaration():
    cases = []
    for length in sorted({len(n) for n in NAMES}):
        cases.append(f'                    case {length}:\n')
        for index, name in enumerate(NAMES):
            if len(name) == length:
                cases.append(f'                        if (name == "{name}") return {index};\n')
        cases.append('                        break;\n')
    return '''        // A snapshot of uniform selection for one render leaf only. Values stay
        // in their live Uniform objects; no selection survives a leaf boundary.
        class LeafUniformBatch
        {
        public:
            static constexpr std::size_t Count = 18;
            explicit LeafUniformBatch(osg::State& state)
                : mState(&state)
            {
                // Dense unrelated lists can cost more to scan than the original
                // named lookups. Keep that path; this preflight visits no entries.
                const auto& stack = state.getStateSetStack();
                std::size_t entries = 0;
                for (const osg::StateSet* stateSet : stack)
                    if (stateSet != nullptr) entries += stateSet->getUniformList().size();
                if (entries > 48 * stack.size())
                {
                    mState = nullptr;
                    return;
                }
                mUniforms.fill(nullptr);
                std::array<osg::StateAttribute::OverrideValue, Count> flags {};
                for (const osg::StateSet* stateSet : stack)
                {
                    if (stateSet == nullptr) continue;
                    for (const auto& entry : stateSet->getUniformList())
                    {
                        const std::size_t slot = querySlot(entry.first);
                        if (slot == Count) continue;
                        const auto& pair = entry.second;
                        if (mUniforms[slot] != nullptr
                            && (flags[slot] & osg::StateAttribute::OVERRIDE) != 0
                            && (pair.second & osg::StateAttribute::PROTECTED) == 0)
                            continue;
                        mUniforms[slot] = pair.first.get();
                        flags[slot] = pair.second;
                    }
                }
            }

            bool lookup(const osg::State& state, const std::string& name,
                const osg::Uniform*& result) const
            {
                if (&state != mState) return false;
                const std::size_t slot = querySlot(name);
                if (slot == Count) return false;
                result = mUniforms[slot];
                return true;
            }

        private:
            static std::size_t querySlot(const std::string& name)
            {
                switch (name.size())
                {
''' + ''.join(cases) + '''                    default: break;
                }
                return Count;
            }
            const osg::State* mState;
            std::array<const osg::Uniform*, Count> mUniforms;
        };

'''


def transform(before):
    changes = []

    def replace(old, new, expected=1):
        nonlocal before
        assert before.count(old) == expected, (old, before.count(old))
        before = before.replace(old, new)
        changes.append(dict(old=old, new=new, count=expected))

    replace('        const osg::Uniform* resolvedUniform(osg::State& state, const std::string& name)\n        {\n',
        declaration()+'''        const osg::Uniform* resolvedUniform(osg::State& state, const std::string& name,
            const LeafUniformBatch* batch = nullptr)
        {
            const osg::Uniform* batched = nullptr;
            if (batch != nullptr && batch->lookup(state, name, batched)) return batched;
''')
    for kind, typ in (('Float', 'float'), ('Int', 'int')):
        replace(f'bool resolved{kind}(osg::State& state, const std::string& name, {typ}& value)',
            f'bool resolved{kind}(osg::State& state, const std::string& name, {typ}& value,\n            const LeafUniformBatch* batch = nullptr)')
    replace('const osg::Uniform* uniform = resolvedUniform(state, name);',
            'const osg::Uniform* uniform = resolvedUniform(state, name, batch);', 2)
    replace('const int requestedPointLights, ResolvedWorldState& result)',
            'const int requestedPointLights, ResolvedWorldState& result, const LeafUniformBatch* batch = nullptr)')
    replace('resolvedUniform(state, uniformQueryNames().pointLightIndex)',
            'resolvedUniform(state, uniformQueryNames().pointLightIndex, batch)')
    replace('ResolvedWorldState resolveWorldState(osg::State& state)',
            'ResolvedWorldState resolveWorldState(osg::State& state, const LeafUniformBatch* batch = nullptr)')
    replace('resolveWp1096UboLights(state, requestedLights, result)',
            'resolveWp1096UboLights(state, requestedLights, result, batch)')
    replace('resolvedUniform(state, uniformQueryNames().lightBuffer)',
            'resolvedUniform(state, uniformQueryNames().lightBuffer, batch)')
    for field, target, kind in (
        ('pointLightCount', 'requestedLights', 'Int'),
        ('maximumShadowMapDistance', '\n                result.frame.maximumShadowDistance', 'Float'),
        ('shadowFadeStart', 'result.frame.shadowFadeStart', 'Float'),
        ('emissiveMult', 'result.emissiveMultiplier', 'Float'),
        ('specStrength', 'result.specularStrength', 'Float'), ('alphaRef', 'result.alphaRef', 'Float')):
        separator = '' if target.startswith('\n') else ' '
        old = f'resolved{kind}(state, uniformQueryNames().{field},{separator}{target})'
        replace(old, old[:-1]+', batch)')
    replace('                timing.mark(LeafPhase::Bindings);',
            '                timing.mark(LeafPhase::Bindings);\n                const LeafUniformBatch uniformBatch(mState);')
    for old in (
        'resolvedInt(mState, uniformQueryNames().opaqueDepthTextureUnit, depthUnit)',
        'resolvedUniform(mState, ShadowSamplerNames[cascade])',
        'resolvedUniform(mState, ShadowMatrixNames[cascade])',
        'resolvedInt(mState, uniformQueryNames().pass, resolvedPass)',
        'resolvedFloat(mState, uniformQueryNames().opacity, skyOpacity)',
        'resolveWorldState(mState)',
        'resolvedInt(mState, uniformQueryNames().stereoEye, stereoEye)'):
        replace(old, old[:-1]+', &uniformBatch)')
    return before, changes


def main():
    checked = {}

    def read(path, expected=None):
        path = Path(path).resolve(strict=True)
        raw = path.read_bytes()
        value = hashlib.sha256(raw).hexdigest()
        assert expected is None or expected == value, str(path)
        checked[str(path)] = value
        return raw

    seal = json.loads(read(ROOT/'reports/input/wp1407-completion-v1.json'))
    for path, value in seal['checked_files_sha256'].items(): read(path, value)
    baseline = ROOT/'artifacts/diagnostics/wp1406-ui-reuse-current-nativepack-v1/candidate-identity.json'
    identity = json.loads(read(baseline, 'a7851f442701c94d0b25399cbfc9a4aa470179b291c13a8aee61eeb071742e90'))
    control = identity['retained_root_controls']['/mnt/f/DEV/OpenMW PS3/openmw-ps3/'+NAME]
    source = ROOT/control['path'].split('/openmw-ps3/', 1)[1]
    before = read(source, control['sha256']).decode()
    after, changes = transform(before)
    undo = after
    for change in reversed(changes): undo = undo.replace(change['new'], change['old'])
    assert undo == before
    out = ROOT/'artifacts/diagnostics/wp1408-leaf-uniform-batch-source-v3'
    assert not out.exists()
    for role, text in (('control', before), ('candidate', after)):
        path = out/role/NAME
        path.parent.mkdir(parents=True)
        path.write_bytes(text.encode())
        read(path)
    start = before.index('        const osg::Uniform* resolvedUniform(')
    end = before.index('\n        void copyMatrix(', start)
    legacy = before[start:end].replace('resolvedUniform', 'controlResolvedUniform', 1)
    start = after.index('        // A snapshot of uniform selection')
    end = after.index('\n        void copyMatrix(', start)
    header = '#include <array>\n#include <string>\n#include <osg/State>\n#include <osg/StateSet>\n#include <osg/Uniform>\nnamespace ActualBridge {\n'+legacy+after[start:end]+'}\n'
    (out/'ActualUniformBatch.hpp').write_bytes(header.encode())
    read(out/'ActualUniformBatch.hpp')
    patch = ROOT/'overlays/openmw-0.51.0/wp1408-ps3-leaf-uniform-batch-v3.patch'
    assert not patch.exists()
    patch.write_bytes(''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
        fromfile='a/'+NAME, tofile='b/'+NAME)).encode())
    read(patch); read(__file__)
    manifest = out/'source-manifest.json'
    manifest.write_bytes((json.dumps(dict(work_package='WP-1408', baseline=str(baseline), source=str(source),
        source_sha256=control['sha256'], source_file=NAME, changes=changes, query_names=NAMES,
        snapshot_lifetime='One resolveLeaf call, after particle preparation and before bindings.',
        values_cached=False, cross_leaf_cache=False, root_edited=False, native_built=False,
        checked_files_sha256=checked), indent=2)+'\n').encode())
    print('WP1408_SOURCE_READY retained_current_source=1 root_edited=0 query_names=18')


if __name__ == '__main__':
    main()
