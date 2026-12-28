#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
source_root="$(realpath "${1:?Expected prepared native source}")"
output="$(realpath -m "${2:?Expected new output directory}")"
[[ ! -e "$output" ]]
mkdir -p "$output"
python3 - "$source_root" "$output" <<'PY'
import hashlib, json, sys
from pathlib import Path
source, out = (Path(p) for p in sys.argv[1:])
manifest = json.loads((source/'source-manifest.json').read_bytes())
row = next(r for r in manifest['files'] if r['relative'].endswith('/characterpreview.cpp'))
p = Path(row['candidate']); assert hashlib.sha256(p.read_bytes()).hexdigest() == row['candidate_sha256']
s = p.read_text(); body = s[s.index('    class DrawOnceCallback'):s.index('    // Set up alpha blending mode')]
prefix = r'''
#include "platform/ps3/osg/OsgPreviewCapture.hpp"
#include <components/sceneutil/nodecallback.hpp>
#include <osg/FrameStamp>
#include <osg/Group>
#include <cassert>
#include <iostream>
#define __PSL1GHT__ 1
namespace MWRender {
'''
suffix = r'''
}
#undef __PSL1GHT__
namespace R = OpenMWPS3::Renderer;
namespace O = OpenMWPS3::OSG;
class Targets final : public R::NativeWorldFrameGraph, public R::NativePreviewTargets
{
public:
    R::NativePreviewLease active;
    bool fail = false;
    unsigned begins = 0;
    bool shouldRenderShadowCascade(const R::NativeShadowCascadeRequest&) override { std::abort(); }
    bool beginShadowCascade(const R::NativeShadowCascadeRequest&) override { std::abort(); }
    bool endShadowCascade(bool) override { std::abort(); }
    bool ensureShadowCascade(const R::NativeFrameTextureRequest&) override { std::abort(); }
    bool beginPreview(const R::NativePreviewLease& owner, std::uint32_t) override
    { ++begins; if (fail) return false; active = owner; return true; }
    bool previewActive(const R::NativePreviewLease& owner) const override { return active && owner == active; }
    bool endPreview(const R::NativePreviewLease& owner, bool publish) override
    { assert(previewActive(owner)); active.reset(); return publish; }
    R::NativeResourceHandle resolvePreviewTexture(const R::NativePreviewLease&) override { std::abort(); }
};
class Visitor final : public osg::NodeVisitor
{
public:
    Visitor() : osg::NodeVisitor(TRAVERSE_ALL_CHILDREN) {}
    unsigned visits = 0;
    void apply(osg::Node& node) override
    { ++visits; assert(getFrameStamp()->getSimulationTime() == 0.0); traverse(node); }
};
int main()
{
    Targets targets;
    R::installNativeWorldBackend(nullptr, &targets);
    osg::ref_ptr<osg::Group> graph = new osg::Group, node = new osg::Group;
    osg::ref_ptr<osg::Camera> camera = new osg::Camera;
    osg::ref_ptr<osg::Texture2D> texture = new osg::Texture2D;
    texture->setTextureSize(256, 256);
    auto capture = O::installPreviewCapture(*camera, *texture);
    assert(capture);
    osg::ref_ptr<MWRender::DrawOnceCallback> callback = new MWRender::DrawOnceCallback(graph);
    callback->mNativeCapture = capture;
    Visitor visitor;
    osg::ref_ptr<osg::FrameStamp> frame = new osg::FrameStamp;
    frame->setSimulationTime(42.0); visitor.setFrameStamp(frame);
    visitor.setTraversalNumber(11);
    auto update = [&] {
        (*callback)(node, &visitor);
        assert(visitor.getFrameStamp() == frame && frame->getSimulationTime() == 42.0);
    };
    update(); assert(visitor.visits == 1 && callback->getLastRenderedFrame() == 11);
    capture->begin(); capture->finish();
    update(); update(); assert(visitor.visits == 1 && node->getNodeMask() == 0 && targets.begins == 1);
    // Ordinary CharacterPreview::redraw re-enables the RTT node and resets this callback.
    callback->redrawNextFrame(); node->setNodeMask(~0U);
    visitor.setTraversalNumber(12); update(); capture->begin(); capture->finish();
    assert(visitor.visits == 2 && callback->getLastRenderedFrame() == 12 && targets.begins == 2);
    update(); assert(visitor.visits == 2 && node->getNodeMask() == 0);
    callback->redrawNextFrame(); node->setNodeMask(~0U); targets.fail = true;
    for (unsigned i = 0; i < 3; ++i)
    {
        update(); assert(node->getNodeMask() != 0);
        capture->begin(); capture->finish();
    }
    update(); assert(visitor.visits == 5 && targets.begins == 5 && node->getNodeMask() == 0);
    R::installNativeWorldBackend(nullptr);
    std::cout << "WP1367_PREVIEW_DRAW_ONCE_PASS exact_engine_body=1 static_updates_stopped=1 redraw=1 retries=3 gpu_rendered=0\n";
}
'''
(out/'probe.cpp').write_text(prefix+body+suffix)
(out/'engine-body.cpp').write_text(body)
PY
osg=/home/kevums/.cache/openmw-ps3/wp430-final/osg
engine=/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source
g++ -std=c++20 -O1 -g -Wall -Wextra -Wpedantic -Werror -fsanitize=address,undefined \
    -fno-omit-frame-pointer -fno-pie -no-pie -I"$root" -I"$engine" \
    -isystem "$osg/build-host/include" \
    -isystem "$osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include" \
    -MD -MF "$output/probe.d" "$output/probe.cpp" \
    "$osg/build-host/lib/libosg.a" "$osg/build-host/lib/libOpenThreads.a" -lGL -pthread -ldl -o "$output/probe"
