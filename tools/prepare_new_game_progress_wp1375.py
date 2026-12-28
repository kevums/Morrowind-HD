#!/usr/bin/env python3
"""Prepare bounded New Game checkpoints from byte-reproduced native sources."""
import argparse
import difflib
import json
from pathlib import Path

from control_new_game_units_wp1375 import BASE_SHA, ROOT, SOURCE, digest

CONTROL = ROOT/'artifacts/diagnostics/wp1375-new-game-controls-v1/control-result.json'
CONTROL_SHA = 'fee063544cf9ec15d934edc5459903bba26e3e3beba2ecb212c3030d89034afa'
HEADER = 'platform/ps3/diagnostics/NewGameProgress.hpp'
HELPER = r'''#ifndef OPENMW_PS3_NEW_GAME_PROGRESS_HPP
#define OPENMW_PS3_NEW_GAME_PROGRESS_HPP

#ifdef __PSL1GHT__
#include <cerrno>
#include <cstdio>
#include <sys/systime.h>

namespace OpenMWPS3::Diagnostic
{
    // These entry points run synchronously on the engine's main thread.
    // An inline function's local static is shared across translation units.
    // No frame-loop hooks, allocation queries, waits or renderer commands.
    inline void newGameProgress(const char* stage) noexcept
    {
        static unsigned records = 0;
        static bool traceOpened = false;
        if (records >= 96)
            return;
        const unsigned sequence = ++records;
        const int savedErrno = errno;
        const long long sampledUsecs = static_cast<long long>(sysGetSystemTime());
        const auto write = [&](std::FILE* stream) {
            std::fprintf(stream,
                "OPENMW_PS3_NEW_GAME_PROGRESS schema=1 sequence=%u stage=%s sampled_us=%lld\n",
                sequence, stage, sampledUsecs);
        };
        // The first successful open replaces a previous launch's trace, even
        // if earlier checkpoints could not open the file.
        // fclose flushes stdio; this is not a guarantee against power loss.
        if (std::FILE* file = std::fopen("/dev_hdd0/tmp/openmw_ps3_w1375_new_game_trace.txt",
                traceOpened ? "a" : "w"))
        {
            traceOpened = true;
            write(file);
            std::fclose(file);
        }
        write(stdout);
        errno = savedErrno;
    }
}
#define OPENMW_PS3_NEW_GAME_STAGE(stage) ::OpenMWPS3::Diagnostic::newGameProgress(stage)
#else
#define OPENMW_PS3_NEW_GAME_STAGE(stage) ((void)0)
#endif

#endif
'''


def once(text, old, new):
    assert text.count(old) == 1, old[:140]
    return text.replace(old, new)


def mark(indent, stage, condition=''):
    return indent + (f'if ({condition}) ' if condition else '') + f'OPENMW_PS3_NEW_GAME_STAGE("{stage}");\n'


