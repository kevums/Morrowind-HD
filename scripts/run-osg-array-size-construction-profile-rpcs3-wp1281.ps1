[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1281-osg-array-size-construction-profile-rpcs3-v1'),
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
    [string] $ExpectedEbootSha256 = 'b511c86daff13062454fc88f6ab7d517e617d14cad593fcfd3d5721fda296977',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $ExpectedStageWorkPackage = 'WP-1281-OSG-ARRAY-SIZE-CONSTRUCTION-PROFILE',
    [switch] $AnalyzeExisting,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$ControlEvidenceDirectory = [IO.Path]::GetFullPath($ControlEvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-current-osg-graph-phase-rpcs3-wp1278.ps1'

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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1281 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1281_OSG_ARRAY_PROFILE schema=1 arrays=(?<arrays>\d+) bytes=(?<bytes>\d+) array_us=(?<arrayUs>\d+) small_count=(?<smallCount>\d+) small_bytes=(?<smallBytes>\d+) small_us=(?<smallUs>\d+) medium_count=(?<mediumCount>\d+) medium_bytes=(?<mediumBytes>\d+) medium_us=(?<mediumUs>\d+) large_count=(?<largeCount>\d+) large_bytes=(?<largeBytes>\d+) large_us=(?<largeUs>\d+) vertex_count=(?<vertexCount>\d+) vertex_bytes=(?<vertexBytes>\d+) vertex_us=(?<vertexUs>\d+) normal_count=(?<normalCount>\d+) normal_bytes=(?<normalBytes>\d+) normal_us=(?<normalUs>\d+) color_count=(?<colorCount>\d+) color_bytes=(?<colorBytes>\d+) color_us=(?<colorUs>\d+) uv_count=(?<uvCount>\d+) uv_bytes=(?<uvBytes>\d+) uv_us=(?<uvUs>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$names = @('arrays','bytes','arrayUs','smallCount','smallBytes','smallUs','mediumCount','mediumBytes','mediumUs',
    'largeCount','largeBytes','largeUs','vertexCount','vertexBytes','vertexUs','normalCount','normalBytes','normalUs',
    'colorCount','colorBytes','colorUs','uvCount','uvBytes','uvUs')
$totals = [ordered]@{}
foreach ($name in $names) { $totals[$name] = [long]0 }
$accountingPassed = $matches.Count -eq 42
foreach ($match in $matches) {
    foreach ($name in $names) { $totals[$name] += [long]$match.Groups[$name].Value }
    $arrays = [long]$match.Groups['arrays'].Value
    $bytes = [long]$match.Groups['bytes'].Value
    $arrayUs = [long]$match.Groups['arrayUs'].Value
    if ($arrays -ne ([long]$match.Groups['smallCount'].Value + [long]$match.Groups['mediumCount'].Value + [long]$match.Groups['largeCount'].Value) `
            -or $arrays -ne ([long]$match.Groups['vertexCount'].Value + [long]$match.Groups['normalCount'].Value + [long]$match.Groups['colorCount'].Value + [long]$match.Groups['uvCount'].Value) `
            -or $bytes -ne ([long]$match.Groups['smallBytes'].Value + [long]$match.Groups['mediumBytes'].Value + [long]$match.Groups['largeBytes'].Value) `
            -or $bytes -ne ([long]$match.Groups['vertexBytes'].Value + [long]$match.Groups['normalBytes'].Value + [long]$match.Groups['colorBytes'].Value + [long]$match.Groups['uvBytes'].Value) `
            -or $arrayUs -ne ([long]$match.Groups['smallUs'].Value + [long]$match.Groups['mediumUs'].Value + [long]$match.Groups['largeUs'].Value) `
            -or $arrayUs -ne ([long]$match.Groups['vertexUs'].Value + [long]$match.Groups['normalUs'].Value + [long]$match.Groups['colorUs'].Value + [long]$match.Groups['uvUs'].Value)) {
        $accountingPassed = $false
    }
}
$corpusPassed = $matches.Count -eq 42 -and $totals.arrays -eq 662 -and $totals.bytes -eq 529584 `
    -and $totals.vertexCount -eq 184 -and $totals.vertexBytes -eq 146916 `
    -and $totals.normalCount -eq 184 -and $totals.normalBytes -eq 146916 `
    -and $totals.colorCount -eq 110 -and $totals.colorBytes -eq 137808 `
    -and $totals.uvCount -eq 184 -and $totals.uvBytes -eq 97944
$nestedPassed = $totals.arrayUs -gt 0 -and $totals.arrayUs -le [long]$result.current_osg_graph_phase_geometry_us
$runtimePassed = [bool]$result.current_osg_graph_phase_runtime_passed `
    -and [bool]$result.current_osg_graph_phase_shape_passed `
    -and [bool]$result.current_osg_graph_phase_accounting_passed
$correctnessGate = $baseExitCode -eq 0 -and $accountingPassed -and $corpusPassed -and $nestedPassed -and $runtimePassed
$fields = [ordered]@{
    work_package = 'WP-1281-OSG-ARRAY-SIZE-CONSTRUCTION-PROFILE-RPCS3'
    osg_array_profile_markers = $matches.Count
    osg_array_profile_totals = $totals
    osg_array_profile_accounting_passed = $accountingPassed
    osg_array_profile_corpus_passed = $corpusPassed
    osg_array_profile_nested_timing_passed = $nestedPassed
    osg_array_profile_runtime_passed = $runtimePassed
    osg_array_profile_diagnostic = $true
    production_policy_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_wp1278_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $correctnessGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1281_OSG_ARRAY_PROFILE markers={0} arrays={1} bytes={2} array_us={3} ' +
    'small={4}/{5} medium={6}/{7} large={8}/{9} passed={10}') -f
    $matches.Count,$totals.arrays,$totals.bytes,$totals.arrayUs,$totals.smallCount,$totals.smallBytes,
    $totals.mediumCount,$totals.mediumBytes,$totals.largeCount,$totals.largeBytes,$correctnessGate)
if (-not $correctnessGate) { exit 1 }