ASAN_OPTIONS=detect_leaks=1 UBSAN_OPTIONS=halt_on_error=1 "$output/probe" > "$output/probe.log"
python3 - "$root" "$source_root" "$output" <<'PY'
import hashlib, json, sys
from pathlib import Path
root, source, out = (Path(p).resolve() for p in sys.argv[1:])
sys.path.insert(0, str(root/'tools'))
from compile_native_world_unit_wp1317 import compiled_dependencies
checked = {}
def check(path, expected=None):
    p=Path(path).resolve(strict=True); h=hashlib.sha256(p.read_bytes()).hexdigest()
    assert expected is None or h == expected, str(p)
    checked[str(p)]=h; return p
manifest=json.loads(check(source/'source-manifest.json').read_bytes())
row=next(r for r in manifest['files'] if r['relative'].endswith('/characterpreview.cpp'))
s=check(row['candidate'],row['candidate_sha256']).read_text()
assert (out/'engine-body.cpp').read_text() == s[s.index('    class DrawOnceCallback'):s.index('    // Set up alpha blending mode')]
for p in compiled_dependencies(out/'probe'): check(p)
for p in ('probe','probe.d','probe.log','engine-body.cpp'): check(out/p)
for p in ('libosg.a','libOpenThreads.a'): check(Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg/build-host/lib')/p)
check(root/'scripts/probe-preview-draw-once-wp1367.sh')
assert 'WP1367_PREVIEW_DRAW_ONCE_PASS' in (out/'probe.log').read_text()
result=dict(work_package='WP-1367',exact_engine_callback=True,real_osg=True,asan_ubsan_passed=True,
    static_preview_updates_stop=True,ordinary_redraw_resumes=True,failed_target_retries_bounded=True,
    source_frame_stamp_restored=True,gpu_rendered=False,native_built=False,physical_ps3_evidence=False,
    checked_files_sha256=checked)
(out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print('WP1367_PREVIEW_DRAW_ONCE_HOST_PASS files='+str(len(checked))+' gpu_rendered=0')
PY
