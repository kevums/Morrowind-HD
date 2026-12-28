[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1289-osg-setter-subphase-profile-rpcs3-v1'),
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
    [string] $ExpectedEbootSha256 = '2bad2d702f828f748ff66d6d522c6855c04a11201a6b33a4b30edaa523147b62',
    [ValidatePattern('^WP-[A-Z0-9-]+$')]
    [string] $ExpectedStageWorkPackage = 'WP-1289-OSG-SETTER-SUBPHASE-PROFILE',
    [switch] $AnalyzeExisting,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$ControlEvidenceDirectory = [IO.Path]::GetFullPath($ControlEvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-osg-setter-clock-control-rpcs3-wp1288.ps1'
$expectedEboot = $ExpectedEbootSha256
$expectedStageWorkPackage = $ExpectedStageWorkPackage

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
            '-ExpectedEbootSha256', $expectedEboot,
            '-ExpectedStageWorkPackage', $expectedStageWorkPackage)) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1289 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1289_OSG_SETTER_SUBPHASE_PROFILE schema=1 setters=(?<setters>\d+) setter_us=(?<setterUs>\d+) outer_probe_us=(?<outerProbeUs>\d+) internal_phases=(?<internalPhases>\d+) internal_phase_us=(?<internalPhaseUs>\d+) internal_probes=(?<internalProbes>\d+) internal_probe_us=(?<internalProbeUs>\d+) binding_count=(?<bindingCount>\d+) binding_us=(?<bindingUs>\d+) growth_count=(?<growthCount>\d+) growth_us=(?<growthUs>\d+) dirty_gl_count=(?<dirtyGlCount>\d+) dirty_gl_us=(?<dirtyGlUs>\d+) dirty_bound_count=(?<dirtyBoundCount>\d+) dirty_bound_us=(?<dirtyBoundUs>\d+) dispatcher_count=(?<dispatcherCount>\d+) dispatcher_us=(?<dispatcherUs>\d+) vbo_count=(?<vboCount>\d+) vbo_us=(?<vboUs>\d+) instrumentation_us=(?<instrumentationUs>\d+) semantic_us=(?<semanticUs>\d+) adjusted_phase_us=(?<adjustedPhaseUs>\d+) unattributed_us=(?<unattributedUs>\d+)'
$names = @('setters','setterUs','outerProbeUs','internalPhases','internalPhaseUs','internalProbes','internalProbeUs',
    'bindingCount','bindingUs','growthCount','growthUs','dirtyGlCount','dirtyGlUs','dirtyBoundCount','dirtyBoundUs',
    'dispatcherCount','dispatcherUs','vboCount','vboUs','instrumentationUs','semanticUs','adjustedPhaseUs','unattributedUs')
