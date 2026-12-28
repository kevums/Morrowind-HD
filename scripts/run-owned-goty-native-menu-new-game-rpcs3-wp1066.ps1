[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $StageRoot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(300, 1800)]
    [int] $TimeoutSeconds = 1200,

    [ValidateRange(30, 600)]
    [int] $PostSessionGraceSeconds = 300,

    [switch] $UsePpuInterpreter,
    [switch] $MenuInputVisuallyObserved,
    [switch] $ReuseEvidence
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
        throw "WP-1066 required file is missing: $required"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$configText = Get-Content -LiteralPath $configPath -Raw
$stageMatched = $stage.work_package -eq 'WP-1065' `
    -and $stage.explicit_session_selector -eq 'native-main-menu' `
    -and [bool]$stage.native_boot_profile `
    -and -not [bool]$stage.blue_selector_presented `
    -and [bool]$stage.openmw_main_menu_authoritative `
    -and -not [bool]$stage.openmw_skip_menu `
    -and -not [bool]$stage.openmw_new_game_automatic `
    -and [bool]$stage.single_player_first_image `
    -and -not [bool]$stage.tes3mp_session_layer_compiled `
    -and -not [bool]$stage.network_layer_expected `
    -and $configText -match '(?m)^skip-menu=false\r?$' `
    -and $configText -match '(?m)^new-game=false\r?$' `
    -and $configText -notmatch '(?m)^start=' `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq [string]$stage.eboot_sha256 `
    -and (Get-FileHash -LiteralPath $stageManifestPath -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq [string]$stage.payload_manifest_sha256
if (-not $stageMatched) {
    throw 'WP-1066 native-menu stage identity drifted'
}

$baseExitCode = 0
if (-not $ReuseEvidence) {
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
        '-WorkPackage', 'WP-1066',
        '-RequiredContentFile', 'Morrowind.esm',
        '-ExpectedSessionMode', 'SinglePlayer',
        '-UseVideoRenderer',
        '-RequireRendererHandoff',
        '-RequireEngineLoop',
        '-RequireNewGameStart',
        '-RequireCellActivation'
    )
    if ($UsePpuInterpreter) {
        $arguments += '-UsePpuInterpreter'
    }
    $hostExe = (Get-Process -Id $PID).Path
    & $hostExe @arguments
    $baseExitCode = $LASTEXITCODE
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-1066 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = Get-Content -LiteralPath $ttyPath -Raw
if ($ReuseEvidence -and
        $result.PSObject.Properties.Name -contains
            'wp1066_base_runner_exit_code') {
    $baseExitCode = [int]$result.wp1066_base_runner_exit_code
}
$rpcs3LogPath = Join-Path $EvidenceDirectory 'RPCS3.log'
$rpcs3Log = if (Test-Path -LiteralPath $rpcs3LogPath -PathType Leaf) {
    Get-Content -LiteralPath $rpcs3LogPath -Raw
} else { '' }
$capturedText = $tty + $rpcs3Log

$nativeBootCount = @([regex]::Matches(
        $tty,
        '(?m)^OPENMW_PS3_NATIVE_BOOT_PROFILE_READY schema=1 ' +
        'selector_presented=0 initial_black_presented=1 ')).Count
$gameShellCount = @([regex]::Matches(
        $tty,
        '(?m)^OPENMW_PS3_GAME_SHELL_BEGIN schema=5 [^\r\n]*' +
        'pregame=0 boot_profile=headless selector_presented=0 ' +
        'initial_black_presented=1 ')).Count
$newGameCount = @([regex]::Matches(
        $tty, '(?m)^.*Starting a new game\s*$')).Count
$interiorChangeCount = @([regex]::Matches(
        $tty, '(?m)^.*Changing to interior.*$')).Count
$loadedCells = @([regex]::Matches($tty, '(?m)^.*Loading cell (.+?)\r?$') |
    ForEach-Object { $_.Groups[1].Value.Trim() })
$forcedShipwreckCount = @($loadedCells | Where-Object {
        $_ -eq 'Unknown Shipwreck, Cabin'
    }).Count
$legacySelectorFrameCount = @([regex]::Matches(
        $tty, '(?m)^OPENMW_PS3_PREGAME_FRAME ')).Count
$legacyAutomationCount = @([regex]::Matches(
        $tty, '(?m)^OPENMW_PS3_PREGAME_AUTOMATION ')).Count
$newGameFailedCount = @([regex]::Matches(
        $tty, '(?m)^.*Failed to start new game:.*$')).Count
$fatalCount = [int]$result.fatal_lines
$cellEnomemCount = [int]$result.cell_enomem_lines
$baseEngineLoopObserved = [bool]$result.engine_loop_observed
$baseCellActivationObserved = [bool]$result.cell_activation_observed
$nativeWorldMarkerPath = Join-Path $EvidenceDirectory `
    'guest-native-world-active.txt'
$nativeWorldMarker = if (Test-Path -LiteralPath $nativeWorldMarkerPath `
        -PathType Leaf) {
    Get-Content -LiteralPath $nativeWorldMarkerPath -Raw
} else { '' }
$nativeWorldMarkerObserved = [bool]$result.native_world_active_observed `
    -and $nativeWorldMarker -match `
        '^OPENMW_PS3_NATIVE_WORLD_ACTIVE schema=1 '
