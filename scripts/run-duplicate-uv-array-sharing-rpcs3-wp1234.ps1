[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1234-duplicate-uv-array-sharing-rpcs3-v1'),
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
$expectedEboot = '9fb7cf29df0d8eadb6ca0684829e98c7388e0473e2d84b12f3c461558c7094c3'
$expectedLongboatHash = 'd7454375ef9ea723'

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
        '-ExpectedStageWorkPackage', 'WP-1234-DUPLICATE-UV-ARRAY-SHARING-CANDIDATE',
        '-RunnerWorkPackage', 'WP-1234',
        '-ResultWorkPackagePrefix', 'WP-1234')) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1234 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN schema=1 sample=(?<sample>\d+) ' +
    'path_fnv1a64=(?<path>[0-9a-f]{16}) .*? osg_convert_us=(?<osg>\d+) .*? ' +
    'image_us=(?<image>\d+) osg_graph_us=(?<graph>\d+) uv_bindings=(?<bindings>\d+) ' +
    'uv_arrays=(?<arrays>\d+) uv_reuses=(?<reuses>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$rows = @($matches | ForEach-Object {
    [pscustomobject]@{
        sample = [int]$_.Groups['sample'].Value
        path = $_.Groups['path'].Value
        osg_us = [long]$_.Groups['osg'].Value
        image_us = [long]$_.Groups['image'].Value
        graph_us = [long]$_.Groups['graph'].Value
        bindings = [long]$_.Groups['bindings'].Value
        arrays = [long]$_.Groups['arrays'].Value
        reuses = [long]$_.Groups['reuses'].Value
    }
})
$samples = @($rows | ForEach-Object sample | Sort-Object -Unique)
$longboat = @($rows | Where-Object path -eq $expectedLongboatHash)
[long]$bindings = 0
[long]$arrays = 0
[long]$reuses = 0
foreach ($row in $rows) {
    $bindings += $row.bindings
    $arrays += $row.arrays
    $reuses += $row.reuses
}
$accountingGate = $rows.Count -gt 0 -and @($rows | Where-Object {
    $_.arrays -gt $_.bindings -or $_.reuses -ne ($_.bindings - $_.arrays)
}).Count -eq 0
$reuseGate = $matches.Count -eq 42 -and $samples.Count -eq 42 -and $longboat.Count -eq 1 `
    -and $accountingGate -and $bindings -gt 0 -and $arrays -gt 0 -and $reuses -gt 0
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed -and [int]$result.fatal_lines -eq 0 `
    -and [bool]$result.direct_save_read_observed -and [bool]$result.compact_water_grid_observed `
    -and [bool]$result.stereo_fixed_ui_gate_passed -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [bool]$result.memory_floor_passed
$candidateGate = $correctnessGate -and $reuseGate
$fields = [ordered]@{
    work_package = 'WP-1234-DUPLICATE-UV-ARRAY-SHARING-RPCS3'
    uv_allocation_markers = $matches.Count
    distinct_uv_allocation_samples = $samples.Count
    expected_longboat_path_fnv1a64 = $expectedLongboatHash
    longboat_observed = $longboat.Count -eq 1
    uv_bindings = $bindings
    uv_arrays = $arrays
    uv_reuses = $reuses
    uv_allocations_avoided_percent = if ($bindings -gt 0) { [math]::Round(100.0 * $reuses / $bindings,2) } else { 0 }
    longboat_uv_bindings = if ($longboat.Count -eq 1) { $longboat[0].bindings } else { $null }
    longboat_uv_arrays = if ($longboat.Count -eq 1) { $longboat[0].arrays } else { $null }
    longboat_uv_reuses = if ($longboat.Count -eq 1) { $longboat[0].reuses } else { $null }
    candidate_osg_us = [long]$result.osgConvert_sum
    candidate_graph_us = [long]$result.osgGraph_sum
    candidate_resource_chain_us = [long]$result.nifTotal_sum + [long]$result.osgConvert_sum
    correctness_gate_passed = $correctnessGate
    allocation_accounting_passed = $accountingGate
    reuse_gate_passed = $reuseGate
    candidate_set_changed = $false
    visual_policy_changed = $false
    production_policy_promoted = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_image_phase_runner_exit_code = $baseExitCode
    passed = $candidateGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1234_UV_SHARING samples={0}/42 bindings={1} arrays={2} reuses={3} avoided={4}% ' +
    'osg={5}us graph={6}us chain={7}us correctness={8} passed={9}') -f
    $matches.Count,$bindings,$arrays,$reuses,$fields.uv_allocations_avoided_percent,
    $fields.candidate_osg_us,$fields.candidate_graph_us,$fields.candidate_resource_chain_us,
    $correctnessGate,$candidateGate)
if (-not $candidateGate) { exit 1 }
