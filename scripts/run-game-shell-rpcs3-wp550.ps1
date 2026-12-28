[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(60, 1800)]
    [int] $TimeoutSeconds = 600,

    [ValidateRange(0, 16)]
    [int] $MaxPpuCompileThreads = 0,

    [switch] $DisablePpuLlvmPrecompilation,

    [switch] $UsePpuInterpreter
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$baseRunner = Join-Path $PSScriptRoot 'run-game-shell-rpcs3-wp545.ps1'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-TimeoutSeconds', $TimeoutSeconds
)
if ($MaxPpuCompileThreads -gt 0) {
    $arguments += @('-MaxPpuCompileThreads', $MaxPpuCompileThreads)
}
if ($DisablePpuLlvmPrecompilation) {
    $arguments += '-DisablePpuLlvmPrecompilation'
}
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}

$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
$rpcs3LogPath = Join-Path $EvidenceDirectory 'RPCS3.log'
foreach ($required in @($resultPath, $ttyPath, $rpcs3LogPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-550 base evidence is incomplete: $required"
    }
}

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$ttyText = Get-Content -LiteralPath $ttyPath -Raw
$rpcs3LogText = Get-Content -LiteralPath $rpcs3LogPath -Raw
$capturedText = $ttyText + "`n" + $rpcs3LogText

$configPathObserved = $ttyText.Contains(
    'Loading config file: /app_home/openmw/openmw.cfg')
$defaultsPathObserved = $ttyText.Contains(
    'Loading settings file: /app_home/openmw/defaults.bin')
$resourcePathObserved = $rpcs3LogText.Contains(
    '/app_home/openmw/resources/version')
$contentRequiredBoundaryObserved = $ttyText.Contains(
    'No content file given (esm/esp, nor omwgame/omwaddon). Aborting...')
$hardStartupErrorObserved = $capturedText -match (
    'Fatal error:|filesystem error:|No default settings file found|'+
    'Neither local config nor global config are available')
$emulatorFaultObserved = $rpcs3LogText -match (
    'Access violation|Unknown function|JIT: Out of memory|CELL_ENOMEM|'+
    "'sys_rsx_memory_allocate' failed")
$shellEndMatch = [regex]::Match(
    $ttyText, 'OPENMW_PS3_GAME_SHELL_END result=(\d+)')
$shellEndObserved = $shellEndMatch.Success
$shellEndResult = if ($shellEndMatch.Success) {
    [int]$shellEndMatch.Groups[1].Value
} else { -1 }
$guestExitStatus = [int]$result.guest_exit_status
$runtimeFilesObserved = $configPathObserved -and $defaultsPathObserved `
    -and $resourcePathObserved
$abiStabilityObserved = [bool]$result.complete_game_shell_observed `
    -and -not $emulatorFaultObserved `
    -and -not [bool]$result.rsx_cell_enomem_observed `
    -and -not $hardStartupErrorObserved
$engineRunningObserved = $abiStabilityObserved `
    -and $runtimeFilesObserved `
    -and -not $shellEndObserved `
    -and $guestExitStatus -eq -1
$cleanContentBoundaryObserved = $abiStabilityObserved `
    -and $runtimeFilesObserved `
    -and $contentRequiredBoundaryObserved `
    -and $shellEndResult -eq 0 `
    -and $guestExitStatus -eq 0
$runtimeBootstrapGatePassed = $engineRunningObserved `
    -or $cleanContentBoundaryObserved

$result.work_package = 'WP-550'
$fields = [ordered]@{
    base_runner_exit_code = $baseExitCode
    config_path_observed = $configPathObserved
    defaults_path_observed = $defaultsPathObserved
    resource_path_observed = $resourcePathObserved
    runtime_files_observed = $runtimeFilesObserved
    content_required_boundary_observed = $contentRequiredBoundaryObserved
    hard_startup_error_observed = $hardStartupErrorObserved
    emulator_fault_observed = $emulatorFaultObserved
    shell_end_observed = $shellEndObserved
    shell_end_result = $shellEndResult
    abi_stability_observed = $abiStabilityObserved
    engine_running_observed = $engineRunningObserved
    clean_content_boundary_observed = $cleanContentBoundaryObserved
    post_shell_stability_observed = $engineRunningObserved
    strict_shell_gate_passed = $engineRunningObserved
    strict_shell_gate_exit_code = $(if ($engineRunningObserved) { 0 } else { 1 })
    runtime_bootstrap_gate_passed = $runtimeBootstrapGatePassed
    runtime_bootstrap_gate_exit_code = $(
        if ($runtimeBootstrapGatePassed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result | ConvertTo-Json -Depth 4 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (
    'WP550_RUNTIME_BOOTSTRAP ' +
    "abi_stable=$($abiStabilityObserved ? 1 : 0) " +
    "runtime_files=$($runtimeFilesObserved ? 1 : 0) " +
    "content_required=$($contentRequiredBoundaryObserved ? 1 : 0) " +
    "engine_running=$($engineRunningObserved ? 1 : 0) " +
    "bootstrap_gate=$($runtimeBootstrapGatePassed ? 1 : 0)")
if (-not $runtimeBootstrapGatePassed) {
    exit 1
}
