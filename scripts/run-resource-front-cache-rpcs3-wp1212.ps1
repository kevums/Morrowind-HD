[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1212-resource-front-cache-rpcs3-v1'),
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
    '14713be247c6eafbef4759d3e6b93feaccbb95914d69bb52cbee39d59cbc9e01'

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
        '-ExpectedStageWorkPackage', 'WP-1212-RESOURCE-FRONT-CACHE-CANDIDATE',
        '-RunnerWorkPackage', 'WP-1212',
        '-ResultWorkPackagePrefix', 'WP-1212')) {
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
        throw "WP1212 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$left = $result.world_phase_left
$right = $result.world_phase_right
$untagged = $result.world_phase_untagged
$geometryLookups = [int64]$left.geometry_front_lookups `
    + [int64]$right.geometry_front_lookups `
    + [int64]$untagged.geometry_front_lookups
$geometryHits = [int64]$left.geometry_front_hits `
    + [int64]$right.geometry_front_hits `
    + [int64]$untagged.geometry_front_hits
$textureLookups = [int64]$left.texture_front_lookups `
    + [int64]$right.texture_front_lookups `
    + [int64]$untagged.texture_front_lookups
$textureHits = [int64]$left.texture_front_hits `
    + [int64]$right.texture_front_hits `
    + [int64]$untagged.texture_front_hits
$geometryRate = if ($geometryLookups -gt 0) {
    [double]$geometryHits / [double]$geometryLookups
} else { 0.0 }
$textureRate = if ($textureLookups -gt 0) {
    [double]$textureHits / [double]$textureLookups
} else { 0.0 }
$frontGate = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and [bool]$result.world_phase_timing_gate_passed `
    -and $geometryLookups -gt 0 -and $geometryHits -gt 0 `
    -and $textureLookups -gt 0 -and $textureHits -gt 0 `
    -and $geometryHits -le $geometryLookups `
    -and $textureHits -le $textureLookups `
    -and [int]$result.paged_object_instances_observed -eq 108 `
    -and [int]$result.fatal_lines -eq 0
$fields = [ordered]@{
    work_package = 'WP-1212-RESOURCE-FRONT-CACHE-RPCS3'
    geometry_front_lookups = $geometryLookups
    geometry_front_hits = $geometryHits
    geometry_front_hit_rate = $geometryRate
    texture_front_lookups = $textureLookups
    texture_front_hits = $textureHits
    texture_front_hit_rate = $textureRate
    authoritative_scan_fallback_retained = $true
    distant_object_coverage_retained = `
        ([int]$result.paged_object_instances_observed -eq 108)
    visual_policy_changed = $false
    physical_ps3_performance_pending = $true
    inherited_world_phase_runner_exit_code = $baseExitCode
    resource_front_cache_gate_passed = $frontGate
    passed = $frontGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText(
    $resultPath,
    ($result | ConvertTo-Json -Depth 10) + "`n",
    [Text.UTF8Encoding]::new($false))
Write-Output (('WP1212_RESOURCE_FRONT_CACHE geometry={0}/{1} ({2:P1}) ' +
    'texture={3}/{4} ({5:P1}) passed={6}') -f
    $geometryHits, $geometryLookups, $geometryRate,
    $textureHits, $textureLookups, $textureRate, $frontGate)
if (-not $frontGate) { exit 1 }
