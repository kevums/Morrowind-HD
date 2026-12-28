[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1270-dds-header-phase-breakdown-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [string] $ControlEvidenceDirectory = (Join-Path $PSScriptRoot '..\reports\runtime\wp1268-unbuffered-shared-bsa-reader-rpcs3-0001'),
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [string] $ExpectedEbootSha256 = '3dfb4404cf7964da61d7d5ea20cd11ea94a577263d18ad5a90757b4f6b66e747',
    [string] $ExpectedStageWorkPackage = 'WP-1270-DDS-HEADER-PHASE-BREAKDOWN',
    [string] $RunnerWorkPackage = 'WP-1270',
    [string] $OutputWorkPackage = 'WP-1270-DDS-HEADER-PHASE-BREAKDOWN-RPCS3',
    [switch] $AnalyzeExisting,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$ControlEvidenceDirectory = [IO.Path]::GetFullPath($ControlEvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-fused-dds-unbuffered-interaction-rpcs3-wp1269.ps1'
$expectedEboot = $ExpectedEbootSha256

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
            '-ExpectedStageWorkPackage', $ExpectedStageWorkPackage,
            '-RunnerWorkPackage', $RunnerWorkPackage,
            '-OutputWorkPackage', "$RunnerWorkPackage-INHERITED-FUSED-DDS-UNBUFFERED-INTERACTION-RPCS3")) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1270 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$headerPattern = 'OPENMW_PS3_WP1270_DDS_HEADER_PHASE schema=1 sample=(?<sample>\d+) request=(?<request>\d+) ' +
    'magic_us=(?<magic>\d+) surface_us=(?<surface>\d+) endian_us=(?<endian>\d+) ' +
    'image_alloc_us=(?<image_alloc>\d+) accounted_us=(?<accounted>\d+) ' +
    'residual_us=(?<residual>\d+) header_us=(?<header>\d+)'
$headerMatches = [regex]::Matches($tty,$headerPattern)
$pairs = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
$magicUs = [long]0
$surfaceUs = [long]0
$endianUs = [long]0
$imageAllocUs = [long]0
$accountedUs = [long]0
$residualUs = [long]0
$headerUs = [long]0
$accountingPassed = $headerMatches.Count -eq 42
foreach ($match in $headerMatches) {
    $sample = [int]$match.Groups['sample'].Value
    $request = [int]$match.Groups['request'].Value
    $magic = [long]$match.Groups['magic'].Value
    $surface = [long]$match.Groups['surface'].Value
    $endian = [long]$match.Groups['endian'].Value
    $imageAlloc = [long]$match.Groups['image_alloc'].Value
    $accounted = [long]$match.Groups['accounted'].Value
    $residual = [long]$match.Groups['residual'].Value
    $header = [long]$match.Groups['header'].Value
    if ($sample -lt 1 -or $sample -gt 42 -or $request -lt 1 -or -not $pairs.Add("$sample/$request") `
            -or $accounted -ne $magic + $surface + $endian + $imageAlloc `
            -or $header -ne $accounted + $residual) {
        $accountingPassed = $false
    }
    $magicUs += $magic
    $surfaceUs += $surface
    $endianUs += $endian
    $imageAllocUs += $imageAlloc
    $accountedUs += $accounted
    $residualUs += $residual
    $headerUs += $header
}
$ddsHeaderPhases = @($result.dds_read_phase_totals | Where-Object { $_.phase -eq 'header' })
$parentHeaderUs = if ($ddsHeaderPhases.Count -eq 1) { [long]$ddsHeaderPhases[0].us } else { [long]-1 }
$accountingPassed = $accountingPassed -and $headerUs -eq $parentHeaderUs

$phaseTotals = [ordered]@{
    magic = $magicUs
    surface = $surfaceUs
    endian = $endianUs
    image_alloc = $imageAllocUs
    residual = $residualUs
}
$dominant = $phaseTotals.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 1
$inheritedPassed = if ($AnalyzeExisting) {
    [bool]$result.correctness_gate_passed -and [bool]$result.fused_payload_accounting_passed `
        -and [bool]$result.unbuffered_mode_passed
} else {
    [bool]$result.passed
}
$correctnessGate = $baseExitCode -eq 0 -and $inheritedPassed -and $accountingPassed `
    -and [int]$result.fatal_lines -eq 0 -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [bool]$result.memory_floor_passed
$fields = [ordered]@{
    work_package = $OutputWorkPackage
    header_phase_markers = $headerMatches.Count
    header_phase_magic_us = $magicUs
    header_phase_surface_us = $surfaceUs
    header_phase_endian_us = $endianUs
    header_phase_image_alloc_us = $imageAllocUs
    header_phase_accounted_us = $accountedUs
    header_phase_residual_us = $residualUs
    header_phase_total_us = $headerUs
    header_phase_parent_us = $parentHeaderUs
    header_phase_dominant = [string]$dominant.Key
    header_phase_dominant_us = [long]$dominant.Value
    header_phase_accounting_passed = $accountingPassed
    diagnostic_only = $true
    production_policy_changed = $false
    archive_request_shape_changed = $false
    dds_decoder_behavior_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_wp1269_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $correctnessGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1270_DDS_HEADER markers={0} magic_us={1} surface_us={2} endian_us={3} ' +
    'image_alloc_us={4} residual_us={5} header_us={6}/{7} dominant={8} accounting={9} passed={10}') -f
    $headerMatches.Count,$magicUs,$surfaceUs,$endianUs,$imageAllocUs,$residualUs,$headerUs,
    $parentHeaderUs,$dominant.Key,$accountingPassed,$correctnessGate)
if (-not $correctnessGate) { exit 1 }
