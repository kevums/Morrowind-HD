[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1283-osg-array-setter-profile-rpcs3-v1'),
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
    [string] $ExpectedEbootSha256 = '3832c75eaf97614ee86314898a79f267c67e32a16374afda11d63fd502f15e96',
    [ValidatePattern('^WP-[A-Z0-9-]+$')]
    [string] $ExpectedStageWorkPackage = 'WP-1283-OSG-ARRAY-SETTER-PROFILE',
    [switch] $AnalyzeExisting,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$ControlEvidenceDirectory = [IO.Path]::GetFullPath($ControlEvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-current-nigeometry-residual-profile-rpcs3-wp1282.ps1'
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1283 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1283_OSG_ARRAY_SETTER_PROFILE schema=1 setters=(?<setters>\d+) setter_us=(?<setterUs>\d+) vertex_count=(?<vertexCount>\d+) vertex_us=(?<vertexUs>\d+) normal_count=(?<normalCount>\d+) normal_us=(?<normalUs>\d+) color_count=(?<colorCount>\d+) color_us=(?<colorUs>\d+) uv_count=(?<uvCount>\d+) uv_us=(?<uvUs>\d+) array_section_us=(?<arraySection>\d+) array_constructor_us=(?<arrayConstructor>\d+) array_overhead_us=(?<arrayOverhead>\d+) control_us=(?<controlUs>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$names = @('setters','setterUs','vertexCount','vertexUs','normalCount','normalUs','colorCount','colorUs',
    'uvCount','uvUs','arraySection','arrayConstructor','arrayOverhead','controlUs')
$totals = [ordered]@{}
foreach ($name in $names) { $totals[$name] = [long]0 }
$accountingPassed = $matches.Count -eq 42
foreach ($match in $matches) {
    foreach ($name in $names) { $totals[$name] += [long]$match.Groups[$name].Value }
    $setters = [long]$match.Groups['setters'].Value
    $setterUs = [long]$match.Groups['setterUs'].Value
    $arraySection = [long]$match.Groups['arraySection'].Value
    $arrayConstructor = [long]$match.Groups['arrayConstructor'].Value
    $arrayOverhead = [long]$match.Groups['arrayOverhead'].Value
    $controlUs = [long]$match.Groups['controlUs'].Value
    if ($setters -ne ([long]$match.Groups['vertexCount'].Value + [long]$match.Groups['normalCount'].Value `
                + [long]$match.Groups['colorCount'].Value + [long]$match.Groups['uvCount'].Value) `
            -or $setterUs -ne ([long]$match.Groups['vertexUs'].Value + [long]$match.Groups['normalUs'].Value `
                + [long]$match.Groups['colorUs'].Value + [long]$match.Groups['uvUs'].Value) `
            -or $arrayOverhead -ne [math]::Max(0,$arraySection - $arrayConstructor) `
            -or $setterUs -gt $arrayOverhead `
            -or $controlUs -ne [math]::Max(0,$arrayOverhead - $setterUs)) {
        $accountingPassed = $false
    }
}
function Get-Share([long] $part, [long] $whole) {
    if ($whole -le 0) { return 0.0 }
    return [math]::Round(100.0 * $part / $whole,2)
}
$corpusPassed = $matches.Count -eq 42 -and $totals.setters -eq 662 `
    -and $totals.vertexCount -eq 184 -and $totals.normalCount -eq 184 `
    -and $totals.colorCount -eq 110 -and $totals.uvCount -eq 184 `
    -and [long]$result.osg_array_profile_totals.arrays -eq 662 `
    -and [long]$result.osg_array_profile_totals.bytes -eq 529584
$runtimePassed = [bool]$result.current_nigeometry_residual_profile_runtime_passed `
    -and [bool]$result.current_nigeometry_residual_profile_accounting_passed `
    -and [bool]$result.current_nigeometry_residual_profile_corpus_passed
$semanticTimes = [ordered]@{
    vertex = [long]$totals.vertexUs
    normal = [long]$totals.normalUs
    color = [long]$totals.colorUs
    uv = [long]$totals.uvUs
}
$dominantSetter = ($semanticTimes.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 1).Key
$setterShare = Get-Share $totals.setterUs $totals.arrayOverhead
$controlShare = Get-Share $totals.controlUs $totals.arrayOverhead
$correctnessGate = $baseExitCode -eq 0 -and $accountingPassed -and $corpusPassed -and $runtimePassed
$fields = [ordered]@{
    work_package = 'WP-1283-OSG-ARRAY-SETTER-PROFILE-RPCS3'
    osg_array_setter_profile_markers = $matches.Count
    osg_array_setter_profile_totals = $totals
    osg_array_setter_profile_dominant_setter = $dominantSetter
    osg_array_setter_profile_setter_share_of_overhead_percent = $setterShare
    osg_array_setter_profile_control_share_of_overhead_percent = $controlShare
    osg_array_setter_profile_accounting_passed = $accountingPassed
    osg_array_setter_profile_corpus_passed = $corpusPassed
    osg_array_setter_profile_runtime_passed = $runtimePassed
    osg_array_setter_profile_diagnostic = $true
    production_policy_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_wp1282_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $correctnessGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 12)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1283_OSG_ARRAY_SETTER_PROFILE markers={0} setters={1} setter_us={2} vertex={3}/{4} ' +
    'normal={5}/{6} color={7}/{8} uv={9}/{10} overhead_us={11} control_us={12} dominant={13} passed={14}') -f
    $matches.Count,$totals.setters,$totals.setterUs,$totals.vertexCount,$totals.vertexUs,
    $totals.normalCount,$totals.normalUs,$totals.colorCount,$totals.colorUs,$totals.uvCount,$totals.uvUs,
    $totals.arrayOverhead,$totals.controlUs,$dominantSetter,$correctnessGate)
if (-not $correctnessGate) { exit 1 }
