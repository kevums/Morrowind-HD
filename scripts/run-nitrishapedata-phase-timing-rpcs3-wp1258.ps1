[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1258-nitrishapedata-phase-timing-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 = '4b8c3216f9c9d493719e4d797c8da60bd21c6b00d9adddee3b6bf9f6f09ca803',
    [string] $ExpectedStageWorkPackage = 'WP-1258-NITRISHAPEDATA-PHASE-TIMING',
    [string] $RunnerWorkPackage = 'WP-1258',
    [string] $ResultWorkPackagePrefix = 'WP-1258',
    [string] $InheritedSharedOutputWorkPackage = 'WP-1258-INHERITED-SHARED-NIF-RPCS3',
    [string] $InheritedPhaseOutputWorkPackage = 'WP-1258-INHERITED-NIF-PARSE-PHASE-RPCS3',
    [string] $InheritedRecordClassOutputWorkPackage = 'WP-1258-INHERITED-NIF-RECORD-CLASS-RPCS3',
    [string] $OutputWorkPackage = 'WP-1258-NITRISHAPEDATA-PHASE-TIMING-RPCS3',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-nif-record-class-timing-rpcs3-wp1257.ps1'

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
        '-ExpectedEbootSha256', $ExpectedEbootSha256,
        '-ExpectedStageWorkPackage', $ExpectedStageWorkPackage,
        '-RunnerWorkPackage', $RunnerWorkPackage,
        '-ResultWorkPackagePrefix', $ResultWorkPackagePrefix,
        '-InheritedSharedOutputWorkPackage', $InheritedSharedOutputWorkPackage,
        '-InheritedPhaseOutputWorkPackage', $InheritedPhaseOutputWorkPackage,
        '-OutputWorkPackage', $InheritedRecordClassOutputWorkPackage)) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "$RunnerWorkPackage evidence missing: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1258_NITRISHAPEDATA_PHASE schema=1 sample=(?<sample>\d+) count=(?<count>\d+) ' +
    'outer_us=(?<outer>\d+) total_us=(?<total>\d+) base_us=(?<base>\d+) prefix_us=(?<prefix>\d+) ' +
    'vertices_us=(?<vertices>\d+) pre_normals_us=(?<pre_normals>\d+) normals_us=(?<normals>\d+) ' +
    'bounds_us=(?<bounds>\d+) colors_us=(?<colors>\d+) uv_setup_us=(?<uv_setup>\d+) ' +
    'uv_us=(?<uv>\d+) geometry_tail_us=(?<geometry_tail>\d+) base_residual_us=(?<base_residual>\d+) ' +
    'triangle_header_us=(?<triangle_header>\d+) triangle_indices_us=(?<triangle_indices>\d+) ' +
    'match_groups_us=(?<match_groups>\d+) outer_residual_us=(?<outer_residual>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$keys = @('count','outer','total','base','prefix','vertices','pre_normals','normals','bounds','colors',
    'uv_setup','uv','geometry_tail','base_residual','triangle_header','triangle_indices','match_groups','outer_residual')
$totals = [ordered]@{}
foreach ($key in $keys) { $totals[$key] = [long]0 }
$accountingPassed = $true
foreach ($match in $matches) {
    foreach ($key in $keys) { $totals[$key] += [long]$match.Groups[$key].Value }
    $geometry = [long]$match.Groups['prefix'].Value + [long]$match.Groups['vertices'].Value `
        + [long]$match.Groups['pre_normals'].Value + [long]$match.Groups['normals'].Value `
        + [long]$match.Groups['bounds'].Value + [long]$match.Groups['colors'].Value `
        + [long]$match.Groups['uv_setup'].Value + [long]$match.Groups['uv'].Value `
        + [long]$match.Groups['geometry_tail'].Value + [long]$match.Groups['base_residual'].Value
    $internal = [long]$match.Groups['base'].Value + [long]$match.Groups['triangle_header'].Value `
        + [long]$match.Groups['triangle_indices'].Value + [long]$match.Groups['match_groups'].Value
    $outer = [long]$match.Groups['total'].Value + [long]$match.Groups['outer_residual'].Value
    if ($geometry -ne [long]$match.Groups['base'].Value `
            -or $internal -ne [long]$match.Groups['total'].Value `
            -or $outer -ne [long]$match.Groups['outer'].Value) { $accountingPassed = $false }
}
$triClass = @($result.nif_record_class_totals | Where-Object { [int]$_.record_type -eq 266 })
$coveragePassed = $matches.Count -eq 42 -and $totals.count -eq 206 `
    -and $triClass.Count -eq 1 -and $totals.outer -eq [long]$triClass[0].read_us
$gatePassed = $coveragePassed -and $accountingPassed
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and [bool]$result.correctness_gate_passed -and [int]$result.fatal_lines -eq 0 `
    -and [int]$result.total_object_instances_accepted -eq 108 -and [bool]$result.memory_floor_passed
$passed = $correctnessGate -and $gatePassed
$fields = [ordered]@{
    work_package = $OutputWorkPackage
    nitrishapedata_phase_markers = $matches.Count
    nitrishapedata_count = $totals.count
    nitrishapedata_outer_sum_us = $totals.outer
    nitrishapedata_total_sum_us = $totals.total
    nitrishapedata_base_sum_us = $totals.base
    nitrishapedata_prefix_sum_us = $totals.prefix
    nitrishapedata_vertices_sum_us = $totals.vertices
    nitrishapedata_pre_normals_sum_us = $totals.pre_normals
    nitrishapedata_normals_sum_us = $totals.normals
    nitrishapedata_bounds_sum_us = $totals.bounds
    nitrishapedata_colors_sum_us = $totals.colors
    nitrishapedata_uv_setup_sum_us = $totals.uv_setup
    nitrishapedata_uv_sum_us = $totals.uv
    nitrishapedata_geometry_tail_sum_us = $totals.geometry_tail
    nitrishapedata_base_residual_sum_us = $totals.base_residual
    nitrishapedata_triangle_header_sum_us = $totals.triangle_header
    nitrishapedata_triangle_indices_sum_us = $totals.triangle_indices
    nitrishapedata_match_groups_sum_us = $totals.match_groups
    nitrishapedata_outer_residual_sum_us = $totals.outer_residual
    nitrishapedata_accounting_passed = $accountingPassed
    nitrishapedata_coverage_passed = $coveragePassed
    nitrishapedata_phase_gate_passed = $gatePassed
    nif_parser_behavior_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_record_class_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $passed
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
$phasePairs = @(
    [pscustomobject]@{ name='vertices'; us=$totals.vertices },
    [pscustomobject]@{ name='normals'; us=$totals.normals },
    [pscustomobject]@{ name='colors'; us=$totals.colors },
    [pscustomobject]@{ name='uv'; us=$totals.uv },
    [pscustomobject]@{ name='triangle_indices'; us=$totals.triangle_indices },
    [pscustomobject]@{ name='match_groups'; us=$totals.match_groups }
)
$dominant = @($phasePairs | Sort-Object -Property @{Expression='us';Descending=$true})[0]
Write-Output (('WP1258_NITRISHAPEDATA markers={0}/42 count={1}/206 outer_us={2} ' +
    'dominant={3}/{4} accounting={5} correctness={6} passed={7}') -f
    $matches.Count,$totals.count,$totals.outer,$dominant.name,$dominant.us,
    $accountingPassed,$correctnessGate,$passed)
if (-not $passed) { exit 1 }
