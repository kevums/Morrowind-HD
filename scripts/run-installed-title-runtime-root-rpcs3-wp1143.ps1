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
        throw "WP1143 installed-layout input is missing: $required"
    }
}

$identity = Get-Content -LiteralPath $stageResult -Raw | ConvertFrom-Json
if ($identity.work_package -ne 'WP-1143-INSTALLED-RUNTIME-ROOT' `
        -or $identity.runtime_root -ne '/dev_hdd0/game/OMWP00010/USRDIR' `
        -or -not [bool]$identity.rpcs3_installed_title_layout `
        -or [bool]$identity.tes3mp_session_layer_compiled `
        -or -not [bool]$identity.single_player_first) {
    throw 'WP1143 installed-layout stage identity drifted'
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestGameRoot = [IO.Path]::GetFullPath(
    (Join-Path $rpcs3Root 'dev_hdd0\game'))
$guestTitle = [IO.Path]::GetFullPath((Join-Path $guestGameRoot 'OMWP00010'))
if (-not $guestTitle.StartsWith(
        $guestGameRoot + [IO.Path]::DirectorySeparatorChar,
        [StringComparison]::OrdinalIgnoreCase)) {
    throw "Unsafe RPCS3 installed-title path: $guestTitle"
}
if (Test-Path -LiteralPath $guestTitle) {
    throw "RPCS3 OMWP00010 already exists; refusing to replace it: $guestTitle"
}

$guestTrace = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp1143_installed_runtime_root.txt'
$capturedTrace = Join-Path $EvidenceDirectory `
    'guest-installed-runtime-root.txt'
$junctionCreated = $false
$baseExitCode = 1
try {
    New-Item -ItemType Directory -Path $guestGameRoot -Force | Out-Null
    $junction = New-Item -ItemType Junction -Path $guestTitle -Target $stage
    $junctionCreated = $true
    $junctionTargetValue = @($junction.Target)[0]
    $junctionTarget = [IO.Path]::GetFullPath([string]$junctionTargetValue)
    if ($junction.LinkType -ne 'Junction' `
            -or -not $junctionTarget.Equals(
                $stage, [StringComparison]::OrdinalIgnoreCase)) {
        throw 'WP1143 RPCS3 installed-title junction target drifted'
    }
    Remove-Item -LiteralPath $guestTrace -Force -ErrorAction SilentlyContinue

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
        '-WorkPackage', 'WP-1143',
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
    if (Test-Path -LiteralPath $guestTrace -PathType Leaf) {
        Copy-Item -LiteralPath $guestTrace -Destination $capturedTrace -Force
    }
}
finally {
    if ($junctionCreated -and (Test-Path -LiteralPath $guestTitle)) {
        $junction = Get-Item -LiteralPath $guestTitle -Force
        $junctionTargetValue = @($junction.Target)[0]
        $junctionTarget = [IO.Path]::GetFullPath([string]$junctionTargetValue)
        if ($junction.LinkType -ne 'Junction' `
                -or -not $junctionTarget.Equals(
                    $stage, [StringComparison]::OrdinalIgnoreCase)) {
            throw 'Refusing to remove an unexpected RPCS3 title path'
        }
        # PowerShell 7's Remove-Item can dereference junction metadata after
        # RPCS3 closes and throw NullReferenceException. The exact link and
        # target were validated above, so remove only the junction itself via
        # the non-recursive .NET directory API.
        [IO.Directory]::Delete($guestTitle)
    }
}

$baseResultPath = Join-Path $EvidenceDirectory 'result.json'
if (-not (Test-Path -LiteralPath $baseResultPath -PathType Leaf) `
        -or -not (Test-Path -LiteralPath $capturedTrace -PathType Leaf)) {
    throw 'WP1143 installed-layout evidence is incomplete'
}
$baseResult = Get-Content -LiteralPath $baseResultPath -Raw | ConvertFrom-Json
$trace = Get-Content -LiteralPath $capturedTrace -Raw
$tracePassed = $trace -match (
    '^OPENMW_PS3_INSTALLED_RUNTIME_ROOT schema=1 ' +
    'root=/dev_hdd0/game/OMWP00010/USRDIR ' +
    'defaults=1 defaults_bytes=61004 config=1 config_bytes=\d+ ' +
    'resources_version=1 resources_version_bytes=\d+ ' +
    'morrowind=1 morrowind_bytes=79837557\s*$'
)
$passed = $tracePassed `
    -and [bool]$baseResult.renderer_handoff_ready `
    -and [bool]$baseResult.engine_entry_observed `
    -and [bool]$baseResult.engine_loop_observed `
    -and [bool]$baseResult.required_content_loaded `
    -and [int]$baseResult.fatal_lines -eq 0

$fields = [ordered]@{
    work_package = 'WP-1143-INSTALLED-RUNTIME-ROOT'
    wp1143_base_runner_exit_code = $baseExitCode
    wp1143_installed_title_layout = $true
    wp1143_runtime_root = '/dev_hdd0/game/OMWP00010/USRDIR'
    wp1143_runtime_root_trace_passed = $tracePassed
    wp1143_physical_ps3_claimed = $false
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

Write-Output (('WP1143_INSTALLED_RUNTIME_ROOT trace={0} handoff={1} ' +
    'engine={2} loop={3} content={4} fatal={5} gate={6}') -f
    [int]$tracePassed,
    [int][bool]$baseResult.renderer_handoff_ready,
    [int][bool]$baseResult.engine_entry_observed,
    [int][bool]$baseResult.engine_loop_observed,
    [int][bool]$baseResult.required_content_loaded,
    [int]$baseResult.fatal_lines,
    [int]$passed)
exit $(if ($passed) { 0 } else { 1 })
