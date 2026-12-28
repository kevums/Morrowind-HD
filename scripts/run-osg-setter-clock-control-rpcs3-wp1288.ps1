[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1288-osg-setter-clock-control-rpcs3-v1'),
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
    [string] $ExpectedEbootSha256 = '423d77d594be2dd2a3f734e57ca4db9508eb576f4bf3c9db9fb4dd6fe4faadcb',
    [ValidatePattern('^WP-[A-Z0-9-]+$')]
    [string] $ExpectedStageWorkPackage = 'WP-1288-OSG-SETTER-CLOCK-CONTROL',
    [switch] $AnalyzeExisting,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$ControlEvidenceDirectory = [IO.Path]::GetFullPath($ControlEvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-osg-array-setter-profile-rpcs3-wp1283.ps1'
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
            '-ExpectedStageWorkPackage', $ExpectedStageWorkPackage)) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1288 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1288_OSG_SETTER_CLOCK_CONTROL schema=1 probes=(?<probes>\d+) probe_us=(?<probeUs>\d+) setters=(?<setters>\d+) setter_us=(?<setterUs>\d+) net_setter_us=(?<netSetterUs>\d+) array_overhead_us=(?<arrayOverheadUs>\d+) outer_control_us=(?<outerControlUs>\d+) residual_control_us=(?<residualControlUs>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$names = @('probes','probeUs','setters','setterUs','netSetterUs','arrayOverheadUs','outerControlUs','residualControlUs')
$totals = [ordered]@{}
foreach ($name in $names) { $totals[$name] = [long]0 }
$accountingPassed = $matches.Count -eq 42
foreach ($match in $matches) {
    foreach ($name in $names) { $totals[$name] += [long]$match.Groups[$name].Value }
    $probes = [long]$match.Groups['probes'].Value
    $probeUs = [long]$match.Groups['probeUs'].Value
    $setters = [long]$match.Groups['setters'].Value
    $setterUs = [long]$match.Groups['setterUs'].Value
    $netSetterUs = [long]$match.Groups['netSetterUs'].Value
    $arrayOverheadUs = [long]$match.Groups['arrayOverheadUs'].Value
    $outerControlUs = [long]$match.Groups['outerControlUs'].Value
    $residualControlUs = [long]$match.Groups['residualControlUs'].Value
    if ($probes -ne $setters `
            -or $netSetterUs -ne [math]::Max(0,$setterUs - $probeUs) `
            -or $outerControlUs -ne [math]::Max(0,$arrayOverheadUs - $setterUs) `
            -or $residualControlUs -ne [math]::Max(0,$outerControlUs - $probeUs)) {
        $accountingPassed = $false
    }
}
function Get-Share([long] $part, [long] $whole) {
    if ($whole -le 0) { return 0.0 }
    return [math]::Round(100.0 * $part / $whole,2)
}
$corpusPassed = $matches.Count -eq 42 -and $totals.probes -eq 662 `
    -and $totals.setters -eq 662 `
    -and [long]$result.osg_array_setter_profile_totals.setters -eq 662 `
    -and [long]$result.osg_array_profile_totals.arrays -eq 662 `
    -and [long]$result.osg_array_profile_totals.bytes -eq 529584
$runtimePassed = [bool]$result.osg_array_setter_profile_runtime_passed `
    -and [bool]$result.osg_array_setter_profile_accounting_passed `
    -and [bool]$result.osg_array_setter_profile_corpus_passed
$probeShare = Get-Share $totals.probeUs $totals.setterUs
$netSetterShare = Get-Share $totals.netSetterUs $totals.setterUs
$correctnessGate = $baseExitCode -eq 0 -and $accountingPassed -and $corpusPassed -and $runtimePassed
$fields = [ordered]@{
    work_package = 'WP-1288-OSG-SETTER-CLOCK-CONTROL-RPCS3'
    osg_setter_clock_control_markers = $matches.Count
    osg_setter_clock_control_totals = $totals
    osg_setter_clock_control_probe_share_of_setter_percent = $probeShare
    osg_setter_clock_control_net_setter_share_percent = $netSetterShare
    osg_setter_clock_control_accounting_passed = $accountingPassed
    osg_setter_clock_control_corpus_passed = $corpusPassed
    osg_setter_clock_control_runtime_passed = $runtimePassed
    osg_setter_clock_control_diagnostic = $true
    production_policy_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_wp1283_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $correctnessGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 12)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1288_OSG_SETTER_CLOCK_CONTROL markers={0} probes={1} probe_us={2} setters={3} ' +
    'setter_us={4} net_setter_us={5} overhead_us={6} outer_control_us={7} residual_control_us={8} ' +
    'probe_share={9} passed={10}') -f
    $matches.Count,$totals.probes,$totals.probeUs,$totals.setters,$totals.setterUs,
    $totals.netSetterUs,$totals.arrayOverheadUs,$totals.outerControlUs,$totals.residualControlUs,
    $probeShare,$correctnessGate)
if (-not $correctnessGate) { exit 1 }
