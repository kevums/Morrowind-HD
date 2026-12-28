[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1232-osg-conversion-phase-timing-rpcs3-v1'),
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
$expectedEboot = '5f72f8329c46d1683be068a20ec6adbde59ae3799139e156f68c5db60f71c91c'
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
        '-ExpectedStageWorkPackage', 'WP-1232-OSG-CONVERSION-PHASE-TIMING-DIAGNOSTIC',
        '-RunnerWorkPackage', 'WP-1232',
        '-ResultWorkPackagePrefix', 'WP-1232')) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1232 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN schema=1 sample=(?<sample>\d+) ' +
    'path_fnv1a64=(?<path>[0-9a-f]{16}) .*? osg_convert_us=(?<osg>\d+) .*? ' +
    'image_us=(?<image>\d+) osg_graph_us=(?<graph>\d+) loader_us=(?<loader>\d+) ' +
    'property_us=(?<property>\d+) geometry_us=(?<geometry>\d+) controller_us=(?<controller>\d+) ' +
    'particle_us=(?<particle>\d+) extra_us=(?<extra>\d+) effect_us=(?<effect>\d+) ' +
    'finalize_us=(?<finalize>\d+) nodes=(?<nodes>\d+) geometries=(?<geometries>\d+) properties=(?<properties>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$rows = @($matches | ForEach-Object {
    [long]$propertyUs = $_.Groups['property'].Value
    [long]$imageUs = $_.Groups['image'].Value
    [long]$propertyNonImageUs = if ($propertyUs -gt $imageUs) { $propertyUs - $imageUs } else { 0 }
    [long]$accountedUs = $propertyNonImageUs + [long]$_.Groups['geometry'].Value `
        + [long]$_.Groups['controller'].Value + [long]$_.Groups['particle'].Value `
        + [long]$_.Groups['extra'].Value + [long]$_.Groups['effect'].Value `
        + [long]$_.Groups['finalize'].Value
    [long]$graphUs = $_.Groups['graph'].Value
    [pscustomobject]@{
        sample = [int]$_.Groups['sample'].Value
        path = $_.Groups['path'].Value
        osg_us = [long]$_.Groups['osg'].Value
        image_us = $imageUs
        graph_us = $graphUs
        loader_us = [long]$_.Groups['loader'].Value
        property_us = $propertyUs
        property_non_image_us = $propertyNonImageUs
        geometry_us = [long]$_.Groups['geometry'].Value
        controller_us = [long]$_.Groups['controller'].Value
        particle_us = [long]$_.Groups['particle'].Value
        extra_us = [long]$_.Groups['extra'].Value
        effect_us = [long]$_.Groups['effect'].Value
        finalize_us = [long]$_.Groups['finalize'].Value
        accounted_graph_us = $accountedUs
        residual_graph_us = if ($graphUs -gt $accountedUs) { $graphUs - $accountedUs } else { 0 }
        nodes = [int]$_.Groups['nodes'].Value
        geometries = [int]$_.Groups['geometries'].Value
        properties = [int]$_.Groups['properties'].Value
    }
})
$samples = @($rows | ForEach-Object sample | Sort-Object -Unique)
$longboat = @($rows | Where-Object path -eq $expectedLongboatHash)
$sumFields = @('osg_us','image_us','graph_us','loader_us','property_us','property_non_image_us','geometry_us',
    'controller_us','particle_us','extra_us','effect_us','finalize_us','accounted_graph_us','residual_graph_us',
    'nodes','geometries','properties')
$sums = [ordered]@{}
foreach ($name in $sumFields) {
    [long]$sum = 0
    foreach ($row in $rows) { $sum += [long]$row.$name }
    $sums["${name}_sum"] = $sum
}
$categories = @(
    [pscustomobject]@{ name='property_non_image'; us=[long]$sums.property_non_image_us_sum },
    [pscustomobject]@{ name='geometry'; us=[long]$sums.geometry_us_sum },
    [pscustomobject]@{ name='controller'; us=[long]$sums.controller_us_sum },
    [pscustomobject]@{ name='particle'; us=[long]$sums.particle_us_sum },
    [pscustomobject]@{ name='extra'; us=[long]$sums.extra_us_sum },
    [pscustomobject]@{ name='effect'; us=[long]$sums.effect_us_sum },
    [pscustomobject]@{ name='finalize'; us=[long]$sums.finalize_us_sum },
    [pscustomobject]@{ name='residual'; us=[long]$sums.residual_graph_us_sum }
)
$dominant = @($categories | Sort-Object us -Descending | Select-Object -First 1)
$accountingGate = $rows.Count -gt 0 -and @($rows | Where-Object {
    $_.property_us -lt $_.image_us -or $_.loader_us -gt $_.osg_us `
        -or $_.accounted_graph_us -gt $_.graph_us
}).Count -eq 0
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed -and [int]$result.fatal_lines -eq 0 `
    -and [bool]$result.direct_save_read_observed -and [bool]$result.compact_water_grid_observed `
    -and [bool]$result.stereo_fixed_ui_gate_passed -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [bool]$result.memory_floor_passed
$timingGate = $matches.Count -eq 42 -and $samples.Count -eq 42 -and $longboat.Count -eq 1 `
    -and $dominant.Count -eq 1 -and $accountingGate -and [long]$sums.nodes_sum -gt 0 `
    -and [long]$sums.geometries_sum -gt 0 -and [long]$sums.properties_sum -gt 0
$candidateGate = $correctnessGate -and $timingGate
$fields = [ordered]@{
    work_package = 'WP-1232-OSG-CONVERSION-PHASE-TIMING-RPCS3'
    osg_conversion_phase_markers = $matches.Count
    distinct_osg_conversion_samples = $samples.Count
    expected_longboat_path_fnv1a64 = $expectedLongboatHash
    longboat_observed = $longboat.Count -eq 1
    longboat_sample = if ($longboat.Count -eq 1) { $longboat[0].sample } else { $null }
    dominant_graph_phase = if ($dominant.Count -eq 1) { $dominant[0].name } else { $null }
    dominant_graph_phase_us = if ($dominant.Count -eq 1) { $dominant[0].us } else { $null }
    phase_accounting_passed = $accountingGate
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
Write-Output (('WP1232_OSG_PHASES samples={0} nodes={1} geometry={2} properties={3} graph_us={4} ' +
    'dominant={5}:{6}us residual={7}us correctness={8} accounting={9} passed={10}') -f
    $matches.Count,$sums.nodes_sum,$sums.geometries_sum,$sums.properties_sum,$sums.graph_us_sum,
    $fields.dominant_graph_phase,$fields.dominant_graph_phase_us,$sums.residual_graph_us_sum,
    $correctnessGate,$accountingGate,$candidateGate)
if (-not $candidateGate) { exit 1 }
