[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $StageRoot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(120, 1200)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 300)]
    [int] $PostSessionGraceSeconds = 60
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$stage = Join-Path $StageRoot 'stage'
$eboot = Join-Path $stage 'USRDIR\EBOOT.BIN'
$stageResult = Join-Path $StageRoot 'result.json'
$stageManifest = Join-Path $StageRoot 'PAYLOAD-SHA256SUMS'
foreach ($required in @($Rpcs3Exe, $eboot, $stageResult, $stageManifest)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1155 installed-layout input is missing: $required"
    }
}

$identity = Get-Content -LiteralPath $stageResult -Raw | ConvertFrom-Json
if ($identity.work_package -ne 'WP-1155-ROOT-ONLY-DIRECT-TRACE' `
        -or $identity.parse_options_variant -ne 1155 `
        -or $identity.trace_writer -ne 'root_only_direct_fprintf_fflush_fclose' `
        -or $identity.trace_line_builder -ne 'none' `
        -or -not [bool]$identity.root_only_direct_trace `
        -or [bool]$identity.rejected_trace_compiled `
        -or [bool]$identity.raw_lv2_trace_writer `
        -or [bool]$identity.sentinel_route_selection `
        -or -not [bool]$identity.rpcs3_installed_title_layout `
        -or [bool]$identity.tes3mp_session_layer_compiled `
        -or -not [bool]$identity.single_player_first) {
    throw 'WP1155 installed-layout stage identity drifted'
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
    throw "RPCS3 OMWP00010 already exists; refusing to replace it: $guestTitle"
}

$traceNames = @(
    'openmw_ps3_wp1143_installed_runtime_root.txt',
    'openmw_ps3_wp470_entry.txt',
    'openmw_ps3_wp942_engine_trace.txt',
    'openmw_ps3_wp951_parse_options_trace.txt',
    'openmw_ps3_wp665_combined_load.txt',
    'openmw_ps3_wp951_exception.txt'
)
$rejectedSentinel = "WP1155_REJECTED_ENGINE_MUST_REMAIN`n"
$junctionCreated = $false
$baseExitCode = 1
try {
    New-Item -ItemType Directory -Path $guestGameRoot -Force | Out-Null
    New-Item -ItemType Directory -Path $guestTmp -Force | Out-Null
    $junction = New-Item -ItemType Junction -Path $guestTitle -Target $stage
    $junctionCreated = $true
    $junctionTarget = [IO.Path]::GetFullPath([string]@($junction.Target)[0])
    if ($junction.LinkType -ne 'Junction' `
            -or -not $junctionTarget.Equals(
                $stage, [StringComparison]::OrdinalIgnoreCase)) {
        throw 'WP1155 RPCS3 installed-title junction target drifted'
    }
    foreach ($name in $traceNames) {
        Remove-Item -LiteralPath (Join-Path $guestTmp $name) `
            -Force -ErrorAction SilentlyContinue
    }
    [IO.File]::WriteAllText(
        (Join-Path $guestTmp 'openmw_ps3_wp942_engine_trace.txt'),
        $rejectedSentinel,
        [Text.UTF8Encoding]::new($false))
    [IO.File]::WriteAllText(
        (Join-Path $guestTmp 'openmw_ps3_wp1143_installed_runtime_root.txt'),
        "WP1155_PREEXISTING_ROOT`n",
        [Text.UTF8Encoding]::new($false))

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
        '-WorkPackage', 'WP-1155',
        '-RequiredContentFile', 'Morrowind.esm',
        '-ExpectedSessionMode', 'SinglePlayer',
        '-PpuDecoder', 'Interpreter (static)',
        '-UseVideoRenderer',
        '-RequireRendererHandoff',
        '-RequireEngineLoop'
    )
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

$baseResultPath = Join-Path $EvidenceDirectory 'result.json'
$entryPath = Join-Path $EvidenceDirectory 'openmw_ps3_wp470_entry.txt'
$rejectedPath = Join-Path $EvidenceDirectory 'openmw_ps3_wp942_engine_trace.txt'
$runtimeRootPath = Join-Path $EvidenceDirectory `
    'openmw_ps3_wp1143_installed_runtime_root.txt'
foreach ($required in @(
        $baseResultPath, $entryPath, $runtimeRootPath
    )) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1155 installed-layout evidence is incomplete: $required"
    }
}

$baseResult = Get-Content -LiteralPath $baseResultPath -Raw | ConvertFrom-Json
$entry = Get-Content -LiteralPath $entryPath -Raw
$runtimeRoot = Get-Content -LiteralPath $runtimeRootPath -Raw
$entryPassed = $entry -match (
    'OPENMW_PS3_GAME_SHELL_BEGIN schema=6 build=1155 ' +
    'boundary_reset=1 root_only_direct_trace=1'
)
$rejectedTraceAbsent = -not (
    Test-Path -LiteralPath $rejectedPath -PathType Leaf
)
$rootIdentityPassed = $runtimeRoot.StartsWith(
    'OPENMW_PS3_INSTALLED_RUNTIME_ROOT schema=6 build=1155 ' +
    'root_only_direct_trace=1 ') `
    -and $runtimeRoot -notmatch 'WP1155_PREEXISTING_ROOT'
