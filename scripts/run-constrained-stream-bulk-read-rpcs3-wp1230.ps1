[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1230-constrained-stream-bulk-read-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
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
$baseRunner = Join-Path $PSScriptRoot 'run-image-load-phase-timing-rpcs3-wp1228.ps1'
$expectedEboot = 'f63a72bf113c05358f1cb27df7815be514e4bbd16c4f90269a7deb1c663d7e57'
$bestControlDecodeUs = [long]31121
$bestControlImageManagerUs = [long]58375
$bestControlResourceChainUs = [long]276247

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
        '-ExpectedStageWorkPackage', 'WP-1230-CONSTRAINED-STREAM-BULK-READ-CANDIDATE',
        '-RunnerWorkPackage', 'WP-1230',
        '-ResultWorkPackagePrefix', 'WP-1230')) {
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
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) { throw "WP1230 evidence missing: $resultPath" }
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$resourceChainUs = [long]$result.nifTotal_sum + [long]$result.osgConvert_sum
$decodeReduction = 100.0 * ($bestControlDecodeUs - [long]$result.image_decode_us) / $bestControlDecodeUs
$managerReduction = 100.0 * ($bestControlImageManagerUs - [long]$result.image_manager_us) / $bestControlImageManagerUs
$chainReduction = 100.0 * ($bestControlResourceChainUs - $resourceChainUs) / $bestControlResourceChainUs
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed -and [int]$result.fatal_lines -eq 0 `
    -and [bool]$result.direct_save_read_observed -and [bool]$result.compact_water_grid_observed `
    -and [bool]$result.stereo_fixed_ui_gate_passed -and [int]$result.total_object_instances_accepted -eq 108
$performanceGate = [long]$result.image_decode_us -lt $bestControlDecodeUs `
    -and [long]$result.image_manager_us -lt $bestControlImageManagerUs `
    -and $resourceChainUs -lt $bestControlResourceChainUs
$candidateGate = $correctnessGate -and $performanceGate
$fields = [ordered]@{
    work_package = 'WP-1230-CONSTRAINED-STREAM-BULK-READ-RPCS3'
    control_best_decode_us = $bestControlDecodeUs
    control_best_image_manager_us = $bestControlImageManagerUs
    control_best_resource_chain_us = $bestControlResourceChainUs
    candidate_decode_us = [long]$result.image_decode_us
    candidate_image_manager_us = [long]$result.image_manager_us
    candidate_resource_chain_us = $resourceChainUs
    decode_reduction_percent = [math]::Round($decodeReduction,2)
    image_manager_reduction_percent = [math]::Round($managerReduction,2)
    resource_chain_reduction_percent = [math]::Round($chainReduction,2)
    correctness_gate_passed = $correctnessGate
    performance_gate_passed = $performanceGate
    production_policy_promoted = $candidateGate
    visual_policy_changed = $false
    physical_ps3_evidence = $false
    inherited_image_phase_runner_exit_code = $baseExitCode
    passed = $candidateGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1230_BULK_READ decode={0}->{1}us/{2}% manager={3}->{4}us/{5}% ' +
    'chain={6}->{7}us/{8}% correctness={9} performance={10} passed={11}') -f
    $bestControlDecodeUs,$fields.candidate_decode_us,$fields.decode_reduction_percent,
    $bestControlImageManagerUs,$fields.candidate_image_manager_us,$fields.image_manager_reduction_percent,
    $bestControlResourceChainUs,$fields.candidate_resource_chain_us,$fields.resource_chain_reduction_percent,
    $correctnessGate,$performanceGate,$candidateGate)
if (-not $candidateGate) { exit 1 }
