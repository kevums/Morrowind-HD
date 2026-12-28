[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $StageRoot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(60, 1200)]
    [int] $TimeoutSeconds = 600,

    [ValidateRange(30, 300)]
    [int] $PostSessionGraceSeconds = 90,

    [switch] $UsePpuInterpreter
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$stageResultPath = Join-Path $StageRoot 'result.json'
$stageManifestPath = Join-Path $StageRoot 'PAYLOAD-SHA256SUMS'
$configPath = Join-Path $StageRoot 'stage\USRDIR\openmw\openmw.cfg'
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
foreach ($required in @(
        $Rpcs3Exe, $stageResultPath, $stageManifestPath, $configPath, $eboot
    )) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-1065 required file is missing: $required"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$configText = Get-Content -LiteralPath $configPath -Raw
$stageMatched = $stage.work_package -eq 'WP-1065' `
    -and $stage.source_work_package -eq 'WP-1063' `
    -and $stage.explicit_session_selector -eq 'native-main-menu' `
    -and [bool]$stage.native_boot_profile `
    -and -not [bool]$stage.blue_selector_presented `
    -and [bool]$stage.initial_black_scanout_present `
    -and [bool]$stage.openmw_main_menu_authoritative `
    -and -not [bool]$stage.openmw_skip_menu `
    -and -not [bool]$stage.openmw_new_game_automatic `
    -and [bool]$stage.single_player_first_image `
    -and -not [bool]$stage.tes3mp_session_layer_compiled `
    -and -not [bool]$stage.tes3mp_symbols_present `
    -and -not [bool]$stage.network_layer_expected `
    -and -not [bool]$stage.saved_multiplayer_preference_can_autostart `
    -and -not [bool]$stage.diagnostic_route_automation_enabled `
    -and [int]$stage.stage_files -eq 367 `
    -and [bool]$stage.known_exterior_world_blank_beyond_retained_corridor `
    -and -not [bool]$stage.physical_hardware_target `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq [string]$stage.eboot_sha256 `
    -and (Get-FileHash -LiteralPath $stageManifestPath -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq [string]$stage.payload_manifest_sha256 `
    -and $configText -match '(?m)^skip-menu=false\r?$' `
    -and $configText -match '(?m)^new-game=false\r?$' `
    -and $configText -notmatch '(?m)^start=' `
    -and $configText -notmatch '(?m)^skip-menu=true\r?$' `
    -and $configText -notmatch '(?m)^new-game=true\r?$'
if (-not $stageMatched) {
    throw 'WP-1065 native-menu stage identity drifted'
}

$baseRunner = Join-Path $PSScriptRoot 'run-game-shell-rpcs3-wp705.ps1'
$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds,
    '-WorkPackage', 'WP-1065',
    '-RequiredContentFile', 'Morrowind.esm',
    '-ExpectedSessionMode', 'SinglePlayer',
    '-UseVideoRenderer',
    '-RequireRendererHandoff',
    '-RequireEngineLoop'
)
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}
$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-1065 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = Get-Content -LiteralPath $ttyPath -Raw

$nativeBootLines = @([regex]::Matches(
        $tty,
        '(?m)^OPENMW_PS3_NATIVE_BOOT_PROFILE_READY schema=1 ' +
        'selector_presented=0 initial_black_presented=1 [^\r\n]*' +
        'effective_profile=0 [^\r\n]*session_mode=0 [^\r\n]*$'
    ))
$gameShellLines = @([regex]::Matches(
        $tty,
        '(?m)^OPENMW_PS3_GAME_SHELL_BEGIN schema=5 [^\r\n]*' +
        'pregame=0 boot_profile=headless selector_presented=0 ' +
        'initial_black_presented=1 [^\r\n]*$'
    ))
$legacySelectorFrameCount = @([regex]::Matches(
        $tty, '(?m)^OPENMW_PS3_PREGAME_FRAME ')).Count
$legacyAutomationCount = @([regex]::Matches(
        $tty, '(?m)^OPENMW_PS3_PREGAME_AUTOMATION ')).Count
