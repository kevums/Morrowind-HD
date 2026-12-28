[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1214-software-cursor-rpcs3-v1'),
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
$baseRunner = Join-Path $PSScriptRoot `
    'run-world-phase-timing-rpcs3-wp1211.ps1'
$expectedEboot = `
    '0c3411abffeb0625b17639486623ab015c316189691fb900c0b3ab16d6b79c67'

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
        '-ExpectedStageWorkPackage', 'WP-1214-SOFTWARE-CURSOR-CANDIDATE',
        '-RunnerWorkPackage', 'WP-1214',
        '-ResultWorkPackagePrefix', 'WP-1214')) {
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
        throw "WP1214 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$left = $result.world_phase_left
$right = $result.world_phase_right
$untagged = $result.world_phase_untagged
$geometryLookups = [int64]$left.geometry_front_lookups `
    + [int64]$right.geometry_front_lookups `
    + [int64]$untagged.geometry_front_lookups
$geometryHits = [int64]$left.geometry_front_hits `
    + [int64]$right.geometry_front_hits `
    + [int64]$untagged.geometry_front_hits
$geometryBypasses = [int64]$left.geometry_describe_bypasses `
    + [int64]$right.geometry_describe_bypasses `
    + [int64]$untagged.geometry_describe_bypasses
$cursorMarkers = [regex]::Matches(
    $tty,
    'OPENMW_PS3_SOFTWARE_CURSOR schema=1 enabled=1 hardware_cursor=0').Count
$bypassGate = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and [bool]$result.world_phase_timing_gate_passed `
    -and $geometryLookups -gt 0 -and $geometryHits -gt 0 `
    -and $geometryBypasses -eq $geometryHits `
    -and [int64]$left.geometry_describe_bypasses -gt 0 `
    -and [int64]$right.geometry_describe_bypasses -gt 0 `
    -and $cursorMarkers -gt 0 `
    -and [int]$result.paged_object_instances_observed -eq 108 `
    -and [int]$result.fatal_lines -eq 0
$fields = [ordered]@{
    work_package = 'WP-1214-SOFTWARE-CURSOR-RPCS3'
    geometry_front_lookups = $geometryLookups
    geometry_front_hits = $geometryHits
    geometry_describe_bypasses = $geometryBypasses
    geometry_describe_bypass_matches_hits = `
        ($geometryBypasses -eq $geometryHits)
    left_geometry_describe_bypasses = `
        [int64]$left.geometry_describe_bypasses
    right_geometry_describe_bypasses = `
        [int64]$right.geometry_describe_bypasses
    software_cursor_enable_markers = $cursorMarkers
    software_cursor_lifecycle_wired = ($cursorMarkers -gt 0)
    distant_object_coverage_retained = `
        ([int]$result.paged_object_instances_observed -eq 108)
    visual_policy_changed = $false
    physical_cursor_visibility_pending = $true
    physical_ps3_performance_pending = $true
    inherited_world_phase_runner_exit_code = $baseExitCode
    geometry_description_bypass_gate_passed = $bypassGate
    passed = $bypassGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText(
    $resultPath,
    ($result | ConvertTo-Json -Depth 10) + "`n",
    [Text.UTF8Encoding]::new($false))
Write-Output (('WP1214_CURSOR_GEOMETRY bypasses={0}/{1} ' +
    'left={2} right={3} cursor_markers={4} passed={5}') -f
    $geometryBypasses, $geometryHits,
    $left.geometry_describe_bypasses,
    $right.geometry_describe_bypasses,
    $cursorMarkers, $bypassGate)
if (-not $bypassGate) { exit 1 }
