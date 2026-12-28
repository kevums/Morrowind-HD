[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [Parameter(Mandatory = $true)] [string] $StageRoot,
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 900,
    [ValidateRange(30, 1200)] [int] $PostSessionGraceSeconds = 60,
    [string] $ExpectedWorkPackage = 'WP-1159-PREGAME-GATE-SNAPSHOT',
    [int] $ParseOptionsVariant = 1159,
    [string] $RunnerWorkPackage = 'WP-1159',
    [int] $Build = 1159,
    [int] $EntrySchema = 8,
    [int] $GateSchema = 1,
    [int] $EngineSchema = 7,
    [int] $DurableSchema = 6,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$stage = Join-Path $StageRoot 'stage'
$eboot = Join-Path $stage 'USRDIR\EBOOT.BIN'
$identityPath = Join-Path $StageRoot 'result.json'
foreach ($required in @($Rpcs3Exe, $eboot, $identityPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1159 input is missing: $required"
    }
}
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne $ExpectedWorkPackage `
        -or $identity.parse_options_variant -ne $ParseOptionsVariant `
        -or -not [bool]$identity.pregame_gate_snapshot `
        -or -not [bool]$identity.optional_performance_and_marker_nonfatal `
        -or [bool]$identity.tes3mp_session_layer_compiled `
        -or -not [bool]$identity.single_player_first) {
    throw 'WP1159 stage identity drifted'
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestGameRoot = [IO.Path]::GetFullPath((Join-Path $rpcs3Root 'dev_hdd0\game'))
$guestTitle = [IO.Path]::GetFullPath((Join-Path $guestGameRoot 'OMWP00010'))
$guestTmp = [IO.Path]::GetFullPath((Join-Path $rpcs3Root 'dev_hdd0\tmp'))
if (-not $guestTitle.StartsWith(
        $guestGameRoot + [IO.Path]::DirectorySeparatorChar,
        [StringComparison]::OrdinalIgnoreCase)) {
    throw "Unsafe RPCS3 installed-title path: $guestTitle"
}
if (Test-Path -LiteralPath $guestTitle) {
    throw "RPCS3 OMWP00010 already exists: $guestTitle"
}

$traceNames = @(
    'openmw_ps3_wp1143_installed_runtime_root.txt',
    'openmw_ps3_wp470_entry.txt',
    'openmw_ps3_wp942_engine_trace.txt',
    'openmw_ps3_wp951_exception.txt',
    'openmw_ps3_wp790_native_world_active.txt',
    'openmw_ps3_wp795_native_world_present_trace.txt',
    'openmw_ps3_wp800_native_world_draw.txt',
    'openmw_ps3_wp800_native_world_frame.ppm',
    'openmw_ps3_wp800_native_world_readback.txt'
)
$junctionCreated = $false
$baseExitCode = 1
try {
    New-Item -ItemType Directory -Path $guestGameRoot -Force | Out-Null
    New-Item -ItemType Directory -Path $guestTmp -Force | Out-Null
    foreach ($name in $traceNames) {
        Remove-Item -LiteralPath (Join-Path $guestTmp $name) `
            -Force -ErrorAction SilentlyContinue
    }
    $junction = New-Item -ItemType Junction -Path $guestTitle -Target $stage
    $junctionCreated = $true
    $junctionTarget = [IO.Path]::GetFullPath([string]@($junction.Target)[0])
    if ($junction.LinkType -ne 'Junction' `
            -or -not $junctionTarget.Equals(
                $stage, [StringComparison]::OrdinalIgnoreCase)) {
        throw 'WP1159 RPCS3 title junction drifted'
    }

    $baseRunner = Join-Path $PSScriptRoot 'run-game-shell-rpcs3-wp705.ps1'
    $arguments = @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $baseRunner,
        '-Rpcs3Exe', $Rpcs3Exe,
        '-Eboot', $eboot,
        '-EvidenceDirectory', $EvidenceDirectory,
        '-TimeoutSeconds', $TimeoutSeconds,
        '-PostSessionGraceSeconds', $PostSessionGraceSeconds,
        '-WorkPackage', $RunnerWorkPackage,
        '-RequiredContentFile', 'Morrowind.esm',
        '-ExpectedSessionMode', 'SinglePlayer',
        '-PpuDecoder', 'Interpreter (static)',
        '-UseVideoRenderer', '-RequireRendererHandoff', '-RequireEngineLoop'
    )
    if ($ShowWindow) {
        $arguments += '-ShowWindow'
    }
    $hostExe = (Get-Process -Id $PID).Path
    & $hostExe @arguments
    $baseExitCode = $LASTEXITCODE
    foreach ($name in $traceNames) {
        $guestTrace = Join-Path $guestTmp $name
        if (Test-Path -LiteralPath $guestTrace -PathType Leaf) {
            Copy-Item -LiteralPath $guestTrace `
                -Destination (Join-Path $EvidenceDirectory $name) -Force
        }
    }
}
finally {
    if ($junctionCreated -and (Test-Path -LiteralPath $guestTitle)) {
        $junction = Get-Item -LiteralPath $guestTitle -Force
        $junctionTarget = [IO.Path]::GetFullPath([string]@($junction.Target)[0])
        if ($junction.LinkType -ne 'Junction' `
                -or -not $junctionTarget.Equals(
                    $stage, [StringComparison]::OrdinalIgnoreCase)) {
            throw 'Refusing to remove an unexpected RPCS3 title path'
        }
        [IO.Directory]::Delete($guestTitle)
    }
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$entryPath = Join-Path $EvidenceDirectory 'openmw_ps3_wp470_entry.txt'
$rootPath = Join-Path $EvidenceDirectory `
    'openmw_ps3_wp1143_installed_runtime_root.txt'
foreach ($required in @($resultPath, $entryPath, $rootPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1159 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$entry = Get-Content -LiteralPath $entryPath -Raw
$rootTrace = Get-Content -LiteralPath $rootPath -Raw
$entryPassed = $entry -match ((
    'OPENMW_PS3_GAME_SHELL_BEGIN schema={0} build={1} ' +
    'boundary_reset=1 pregame_gate_snapshot=1') -f $EntrySchema, $Build)
$gatePassed = $rootTrace.StartsWith(
    (('OPENMW_PS3_PREGAME_GATE schema={0} build={1} phase=4 ') -f
        $GateSchema, $Build)) `
    -and $rootTrace -match 'status=0 selector=0 display=1 rsx=1 config=1 ' `
    -and $rootTrace -match 'core=1 published=1 binding_ready=1 ' `
    -and $rootTrace -match 'display_plan=1 performance=1 marker=1 '
$enginePassed = $rootTrace -match ((
    'OPENMW_PS3_ENGINE_STAGE schema={0} build={1} sequence=1 value=1') -f
    $EngineSchema, $Build) `
    -and $rootTrace -match ((
        'OPENMW_PS3_DURABLE_STAGE schema={0} build={1} ' +
        'category=parse_options sequence=30 value=1') -f $DurableSchema, $Build)
$rejectedAbsent = -not (Test-Path -LiteralPath (Join-Path $EvidenceDirectory `
    'openmw_ps3_wp942_engine_trace.txt') -PathType Leaf)
$passed = $entryPassed -and $gatePassed -and $enginePassed `
    -and $rejectedAbsent -and [bool]$result.renderer_handoff_ready `
    -and [bool]$result.engine_entry_observed `
    -and [bool]$result.engine_loop_observed `
    -and [bool]$result.required_content_loaded `
    -and [int]$result.fatal_lines -eq 0

$fields = [ordered]@{
    work_package = $ExpectedWorkPackage
    physical_rsx_boot_base_runner_exit_code = $baseExitCode
    physical_rsx_boot_entry_identity_passed = $entryPassed
    physical_rsx_boot_gate_snapshot_passed = $gatePassed
    physical_rsx_boot_engine_sequence_passed = $enginePassed
    wp1159_base_runner_exit_code = $baseExitCode
    wp1159_entry_identity_passed = $entryPassed
    wp1159_gate_snapshot_passed = $gatePassed
    wp1159_engine_sequence_passed = $enginePassed
    wp1159_rejected_trace_absent = $rejectedAbsent
    wp1159_optional_performance_and_marker_nonfatal = $true
    wp1159_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    passed = $passed
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath (Join-Path $EvidenceDirectory 'result.txt') -Encoding utf8

Write-Output (('WP1159_PREGAME_GATE entry={0} gate={1} engine={2} ' +
    'rejected_absent={3} handoff={4} loop={5} content={6} fatal={7} pass={8}') -f
    [int]$entryPassed, [int]$gatePassed, [int]$enginePassed,
    [int]$rejectedAbsent, [int][bool]$result.renderer_handoff_ready,
    [int][bool]$result.engine_loop_observed,
    [int][bool]$result.required_content_loaded,
    [int]$result.fatal_lines, [int]$passed)
exit $(if ($passed) { 0 } else { 1 })