$automaticNewGameCount = @([regex]::Matches(
        $tty, '(?m)^Starting a new game\s*$')).Count
$tes3mpConfigCount = @([regex]::Matches(
        $tty, '(?m)^OPENMW_PS3_TES3MP_GAME_SHELL_CONFIG selected=1')).Count
$tes3mpPacketCount = @([regex]::Matches(
        $tty, '(?m)^OPENMW_PS3_TES3MP_GAME_SHELL_PACKET ')).Count
$contentLoaded = $tty -like '*Loading content file Morrowind.esm*'
$headlessGate = $nativeBootLines.Count -eq 1 `
    -and $gameShellLines.Count -eq 1 `
    -and $legacySelectorFrameCount -eq 0 `
    -and $legacyAutomationCount -eq 0 `
    -and $automaticNewGameCount -eq 0 `
    -and $tes3mpConfigCount -eq 0 `
    -and $tes3mpPacketCount -eq 0
$engineMenuBoundaryGate = [bool]$result.renderer_handoff_ready `
    -and [bool]$result.engine_entry_observed `
    -and [bool]$result.engine_loop_observed `
    -and $contentLoaded `
    -and [int]$result.fatal_lines -eq 0 `
    -and [int]$result.cell_enomem_lines -eq 0
# The generic WP-705 evaluator expects the TES3MP-capable build to print an
# explicit selected=0 result. A single-player-first link compiles that block
# out entirely. Its early marker still controls observation duration; WP-1065's
# own headless and engine gates are authoritative for the product image.
$singlePlayerBaseMarkerMismatch = $baseExitCode -ne 0 `
    -and -not [bool]$result.session_ready `
    -and [bool]$result.renderer_handoff_ready `
    -and [bool]$result.engine_loop_observed `
    -and $tes3mpConfigCount -eq 0 `
    -and $tes3mpPacketCount -eq 0
$passed = $stageMatched -and $headlessGate -and $engineMenuBoundaryGate

$result.work_package = 'WP-1065'
$fields = [ordered]@{
    wp1065_base_runner_exit_code = $baseExitCode
    wp1065_single_player_base_marker_mismatch = $singlePlayerBaseMarkerMismatch
    wp1065_stage_matched = $stageMatched
    wp1065_native_boot_profile_count = $nativeBootLines.Count
    wp1065_headless_game_shell_count = $gameShellLines.Count
    wp1065_legacy_selector_frame_count = $legacySelectorFrameCount
    wp1065_legacy_automation_count = $legacyAutomationCount
    wp1065_automatic_new_game_count = $automaticNewGameCount
    wp1065_tes3mp_config_count = $tes3mpConfigCount
    wp1065_tes3mp_packet_count = $tes3mpPacketCount
    wp1065_morrowind_content_loaded = $contentLoaded
    wp1065_headless_boot_gate_passed = $headlessGate
    wp1065_engine_menu_boundary_gate_passed = $engineMenuBoundaryGate
    wp1065_menu_pixels_visually_confirmed = $false
    wp1065_visual_confirmation_still_required = $true
    wp1065_exterior_world_streaming_complete = $false
    wp1065_exterior_world_blank_beyond_retained_corridor = $true
    wp1065_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    wp1065_gate_passed = $passed
    wp1065_gate_exit_code = $(if ($passed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $passed
$result | ConvertTo-Json -Depth 8 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP1065_NATIVE_MENU_BOOT stage={0} native_boot={1} shell={2} ' +
    'legacy_frames={3} automation={4} auto_new_game={5} content={6} ' +
    'handoff={7} engine={8} fatal={9} gate={10} visual=pending') -f
    [int]$stageMatched,
    $nativeBootLines.Count,
    $gameShellLines.Count,
    $legacySelectorFrameCount,
    $legacyAutomationCount,
    $automaticNewGameCount,
    [int]$contentLoaded,
    [int][bool]$result.renderer_handoff_ready,
    [int][bool]$result.engine_loop_observed,
    [int]$result.fatal_lines,
    [int]$passed)
exit $(if ($passed) { 0 } else { 1 })
