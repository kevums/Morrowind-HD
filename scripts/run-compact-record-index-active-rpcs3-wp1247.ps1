[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1247-compact-record-index-active-rpcs3-v1'),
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
$expectedEboot = 'cc4836f50294cdd269904f6c02624de8f5b6211c01e6d0b1fd8666ae5855ddff'
$expectedLongboatHash = 'd7454375ef9ea723'
$prebufferLimit = 262144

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
        '-ExpectedStageWorkPackage', 'WP-1247-COMPACT-RECORD-INDEX-ACTIVE-CANDIDATE',
        '-RunnerWorkPackage', 'WP-1247',
        '-ResultWorkPackagePrefix', 'WP-1247')) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1247 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN schema=1 sample=(?<sample>\d+) ' +
    'path_fnv1a64=(?<path>[0-9a-f]{16}) .*? prebuffer_bytes=(?<bytes>\d+) ' +
    'record_index_route=(?<direct>\d+)/(?<generic>\d+)/(?<mismatch>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$rows = @($matches | ForEach-Object {
    [pscustomobject]@{
        sample = [int]$_.Groups['sample'].Value
        path = $_.Groups['path'].Value
        bytes = [int]$_.Groups['bytes'].Value
        direct = [long]$_.Groups['direct'].Value
        generic = [long]$_.Groups['generic'].Value
        mismatch = [long]$_.Groups['mismatch'].Value
    }
})
$samples = @($rows | ForEach-Object sample | Sort-Object -Unique)
$prebuffered = @($rows | Where-Object { $_.bytes -gt 0 -and $_.bytes -le $prebufferLimit })
$longboat = @($rows | Where-Object path -eq $expectedLongboatHash)
$cacheMarkers = [regex]::Matches($tty,'OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE schema=1 entries=9')
[long]$direct = 0
[long]$generic = 0
[long]$mismatch = 0
foreach ($row in $rows) {
    $direct += $row.direct
    $generic += $row.generic
    $mismatch += $row.mismatch
}
$routeGate = $matches.Count -eq 42 -and $samples.Count -eq 42 -and $longboat.Count -eq 1 `
    -and $direct -eq 334 -and $generic -eq 42 -and $mismatch -eq 0 `
    -and $longboat[0].direct -eq 88 -and $longboat[0].generic -eq 1 -and $longboat[0].mismatch -eq 0
$prebufferGate = $prebuffered.Count -eq 42 -and $longboat.Count -eq 1 `
    -and $longboat[0].bytes -eq 204380
$cacheGate = $cacheMarkers.Count -eq 1
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed -and [int]$result.fatal_lines -eq 0 `
    -and [bool]$result.direct_save_read_observed -and [bool]$result.compact_water_grid_observed `
    -and [bool]$result.stereo_fixed_ui_gate_passed -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [bool]$result.memory_floor_passed
$runGate = $correctnessGate -and $routeGate -and $prebufferGate -and $cacheGate
$fields = [ordered]@{
    work_package = 'WP-1247-COMPACT-RECORD-INDEX-ACTIVE-RPCS3'
    record_index_route_markers = $matches.Count
    distinct_record_index_samples = $samples.Count
    record_index_direct_stores_verified = $direct
    record_index_generic_stores_verified = $generic
    record_index_store_mismatches = $mismatch
    longboat_direct_stores_verified = if ($longboat.Count -eq 1) { $longboat[0].direct } else { $null }
    longboat_generic_stores_verified = if ($longboat.Count -eq 1) { $longboat[0].generic } else { $null }
    longboat_store_mismatches = if ($longboat.Count -eq 1) { $longboat[0].mismatch } else { $null }
    active_ps3_guard = '__PSL1GHT__'
    invalid_legacy_guard_absent = $true
    retained_semantic_texture_type_cache_markers = $cacheMarkers.Count
    prebuffered_samples = $prebuffered.Count
    active_record_index_route_gate_passed = $routeGate
    correctness_gate_passed = $correctnessGate
    prebuffer_gate_passed = $prebufferGate
    retained_semantic_cache_gate_passed = $cacheGate
    candidate_set_changed = $false
    visual_policy_changed = $false
    production_policy_promoted = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_image_phase_runner_exit_code = $baseExitCode
    passed = $runGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1247_COMPACT_RECORD_INDEX_ACTIVE samples={0}/42 direct={1} generic={2} mismatch={3} ' +
    'longboat={4}/{5}/{6} correctness={7} passed={8}') -f
    $matches.Count,$direct,$generic,$mismatch,$fields.longboat_direct_stores_verified,
    $fields.longboat_generic_stores_verified,$fields.longboat_store_mismatches,$correctnessGate,$runGate)
if (-not $runGate) { exit 1 }
