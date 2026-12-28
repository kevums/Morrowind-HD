[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1290-vbo-internal-profile-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [string] $ControlEvidenceDirectory = (Join-Path $PSScriptRoot '..\reports\runtime\wp1275-dds-header-shared-phase-rpcs3-0001'),
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [switch] $AnalyzeExisting,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$ControlEvidenceDirectory = [IO.Path]::GetFullPath($ControlEvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-osg-setter-subphase-profile-rpcs3-wp1289.ps1'
$expectedEboot = '5eb1b6aa01c2ac2d50cf1cbd185799ee18b3652b26843c311eb85be95de4320a'
$expectedStageWorkPackage = 'WP-1290-VBO-INTERNAL-PROFILE'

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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1290 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
if ($result.eboot_sha256 -ne $expectedEboot) { throw 'WP1290 evidence image identity drifted' }
if ($AnalyzeExisting) {
    if ($result.work_package -ne 'WP-1290-VBO-INTERNAL-PROFILE-RPCS3' `
            -or -not $result.PSObject.Properties['inherited_wp1289_runner_exit_code']) {
        throw 'WP1290 analysis requires a completed WP1290 capture with its inherited runner status'
    }
    $baseExitCode = [int]$result.inherited_wp1289_runner_exit_code
    # Re-analysis must preserve the original acceptance/rejection record.
    $resultPath = Join-Path $EvidenceDirectory 'wp1290-analysis.json'
    if (Test-Path -LiteralPath $resultPath) { throw 'WP1290 analysis output already exists' }
}
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1290_VBO_INTERNAL_PROFILE schema=1 parent_vbo_count=(?<parentVboCount>\d+) parent_vbo_us=(?<parentVboUs>\d+) calls=(?<calls>\d+) outer_us=(?<outerUs>\d+) outer_probes=(?<outerProbes>\d+) outer_probe_us=(?<outerProbeUs>\d+) internal_phases=(?<internalPhases>\d+) internal_phase_us=(?<internalPhaseUs>\d+) internal_probes=(?<internalProbes>\d+) internal_probe_us=(?<internalProbeUs>\d+) guard_count=(?<guardCount>\d+) guard_us=(?<guardUs>\d+) collection_count=(?<collectionCount>\d+) collection_us=(?<collectionUs>\d+) scan_count=(?<scanCount>\d+) scan_us=(?<scanUs>\d+) construction_count=(?<constructionCount>\d+) construction_us=(?<constructionUs>\d+) attachment_count=(?<attachmentCount>\d+) attachment_us=(?<attachmentUs>\d+) instrumentation_us=(?<instrumentationUs>\d+) semantic_us=(?<semanticUs>\d+) adjusted_phase_us=(?<adjustedPhaseUs>\d+) signed_unattributed_us=(?<signedUnattributedUs>-?\d+) unattributed_us=(?<unattributedUs>\d+)'
$names = @('parentVboCount','parentVboUs','calls','outerUs','outerProbes','outerProbeUs',
    'internalPhases','internalPhaseUs','internalProbes','internalProbeUs','guardCount','guardUs',
    'collectionCount','collectionUs','scanCount','scanUs','constructionCount','constructionUs',
    'attachmentCount','attachmentUs','instrumentationUs','semanticUs','adjustedPhaseUs',
    'signedUnattributedUs','unattributedUs')
$totals = [ordered]@{}
foreach ($name in $names) { $totals[$name] = [long]0 }
$matches = [regex]::Matches($tty,$pattern)
$accountingPassed = $matches.Count -eq 42
$negativeResidualSamples = [long]0
$negativeResidualUs = [long]0
foreach ($match in $matches) {
    foreach ($name in $names) { $totals[$name] += [long]$match.Groups[$name].Value }
    $parentVboCount = [long]$match.Groups['parentVboCount'].Value
    $calls = [long]$match.Groups['calls'].Value
    $outerUs = [long]$match.Groups['outerUs'].Value
    $outerProbes = [long]$match.Groups['outerProbes'].Value
    $outerProbeUs = [long]$match.Groups['outerProbeUs'].Value
    $internalPhases = [long]$match.Groups['internalPhases'].Value
    $internalPhaseUs = [long]$match.Groups['internalPhaseUs'].Value
    $internalProbes = [long]$match.Groups['internalProbes'].Value
    $internalProbeUs = [long]$match.Groups['internalProbeUs'].Value
    $guardCount = [long]$match.Groups['guardCount'].Value
    $collectionCount = [long]$match.Groups['collectionCount'].Value
    $scanCount = [long]$match.Groups['scanCount'].Value
    $constructionCount = [long]$match.Groups['constructionCount'].Value
    $attachmentCount = [long]$match.Groups['attachmentCount'].Value
    $phaseCountSum = $guardCount + $collectionCount + $scanCount + $constructionCount + $attachmentCount
    $phaseUsSum = [long]$match.Groups['guardUs'].Value + [long]$match.Groups['collectionUs'].Value `
        + [long]$match.Groups['scanUs'].Value + [long]$match.Groups['constructionUs'].Value `
        + [long]$match.Groups['attachmentUs'].Value
    $instrumentationUs = [long]$match.Groups['instrumentationUs'].Value
    $semanticUs = [long]$match.Groups['semanticUs'].Value
    $adjustedPhaseUs = [long]$match.Groups['adjustedPhaseUs'].Value
    $signedUnattributedUs = [long]$match.Groups['signedUnattributedUs'].Value
    $unattributedUs = [long]$match.Groups['unattributedUs'].Value
    $outerClockAdjustedUs = [math]::Max(0,$outerUs - $outerProbeUs)
    if ($signedUnattributedUs -lt 0) {
        ++$negativeResidualSamples
        $negativeResidualUs += -$signedUnattributedUs
    }
    if ($parentVboCount -ne $calls `
            -or $outerProbes -ne $calls `
            -or $guardCount -ne $calls `
            -or $collectionCount -ne $calls `
            -or $scanCount -ne $calls `
            -or $attachmentCount -ne $calls `
            -or $constructionCount -gt $calls `
            -or $internalPhases -ne $phaseCountSum `
            -or $internalPhaseUs -ne $phaseUsSum `
            -or $internalProbes -ne $internalPhases `
            -or $instrumentationUs -ne (4 * $internalProbeUs) `
            -or $semanticUs -ne [math]::Max(0,$outerClockAdjustedUs - $instrumentationUs) `
            -or $adjustedPhaseUs -ne [math]::Max(0,$internalPhaseUs - $internalProbeUs) `
            -or $signedUnattributedUs -ne ($semanticUs - $adjustedPhaseUs) `
            -or $signedUnattributedUs -lt -$internalPhases `
            -or $unattributedUs -ne [math]::Max(0,$signedUnattributedUs)) {
        $accountingPassed = $false
    }
}
$aggregateSignedResidualUs = $totals.semanticUs - $totals.adjustedPhaseUs
if ($aggregateSignedResidualUs -lt 0 `
        -or $totals.signedUnattributedUs -ne $aggregateSignedResidualUs `
        -or $totals.unattributedUs - $negativeResidualUs -ne $aggregateSignedResidualUs) {
    $accountingPassed = $false
}
function Get-Share([long] $part, [long] $whole) {
    if ($whole -le 0) { return 0.0 }
    return [math]::Round(100.0 * $part / $whole,2)
}
$corpusPassed = $matches.Count -eq 42 -and $totals.parentVboCount -eq 662 `
    -and $totals.calls -eq 662 -and $totals.outerProbes -eq 662 `
    -and $totals.internalPhases -eq 2832 -and $totals.internalProbes -eq 2832 `
    -and $totals.guardCount -eq 662 -and $totals.collectionCount -eq 662 `
    -and $totals.scanCount -eq 662 -and $totals.constructionCount -eq 184 `
    -and $totals.attachmentCount -eq 662 `
    -and [long]$result.osg_setter_subphase_profile_totals.vboCount -eq 662 `
    -and [long]$result.osg_array_setter_profile_totals.setters -eq 662 `
    -and [long]$result.osg_array_profile_totals.arrays -eq 662 `
    -and [long]$result.osg_array_profile_totals.bytes -eq 529584
$runtimePassed = [bool]$result.osg_setter_subphase_profile_runtime_passed `
    -and [bool]$result.osg_setter_subphase_profile_accounting_passed `
    -and [bool]$result.osg_setter_subphase_profile_corpus_passed
$phaseTimes = [ordered]@{
    guard = [long]$totals.guardUs
    collection = [long]$totals.collectionUs
    scan = [long]$totals.scanUs
    construction = [long]$totals.constructionUs
    attachment = [long]$totals.attachmentUs
}
$dominantPhase = ($phaseTimes.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 1).Key
$outerClockAdjustedTotal = [math]::Max(0,$totals.outerUs - $totals.outerProbeUs)
$instrumentationShare = Get-Share $totals.instrumentationUs $outerClockAdjustedTotal
$semanticShare = Get-Share $totals.semanticUs $outerClockAdjustedTotal
$phaseCoverage = Get-Share $totals.adjustedPhaseUs $totals.semanticUs
$unattributedShare = Get-Share $totals.unattributedUs $totals.semanticUs
$correctnessGate = $baseExitCode -eq 0 -and $accountingPassed -and $corpusPassed -and $runtimePassed
$fields = [ordered]@{
    work_package = 'WP-1290-VBO-INTERNAL-PROFILE-RPCS3'
    vbo_internal_profile_markers = $matches.Count
    vbo_internal_profile_totals = $totals
    vbo_internal_profile_dominant_raw_phase = $dominantPhase
    vbo_internal_profile_outer_clock_adjusted_us = $outerClockAdjustedTotal
    vbo_internal_profile_instrumentation_share_percent = $instrumentationShare
    vbo_internal_profile_semantic_share_percent = $semanticShare
    vbo_internal_profile_phase_coverage_percent = $phaseCoverage
    vbo_internal_profile_unattributed_share_percent = $unattributedShare
    vbo_internal_profile_signed_unattributed_us = $aggregateSignedResidualUs
    vbo_internal_profile_quantization_negative_samples = $negativeResidualSamples
    vbo_internal_profile_quantization_negative_us = $negativeResidualUs
    vbo_internal_profile_accounting_passed = $accountingPassed
    vbo_internal_profile_corpus_passed = $corpusPassed
    vbo_internal_profile_runtime_passed = $runtimePassed
    vbo_internal_profile_diagnostic = $true
    production_policy_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_wp1289_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $correctnessGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 12)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1290_VBO_INTERNAL_PROFILE markers={0} calls={1} phases={2} probes={3} ' +
    'outer_us={4} semantic_us={5} adjusted_phase_us={6} signed_unattributed_us={7} dominant={8} passed={9}') -f
    $matches.Count,$totals.calls,$totals.internalPhases,$totals.internalProbes,$totals.outerUs,
    $totals.semanticUs,$totals.adjustedPhaseUs,$aggregateSignedResidualUs,$dominantPhase,$correctnessGate)
if (-not $correctnessGate) { exit 1 }
