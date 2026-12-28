[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1278-current-osg-graph-phase-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [string] $ControlEvidenceDirectory = (Join-Path $PSScriptRoot '..\reports\runtime\wp1275-dds-header-shared-phase-rpcs3-0001'),
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 = '265bc9bc10f3dcbb00c3af893ca4492386f77fb19aa50a8e1fb909f7a98f162f',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $ExpectedStageWorkPackage = 'WP-1278-CURRENT-OSG-GRAPH-PHASE',
    [switch] $AnalyzeExisting,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$ControlEvidenceDirectory = [IO.Path]::GetFullPath($ControlEvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-direct-sysfs-shared-read-rpcs3-wp1277.ps1'

$baseExitCode = 0
if (-not $AnalyzeExisting) {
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
            '-ControlEvidenceDirectory', $ControlEvidenceDirectory,
            '-TimeoutSeconds', [string]$TimeoutSeconds,
            '-PostSessionGraceSeconds', [string]$PostSessionGraceSeconds,
            '-PpuDecoder', $PpuDecoder,
            '-MaxLlvmCompileThreads', [string]$MaxLlvmCompileThreads,
            '-PadProfile', $PadProfile,
            '-ExpectedEbootSha256', $ExpectedEbootSha256,
            '-ExpectedStageWorkPackage', $ExpectedStageWorkPackage,
            '-RunnerWorkPackage', 'WP-1278',
            '-OutputWorkPackage', 'WP-1278-INHERITED-DIRECT-SYSFS-SHARED-READ-RPCS3')) {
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
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
foreach ($required in @($resultPath,$ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1278 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1278_CURRENT_OSG_GRAPH_PHASE schema=1 nodes=(?<nodes>\d+) geometries=(?<geometries>\d+) properties=(?<properties>\d+) loader_us=(?<loader>\d+) image_us=(?<image>\d+) graph_us=(?<graph>\d+) property_us=(?<property>\d+) property_graph_us=(?<propertyGraph>\d+) geometry_us=(?<geometry>\d+) accounted_us=(?<accounted>\d+) residual_us=(?<residual>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$totals = [ordered]@{
    nodes = [long]0
    geometries = [long]0
    properties = [long]0
    loader = [long]0
    image = [long]0
    graph = [long]0
    property = [long]0
    propertyGraph = [long]0
    geometry = [long]0
    accounted = [long]0
    residual = [long]0
}
$accountingPassed = $matches.Count -eq 42
foreach ($match in $matches) {
    foreach ($name in @($totals.Keys)) {
        $totals[$name] += [long]$match.Groups[$name].Value
    }
    $loader = [long]$match.Groups['loader'].Value
    $image = [long]$match.Groups['image'].Value
    $graph = [long]$match.Groups['graph'].Value
    $property = [long]$match.Groups['property'].Value
    $propertyGraph = [long]$match.Groups['propertyGraph'].Value
    $geometry = [long]$match.Groups['geometry'].Value
    $accounted = [long]$match.Groups['accounted'].Value
    $residual = [long]$match.Groups['residual'].Value
    $expectedGraph = [math]::Max(0,$loader - $image)
    $expectedPropertyGraph = [math]::Max(0,$property - $image)
    $expectedAccounted = $geometry + $expectedPropertyGraph
    $expectedResidual = [math]::Max(0,$expectedGraph - $expectedAccounted)
    if ($graph -ne $expectedGraph -or $propertyGraph -ne $expectedPropertyGraph `
            -or $accounted -ne $expectedAccounted -or $residual -ne $expectedResidual) {
        $accountingPassed = $false
    }
}
function Get-Share([long] $part, [long] $whole) {
    if ($whole -le 0) { return 0.0 }
    return [math]::Round(100.0 * $part / $whole,2)
}
$geometryShare = Get-Share $totals.geometry $totals.graph
$propertyGraphShare = Get-Share $totals.propertyGraph $totals.graph
$residualShare = Get-Share $totals.residual $totals.graph
$imageShare = Get-Share $totals.image $totals.loader
$phaseValues = [ordered]@{
    geometry = [long]$totals.geometry
    property_graph = [long]$totals.propertyGraph
    residual_graph = [long]$totals.residual
}
$dominantPhase = ($phaseValues.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 1).Key
$shapePassed = $matches.Count -eq 42 -and $totals.nodes -gt 0 -and $totals.geometries -gt 0 `
    -and $totals.properties -gt 0 -and $totals.loader -gt 0 -and $totals.graph -gt 0
$runtimePassed = [bool]$result.direct_sysfs_shared_read_runtime_passed `
    -and [bool]$result.direct_sysfs_shared_read_shape_passed `
    -and [bool]$result.direct_sysfs_shared_read_inherited_accounting_passed `
    -and [bool]$result.direct_sysfs_shared_read_policy_passed
$correctnessGate = $baseExitCode -eq 0 -and $shapePassed -and $accountingPassed -and $runtimePassed
$fields = [ordered]@{
    work_package = 'WP-1278-CURRENT-OSG-GRAPH-PHASE-RPCS3'
    current_osg_graph_phase_markers = $matches.Count
    current_osg_graph_phase_nodes = $totals.nodes
    current_osg_graph_phase_geometries = $totals.geometries
    current_osg_graph_phase_properties = $totals.properties
    current_osg_graph_phase_loader_us = $totals.loader
    current_osg_graph_phase_image_us = $totals.image
    current_osg_graph_phase_graph_us = $totals.graph
    current_osg_graph_phase_property_us = $totals.property
    current_osg_graph_phase_property_graph_us = $totals.propertyGraph
    current_osg_graph_phase_geometry_us = $totals.geometry
    current_osg_graph_phase_accounted_us = $totals.accounted
    current_osg_graph_phase_residual_us = $totals.residual
    current_osg_graph_phase_geometry_share_percent = $geometryShare
    current_osg_graph_phase_property_graph_share_percent = $propertyGraphShare
    current_osg_graph_phase_residual_share_percent = $residualShare
    current_osg_graph_phase_image_share_of_loader_percent = $imageShare
    current_osg_graph_phase_dominant_phase = $dominantPhase
    current_osg_graph_phase_shape_passed = $shapePassed
    current_osg_graph_phase_accounting_passed = $accountingPassed
    current_osg_graph_phase_runtime_passed = $runtimePassed
    current_osg_graph_phase_diagnostic = $true
    production_policy_changed = $false
    archive_request_shape_changed = $false
    dds_decoder_read_schedule_changed = $false
    dds_decoder_output_contract_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_wp1277_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $correctnessGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1278_CURRENT_OSG_GRAPH_PHASE markers={0} nodes={1} geometries={2} properties={3} ' +
    'graph_us={4} geometry_us={5} property_graph_us={6} residual_us={7} dominant={8} passed={9}') -f
    $matches.Count,$totals.nodes,$totals.geometries,$totals.properties,$totals.graph,$totals.geometry,
    $totals.propertyGraph,$totals.residual,$dominantPhase,$correctnessGate)
if (-not $correctnessGate) { exit 1 }
