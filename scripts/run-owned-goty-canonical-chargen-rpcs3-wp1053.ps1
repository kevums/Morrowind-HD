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
    [int] $PostSessionGraceSeconds = 180,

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
        throw "WP-1053 required file is missing: $required"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$stageMatched = $stage.work_package -eq 'WP-1053' `
    -and $stage.explicit_session_selector -eq 'single-player' `
    -and -not [bool]$stage.network_layer_expected `
    -and -not [bool]$stage.forced_start_cell_present `
    -and [bool]$stage.normal_new_game_sequence `
    -and [bool]$stage.early_osk_container_reservation_expected `
    -and [int]$stage.osk_container_bytes -eq 2097152 `
    -and -not [bool]$stage.osk_container_hardware_minimum_proven `
    -and [bool]$stage.wp1052_delayed_readback_removed `
    -and [bool]$stage.ordinary_wp800_immediate_readback_retained `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq '5d0837caa8148d1e9be0f776e448096c8dd4551dda5246841a5fe46333ff9831'
if (-not $stageMatched) {
    throw 'WP-1053 canonical chargen stage identity or contract drifted'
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
        throw "WP-1053 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = Get-Content -LiteralPath $ttyPath -Raw
$reserved = $tty -like `
    '*OPENMW_PS3_WP1053_OSK_CONTAINER schema=1 stage=reserved bytes=2097152*'
$reserveFailed = $tty -like '*stage=reserve_failed*'
$openCount = [regex]::Matches($tty, '(?m)^WP610_OSK_OPEN physical_keyboard=0').Count
$loadedCount = [regex]::Matches($tty, '(?m)^WP610_OSK_LOADED').Count
$unloadedCount = [regex]::Matches($tty, '(?m)^WP610_OSK_UNLOADED').Count
$openFailedCount = [regex]::Matches($tty, '(?m)^WP610_OSK_OPEN_FAILED').Count
$canonicalCell = $tty -like '*Loading cell Imperial Prison Ship*'
$normalNewGame = $tty -like '*Starting a new game*'
$baseGate = $baseExitCode -eq 0 `
    -and [bool]$result.passed `
    -and [bool]$result.owned_goty_visible_world_gate_passed `
    -and [bool]$result.owned_goty_all_masters_loaded `
    -and [bool]$result.native_world_readback_passed
$gatePassed = $stageMatched -and $baseGate -and $reserved -and -not $reserveFailed `
    -and $openCount -gt 0 -and $loadedCount -gt 0 -and $openFailedCount -eq 0 `
    -and $canonicalCell -and $normalNewGame -and [int]$result.fatal_lines -eq 0

$result.work_package = 'WP-1053'
$fields = [ordered]@{
    wp1053_base_runner_exit_code = $baseExitCode
    wp1053_stage_matched = $stageMatched
    wp1053_osk_container_reserved_early = $reserved
    wp1053_osk_container_reserve_failed = $reserveFailed
    wp1053_osk_open_count = $openCount
    wp1053_osk_loaded_count = $loadedCount
    wp1053_osk_unloaded_count = $unloadedCount
    wp1053_osk_open_failed_count = $openFailedCount
    wp1053_normal_new_game_observed = $normalNewGame
    wp1053_canonical_cell_observed = $canonicalCell
    wp1053_name_commit_claimed = $false
    wp1053_chargen_completion_claimed = $false
    physical_ps3_evidence = $false
    wp1053_gate_passed = $gatePassed
    wp1053_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP1053_OSK_RESERVATION stage={0} base={1} reserved={2} ' +
    'reserve_failed={3} open={4} loaded={5} unloaded={6} open_failed={7} gate={8}') -f
    [int]$stageMatched,
    [int]$baseGate,
    [int]$reserved,
    [int]$reserveFailed,
    $openCount,
    $loadedCount,
    $unloadedCount,
    $openFailedCount,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
