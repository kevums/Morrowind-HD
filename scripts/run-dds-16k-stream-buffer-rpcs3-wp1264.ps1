[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1264-dds-16k-stream-buffer-rpcs3-v1'),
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
$baseRunner = Join-Path $PSScriptRoot 'run-shared-bsa-read-phase-timing-rpcs3-wp1263.ps1'
$expectedEboot = 'fef4304aab00b17c58bf1a61441701d22f7d50f00ce78f6a115b9143b7b08343'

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
        '-ExpectedStageWorkPackage', 'WP-1264-DDS-16K-STREAM-BUFFER',
        '-RunnerWorkPackage', 'WP-1264',
        '-OutputWorkPackage', 'WP-1264-INHERITED-SHARED-BSA-READ-PHASE-RPCS3')) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1264 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$bufferMatches = [regex]::Matches($tty,'OPENMW_PS3_WP1264_DDS_STREAM_BUFFER schema=1 bytes=(?<bytes>\d+)')
$bufferMarkerPassed = $bufferMatches.Count -eq 1 -and [int]$bufferMatches[0].Groups['bytes'].Value -eq 16384
$ddsRows = @($result.shared_read_groups | Where-Object route -eq 1)
$ddsCalls = [int](($ddsRows | Measure-Object calls -Sum).Sum)
$ddsBytes = [long](($ddsRows | Measure-Object bytes -Sum).Sum)
$ddsTotalUs = [long](($ddsRows | Measure-Object total_us -Sum).Sum)
$ddsReadUs = [long](($ddsRows | Measure-Object read_us -Sum).Sum)
$callReductionPassed = $ddsCalls -gt 0 -and $ddsCalls -lt 229
$byteNonRegressionPassed = $ddsBytes -gt 0 -and $ddsBytes -le 1240544
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed -and $bufferMarkerPassed `
    -and [int]$result.fatal_lines -eq 0 -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [bool]$result.memory_floor_passed
$passed = $correctnessGate -and $callReductionPassed -and $byteNonRegressionPassed
$fields = [ordered]@{
    work_package = 'WP-1264-DDS-16K-STREAM-BUFFER-RPCS3'
    dds_stream_buffer_bytes = 16384
    default_stream_buffer_bytes = 8192
    dds_stream_buffer_markers = $bufferMatches.Count
    dds_stream_buffer_marker_passed = $bufferMarkerPassed
    dds_shared_read_calls = $ddsCalls
    dds_shared_read_control_calls = 229
    dds_shared_read_call_reduction = 229 - $ddsCalls
    dds_shared_read_bytes = $ddsBytes
    dds_shared_read_control_bytes = 1240544
    dds_shared_read_total_us = $ddsTotalUs
    dds_shared_read_read_us = $ddsReadUs
    dds_shared_read_call_reduction_passed = $callReductionPassed
    dds_shared_read_byte_non_regression_passed = $byteNonRegressionPassed
    performance_gate_pending_replicates = $true
    archive_reader_behavior_changed = $true
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_shared_phase_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $passed
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1264_DDS_16K calls={0}/229 reduction={1} bytes={2}/1240544 total_us={3} read_us={4} ' +
    'marker={5} correctness={6} passed={7}') -f $ddsCalls,(229-$ddsCalls),$ddsBytes,$ddsTotalUs,
    $ddsReadUs,$bufferMarkerPassed,$correctnessGate,$passed)
if (-not $passed) { exit 1 }
