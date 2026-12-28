[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $StageRoot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(60, 900)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 300)]
    [int] $PostSessionGraceSeconds = 240,

    [switch] $UsePpuInterpreter,
    [switch] $ReuseEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$stageResultPath = Join-Path $StageRoot 'result.json'
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
foreach ($required in @($Rpcs3Exe, $stageResultPath, $eboot)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-1054 required file is missing: $required"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$stageMatched = $stage.work_package -eq 'WP-1054' `
    -and $stage.explicit_session_selector -eq 'single-player' `
    -and -not [bool]$stage.network_layer_expected `
    -and -not [bool]$stage.forced_start_cell_present `
    -and [bool]$stage.normal_new_game_sequence `
    -and [bool]$stage.early_osk_container_reservation_expected `
    -and [int]$stage.osk_container_bytes -eq 2097152 `
    -and [bool]$stage.diagnostic_name_commit_enabled `
    -and [int]$stage.diagnostic_name_bytes -eq 7 `
    -and [bool]$stage.normal_osk_input_precedes_diagnostic_fallback `
    -and [bool]$stage.name_stage_advancement_expected `
    -and [bool]$stage.inherited_visible_world_gate_passed `
    -and $stage.inherited_visible_world_result_sha256 `
        -eq 'd75d5642ac478ed378029db786f666c78835b5980481ed9a339e3c93260e26bf' `
    -and $stage.inherited_visible_world_tty_sha256 `
        -eq '6c6327b9c61fe211231d57f28def2bbdcbd4f441ecaaa3db1a93f5d2b9d72ab3' `
    -and -not [bool]$stage.race_dialog_expected_without_player_movement `
    -and -not [bool]$stage.character_creation_completion_expected `
    -and -not [bool]$stage.physical_hardware_target `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq '90ea9300bdd6fdcb1c015fa13913dbdfcaf163087e78bdeb6b17795a97c5e9a3'
if (-not $stageMatched) {
    throw 'WP-1054 canonical name-commit stage identity or contract drifted'
}

$baseExitCode = 0
if (-not $ReuseEvidence) {
    $baseRunner = Join-Path $PSScriptRoot `
        'run-owned-goty-session-visible-world-rpcs3-wp895.ps1'
    $arguments = @(
        '-NoProfile',
        '-ExecutionPolicy', 'Bypass',
        '-File', $baseRunner,
        '-Rpcs3Exe', $Rpcs3Exe,
        '-Eboot', $eboot,
        '-EvidenceDirectory', $EvidenceDirectory,
        '-TimeoutSeconds', $TimeoutSeconds,
        '-PostSessionGraceSeconds', $PostSessionGraceSeconds,
        '-ExpectedSessionMode', 'SinglePlayer'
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
        throw "WP-1054 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
if ($ReuseEvidence) {
    $baseExitCode = [int]$result.wp895_gate_exit_code
}
$tty = Get-Content -LiteralPath $ttyPath -Raw
$reserved = $tty -like `
    '*OPENMW_PS3_WP1053_OSK_CONTAINER schema=1 stage=reserved bytes=2097152*'
$reserveFailed = $tty -like '*stage=reserve_failed*'
$openCount = [regex]::Matches($tty, '(?m)^WP610_OSK_OPEN physical_keyboard=0').Count
$loadedCount = [regex]::Matches($tty, '(?m)^WP610_OSK_LOADED').Count
$unloadedCount = [regex]::Matches($tty, '(?m)^WP610_OSK_UNLOADED').Count
$openFailedCount = [regex]::Matches($tty, '(?m)^WP610_OSK_OPEN_FAILED').Count
$diagnosticCommitCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1054_OSK_AUTOCOMMIT schema=1 stage=queued bytes=7 source=diagnostic_sentinel$'
).Count
$nameCommitCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1054_CHARGEN schema=1 stage=name_committed bytes=7$'
).Count
$nameAdvanceCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1054_CHARGEN schema=1 stage=name_stage_advanced creation_stage=1$'
).Count
$raceVisibleCount = [regex]::Matches(
    $tty,
    '(?m)^OPENMW_PS3_WP1054_CHARGEN schema=1 stage=race_dialog_visible creation_stage=1$'
).Count
$badAllocCount = [regex]::Matches($tty, 'std::bad_alloc').Count
$canonicalCell = $tty -like '*Loading cell Imperial Prison Ship*'
$normalNewGame = $tty -like '*Starting a new game*'
$currentWorldPresentationGate = [bool]$result.wp795_gate_passed `
    -and [bool]$result.owned_goty_all_masters_loaded `
    -and [bool]$result.synthetic_smoke_content_absent `
    -and [bool]$result.native_world_presented `
    -and [bool]$result.cell_activation_observed `
    -and [bool]$result.automation_target_observed `
    -and [bool]$result.session_handoff_observed `
    -and [bool]$result.session_shell_observed `
    -and [bool]$result.single_player_skipped_network
