"""Component 437, platform/ps3/osg/OsgMyGuiBridge.cpp: finding a UI batch no longer walks the whole cache (v5.36, 2026-12-22).

    python3 -B claude/v536/bridge/build437.py NAME          (WSL, about 1 minute)
    python3 -B claude/v536/bridge/build437.py --dump FILE   (the changed source)

The bridge keeps the uploaded vertices of up to 640 UI batches. Every batch that was new or changed walked all entries
(118 KiB), which while a window with hundreds of icons is rebuilt means once per icon layer. An exact index (array address
to entry), a list of free entries and a cursor that gives back the vertices of destroyed arrays (four entries a lookup, all
of them when no entry is free) do the same in a few steps. The switch file USRDIR/config/hud-hints-off, which already turned
the hints of v5.05 off, now gives the plain walk. The texture line of openmw-claude-ui.txt gets batches=, geometry_uploads=
and geometry_evicted=.

Input: 5.35's source and object (DIAG/splitscreen-ui-bridge-535-a), reproduced first.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / 'openmw-ps3/tools')]

PARENT = 'splitscreen-ui-bridge-535-a'
MEMBER = 'OsgMyGuiBridge.cpp.obj'


def once(text, old, new):
    assert text.count(old) == 1, (text.count(old), old[:90])
    return text.replace(old, new)


INDEX = (HERE / 'index.inc').read_text(encoding='utf-8')
LOOKUP = (HERE / 'lookup.inc').read_text(encoding='utf-8')


def edited(text):
    # The index follows the hints of v5.05 in the first anonymous namespace.
    text = once(text, """        ClaudeUiHints& claudeUiHints()
        {
            static ClaudeUiHints hints;
            return hints;
        }
""", """        ClaudeUiHints& claudeUiHints()
        {
            static ClaudeUiHints hints;
            return hints;
        }

""" + INDEX)
    begin = text.index("        ClaudeUiHints& hints = claudeUiHints();\n        const std::size_t hintSlot")
    end = text.index("        for (GeometryEntry& entry : mGeometry)\n", begin)
    text = text[:begin] + LOOKUP + text[end:]
    # The walk stays for hud-hints-off.
    text = once(text, """        for (GeometryEntry& entry : mGeometry)
        {
            if (entry.handle != Renderer::InvalidNativeResource
                && !entry.array.valid())
""", """        for (GeometryEntry& entry : std::span(mGeometry.data(), hints.on ? 0 : mGeometry.size()))
        {
            if (entry.handle != Renderer::InvalidNativeResource
                && !entry.array.valid())
""")
    text = once(text, """                    ++mStats.geometryHits;
                    hints.entry[hintSlot] = static_cast<std::uint16_t>(&entry - mGeometry.data());
                    return true;
""", """                    ++mStats.geometryHits;
                    return true;
""")
    text = once(text, """            mGeometryEvictionCursor
                = (mGeometryEvictionCursor + 1) % mGeometry.size();
            mBackend->releaseGeometry(destination->handle);
""", """            mGeometryEvictionCursor
                = (mGeometryEvictionCursor + 1) % mGeometry.size();
            if (hints.on)
            {
                taken.entry = static_cast<std::size_t>(destination - mGeometry.data());
                known.drop(taken.entry);
            }
            ++known.evicted;
            mBackend->releaseGeometry(destination->handle);
""")
    text = once(text, """        hints.entry[hintSlot] = static_cast<std::uint16_t>(destination - mGeometry.data());
        ++mStats.geometryUploads;
""", """        if (hints.on)
            known.put(array, static_cast<std::size_t>(destination - mGeometry.data()));
        ++mStats.geometryUploads;
""")
    text = once(text, "        mGeometryEvictionCursor = 0;\n",
                "        mGeometryEvictionCursor = 0;\n        claudeUiGeometryIndex().owner = nullptr;\n")
    # The line of the texture cache also counts batches.
    text = once(text, "            void report()\n", "            void report(const NativeUiBridgeStats& stats)\n")
    text = once(text, """                    "slot_retries=%u skipped=%u idle_released=%u\\n",
""", """                    "slot_retries=%u skipped=%u idle_released=%u batches=%u geometry_uploads=%u "
                    "geometry_evicted=%u geometry_sweeps=%u\\n",
""")
    text = once(text, "protectedOverflows, swept, slotRetries, skipped, idleReleased);\n",
                "protectedOverflows, swept, slotRetries, skipped, idleReleased,\n"
                "                    stats.batchesVisited, stats.geometryUploads, claudeUiGeometryIndex().evicted,\n"
                "                    claudeUiGeometryIndex().sweeps);\n")
    assert text.count("cache.report();") == 4
    return text.replace("cache.report();", "cache.report(mStats);")


def main():
    import claude_build_ui_textures as ui
    from build_steady_render_position import apply_native_patch, digest, replay_flags, sdk_environment
    parent = ui.DIAG / PARENT
    before = (parent / 'OsgMyGuiBridge.cpp').read_text(encoding='utf-8')
    after = edited(before)
    if sys.argv[1] == '--dump':
        Path(sys.argv[2]).write_text(after, encoding='utf-8', newline='\n')
        return
    out = ui.DIAG / sys.argv[1]
    assert not out.exists(), out
    stamp = json.loads((parent / 'native-build.json').read_text())
    old, = stamp['members']
    unit = ui.recipe_unit()
    mapping = ui.reconstruct(unit)
    with TemporaryDirectory(dir=ui.VIEW.parent, prefix='claude-bridge437-') as temp:
        tree = Path(temp) / 'tree'
        shutil.copytree(ui.VIEW, tree, copy_function=lambda a, b: Path(b).hardlink_to(a))
        header, = stamp['added_headers']                       # Codex's renderer/ParticleVertexUpload.hpp
        source = ROOT / 'openmw-ps3' / header
        target = tree / header
        if not target.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        assert digest(target) == stamp['added_headers'][header], header
        flags = replay_flags(tree, unit['command'], mapping)
        obj, dep = Path(temp) / 'x.obj', Path(temp) / 'x.d'

        def compile_(text):
            place = tree / ui.SOURCE
            place.unlink()
            place.write_text(text, encoding='utf-8', newline='\n')
            run = subprocess.run([*flags, '-MD', '-MF', dep, '-c', place, '-o', obj], cwd=tree,
                                 env=sdk_environment(unit['command']), text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if run.returncode:
                raise RuntimeError('\n'.join(l for l in run.stdout.splitlines() if 'error' in l) or run.stdout[-4000:])
            return digest(obj)

        control = compile_(before)
        assert control == old['after_sha256'], control
        print("reproduces 5.35's bridge", control, flush=True)
        result = compile_(after)
        out.mkdir()
        shutil.copyfile(obj, out / MEMBER)
    (out / 'OsgMyGuiBridge.cpp').write_text(after, encoding='utf-8', newline='\n')
    row = dict(member=MEMBER, member_index=437, command_index=185, before_sha256=control, after_sha256=result,
               object_path=MEMBER, object_sha256=result, control_object_sha256=control)
    receipt = dict(parent_identity_sha256=stamp['parent_identity_sha256'], command_index=185, members=[row],
                   source=PARENT, description='An exact index of the uploaded UI batches', game_link_executed=False)
    (out / 'native-build.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(sys.argv[1], result, flush=True)


if __name__ == '__main__':
    main()
