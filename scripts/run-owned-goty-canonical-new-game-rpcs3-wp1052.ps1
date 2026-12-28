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
    [int] $PostSessionGraceSeconds = 120,

    [switch] $UsePpuInterpreter,
    [switch] $ReuseEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$stageResultPath = Join-Path $StageRoot 'result.json'
$stageManifestPath = Join-Path $StageRoot 'PAYLOAD-SHA256SUMS'
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
$config = Join-Path $StageRoot 'stage\USRDIR\openmw\openmw.cfg'
foreach ($required in @($Rpcs3Exe, $stageResultPath, $stageManifestPath, $eboot, $config)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-1052 required file is missing: $required"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$configText = Get-Content -LiteralPath $config -Raw
$stageMatched = $stage.work_package -eq 'WP-1052' `
    -and $stage.explicit_session_selector -eq 'single-player' `
    -and -not [bool]$stage.network_layer_expected `
    -and -not [bool]$stage.forced_start_cell_present `
    -and [bool]$stage.skip_main_menu `
    -and [bool]$stage.normal_new_game_sequence `
    -and [int]$stage.expected_chargen_state -eq 1 `
    -and $configText -match '(?m)^skip-menu=true\r?$' `
    -and $configText -match '(?m)^new-game=true\r?$' `
    -and $configText -notmatch '(?m)^start=' `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq 'e8021e9dc1356180667537e1046853f2f394ab1765746d8f02246b6dc79047c3'
if (-not $stageMatched) {
    throw 'WP-1052 canonical single-player stage identity or contract drifted'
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
        throw "WP-1052 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = Get-Content -LiteralPath $ttyPath -Raw
$cellMatches = [regex]::Matches($tty, '(?m)^.*Loading cell (.+?)\r?$')
$loadedCells = @($cellMatches | ForEach-Object { $_.Groups[1].Value.Trim() })
$firstLoadedCell = if ($loadedCells.Count -gt 0) { $loadedCells[0] } else { '' }
$badAllocCount = [regex]::Matches($tty, 'std::bad_alloc').Count
$newGameObserved = $tty -like '*Starting a new game*'
$forcedShipwreckObserved = $tty -like '*Loading cell Unknown Shipwreck, Cabin*'
$canonicalCellObserved = -not [string]::IsNullOrWhiteSpace($firstLoadedCell) `
    -and -not $forcedShipwreckObserved
$baseGatePassed = $baseExitCode -eq 0 `
    -and [bool]$result.passed `
    -and [bool]$result.owned_goty_visible_world_gate_passed `
    -and [bool]$result.owned_goty_all_masters_loaded `
    -and [bool]$result.native_world_readback_passed `
    -and [uint64]$result.native_world_present_world_draws -gt 0 `
    -and [uint64]$result.native_world_present_geometry_uploads -gt 0
$sessionGatePassed = $result.expected_session_mode -eq 'SinglePlayer' `
    -and [int]$result.session_mode -eq 0 `
    -and [bool]$result.single_player_skipped_network `
    -and -not [bool]$result.tes3mp_selected `
    -and $tty -notlike '*OPENMW_PS3_TES3MP_GAME_SHELL_PACKET*'
$gatePassed = $stageMatched -and $baseGatePassed -and $sessionGatePassed `
    -and $newGameObserved -and $canonicalCellObserved `
    -and $badAllocCount -eq 0 -and [int]$result.fatal_lines -eq 0

$result.work_package = 'WP-1052'
$fields = [ordered]@{
    wp1052_base_runner_exit_code = $baseExitCode
    wp1052_stage_matched = $stageMatched
    wp1052_forced_start_cell_present = $false
    wp1052_normal_new_game_sequence = $true
    wp1052_new_game_observed = $newGameObserved
    wp1052_loaded_cells = $loadedCells
    wp1052_first_loaded_cell = $firstLoadedCell
    wp1052_forced_shipwreck_observed = $forcedShipwreckObserved
    wp1052_canonical_cell_observed = $canonicalCellObserved
    wp1052_shared_engine_gate_passed = $baseGatePassed
    wp1052_single_player_gate_passed = $sessionGatePassed
    wp1052_std_bad_alloc_count = $badAllocCount
    wp1052_character_creation_completion_claimed = $false
    wp1052_title_menu_claimed = $false
    physical_ps3_evidence = $false
    wp1052_gate_passed = $gatePassed
    wp1052_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP1052_CANONICAL_NEW_GAME stage={0} base={1} session={2} ' +
    'new_game={3} cell="{4}" forced_shipwreck={5} bad_alloc={6} gate={7}') -f
    [int]$stageMatched,
    [int]$baseGatePassed,
    [int]$sessionGatePassed,
    [int]$newGameObserved,
    $firstLoadedCell,
    [int]$forcedShipwreckObserved,
    $badAllocCount,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