$totals = [ordered]@{}
foreach ($name in $names) { $totals[$name] = [long]0 }
$matches = [regex]::Matches($tty,$pattern)
$accountingPassed = $matches.Count -eq 42
$negativeResidualSamples = [long]0
$negativeResidualUs = [long]0
foreach ($match in $matches) {
    foreach ($name in $names) { $totals[$name] += [long]$match.Groups[$name].Value }
    $setters = [long]$match.Groups['setters'].Value
    $setterUs = [long]$match.Groups['setterUs'].Value
    $outerProbeUs = [long]$match.Groups['outerProbeUs'].Value
    $internalPhases = [long]$match.Groups['internalPhases'].Value
    $internalPhaseUs = [long]$match.Groups['internalPhaseUs'].Value
    $internalProbes = [long]$match.Groups['internalProbes'].Value
    $internalProbeUs = [long]$match.Groups['internalProbeUs'].Value
    $phaseCountSum = [long]$match.Groups['bindingCount'].Value + [long]$match.Groups['growthCount'].Value `
        + [long]$match.Groups['dirtyGlCount'].Value + [long]$match.Groups['dirtyBoundCount'].Value `
        + [long]$match.Groups['dispatcherCount'].Value + [long]$match.Groups['vboCount'].Value
    $phaseUsSum = [long]$match.Groups['bindingUs'].Value + [long]$match.Groups['growthUs'].Value `
        + [long]$match.Groups['dirtyGlUs'].Value + [long]$match.Groups['dirtyBoundUs'].Value `
        + [long]$match.Groups['dispatcherUs'].Value + [long]$match.Groups['vboUs'].Value
    $instrumentationUs = [long]$match.Groups['instrumentationUs'].Value
    $semanticUs = [long]$match.Groups['semanticUs'].Value
    $adjustedPhaseUs = [long]$match.Groups['adjustedPhaseUs'].Value
    $unattributedUs = [long]$match.Groups['unattributedUs'].Value
    $outerClockAdjustedUs = [math]::Max(0,$setterUs - $outerProbeUs)
    $signedResidualUs = $semanticUs - $adjustedPhaseUs
    if ($signedResidualUs -lt 0) {
        ++$negativeResidualSamples
        $negativeResidualUs += -$signedResidualUs
    }
    if ($internalPhases -ne $phaseCountSum `
            -or $internalPhaseUs -ne $phaseUsSum `
            -or $internalProbes -ne $internalPhases `
            -or $instrumentationUs -ne (4 * $internalProbeUs) `
            -or $semanticUs -ne [math]::Max(0,$outerClockAdjustedUs - $instrumentationUs) `
            -or $adjustedPhaseUs -ne [math]::Max(0,$internalPhaseUs - $internalProbeUs) `
            -or $signedResidualUs -lt -$internalPhases `
            -or $unattributedUs -ne [math]::Max(0,$signedResidualUs)) {
        $accountingPassed = $false
    }
}
$aggregateSignedResidualUs = $totals.semanticUs - $totals.adjustedPhaseUs
if ($aggregateSignedResidualUs -lt 0 `
        -or $totals.unattributedUs - $negativeResidualUs -ne $aggregateSignedResidualUs) {
    $accountingPassed = $false
}
function Get-Share([long] $part, [long] $whole) {
    if ($whole -le 0) { return 0.0 }
    return [math]::Round(100.0 * $part / $whole,2)
}
$corpusPassed = $matches.Count -eq 42 -and $totals.setters -eq 662 `
    -and $totals.internalPhases -eq 3016 -and $totals.internalProbes -eq 3016 `
    -and $totals.bindingCount -eq 662 -and $totals.growthCount -eq 184 `
    -and $totals.dirtyGlCount -eq 662 -and $totals.dirtyBoundCount -eq 184 `
    -and $totals.dispatcherCount -eq 662 -and $totals.vboCount -eq 662 `
    -and [long]$result.osg_array_setter_profile_totals.setters -eq 662 `
    -and [long]$result.osg_array_profile_totals.arrays -eq 662 `
    -and [long]$result.osg_array_profile_totals.bytes -eq 529584
$runtimePassed = [bool]$result.osg_setter_clock_control_runtime_passed `
    -and [bool]$result.osg_setter_clock_control_accounting_passed `
    -and [bool]$result.osg_setter_clock_control_corpus_passed
$phaseTimes = [ordered]@{
    binding = [long]$totals.bindingUs
    growth = [long]$totals.growthUs
    dirty_gl = [long]$totals.dirtyGlUs
    dirty_bound = [long]$totals.dirtyBoundUs
    dispatcher = [long]$totals.dispatcherUs
    vbo = [long]$totals.vboUs
}
$dominantPhase = ($phaseTimes.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 1).Key
$outerClockAdjustedTotal = [math]::Max(0,$totals.setterUs - $totals.outerProbeUs)
$instrumentationShare = Get-Share $totals.instrumentationUs $outerClockAdjustedTotal
$semanticShare = Get-Share $totals.semanticUs $outerClockAdjustedTotal
$phaseCoverage = Get-Share $totals.adjustedPhaseUs $totals.semanticUs
$unattributedShare = Get-Share $totals.unattributedUs $totals.semanticUs
$correctnessGate = $baseExitCode -eq 0 -and $accountingPassed -and $corpusPassed -and $runtimePassed
$fields = [ordered]@{
    work_package = 'WP-1289-OSG-SETTER-SUBPHASE-PROFILE-RPCS3'
    osg_setter_subphase_profile_markers = $matches.Count
    osg_setter_subphase_profile_totals = $totals
    osg_setter_subphase_profile_dominant_raw_phase = $dominantPhase
    osg_setter_subphase_profile_outer_clock_adjusted_us = $outerClockAdjustedTotal
    osg_setter_subphase_profile_instrumentation_share_percent = $instrumentationShare
    osg_setter_subphase_profile_semantic_share_percent = $semanticShare
    osg_setter_subphase_profile_phase_coverage_percent = $phaseCoverage
    osg_setter_subphase_profile_unattributed_share_percent = $unattributedShare
    osg_setter_subphase_profile_signed_unattributed_us = $aggregateSignedResidualUs
    osg_setter_subphase_profile_quantization_negative_samples = $negativeResidualSamples
    osg_setter_subphase_profile_quantization_negative_us = $negativeResidualUs
    osg_setter_subphase_profile_accounting_passed = $accountingPassed
    osg_setter_subphase_profile_corpus_passed = $corpusPassed
    osg_setter_subphase_profile_runtime_passed = $runtimePassed
    osg_setter_subphase_profile_diagnostic = $true
    production_policy_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_wp1288_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $correctnessGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 12)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1289_OSG_SETTER_SUBPHASE_PROFILE markers={0} setters={1} phases={2} probes={3} ' +
    'setter_us={4} semantic_us={5} adjusted_phase_us={6} unattributed_us={7} dominant={8} passed={9}') -f
    $matches.Count,$totals.setters,$totals.internalPhases,$totals.internalProbes,$totals.setterUs,
    $totals.semanticUs,$totals.adjustedPhaseUs,$totals.unattributedUs,$dominantPhase,$correctnessGate)
if (-not $correctnessGate) { exit 1 }
