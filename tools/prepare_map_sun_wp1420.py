"""Retain per-camera sun uniforms even when the point-light count is zero."""
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/'artifacts/diagnostics/wp1417-movie-queue-nativepack-v2/candidate-identity.json'
BASE_SHA = 'b2ae2e093dc0fa0405cc59f7ee0d969490fa411e4f06342df15f3d503143f843'
AUDIT = ROOT/'reports/renderer/wp1417-movie-queue-native-audit-v1.json'
AUDIT_SHA = '908a95d9c8fba306909709bdfe0faa79f0a56dd9b7c5d5af53a938eef8326c4d'
OUT = ROOT/'artifacts/diagnostics/wp1420-map-sun-source-v1'
RELATIVE = 'platform/ps3/osg/OsgRenderLeafBridge.cpp'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def transform(text):
    old = '''            const osg::Uniform* lightBuffer
                = uboLightsResolved ? nullptr : resolvedUniform(state, uniformQueryNames().lightBuffer, batch);
            for (int index = 0;'''
    new = '''            const osg::Uniform* lightBuffer
                = uboLightsResolved ? nullptr : resolvedUniform(state, uniformQueryNames().lightBuffer, batch);
            // OpenMW evaluates LightBuffer[0] as the sun independently of
            // PointLightCount. Map cameras override that element without
            // adding point lights. Prefer their resolved sun to world fallback.
            if (lightBuffer != nullptr)
                requestedLights = std::max(requestedLights, 1);
            for (int index = 0;'''
    assert text.count(old) == 1
    return text.replace(old, new)


def main():
    assert digest(BASE) == BASE_SHA and digest(AUDIT) == AUDIT_SHA
    base, audit = (json.loads(path.read_bytes()) for path in (BASE, AUDIT))
    assert audit['verification_passed'] and audit['native_identity_sha256'] == BASE_SHA
    row = base['retained_root_controls'][str(ROOT/RELATIVE)]
    source = Path(row['path'])
    assert digest(source) == row['sha256']
    assert not OUT.exists()
    before = source.read_text()
    after = transform(before)
    result = dict(relative=RELATIVE, original=str(source), original_sha256=digest(source))
    for role, text in (('control', before), ('candidate', after)):
        path = OUT/role/RELATIVE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode())
        result[role], result[role+'_sha256'] = str(path), digest(path)
    patch = ROOT/'overlays/openmw-0.51.0/wp1420-ps3-map-sun.patch'
    assert not patch.exists()
    patch.write_bytes(''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
        fromfile='a/'+RELATIVE, tofile='b/'+RELATIVE)).encode())
    manifest = dict(work_package='WP-1420', baseline=str(BASE), baseline_sha256=BASE_SHA,
        baseline_audit=str(AUDIT), baseline_audit_sha256=AUDIT_SHA, files=[result],
        preparer=str(Path(__file__).resolve()), preparer_sha256=digest(__file__),
        patch=str(patch), patch_sha256=digest(patch),
        new_per_leaf_allocations=0, point_light_capacity_changed=False,
        map_visual_fix_verified=False, native_compiled=False, hardware_tested=False)
    (OUT/'source-manifest.json').write_bytes((json.dumps(manifest, indent=2)+'\n').encode())
    print('WP1420_SOURCE_PREPARED units=1 baseline_unchanged=1')


if __name__ == '__main__':
    main()
