[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1236-model-local-array-reuse-timing-rpcs3-v1'),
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
$expectedEboot = '3f4253c467e8812756af75fc0caf6b25aa4866ee2ab84a2544b19450e7053c1e'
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
        '-ExpectedStageWorkPackage', 'WP-1236-MODEL-LOCAL-ARRAY-REUSE-TIMING-DIAGNOSTIC',
        '-RunnerWorkPackage', 'WP-1236',
        '-ResultWorkPackagePrefix', 'WP-1236')) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1236 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN schema=1 sample=(?<sample>\d+) ' +
    'path_fnv1a64=(?<path>[0-9a-f]{16}) .*? array_seen=(?<vs>\d+)/(?<ns>\d+)/(?<cs>\d+)/(?<us>\d+) ' +
    'array_reusable=(?<vr>\d+)/(?<nr>\d+)/(?<cr>\d+)/(?<ur>\d+) ' +
    'reusable_bytes=(?<vb>\d+)/(?<nb>\d+)/(?<cb>\d+)/(?<ub>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$rows = @($matches | ForEach-Object {
    [pscustomobject]@{
        sample = [int]$_.Groups['sample'].Value
        path = $_.Groups['path'].Value
        vertex_seen = [long]$_.Groups['vs'].Value
        normal_seen = [long]$_.Groups['ns'].Value
        color_seen = [long]$_.Groups['cs'].Value
        uv_seen = [long]$_.Groups['us'].Value
        vertex_reusable = [long]$_.Groups['vr'].Value
        normal_reusable = [long]$_.Groups['nr'].Value
        color_reusable = [long]$_.Groups['cr'].Value
        uv_reusable = [long]$_.Groups['ur'].Value
        vertex_bytes = [long]$_.Groups['vb'].Value
        normal_bytes = [long]$_.Groups['nb'].Value
        color_bytes = [long]$_.Groups['cb'].Value
        uv_bytes = [long]$_.Groups['ub'].Value
    }
})
$samples = @($rows | ForEach-Object sample | Sort-Object -Unique)
$longboat = @($rows | Where-Object path -eq $expectedLongboatHash)
$names = @('vertex_seen','normal_seen','color_seen','uv_seen','vertex_reusable','normal_reusable',
    'color_reusable','uv_reusable','vertex_bytes','normal_bytes','color_bytes','uv_bytes')
$sums = [ordered]@{}
foreach ($name in $names) {
    [long]$sum = 0
    foreach ($row in $rows) { $sum += [long]$row.$name }
    $sums["${name}_sum"] = $sum
}
[long]$reusableArrays = $sums.vertex_reusable_sum + $sums.normal_reusable_sum `
    + $sums.color_reusable_sum + $sums.uv_reusable_sum
[long]$reusableBytes = $sums.vertex_bytes_sum + $sums.normal_bytes_sum `
    + $sums.color_bytes_sum + $sums.uv_bytes_sum
$accountingGate = $rows.Count -gt 0 -and @($rows | Where-Object {
    $_.vertex_reusable -gt $_.vertex_seen -or $_.normal_reusable -gt $_.normal_seen `
        -or $_.color_reusable -gt $_.color_seen -or $_.uv_reusable -gt $_.uv_seen
}).Count -eq 0
$coverageGate = $matches.Count -eq 42 -and $samples.Count -eq 42 -and $longboat.Count -eq 1 `
    -and $accountingGate -and $sums.vertex_seen_sum -eq 184 -and $sums.normal_seen_sum -eq 184 `
    -and $sums.color_seen_sum -eq 110 -and $sums.uv_seen_sum -eq 184
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed -and [int]$result.fatal_lines -eq 0 `
    -and [bool]$result.direct_save_read_observed -and [bool]$result.compact_water_grid_observed `
    -and [bool]$result.stereo_fixed_ui_gate_passed -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [bool]$result.memory_floor_passed
$diagnosticGate = $correctnessGate -and $coverageGate
$fields = [ordered]@{
    work_package = 'WP-1236-MODEL-LOCAL-ARRAY-REUSE-TIMING-RPCS3'
    array_reuse_markers = $matches.Count
    distinct_array_reuse_samples = $samples.Count
    expected_longboat_path_fnv1a64 = $expectedLongboatHash
    longboat_observed = $longboat.Count -eq 1
    reusable_arrays_total = $reusableArrays
    reusable_bytes_total = $reusableBytes
    model_local_sharing_candidate_viable = $reusableArrays -gt 0 -and $reusableBytes -gt 0
    array_accounting_passed = $accountingGate
    coverage_gate_passed = $coverageGate
    correctness_gate_passed = $correctnessGate
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_image_phase_runner_exit_code = $baseExitCode
    passed = $diagnosticGate
}
foreach ($field in $sums.GetEnumerator()) { $fields[$field.Key] = $field.Value }
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1236_ARRAY_REUSE samples={0}/42 seen={1}/{2}/{3}/{4} reusable={5}/{6}/{7}/{8} ' +
    'bytes={9}/{10}/{11}/{12} total_arrays={13} total_bytes={14} viable={15} correctness={16} passed={17}') -f
    $matches.Count,$sums.vertex_seen_sum,$sums.normal_seen_sum,$sums.color_seen_sum,$sums.uv_seen_sum,
    $sums.vertex_reusable_sum,$sums.normal_reusable_sum,$sums.color_reusable_sum,$sums.uv_reusable_sum,
    $sums.vertex_bytes_sum,$sums.normal_bytes_sum,$sums.color_bytes_sum,$sums.uv_bytes_sum,
    $reusableArrays,$reusableBytes,$fields.model_local_sharing_candidate_viable,$correctnessGate,$diagnosticGate)
if (-not $diagnosticGate) { exit 1 }
