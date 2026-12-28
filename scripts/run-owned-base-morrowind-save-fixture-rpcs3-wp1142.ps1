[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $StageRoot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(300, 1200)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(60, 600)]
    [int] $PostSessionGraceSeconds = 180,

    [switch] $ReuseEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$stageResultPath = Join-Path $StageRoot 'result.json'
$manifestPath = Join-Path $StageRoot 'PAYLOAD-SHA256SUMS'
$configPath = Join-Path $StageRoot 'stage\USRDIR\openmw\openmw.cfg'
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
$sentinel = Join-Path $StageRoot `
    'stage\USRDIR\openmw\wp899-autosave-mipmap.enabled'
$savePath = Join-Path $StageRoot `
    'stage\USRDIR\userdata\openmw\saves\player\Autosave.omwsave'
foreach ($required in @(
        $Rpcs3Exe, $stageResultPath, $manifestPath, $configPath, $eboot,
        $sentinel
    )) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-1142 fixture input is missing: $required"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$configText = Get-Content -LiteralPath $configPath -Raw
$stageMatched = $stage.work_package -eq 'WP-1142-SAVE-FIXTURE' `
    -and $stage.stage_mode -eq 'fixture' `
    -and [bool]$stage.same_eboot_as_wp1141 `
    -and [bool]$stage.base_morrowind_only `
    -and [bool]$stage.single_player_first `
    -and -not [bool]$stage.tes3mp_session_layer_compiled `
    -and -not [bool]$stage.network_layer_expected `
    -and [bool]$stage.wp1141_atmosphere_fade_release_default `
    -and [bool]$stage.wp1141_enable_sentinel_absent `
    -and [bool]$stage.autosave_fixture_sentinel_present `
    -and [bool]$stage.fixture_bypasses_character_creation `
    -and $stage.fixture_forced_start_cell -eq 'Unknown Shipwreck, Cabin' `
    -and [bool]$stage.menu_route_automation_removed `
    -and $configText -match '(?m)^start=Unknown Shipwreck, Cabin\r?$' `
    -and $configText -match '(?m)^skip-menu=true\r?$' `
    -and $configText -match '(?m)^new-game=false\r?$' `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq [string]$stage.eboot_sha256 `
    -and (Get-FileHash -LiteralPath $manifestPath -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq [string]$stage.payload_manifest_sha256
if (-not $stageMatched) {
    throw 'WP-1142 fixture stage identity drifted'
}
if (-not $ReuseEvidence -and (Test-Path -LiteralPath $savePath -PathType Leaf)) {
    throw 'WP-1142 fixture save already exists; rebuild the fixture stage first'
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
        '-WorkPackage', 'WP-1142',
        '-RequiredContentFile', 'Morrowind.esm',
        '-ExpectedSessionMode', 'SinglePlayer',
        '-UseVideoRenderer',
        '-RequireRendererHandoff',
        '-RequireEngineLoop',
        '-RequireNewGameStart',
        '-RequireCellActivation',
        '-RequireNativeWorldActive',
        '-RequireNativeWorldMarkerFile'
    )
    $hostExe = (Get-Process -Id $PID).Path
    & $hostExe @arguments
    $baseExitCode = $LASTEXITCODE
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
$preservedSave = Join-Path $EvidenceDirectory 'Autosave.omwsave'
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-1142 fixture evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = Get-Content -LiteralPath $ttyPath -Raw
if ($ReuseEvidence -and
        $result.PSObject.Properties.Name -contains `
            'wp1142_fixture_base_runner_exit_code') {
    $baseExitCode = [int]$result.wp1142_fixture_base_runner_exit_code
}

$requestedCount = @([regex]::Matches(
        $tty,
        '(?m)^OPENMW_PS3_WP899_AUTOSAVE schema=1 stage=requested frame=(\d+)\r?$'
    )).Count
$completeCount = @([regex]::Matches(
        $tty,
        '(?m)^OPENMW_PS3_WP899_AUTOSAVE schema=1 stage=complete frame=(\d+)\r?$'
    )).Count
$writeObserved = $tty -match `
    "(?m)^.*Writing saved game 'Autosave' for character 'player'\s*$"
$savedObserved = $tty -match `
    "(?m)^.*'Autosave' is saved in [0-9.]+ms\s*$"
if (-not $ReuseEvidence) {
    if (Test-Path -LiteralPath $savePath -PathType Leaf) {
        Copy-Item -LiteralPath $savePath -Destination $preservedSave -Force
    }
}
$savePresent = Test-Path -LiteralPath $preservedSave -PathType Leaf
$saveBytes = if ($savePresent) {
    (Get-Item -LiteralPath $preservedSave).Length
} else { 0 }
$saveSha256 = if ($savePresent) {
    (Get-FileHash -LiteralPath $preservedSave -Algorithm SHA256).Hash.ToLowerInvariant()
} else { '' }
$baseGate = [bool]$result.renderer_handoff_ready `
    -and [bool]$result.engine_entry_observed `
    -and [bool]$result.engine_loop_observed `
    -and [bool]$result.required_content_loaded `
    -and [bool]$result.new_game_start_observed `
    -and [bool]$result.cell_activation_observed `
    -and [bool]$result.native_world_active_observed `
    -and [int]$result.fatal_lines -eq 0
$fixtureGate = $stageMatched `
    -and $requestedCount -eq 1 `
    -and $completeCount -eq 1 `
    -and $writeObserved `
    -and $savedObserved `
    -and $saveBytes -ge 1024 `
    -and $baseGate

$result.work_package = 'WP-1142-SAVE-FIXTURE'
$fields = [ordered]@{
    wp1142_fixture_base_runner_exit_code = $baseExitCode
    wp1142_fixture_stage_matched = $stageMatched
    wp1142_fixture_requested_count = $requestedCount
    wp1142_fixture_complete_count = $completeCount
    wp1142_fixture_write_observed = $writeObserved
    wp1142_fixture_saved_observed = $savedObserved
    wp1142_fixture_save_path = 'Autosave.omwsave'
    wp1142_fixture_save_bytes = $saveBytes
    wp1142_fixture_save_sha256 = $saveSha256
    wp1142_fixture_same_eboot_as_wp1141 = $true
    wp1142_fixture_base_morrowind_only = $true
    wp1142_fixture_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    wp1142_fixture_gate_passed = $fixtureGate
    wp1142_fixture_gate_exit_code = $(if ($fixtureGate) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $fixtureGate
$result | ConvertTo-Json -Depth 10 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP1142_SAVE_FIXTURE stage={0} requested={1} complete={2} ' +
    'bytes={3} base={4} gate={5}') -f
    [int]$stageMatched,
    $requestedCount,
    $completeCount,
    $saveBytes,
    [int]$baseGate,
    [int]$fixtureGate)
exit $(if ($fixtureGate) { 0 } else { 1 })
