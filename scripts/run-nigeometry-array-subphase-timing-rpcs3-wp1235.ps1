[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1235-nigeometry-array-subphase-timing-rpcs3-v1'),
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
$expectedEboot = 'e1de3fc963b0f2eabd7dc9a3e4c4f0291a3f6999dd4dfde41e8acdb3cb33aa06'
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
        '-ExpectedStageWorkPackage', 'WP-1235-NIGEOMETRY-ARRAY-SUBPHASE-TIMING-DIAGNOSTIC',
        '-RunnerWorkPackage', 'WP-1235',
        '-ResultWorkPackagePrefix', 'WP-1235')) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1235 evidence missing: $required" }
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
    'geometry_drawable_us=(?<drawable>\d+) ni_geometries=(?<ni>\d+) bs_geometries=(?<bs>\d+) ' +
    'array_vertex_us=(?<vertex_us>\d+) array_normal_us=(?<normal_us>\d+) ' +
    'array_color_us=(?<color_us>\d+) array_uv_us=(?<uv_us>\d+) ' +
    'vertex_arrays=(?<vertex_arrays>\d+) normal_arrays=(?<normal_arrays>\d+) ' +
    'color_arrays=(?<color_arrays>\d+) uv_arrays=(?<uv_arrays>\d+) ' +
    'vertex_elements=(?<vertex_elements>\d+) normal_elements=(?<normal_elements>\d+) ' +
    'color_elements=(?<color_elements>\d+) uv_elements=(?<uv_elements>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$rows = @($matches | ForEach-Object {
    $arrayUs = [long]$_.Groups['array'].Value
    $vertexUs = [long]$_.Groups['vertex_us'].Value
    $normalUs = [long]$_.Groups['normal_us'].Value
    $colorUs = [long]$_.Groups['color_us'].Value
    $uvUs = [long]$_.Groups['uv_us'].Value
    [pscustomobject]@{
        sample = [int]$_.Groups['sample'].Value
        path = $_.Groups['path'].Value
        geometry_us = [long]$_.Groups['geometry'].Value
        array_us = $arrayUs
        vertex_us = $vertexUs
        normal_us = $normalUs
        color_us = $colorUs
        uv_us = $uvUs
        array_residual_us = [math]::Max(0,$arrayUs-$vertexUs-$normalUs-$colorUs-$uvUs)
        geometries = [int]$_.Groups['geometries'].Value
        ni_geometries = [int]$_.Groups['ni'].Value
        bs_geometries = [int]$_.Groups['bs'].Value
        vertex_arrays = [int]$_.Groups['vertex_arrays'].Value
        normal_arrays = [int]$_.Groups['normal_arrays'].Value
        color_arrays = [int]$_.Groups['color_arrays'].Value
        uv_arrays = [int]$_.Groups['uv_arrays'].Value
        vertex_elements = [long]$_.Groups['vertex_elements'].Value
        normal_elements = [long]$_.Groups['normal_elements'].Value
        color_elements = [long]$_.Groups['color_elements'].Value
        uv_elements = [long]$_.Groups['uv_elements'].Value
    }
})
$samples = @($rows | ForEach-Object sample | Sort-Object -Unique)
$longboat = @($rows | Where-Object path -eq $expectedLongboatHash)
$sumFields = @('geometry_us','array_us','vertex_us','normal_us','color_us','uv_us','array_residual_us',
    'geometries','ni_geometries','bs_geometries','vertex_arrays','normal_arrays','color_arrays','uv_arrays',
    'vertex_elements','normal_elements','color_elements','uv_elements')
$sums = [ordered]@{}
foreach ($name in $sumFields) {
    [long]$sum = 0
    foreach ($row in $rows) { $sum += [long]$row.$name }
    $sums["${name}_sum"] = $sum
}
$categories = @(
    [pscustomobject]@{ name='vertex'; us=[long]$sums.vertex_us_sum },
    [pscustomobject]@{ name='normal'; us=[long]$sums.normal_us_sum },
    [pscustomobject]@{ name='color'; us=[long]$sums.color_us_sum },
    [pscustomobject]@{ name='uv'; us=[long]$sums.uv_us_sum },
    [pscustomobject]@{ name='residual'; us=[long]$sums.array_residual_us_sum }
)
$dominant = @($categories | Sort-Object us -Descending | Select-Object -First 1)
$accountingGate = $rows.Count -gt 0 -and @($rows | Where-Object {
    ($_.vertex_us + $_.normal_us + $_.color_us + $_.uv_us) -gt $_.array_us `
        -or ($_.ni_geometries + $_.bs_geometries) -ne $_.geometries
}).Count -eq 0
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed -and [int]$result.fatal_lines -eq 0 `
    -and [bool]$result.direct_save_read_observed -and [bool]$result.compact_water_grid_observed `
    -and [bool]$result.stereo_fixed_ui_gate_passed -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [bool]$result.memory_floor_passed
$timingGate = $matches.Count -eq 42 -and $samples.Count -eq 42 -and $longboat.Count -eq 1 `
    -and $dominant.Count -eq 1 -and $accountingGate -and [long]$sums.geometries_sum -eq 184 `
    -and [long]$sums.ni_geometries_sum -eq 184 -and [long]$sums.bs_geometries_sum -eq 0 `
    -and [long]$sums.vertex_arrays_sum -eq 184 -and [long]$sums.uv_arrays_sum -eq 184 `
    -and [long]$sums.vertex_elements_sum -gt 0 -and [long]$sums.uv_elements_sum -gt 0
$diagnosticGate = $correctnessGate -and $timingGate
$fields = [ordered]@{
    work_package = 'WP-1235-NIGEOMETRY-ARRAY-SUBPHASE-TIMING-RPCS3'
    array_subphase_markers = $matches.Count
    distinct_array_subphase_samples = $samples.Count
    expected_longboat_path_fnv1a64 = $expectedLongboatHash
    longboat_observed = $longboat.Count -eq 1
    dominant_array_subphase = if ($dominant.Count -eq 1) { $dominant[0].name } else { $null }
    dominant_array_subphase_us = if ($dominant.Count -eq 1) { $dominant[0].us } else { $null }
    subphase_accounting_passed = $accountingGate
    correctness_gate_passed = $correctnessGate
    timing_gate_passed = $timingGate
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
Write-Output (('WP1235_ARRAY_SUBPHASE samples={0}/42 arrays={1}us vertex={2}us normal={3}us color={4}us ' +
    'uv={5}us residual={6}us counts={7}/{8}/{9}/{10} dominant={11}:{12}us correctness={13} passed={14}') -f
    $matches.Count,$sums.array_us_sum,$sums.vertex_us_sum,$sums.normal_us_sum,$sums.color_us_sum,
    $sums.uv_us_sum,$sums.array_residual_us_sum,$sums.vertex_arrays_sum,$sums.normal_arrays_sum,
    $sums.color_arrays_sum,$sums.uv_arrays_sum,$fields.dominant_array_subphase,
    $fields.dominant_array_subphase_us,$correctnessGate,$diagnosticGate)
if (-not $diagnosticGate) { exit 1 }
