[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1233-nigeometry-subphase-timing-rpcs3-v1'),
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
$expectedEboot = 'cc209a873ecce30829b1672eebfbec88c7a3c018f21598e7b7171a4e158543fc'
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
        '-ExpectedStageWorkPackage', 'WP-1233-NIGEOMETRY-SUBPHASE-TIMING-DIAGNOSTIC',
        '-RunnerWorkPackage', 'WP-1233',
        '-ResultWorkPackagePrefix', 'WP-1233')) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1233 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN schema=1 sample=(?<sample>\d+) ' +
    'path_fnv1a64=(?<path>[0-9a-f]{16}) .*? osg_convert_us=(?<osg>\d+) .*? ' +
    'image_us=(?<image>\d+) osg_graph_us=(?<graph>\d+) loader_us=(?<loader>\d+) ' +
    'property_us=(?<property>\d+) geometry_us=(?<geometry>\d+) controller_us=(?<controller>\d+) ' +
    'particle_us=(?<particle>\d+) extra_us=(?<extra>\d+) effect_us=(?<effect>\d+) ' +
    'finalize_us=(?<finalize>\d+) nodes=(?<nodes>\d+) geometries=(?<geometries>\d+) properties=(?<properties>\d+) ' +
    'geometry_primitive_us=(?<primitive>\d+) geometry_array_us=(?<array>\d+) ' +
    'geometry_drawable_us=(?<drawable>\d+) ni_geometries=(?<ni>\d+) bs_geometries=(?<bs>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$rows = @($matches | ForEach-Object {
    [long]$geometryUs = $_.Groups['geometry'].Value
    [long]$primitiveUs = $_.Groups['primitive'].Value
    [long]$arrayUs = $_.Groups['array'].Value
    [long]$drawableUs = $_.Groups['drawable'].Value
    [long]$accountedUs = $primitiveUs + $arrayUs + $drawableUs
    [pscustomobject]@{
        sample = [int]$_.Groups['sample'].Value
        path = $_.Groups['path'].Value
        osg_us = [long]$_.Groups['osg'].Value
        graph_us = [long]$_.Groups['graph'].Value
        geometry_us = $geometryUs
        primitive_us = $primitiveUs
        array_us = $arrayUs
        drawable_us = $drawableUs
        residual_us = if ($geometryUs -gt $accountedUs) { $geometryUs - $accountedUs } else { 0 }
        geometries = [int]$_.Groups['geometries'].Value
        ni_geometries = [int]$_.Groups['ni'].Value
        bs_geometries = [int]$_.Groups['bs'].Value
    }
})
$samples = @($rows | ForEach-Object sample | Sort-Object -Unique)
$longboat = @($rows | Where-Object path -eq $expectedLongboatHash)
$sumFields = @('osg_us','graph_us','geometry_us','primitive_us','array_us','drawable_us','residual_us',
    'geometries','ni_geometries','bs_geometries')
$sums = [ordered]@{}
foreach ($name in $sumFields) {
    [long]$sum = 0
    foreach ($row in $rows) { $sum += [long]$row.$name }
    $sums["${name}_sum"] = $sum
}
$categories = @(
    [pscustomobject]@{ name='primitive'; us=[long]$sums.primitive_us_sum },
    [pscustomobject]@{ name='array'; us=[long]$sums.array_us_sum },
    [pscustomobject]@{ name='drawable_property'; us=[long]$sums.drawable_us_sum },
    [pscustomobject]@{ name='wrapper_residual'; us=[long]$sums.residual_us_sum }
)
$dominant = @($categories | Sort-Object us -Descending | Select-Object -First 1)
$accountingGate = $rows.Count -gt 0 -and @($rows | Where-Object {
    ($_.primitive_us + $_.array_us + $_.drawable_us) -gt $_.geometry_us `
        -or ($_.ni_geometries + $_.bs_geometries) -ne $_.geometries
}).Count -eq 0
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed -and [int]$result.fatal_lines -eq 0 `
    -and [bool]$result.direct_save_read_observed -and [bool]$result.compact_water_grid_observed `
    -and [bool]$result.stereo_fixed_ui_gate_passed -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [bool]$result.memory_floor_passed
$timingGate = $matches.Count -eq 42 -and $samples.Count -eq 42 -and $longboat.Count -eq 1 `
    -and $dominant.Count -eq 1 -and $accountingGate -and [long]$sums.geometries_sum -eq 184 `
    -and [long]$sums.ni_geometries_sum -eq 184 -and [long]$sums.bs_geometries_sum -eq 0
$candidateGate = $correctnessGate -and $timingGate
$fields = [ordered]@{
    work_package = 'WP-1233-NIGEOMETRY-SUBPHASE-TIMING-RPCS3'
    nigeometry_subphase_markers = $matches.Count
    distinct_nigeometry_samples = $samples.Count
    expected_longboat_path_fnv1a64 = $expectedLongboatHash
    longboat_observed = $longboat.Count -eq 1
    longboat_sample = if ($longboat.Count -eq 1) { $longboat[0].sample } else { $null }
    dominant_geometry_subphase = if ($dominant.Count -eq 1) { $dominant[0].name } else { $null }
    dominant_geometry_subphase_us = if ($dominant.Count -eq 1) { $dominant[0].us } else { $null }
    subphase_accounting_passed = $accountingGate
    correctness_gate_passed = $correctnessGate
    timing_gate_passed = $timingGate
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_image_phase_runner_exit_code = $baseExitCode
    passed = $candidateGate
}
foreach ($field in $sums.GetEnumerator()) { $fields[$field.Key] = $field.Value }
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1233_NIGEOMETRY samples={0} geometries={1} ni={2} bs={3} total={4}us ' +
    'primitive={5}us array={6}us drawable={7}us residual={8}us dominant={9}:{10}us passed={11}') -f
    $matches.Count,$sums.geometries_sum,$sums.ni_geometries_sum,$sums.bs_geometries_sum,
    $sums.geometry_us_sum,$sums.primitive_us_sum,$sums.array_us_sum,$sums.drawable_us_sum,
    $sums.residual_us_sum,$fields.dominant_geometry_subphase,$fields.dominant_geometry_subphase_us,$candidateGate)
if (-not $candidateGate) { exit 1 }