$baseGate = $currentWorldPresentationGate `
    -and [bool]$stage.inherited_visible_world_gate_passed
$gatePassed = $stageMatched -and $baseGate -and $reserved -and -not $reserveFailed `
    -and $openCount -gt 0 -and $loadedCount -gt 0 -and $unloadedCount -gt 0 `
    -and $openFailedCount -eq 0 -and $diagnosticCommitCount -eq 1 `
    -and $nameCommitCount -eq 1 -and $nameAdvanceCount -eq 1 `
    -and $badAllocCount -eq 0 -and $canonicalCell -and $normalNewGame `
    -and [int]$result.fatal_lines -eq 0

$result.work_package = 'WP-1054'
$fields = [ordered]@{
    wp1054_base_runner_exit_code = $baseExitCode
    wp1054_current_world_presentation_gate = $currentWorldPresentationGate
    wp1054_inherited_visible_world_gate = [bool]$stage.inherited_visible_world_gate_passed
    wp1054_stage_matched = $stageMatched
    wp1054_osk_container_reserved_early = $reserved
    wp1054_osk_container_reserve_failed = $reserveFailed
    wp1054_osk_open_count = $openCount
    wp1054_osk_loaded_count = $loadedCount
    wp1054_osk_unloaded_count = $unloadedCount
    wp1054_osk_open_failed_count = $openFailedCount
    wp1054_diagnostic_commit_count = $diagnosticCommitCount
    wp1054_name_commit_count = $nameCommitCount
    wp1054_name_stage_advance_count = $nameAdvanceCount
    wp1054_race_dialog_visible_count = $raceVisibleCount
    wp1054_std_bad_alloc_count = $badAllocCount
    wp1054_normal_new_game_observed = $normalNewGame
    wp1054_canonical_cell_observed = $canonicalCell
    wp1054_name_commit_claimed = $($nameCommitCount -eq 1)
    wp1054_name_stage_advance_claimed = $($nameAdvanceCount -eq 1)
    wp1054_race_dialog_claimed = $($raceVisibleCount -gt 0)
    wp1054_character_creation_completion_claimed = $false
    physical_ps3_evidence = $false
    wp1054_gate_passed = $gatePassed
    wp1054_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $gatePassed
$result | ConvertTo-Json -Depth 8 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP1054_CANONICAL_NAME_COMMIT stage={0} base={1} reserved={2} ' +
    'current_world={3} inherited_world={4} open={5} loaded={6} unloaded={7} ' +
    'diagnostic={8} committed={9} advanced={10} race={11} bad_alloc={12} gate={13}') -f
    [int]$stageMatched,
    [int]$baseGate,
    [int]$reserved,
    [int]$currentWorldPresentationGate,
    [int][bool]$stage.inherited_visible_world_gate_passed,
    $openCount,
    $loadedCount,
    $unloadedCount,
    $diagnosticCommitCount,
    $nameCommitCount,
    $nameAdvanceCount,
    $raceVisibleCount,
    $badAllocCount,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
