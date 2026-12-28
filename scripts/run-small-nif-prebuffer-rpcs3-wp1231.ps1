[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1231-small-nif-prebuffer-rpcs3-v1'),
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
$expectedEboot = 'df6343349770df8cd4861db645a01dbcae4bb330bdbe9f3971178176703f746b'
$expectedLongboatHash = 'd7454375ef9ea723'
$prebufferLimit = 262144
$controlMedianNifUs = [long]134238
$controlMedianHashPlusBodyUs = [long]105021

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
        '-ExpectedStageWorkPackage', 'WP-1231-SMALL-NIF-PREBUFFER-CANDIDATE',
        '-RunnerWorkPackage', 'WP-1231',
        '-ResultWorkPackagePrefix', 'WP-1231')) {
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
foreach ($required in @($resultPath,$ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1231 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN schema=1 sample=(?<sample>\d+) ' +
    'path_fnv1a64=(?<path>[0-9a-f]{16}) .*? prebuffer_bytes=(?<bytes>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$rows = @($matches | ForEach-Object {
    [pscustomobject]@{
        sample = [int]$_.Groups['sample'].Value
        path = $_.Groups['path'].Value
        bytes = [int]$_.Groups['bytes'].Value
    }
})
$samples = @($rows | ForEach-Object sample | Sort-Object -Unique)
$prebuffered = @($rows | Where-Object { $_.bytes -gt 0 -and $_.bytes -le $prebufferLimit })
$longboat = @($rows | Where-Object path -eq $expectedLongboatHash)
$maxBytes = if ($rows.Count -gt 0) { [int](($rows | Measure-Object bytes -Maximum).Maximum) } else { 0 }
[long]$totalBytes = 0
foreach ($row in $rows) { $totalBytes += $row.bytes }
$prebufferGate = $matches.Count -eq 42 -and $samples.Count -eq 42 -and $prebuffered.Count -eq 42 `
    -and $longboat.Count -eq 1 -and $longboat[0].bytes -eq 204380 -and $maxBytes -eq 204380
$candidateNifUs = [long]$result.nifTotal_sum
$candidateHashPlusBodyUs = [long]$result.hash_sum + [long]$result.parseBody_sum
$nifReduction = 100.0 * ($controlMedianNifUs - $candidateNifUs) / $controlMedianNifUs
$hashBodyReduction = 100.0 * ($controlMedianHashPlusBodyUs - $candidateHashPlusBodyUs) / $controlMedianHashPlusBodyUs
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed -and [int]$result.fatal_lines -eq 0 `
    -and [bool]$result.direct_save_read_observed -and [bool]$result.compact_water_grid_observed `
    -and [bool]$result.stereo_fixed_ui_gate_passed -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [bool]$result.memory_floor_passed
$performanceGate = $candidateNifUs -lt $controlMedianNifUs `
    -and $candidateHashPlusBodyUs -lt $controlMedianHashPlusBodyUs
$candidateGate = $correctnessGate -and $prebufferGate -and $performanceGate
$fields = [ordered]@{
    work_package = 'WP-1231-SMALL-NIF-PREBUFFER-RPCS3'
    prebuffer_markers = $matches.Count
    distinct_prebuffer_samples = $samples.Count
    prebuffered_samples = $prebuffered.Count
    prebuffer_limit_bytes = $prebufferLimit
    prebuffer_total_bytes = $totalBytes
    prebuffer_max_bytes = $maxBytes
    longboat_prebuffer_bytes = if ($longboat.Count -eq 1) { $longboat[0].bytes } else { $null }
    control_median_nif_us = $controlMedianNifUs
    candidate_nif_us = $candidateNifUs
    nif_reduction_percent = [math]::Round($nifReduction,2)
    control_median_hash_plus_body_us = $controlMedianHashPlusBodyUs
    candidate_hash_plus_body_us = $candidateHashPlusBodyUs
    hash_plus_body_reduction_percent = [math]::Round($hashBodyReduction,2)
    correctness_gate_passed = $correctnessGate
    prebuffer_gate_passed = $prebufferGate
    performance_gate_passed = $performanceGate
    production_policy_promoted = $false
    visual_policy_changed = $false
    physical_ps3_evidence = $false
    inherited_image_phase_runner_exit_code = $baseExitCode
    passed = $candidateGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1231_SMALL_NIF_PREBUFFER samples={0}/42 bytes={1} max={2} ' +
    'nif={3}->{4}us/{5}% hash_body={6}->{7}us/{8}% correctness={9} prebuffer={10} performance={11} passed={12}') -f
    $prebuffered.Count,$totalBytes,$maxBytes,$controlMedianNifUs,$candidateNifUs,$fields.nif_reduction_percent,
    $controlMedianHashPlusBodyUs,$candidateHashPlusBodyUs,$fields.hash_plus_body_reduction_percent,
    $correctnessGate,$prebufferGate,$performanceGate,$candidateGate)
if (-not $candidateGate) { exit 1 }
