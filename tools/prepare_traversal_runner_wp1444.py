"""Derive an isolated hardware-image observation runner with settings/reload checks."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    source = (ROOT / 'scripts/run-revisit-candidate-wp1443.ps1').read_text()
    source = source.replace('1443', '1444')
    source = source.replace('prepare_revisit_candidate_selection_wp1444.py', 'prepare_traversal_selection_wp1444.py')
    source = source.replace('wp1441-exterior-budget-result.json', 'wp1444-traversal-result.json')
    marker = "    no_new_game_started = $tty -notmatch 'Starting a new game'"
    assert source.count(marker) == 1
    source = source.replace(marker, marker + "\n    no_save_reload_failure = $tty -notmatch 'Failed to load saved game|OPENMW_PS3_UI_STAGING_OOM|Native UI packet rejected'")
    source = source.replace("one_save_load = [regex]::Matches($tty, 'Reading save file ').Count -eq 1",
        "save_loaded = [regex]::Matches($tty, 'Reading save file ').Count -ge 1")
    old = '''        $expectedSettingsWrite = $afterText -ceq ($beforeText.Replace("`r`n", "`n") + "`n[Saves]`ncharacter = kevy`n`n[Video]`nresolution x = 1280`nresolution y = 720`n")'''
    new = '''        $cameraPattern = '(?m)^viewing distance = ([0-9]+(?:\\.[0-9]+)?)\\r?$'
        $cameraMatches = [regex]::Matches($afterText, $cameraPattern)
        $validCamera = $cameraMatches.Count -eq 1 -and [double]$cameraMatches[0].Groups[1].Value -ge 2048 -and [double]$cameraMatches[0].Groups[1].Value -le 6144
        $normalizedAfter = [regex]::Replace($afterText, $cameraPattern, 'viewing distance = 4096')
        $settingsBase = $beforeText.Replace("`r`n", "`n")
        $videoSuffix = "`n[Video]`nresolution x = 1280`nresolution y = 720`n"
        $saveSuffix = "`n[Saves]`ncharacter = kevy`n"
        $expectedSettingsWrite = $validCamera -and (($normalizedAfter -ceq ($settingsBase + $videoSuffix)) -or ($normalizedAfter -ceq ($settingsBase + $saveSuffix + $videoSuffix)) -or ($normalizedAfter -ceq ($settingsBase + $videoSuffix + $saveSuffix)))'''
    assert source.count(old) == 1
    source = source.replace(old, new)
    (ROOT / 'scripts/run-traversal-candidate-wp1444.ps1').write_text(source)
    selection = (ROOT / 'tools/prepare_revisit_candidate_selection_wp1443.py').read_text().replace('W1443', 'W1444')
    (ROOT / 'tools/prepare_traversal_selection_wp1444.py').write_text(selection)
    wrapper = (ROOT / 'scripts/invoke-traversal-baseline-wp1444.ps1').read_text()
    wrapper = wrapper.replace('traversal-baseline', 'traversal-candidate')
    wrapper = wrapper.replace('WP1444 longer traversal baseline on unchanged WP1443', 'WP1444 traversal, settings, and return observation')
    wrapper = wrapper.replace('run-revisit-candidate-wp1443.ps1', 'run-traversal-candidate-wp1444.ps1')
    wrapper = wrapper.replace('wp1443-revisit-hardware-v2', 'wp1444-traversal-diagnostic-v17')
    wrapper = wrapper.replace('wp1443-revisit-nativepack-v3', 'wp1444-traversal-nativepack-v19')
    wrapper = wrapper.replace('WP1443 candidate', 'WP1444 candidate')
    wrapper = wrapper.replace('traversal-candidate-session-v1.out', 'traversal-candidate-session-v20.out')
    wrapper = wrapper.replace('traversal-candidate-0001', 'traversal-candidate-0020')
    (ROOT / 'scripts/invoke-traversal-candidate-wp1444.ps1').write_text(wrapper)


if __name__ == '__main__':
    main()