$nativeWorldDraws = if ($nativeWorldMarker -match '\bdraws=(\d+)\b') {
    [int]$Matches[1]
} else { 0 }
$nativeWorldGeometryUploads = if ($nativeWorldMarker -match `
        '\bgeometry_uploads=(\d+)\b') {
    [int]$Matches[1]
} else { 0 }
$nonRecoverableFatalLines = @($capturedText -split "`r?`n" |
    Where-Object {
        $_ -match 'Fatal error:|Failed to start new game:|Unknown function|Access violation|JIT: Out of memory|PPU Trap!|Emulation has been frozen'
    })
$cellEnomemRecovered = $cellEnomemCount -gt 0 `
    -and $nativeWorldMarkerObserved `
    -and $newGameCount -eq 1 `
    -and $interiorChangeCount -gt 0 `
    -and $loadedCells -contains 'Imperial Prison Ship'
$engineLoopEvidence = [bool]$result.engine_loop_observed `
    -or $nativeWorldMarkerObserved

# The single-player-only product intentionally compiles out the generic
# runner's TES3MP selected=0 record, so WP-1066 evaluates the shared engine
# and native-menu boundaries directly.
$engineGate = [bool]$result.renderer_handoff_ready `
    -and [bool]$result.engine_entry_observed `
    -and [bool]$result.required_content_loaded `
    -and $engineLoopEvidence `
    -and $nonRecoverableFatalLines.Count -eq 0 `
    -and ($cellEnomemCount -eq 0 -or $cellEnomemRecovered) `
    -and $nativeWorldDraws -gt 0 `
    -and $nativeWorldGeometryUploads -gt 0
$menuNewGameGate = $nativeBootCount -eq 1 `
    -and $gameShellCount -eq 1 `
    -and $legacySelectorFrameCount -eq 0 `
    -and $legacyAutomationCount -eq 0 `
    -and $newGameCount -eq 1 `
    -and $interiorChangeCount -gt 0 `
    -and $newGameFailedCount -eq 0 `
    -and $forcedShipwreckCount -eq 0 `
    -and [bool]$MenuInputVisuallyObserved
$passed = $stageMatched -and $engineGate -and $menuNewGameGate

$result.work_package = 'WP-1066'
$fields = [ordered]@{
    wp1066_base_runner_exit_code = $baseExitCode
    wp1066_single_player_base_marker_mismatch = (-not [bool]$result.session_ready)
    wp1066_stage_matched = $stageMatched
    wp1066_native_boot_profile_count = $nativeBootCount
    wp1066_headless_game_shell_count = $gameShellCount
    wp1066_legacy_selector_frame_count = $legacySelectorFrameCount
    wp1066_legacy_automation_count = $legacyAutomationCount
    wp1066_menu_input_required = $true
    wp1066_menu_input_visually_observed = [bool]$MenuInputVisuallyObserved
    wp1066_new_game_start_count = $newGameCount
    wp1066_interior_change_count = $interiorChangeCount
    wp1066_loaded_cells = $loadedCells
    wp1066_forced_shipwreck_count = $forcedShipwreckCount
    wp1066_new_game_failed_count = $newGameFailedCount
    wp1066_native_world_marker_observed = $nativeWorldMarkerObserved
    wp1066_native_world_draw_count = $nativeWorldDraws
    wp1066_native_world_geometry_upload_count = $nativeWorldGeometryUploads
    wp1066_cell_enomem_recovered_after_native_world = $cellEnomemRecovered
    wp1066_nonrecoverable_fatal_count = $nonRecoverableFatalLines.Count
    wp1066_base_engine_loop_observed = $baseEngineLoopObserved
    wp1066_base_cell_activation_observed = $baseCellActivationObserved
    wp1066_base_fatal_count = $fatalCount
    wp1066_base_cell_enomem_count = $cellEnomemCount
    wp1066_engine_gate_passed = $engineGate
    wp1066_menu_new_game_gate_passed = $menuNewGameGate
    wp1066_character_creation_completion_claimed = $false
    wp1066_exterior_world_streaming_complete = $false
    wp1066_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    wp1066_gate_passed = $passed
    wp1066_gate_exit_code = $(if ($passed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.engine_loop_observed = $engineLoopEvidence
$result.cell_activation_observed = $engineGate -and $menuNewGameGate
$result.cell_enomem_recovered_after_native_world = $cellEnomemRecovered
$result.fatal_lines = $nonRecoverableFatalLines.Count
$result.passed = $passed
$result | ConvertTo-Json -Depth 8 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP1066_NATIVE_MENU_NEW_GAME stage={0} engine={1} ' +
    'native_boot={2} shell={3} new_game={4} interior={5} ' +
    'forced_shipwreck={6} fatal={7} gate={8}') -f
    [int]$stageMatched,
    [int]$engineGate,
    $nativeBootCount,
    $gameShellCount,
    $newGameCount,
    $interiorChangeCount,
    $forcedShipwreckCount,
    $nonRecoverableFatalLines.Count,
    [int]$passed)
exit $(if ($passed) { 0 } else { 1 })
