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

$repositoryRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$stage = Join-Path $StageRoot 'stage'
$eboot = Join-Path $stage 'USRDIR\EBOOT.BIN'
$stageResult = Join-Path $StageRoot 'result.json'
$stageManifest = Join-Path $StageRoot 'PAYLOAD-SHA256SUMS'
foreach ($required in @($Rpcs3Exe, $eboot, $stageResult, $stageManifest)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1147 installed-layout input is missing: $required"
    }
}

$identity = Get-Content -LiteralPath $stageResult -Raw | ConvertFrom-Json
if ($identity.work_package -ne 'WP-1147-RECYCLED-TRACES-C-SETTINGS-READER' `
        -or $identity.parse_options_variant -ne 1147 `
        -or $identity.ps3_settings_reader -ne 'c_file_to_memory_stream' `
        -or [bool]$identity.sentinel_route_selection `
        -or -not [bool]$identity.rpcs3_installed_title_layout `
        -or [bool]$identity.tes3mp_session_layer_compiled `
        -or -not [bool]$identity.single_player_first) {
    throw 'WP1147 installed-layout stage identity drifted'
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestGameRoot = [IO.Path]::GetFullPath((Join-Path $rpcs3Root 'dev_hdd0\game'))
$guestTitle = [IO.Path]::GetFullPath((Join-Path $guestGameRoot 'OMWP00010'))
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
    'openmw_ps3_wp951_parse_options_trace.txt',
    'openmw_ps3_wp665_combined_load.txt',
    'openmw_ps3_wp951_exception.txt'
)
$junctionCreated = $false
$baseExitCode = 1
try {
    New-Item -ItemType Directory -Path $guestGameRoot -Force | Out-Null
    $junction = New-Item -ItemType Junction -Path $guestTitle -Target $stage
    $junctionCreated = $true
    $junctionTarget = [IO.Path]::GetFullPath([string]@($junction.Target)[0])
    if ($junction.LinkType -ne 'Junction' `
            -or -not $junctionTarget.Equals(
                $stage, [StringComparison]::OrdinalIgnoreCase)) {
        throw 'WP1147 RPCS3 installed-title junction target drifted'
    }
    foreach ($name in $traceNames) {
        Remove-Item -LiteralPath (Join-Path $rpcs3Root "dev_hdd0\tmp\$name") `
            -Force -ErrorAction SilentlyContinue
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
        '-WorkPackage', 'WP-1147',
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
        $guestTrace = Join-Path $rpcs3Root "dev_hdd0\tmp\$name"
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
$parsePath = Join-Path $EvidenceDirectory `
    'openmw_ps3_wp951_parse_options_trace.txt'
$defaultsPath = Join-Path $EvidenceDirectory `
    'openmw_ps3_wp665_combined_load.txt'
$runtimeRootPath = Join-Path $EvidenceDirectory `
    'openmw_ps3_wp1143_installed_runtime_root.txt'
foreach ($required in @(
        $baseResultPath, $entryPath, $parsePath, $defaultsPath, $runtimeRootPath
    )) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1147 installed-layout evidence is incomplete: $required"
    }
}

$baseResult = Get-Content -LiteralPath $baseResultPath -Raw | ConvertFrom-Json
$entry = Get-Content -LiteralPath $entryPath -Raw
$parse = Get-Content -LiteralPath $parsePath -Raw
$defaults = Get-Content -LiteralPath $defaultsPath -Raw
$runtimeRoot = Get-Content -LiteralPath $runtimeRootPath -Raw
$entryPassed = $entry -match (
    'OPENMW_PS3_GAME_SHELL_BEGIN schema=2 build=1147 '
)
$parsePassed = $parse -match (
    'OPENMW_PS3_PARSE_OPTIONS schema=1 variant=1147 sequence=30 value=1'
)
$defaultsPassed = $defaults -match (
    'OPENMW_PS3_DEFAULTS_SETTINGS schema=2 build=1147 .*sequence=20 value=1'
) -and $defaults -match (
    'OPENMW_PS3_DEFAULTS_SETTINGS schema=2 build=1147 .*sequence=21 value=1'
) -and $defaults -match (
    'OPENMW_PS3_DEFAULTS_SETTINGS schema=2 build=1147 .*sequence=22 value=61004'
) -and $defaults -match (
    'OPENMW_PS3_DEFAULTS_SETTINGS schema=2 build=1147 .*sequence=23 value=1'
) -and $defaults -match (
    'OPENMW_PS3_DEFAULTS_SETTINGS schema=2 build=1147 .*sequence=7 value=483'
) -and $defaults -match (
    'OPENMW_PS3_DEFAULTS_SETTINGS schema=2 build=1147 .*sequence=11 value=483'
)
$settingsPathPassed = $defaults -match (
    'direct=/dev_hdd0/game/OMWP00010/USRDIR/openmw/defaults.bin'
) -and $defaults -match 'direct_readable=1 direct_file_bytes=61004'
$runtimeRootPassed = $runtimeRoot -match (
    '^OPENMW_PS3_INSTALLED_RUNTIME_ROOT schema=2 build=1147 ' +
    'recycled_trace_paths=1 ' +
    'root=/dev_hdd0/game/OMWP00010/USRDIR ' +
    'defaults=1 defaults_bytes=61004 config=1 config_bytes=\d+ ' +
    'resources_version=1 resources_version_bytes=\d+ ' +
    'morrowind=1 morrowind_bytes=79837557\s*$'
)
$exceptionAbsent = -not (Test-Path -LiteralPath (
    Join-Path $EvidenceDirectory 'openmw_ps3_wp951_exception.txt'
) -PathType Leaf)
$passed = $entryPassed `
    -and $parsePassed `
    -and $defaultsPassed `
    -and $settingsPathPassed `
    -and $runtimeRootPassed `
    -and $exceptionAbsent `
    -and [bool]$baseResult.renderer_handoff_ready `
    -and [bool]$baseResult.engine_entry_observed `
    -and [bool]$baseResult.engine_loop_observed `
    -and [bool]$baseResult.required_content_loaded `
    -and [int]$baseResult.fatal_lines -eq 0

$fields = [ordered]@{
    work_package = 'WP-1147-RECYCLED-TRACES-C-SETTINGS-READER'
    wp1147_base_runner_exit_code = $baseExitCode
    wp1147_entry_identity_passed = $entryPassed
    wp1147_parse_options_passed = $parsePassed
    wp1147_c_settings_reader_passed = $defaultsPassed
    wp1147_settings_path_passed = $settingsPathPassed
    wp1147_runtime_root_passed = $runtimeRootPassed
    wp1147_exception_absent = $exceptionAbsent
    wp1147_physical_ps3_claimed = $false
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

Write-Output (('WP1147_C_SETTINGS entry={0} parse={1} c_reader={2} ' +
    'path={3} root={4} exception_absent={5} handoff={6} engine={7} ' +
    'loop={8} content={9} fatal={10} gate={11}') -f
    [int]$entryPassed,
    [int]$parsePassed,
    [int]$defaultsPassed,
    [int]$settingsPathPassed,
    [int]$runtimeRootPassed,
    [int]$exceptionAbsent,
    [int][bool]$baseResult.renderer_handoff_ready,
    [int][bool]$baseResult.engine_entry_observed,
    [int][bool]$baseResult.engine_loop_observed,
    [int][bool]$baseResult.required_content_loaded,
    [int]$baseResult.fatal_lines,
    [int]$passed)
exit $(if ($passed) { 0 } else { 1 })
