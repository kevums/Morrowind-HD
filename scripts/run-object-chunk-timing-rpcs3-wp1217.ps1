[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1217-object-chunk-timing-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 300,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 150,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-world-phase-timing-rpcs3-wp1211.ps1'
$expectedEboot = 'b4b94640659abd95bc619aab19a6147abfa990a4634207266638f15a5fc1b0ff'

$hostExe = (Get-Process -Id $PID).Path
$startInfo = [Diagnostics.ProcessStartInfo]::new()
$startInfo.FileName = $hostExe
$startInfo.UseShellExecute = $false
$startInfo.RedirectStandardOutput = $true
$startInfo.RedirectStandardError = $true
foreach ($argument in @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $baseRunner,
        '-Rpcs3Exe', $Rpcs3Exe,
        '-StageRoot', $StageRoot,
        '-EvidenceDirectory', $EvidenceDirectory,
        '-TimeoutSeconds', [string]$TimeoutSeconds,
        '-PostSessionGraceSeconds', [string]$PostSessionGraceSeconds,
        '-PpuDecoder', $PpuDecoder,
        '-MaxLlvmCompileThreads', [string]$MaxLlvmCompileThreads,
        '-PadProfile', $PadProfile,
        '-ExpectedEbootSha256', $expectedEboot,
        '-ExpectedStageWorkPackage', 'WP-1217-OBJECT-CHUNK-TIMING-DIAGNOSTIC',
        '-RunnerWorkPackage', 'WP-1217',
        '-ResultWorkPackagePrefix', 'WP-1217')) {
    [void]$startInfo.ArgumentList.Add([string]$argument)
}
if ($ShowWindow) { [void]$startInfo.ArgumentList.Add('-ShowWindow') }
$baseProcess = [Diagnostics.Process]::Start($startInfo)
$stdoutTask = $baseProcess.StandardOutput.ReadToEndAsync()
$stderrTask = $baseProcess.StandardError.ReadToEndAsync()
$baseProcess.WaitForExit()
$baseExitCode = $baseProcess.ExitCode
$stdout = $stdoutTask.GetAwaiter().GetResult()
$stderr = $stderrTask.GetAwaiter().GetResult()
if ($stdout) { Write-Output $stdout }
if ($stderr) { Write-Error $stderr -ErrorAction Continue }

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1217 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$timingPattern = 'OPENMW_PS3_WP1217_OBJECT_CHUNK_TIMING schema=1 sample=(?<sample>\d+) ' +
    'total_us=(?<total>\d+) collection_us=(?<collection>\d+) prepare_us=(?<prepare>\d+) ' +
    'selection_us=(?<selection>\d+) assembly_us=(?<assembly>\d+) optimize_us=(?<optimize>\d+) ' +
    'compile_us=(?<compile>\d+) finalize_us=(?<finalize>\d+) resolve_model_us=(?<resolve>\d+) ' +
    'template_us=(?<template>\d+) bounds_us=(?<bounds>\d+) analyze_us=(?<analyze>\d+) ' +
    'copy_us=(?<copy>\d+) state_compile_us=(?<statecompile>\d+) refs_examined=(?<refs>\d+) ' +
    'accepted_instances=(?<accepted>\d+) candidate_set=unchanged'
$matches = [regex]::Matches($tty, $timingPattern)
$sums = [ordered]@{}
foreach ($name in @('total','collection','prepare','selection','assembly','optimize','compile',
        'finalize','resolve','template','bounds','analyze','copy','statecompile')) {
    [long]$sum = 0
    [long]$maximum = 0
    foreach ($match in $matches) {
        $value = [long]$match.Groups[$name].Value
        $sum += $value
        if ($value -gt $maximum) { $maximum = $value }
    }
    $sums["${name}_sum_us"] = $sum
    $sums["${name}_max_us"] = $maximum
}
$timingGate = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and $matches.Count -gt 0 -and $matches.Count -le 32 `
    -and [int]$result.fatal_lines -eq 0
$fields = [ordered]@{
    work_package = 'WP-1217-OBJECT-CHUNK-TIMING-RPCS3'
    object_chunk_timing_markers = $matches.Count
    object_chunk_timing_bounded = $matches.Count -le 32
    candidate_set_changed = $false
    physical_ps3_evidence = $false
    inherited_world_phase_runner_exit_code = $baseExitCode
}
foreach ($field in $sums.GetEnumerator()) { $fields[$field.Key] = $field.Value }
$fields['passed'] = $timingGate
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText(
    $resultPath,
    ($result | ConvertTo-Json -Depth 10) + "`n",
    [Text.UTF8Encoding]::new($false))
Write-Output (('WP1217_OBJECT_CHUNK_TIMING samples={0} total_us={1} selection_us={2} ' +
    'assembly_us={3} optimize_us={4} compile_us={5} passed={6}') -f
    $matches.Count, $sums.total_sum_us, $sums.selection_sum_us,
    $sums.assembly_sum_us, $sums.optimize_sum_us, $sums.compile_sum_us, $timingGate)
if (-not $timingGate) { exit 1 }
