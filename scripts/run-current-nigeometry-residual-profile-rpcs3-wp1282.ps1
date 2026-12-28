[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1282-current-nigeometry-residual-profile-rpcs3-v1'),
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
    [string] $ExpectedEbootSha256 = 'e06cd131550309912934b6f0aa59b95e2f7f5f76f21f3f9f05db154471a8b8b7',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $ExpectedStageWorkPackage = 'WP-1282-CURRENT-NIGEOMETRY-RESIDUAL-PROFILE',
    [switch] $AnalyzeExisting,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$ControlEvidenceDirectory = [IO.Path]::GetFullPath($ControlEvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-osg-array-size-construction-profile-rpcs3-wp1281.ps1'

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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1282 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1282_NIGEOMETRY_RESIDUAL_PROFILE schema=1 ni=(?<ni>\d+) bs=(?<bs>\d+) valid=(?<valid>\d+) primitive_sets=(?<primitiveSets>\d+) skins=(?<skins>\d+) morphs=(?<morphs>\d+) attachments=(?<attachments>\d+) geometry_us=(?<geometry>\d+) object_us=(?<object>\d+) data_us=(?<data>\d+) primitive_us=(?<primitive>\d+) array_section_us=(?<arraySection>\d+) array_constructor_us=(?<arrayConstructor>\d+) array_overhead_us=(?<arrayOverhead>\d+) drawable_us=(?<drawable>\d+) data_accounted_us=(?<dataAccounted>\d+) data_residual_us=(?<dataResidual>\d+) post_us=(?<post>\d+) attach_us=(?<attach>\d+) outer_accounted_us=(?<outerAccounted>\d+) outer_residual_us=(?<outerResidual>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$names = @('ni','bs','valid','primitiveSets','skins','morphs','attachments','geometry','object','data',
    'primitive','arraySection','arrayConstructor','arrayOverhead','drawable','dataAccounted','dataResidual',
    'post','attach','outerAccounted','outerResidual')
$totals = [ordered]@{}
foreach ($name in $names) { $totals[$name] = [long]0 }
$accountingPassed = $matches.Count -eq 42
foreach ($match in $matches) {
    foreach ($name in $names) { $totals[$name] += [long]$match.Groups[$name].Value }
    $geometry = [long]$match.Groups['geometry'].Value
    $object = [long]$match.Groups['object'].Value
    $data = [long]$match.Groups['data'].Value
    $primitive = [long]$match.Groups['primitive'].Value
    $arraySection = [long]$match.Groups['arraySection'].Value
    $arrayConstructor = [long]$match.Groups['arrayConstructor'].Value
    $arrayOverhead = [long]$match.Groups['arrayOverhead'].Value
    $drawable = [long]$match.Groups['drawable'].Value
    $dataAccounted = [long]$match.Groups['dataAccounted'].Value
    $dataResidual = [long]$match.Groups['dataResidual'].Value
    $post = [long]$match.Groups['post'].Value
    $attach = [long]$match.Groups['attach'].Value
    $outerAccounted = [long]$match.Groups['outerAccounted'].Value
    $outerResidual = [long]$match.Groups['outerResidual'].Value
    if ($arrayConstructor -gt $arraySection `
            -or $arrayOverhead -ne [math]::Max(0,$arraySection - $arrayConstructor) `
            -or $dataAccounted -ne ($primitive + $arraySection + $drawable) `
            -or $dataAccounted -gt $data `
            -or $dataResidual -ne [math]::Max(0,$data - $dataAccounted) `
            -or $outerAccounted -ne ($object + $data + $post + $attach) `
            -or $outerAccounted -gt $geometry `
            -or $outerResidual -ne [math]::Max(0,$geometry - $outerAccounted)) {
        $accountingPassed = $false
    }
}
function Get-Share([long] $part, [long] $whole) {
    if ($whole -le 0) { return 0.0 }
    return [math]::Round(100.0 * $part / $whole,2)
}
$shapePassed = $matches.Count -eq 42 -and $totals.ni -eq 184 -and $totals.bs -eq 0 `
    -and $totals.valid -eq 184 -and $totals.attachments -eq 184 -and $totals.primitiveSets -gt 0 `
    -and $totals.geometry -gt 0 -and $totals.data -gt 0
$corpusPassed = [bool]$result.osg_array_profile_corpus_passed `
    -and [long]$result.osg_array_profile_totals.arrays -eq 662 `
    -and [long]$result.osg_array_profile_totals.bytes -eq 529584
$runtimePassed = [bool]$result.osg_array_profile_runtime_passed `
    -and [bool]$result.osg_array_profile_accounting_passed `
    -and [bool]$result.current_osg_graph_phase_runtime_passed
$phaseValues = [ordered]@{
    object = [long]$totals.object
    primitive = [long]$totals.primitive
    array_constructor = [long]$totals.arrayConstructor
    array_overhead = [long]$totals.arrayOverhead
    drawable = [long]$totals.drawable
    data_residual = [long]$totals.dataResidual
    post = [long]$totals.post
    attach = [long]$totals.attach
    outer_residual = [long]$totals.outerResidual
}
$dominantPhase = ($phaseValues.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 1).Key
$shares = [ordered]@{}
foreach ($phase in $phaseValues.GetEnumerator()) { $shares[$phase.Key] = Get-Share $phase.Value $totals.geometry }
$correctnessGate = $baseExitCode -eq 0 -and $shapePassed -and $accountingPassed -and $corpusPassed -and $runtimePassed
$fields = [ordered]@{
    work_package = 'WP-1282-CURRENT-NIGEOMETRY-RESIDUAL-PROFILE-RPCS3'
    current_nigeometry_residual_profile_markers = $matches.Count
    current_nigeometry_residual_profile_totals = $totals
    current_nigeometry_residual_profile_phase_shares_percent = $shares
    current_nigeometry_residual_profile_dominant_phase = $dominantPhase
    current_nigeometry_residual_profile_shape_passed = $shapePassed
    current_nigeometry_residual_profile_accounting_passed = $accountingPassed
    current_nigeometry_residual_profile_corpus_passed = $corpusPassed
    current_nigeometry_residual_profile_runtime_passed = $runtimePassed
    current_nigeometry_residual_profile_diagnostic = $true
    production_policy_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_wp1281_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $correctnessGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 12)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1282_CURRENT_NIGEOMETRY_RESIDUAL_PROFILE markers={0} ni={1} valid={2} primitive_sets={3} ' +
    'geometry_us={4} data_us={5} primitive_us={6} array_section_us={7} drawable_us={8} ' +
    'data_residual_us={9} post_us={10} attach_us={11} outer_residual_us={12} dominant={13} passed={14}') -f
    $matches.Count,$totals.ni,$totals.valid,$totals.primitiveSets,$totals.geometry,$totals.data,$totals.primitive,
    $totals.arraySection,$totals.drawable,$totals.dataResidual,$totals.post,$totals.attach,$totals.outerResidual,
    $dominantPhase,$correctnessGate)
if (-not $correctnessGate) { exit 1 }
