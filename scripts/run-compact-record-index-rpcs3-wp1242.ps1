[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1242-compact-record-index-rpcs3-v2'),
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
$expectedEboot = 'f1685e8a013a8ba29551fa69e13bf1e4ab634c031e8a727962ed1c377ff976a0'
$expectedLongboatHash = 'd7454375ef9ea723'
$prebufferLimit = 262144
$controlMedianOsgUs = [long]140599
$controlMedianGraphUs = [long]74652
$controlMedianChainUs = [long]272828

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
        '-ExpectedStageWorkPackage', 'WP-1242-COMPACT-RECORD-INDEX-CANDIDATE',
        '-RunnerWorkPackage', 'WP-1242',
        '-ResultWorkPackagePrefix', 'WP-1242')) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1242 evidence missing: $required" }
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
$cacheMarkers = [regex]::Matches($tty,'OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE schema=1 entries=9')
$maxBytes = if ($rows.Count -gt 0) { [int](($rows | Measure-Object bytes -Maximum).Maximum) } else { 0 }
$prebufferGate = $matches.Count -eq 42 -and $samples.Count -eq 42 -and $prebuffered.Count -eq 42 `
    -and $longboat.Count -eq 1 -and $longboat[0].bytes -eq 204380 -and $maxBytes -eq 204380
$cacheGate = $cacheMarkers.Count -eq 1
$candidateOsgUs = [long]$result.osgConvert_sum
$candidateGraphUs = [long]$result.osgGraph_sum
$candidateChainUs = [long]$result.nifTotal_sum + $candidateOsgUs
$osgReduction = 100.0 * ($controlMedianOsgUs - $candidateOsgUs) / $controlMedianOsgUs
$graphReduction = 100.0 * ($controlMedianGraphUs - $candidateGraphUs) / $controlMedianGraphUs
$chainReduction = 100.0 * ($controlMedianChainUs - $candidateChainUs) / $controlMedianChainUs
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed -and [int]$result.fatal_lines -eq 0 `
    -and [bool]$result.direct_save_read_observed -and [bool]$result.compact_water_grid_observed `
    -and [bool]$result.stereo_fixed_ui_gate_passed -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [bool]$result.memory_floor_passed
$runGate = $correctnessGate -and $prebufferGate -and $cacheGate
$fields = [ordered]@{
    work_package = 'WP-1242-COMPACT-RECORD-INDEX-RPCS3'
    retained_semantic_texture_type_cache_markers = $cacheMarkers.Count
    compact_record_index_expected_transform_population = 334
    generic_record_index_expected_root_population = 42
    prebuffer_markers = $matches.Count
    prebuffered_samples = $prebuffered.Count
    longboat_prebuffer_bytes = if ($longboat.Count -eq 1) { $longboat[0].bytes } else { $null }
    control_median_osg_us = $controlMedianOsgUs
    candidate_osg_us = $candidateOsgUs
    osg_reduction_percent = [math]::Round($osgReduction,2)
    control_median_graph_us = $controlMedianGraphUs
    candidate_graph_us = $candidateGraphUs
    graph_reduction_percent = [math]::Round($graphReduction,2)
    control_median_resource_chain_us = $controlMedianChainUs
    candidate_resource_chain_us = $candidateChainUs
    resource_chain_reduction_percent = [math]::Round($chainReduction,2)
    individual_run_performance_improved = $candidateOsgUs -lt $controlMedianOsgUs `
        -and $candidateGraphUs -lt $controlMedianGraphUs
    correctness_gate_passed = $correctnessGate
    prebuffer_gate_passed = $prebufferGate
    retained_semantic_cache_gate_passed = $cacheGate
    compact_record_index_candidate = $true
    production_policy_promoted = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_image_phase_runner_exit_code = $baseExitCode
    passed = $runGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1242_COMPACT_RECORD_INDEX retained_cache_markers={0} samples={1}/42 osg={2}->{3}us/{4}% ' +
    'graph={5}->{6}us/{7}% chain={8}->{9}us/{10}% correctness={11} prebuffer={12} passed={13}') -f
    $cacheMarkers.Count,$prebuffered.Count,$controlMedianOsgUs,$candidateOsgUs,$fields.osg_reduction_percent,
    $controlMedianGraphUs,$candidateGraphUs,$fields.graph_reduction_percent,
    $controlMedianChainUs,$candidateChainUs,$fields.resource_chain_reduction_percent,
    $correctnessGate,$prebufferGate,$runGate)
if (-not $runGate) { exit 1 }