$parsePattern = (
    'OPENMW_PS3_DURABLE_STAGE schema=4 build=1155 ' +
    'category=parse_options sequence=30 value=1'
)
$settingsPattern = (
    'OPENMW_PS3_DURABLE_STAGE schema=4 build=1155 ' +
    'category=settings sequence=22 value=61004'
)
$entryStagePattern = (
    'OPENMW_PS3_ENGINE_STAGE schema=5 build=1155 sequence=1 value=1'
)
$rootSequencePassed = $runtimeRoot -match $parsePattern `
    -and $runtimeRoot -match $settingsPattern `
    -and $runtimeRoot -match $entryStagePattern
$durableExceptionAbsent = $runtimeRoot -notmatch 'OPENMW_PS3_DURABLE_EXCEPTION'
$dedicatedTracesAbsent = @(
    'openmw_ps3_wp951_parse_options_trace.txt',
    'openmw_ps3_wp665_combined_load.txt',
    'openmw_ps3_wp951_exception.txt'
) | ForEach-Object {
    -not (Test-Path -LiteralPath (Join-Path $EvidenceDirectory $_) -PathType Leaf)
} | Where-Object { -not $_ } | Measure-Object | Select-Object -ExpandProperty Count
$dedicatedTracesAbsent = $dedicatedTracesAbsent -eq 0
$passed = $entryPassed `
    -and $rejectedTraceAbsent `
    -and $rootIdentityPassed `
    -and $rootSequencePassed `
    -and $durableExceptionAbsent `
    -and $dedicatedTracesAbsent `
    -and [bool]$baseResult.renderer_handoff_ready `
    -and [bool]$baseResult.engine_entry_observed `
    -and [bool]$baseResult.engine_loop_observed `
    -and [bool]$baseResult.required_content_loaded `
    -and [int]$baseResult.fatal_lines -eq 0

$fields = [ordered]@{
    work_package = 'WP-1155-ROOT-ONLY-DIRECT-TRACE'
    wp1155_base_runner_exit_code = $baseExitCode
    wp1155_entry_identity_passed = $entryPassed
    wp1155_rejected_trace_absent_after_run = $rejectedTraceAbsent
    wp1155_root_identity_passed = $rootIdentityPassed
    wp1155_root_sequence_passed = $rootSequencePassed
    wp1155_durable_exception_absent = $durableExceptionAbsent
    wp1155_dedicated_traces_absent = $dedicatedTracesAbsent
    wp1155_trace_line_builder = 'none'
    wp1155_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    passed = $passed
}
foreach ($field in $fields.GetEnumerator()) {
    $baseResult | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$baseResult | ConvertTo-Json -Depth 10 | Set-Content `
    -LiteralPath $baseResultPath -Encoding utf8
$baseResult.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath (Join-Path $EvidenceDirectory 'result.txt') `
    -Encoding utf8

Write-Output (('WP1155_ROOT_ONLY entry={0} rejected_absent={1} ' +
    'root_id={2} root_sequence={3} exception_absent={4} ' +
    'dedicated_absent={5} handoff={6} engine={7} loop={8} content={9} ' +
    'fatal={10} gate={11}') -f
    [int]$entryPassed,
    [int]$rejectedTraceAbsent,
    [int]$rootIdentityPassed,
    [int]$rootSequencePassed,
    [int]$durableExceptionAbsent,
    [int]$dedicatedTracesAbsent,
    [int][bool]$baseResult.renderer_handoff_ready,
    [int][bool]$baseResult.engine_entry_observed,
    [int][bool]$baseResult.engine_loop_observed,
    [int][bool]$baseResult.required_content_loaded,
    [int]$baseResult.fatal_lines,
    [int]$passed)
exit $(if ($passed) { 0 } else { 1 })