def instrument(text, relative):
    # Insert after the first existing include without altering any original line.
    at = text.index('\n') + 1
    text = text[:at] + f'\n#include <{HEADER}>\n' + text[at:]
    methods = {
        'apps/openmw/mwgui/mainmenu.cpp': ('    void MainMenu::onNewGameConfirmed()', '    void MainMenu::onExitConfirmed()'),
        'apps/openmw/mwstate/statemanagerimp.cpp': ('void MWState::StateManager::newGame(bool bypass)', 'void MWState::StateManager::endGame()'),
        'apps/openmw/mwgui/windowmanagerimp.cpp': ('    void WindowManager::setNewGame(bool newgame)', '    WindowManager::~WindowManager()'),
        'apps/openmw/mwworld/worldimp.cpp': ('    void World::startNewGame(bool bypass)', '    void World::clear()'),
    }
    begin, end = methods[relative]
    start = text.index(begin); stop = text.index(end, start)
    body = text[start:stop]

    def before(statement, stage, condition=''):
        nonlocal body
        indent = statement[:len(statement)-len(statement.lstrip())]
        body = once(body, statement, mark(indent, stage, condition) + statement)

    def after(statement, stage, condition='', indent=None):
        nonlocal body
        if indent is None:
            indent = statement[:len(statement)-len(statement.lstrip())]
        body = once(body, statement+'\n', statement+'\n' + mark(indent, stage, condition))

    if relative.endswith('/mainmenu.cpp'):
        before('        MWBase::Environment::get().getWindowManager()->removeGuiMode(MWGui::GM_MainMenu);', 'menu_remove_begin')
        after('        MWBase::Environment::get().getWindowManager()->removeGuiMode(MWGui::GM_MainMenu);', 'menu_remove_end')
        after('        MWBase::Environment::get().getStateManager()->newGame();', 'menu_dispatch_return')
    elif relative.endswith('/statemanagerimp.cpp'):
        before('    cleanup();', 'cleanup_begin')
        after('    cleanup();', 'cleanup_end')
        # Both checkpoints remain outside the single-statement if body.
        before('    if (!bypass)', 'set_new_game_begin')
        after('        MWBase::Environment::get().getWindowManager()->setNewGame(true);', 'set_new_game_end', indent='    ')
        before('        MWBase::Environment::get().getScriptManager()->getGlobalScripts().addStartup();', 'startup_add_begin')
        after('        MWBase::Environment::get().getScriptManager()->getGlobalScripts().addStartup();', 'startup_add_end')
        after('        MWBase::Environment::get().getWorld()->startNewGame(bypass);', 'world_start_return')
        before('        MWBase::Environment::get().getLuaManager()->gameLoaded();', 'lua_game_loaded_begin')
        after('        MWBase::Environment::get().getLuaManager()->gameLoaded();', 'lua_game_loaded_end')
        after('        MWBase::Environment::get().getWindowManager()->fadeScreenIn(1);', 'new_game_complete')
        before('        std::stringstream error;', 'new_game_exception')
        after('        cleanup(true);', 'exception_cleanup_end')
        after('        MWBase::Environment::get().getWindowManager()->interactiveMessageBox(error.str(), buttons);', 'exception_dialog_return')
    elif relative.endswith('/windowmanagerimp.cpp'):
        before('            disallowAll();', 'chargen_disallow_begin')
        after('            disallowAll();', 'chargen_disallow_end')
        after('            mStatsWatcher->removeListener(mCharGen.get());', 'chargen_construct_begin')
        after('            mCharGen = std::make_unique<CharacterCreation>(mViewer->getSceneData()->asGroup(), mResourceSystem);', 'chargen_construct_end')
        before('        mStatsWatcher->forceUpdate();', 'chargen_stats_begin', 'newgame')
        after('        mStatsWatcher->forceUpdate();', 'chargen_stats_end', 'newgame')
    else:
        before('        setupPlayer();', 'player_setup_begin')
        after('        setupPlayer();', 'player_setup_end')
        after('        renderPlayer();', 'player_render_end')
        after('        mRendering->getCamera()->reset();', 'camera_reset_end')
        after('        mWeatherManager = std::make_unique<MWWorld::WeatherManager>(*mRendering.get(), mStore);', 'weather_reset_end')
        before('        MWBase::Environment::get().getLuaManager()->newGameStarted();', 'lua_new_game_begin')
        after('        MWBase::Environment::get().getLuaManager()->newGameStarted();', 'lua_new_game_end')
        before('        if (bypass && !mStartCell.empty())', 'initial_cell_begin')
        before('            for (int i = 0; i < 5; ++i)', 'startup_scripts_begin')
        after('                MWBase::Environment::get().getScriptManager()->getGlobalScripts().run();', 'startup_scripts_end', indent='            ')
        # This anchor occurs only after either ordinary or bypass cell selection.
        before('        if (!bypass)\n        {\n            std::string_view video', 'initial_cell_end')
        before('                MWBase::Environment::get().getSoundManager()->stopMusic();', 'video_stop_music_begin')
        after('                MWBase::Environment::get().getSoundManager()->stopMusic();', 'video_stop_music_end')
        before('                MWBase::Environment::get().getWindowManager()->playVideo(video, true);', 'video_play_begin')
        after('                MWBase::Environment::get().getWindowManager()->playVideo(video, true);', 'video_play_end')
        before('        // enable collision', 'video_section_end')
        before('        MWBase::Environment::get().getWindowManager()->updatePlayer();', 'window_player_update_begin')
        after('        MWBase::Environment::get().getWindowManager()->updatePlayer();', 'window_player_update_end')
        after('        mPrng.seed(mRandomSeed);', 'world_start_complete')
    text = text[:start] + body + text[stop:]
    if relative.endswith('/mainmenu.cpp'):
        sound = '        winMgr->playSound(ESM::RefId::stringRefId("Menu Click"));\n'
        text = once(text, sound, mark('        ', 'menu_sound_begin', 'name == "newgame"')
            + sound + mark('        ', 'menu_sound_end', 'name == "newgame"'))
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    assert not out.exists() and digest(CONTROL) == CONTROL_SHA
    controls = json.loads(CONTROL.read_bytes())
    assert controls['baseline_sha256'] == BASE_SHA
    assert all(controls[k] for k in ('all_controls_reproduced_exactly', 'source_restored', 'inputs_unchanged'))
    assert not controls['changed_inputs']
    out.mkdir(parents=True)
    rows = []
    for original, row in controls['control_sources'].items():
        relative = str(Path(original).relative_to(SOURCE))
        control = Path(row['path'])
        assert digest(control) == row['sha256']
        text = control.read_text()
        candidate = instrument(text, relative)
        for action, _, _, _, _ in difflib.SequenceMatcher(None, text.splitlines(), candidate.splitlines(), autojunk=False).get_opcodes():
            assert action in ('equal', 'insert'), (relative, action)
        target = out/'candidate'/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(candidate.encode())
        rows.append(dict(relative=relative, control=str(control), control_sha256=digest(control),
            candidate=str(target), candidate_sha256=digest(target),
            original_lines_preserved=True, added_lines=len(candidate.splitlines())-len(text.splitlines())))
    header = out/'candidate'/HEADER
    header.parent.mkdir(parents=True, exist_ok=True)
    header.write_bytes(HELPER.encode())
    report = dict(work_package='WP-1375', baseline_sha256=BASE_SHA, control_result=str(CONTROL),
        control_result_sha256=CONTROL_SHA, files=rows, header=dict(relative=HEADER,path=str(header),sha256=digest(header)),
        preparer=str(Path(__file__).resolve()), preparer_sha256=digest(__file__),
        diagnostic_only=True, record_limit=96, hardware_freeze_resolved=False,
        candidate_compiled=False, runtime_tested=False, hardware_package_promoted=False)
    (out/'source-manifest.json').write_text(json.dumps(report, indent=2)+'\n')
    print('WP1375_SOURCE_PASS files=4 header=1 original_lines_preserved=1', flush=True)


if __name__ == '__main__':
    main()
