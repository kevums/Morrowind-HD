[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1256-nif-parse-phase-timing-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 = 'fc489469401cac4f7546b3f6014a56bf39bac579eb2e85ed6e8410fe4c4cb469',
    [string] $ExpectedStageWorkPackage = 'WP-1256-NIF-PARSE-PHASE-TIMING',
    [string] $RunnerWorkPackage = 'WP-1256',
    [string] $ResultWorkPackagePrefix = 'WP-1256',
    [string] $InheritedOutputWorkPackage = 'WP-1256-INHERITED-SHARED-NIF-RPCS3',
    [string] $OutputWorkPackage = 'WP-1256-NIF-PARSE-PHASE-TIMING-RPCS3',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-shared-constrained-bsa-nif-rpcs3-wp1254.ps1'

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
        '-ExpectedEbootSha256', $ExpectedEbootSha256,
        '-ExpectedStageWorkPackage', $ExpectedStageWorkPackage,
        '-RunnerWorkPackage', $RunnerWorkPackage,
        '-ResultWorkPackagePrefix', $ResultWorkPackagePrefix,
        '-OutputWorkPackage', $InheritedOutputWorkPackage)) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "$RunnerWorkPackage evidence missing: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$phasePattern = 'OPENMW_PS3_WP1256_NIF_PARSE_PHASE schema=1 sample=(?<sample>\d+) records=(?<records>\d+) ' +
    'body_us=(?<body>\d+) header_us=(?<header>\d+) records_us=(?<records_us>\d+) ' +
    'route_us=(?<route>\d+) construct_us=(?<construct>\d+) read_us=(?<read>\d+) ' +
    'commit_us=(?<commit>\d+) record_residual_us=(?<record_residual>\d+) roots_us=(?<roots>\d+) ' +
    'post_us=(?<post>\d+) residual_us=(?<residual>\d+)'
$phaseMatches = [regex]::Matches($tty,$phasePattern)
$directPattern = 'OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN schema=1 sample=\d+ ' +
    '[^\r\n]* prebuffer_bytes=(?<bytes>\d+) direct_prebuffer_hash=(?<direct>[01])'
$directMatches = [regex]::Matches($tty,$directPattern)
$totals = [ordered]@{
    records = [long]0; body = [long]0; header = [long]0; records_us = [long]0
    route = [long]0; construct = [long]0; read = [long]0; commit = [long]0
    record_residual = [long]0; roots = [long]0; post = [long]0; residual = [long]0
}
$phaseAccounting = $true
foreach ($match in $phaseMatches) {
    foreach ($key in @($totals.Keys)) { $totals[$key] += [long]$match.Groups[$key].Value }
    $phaseSum = [long]$match.Groups['header'].Value + [long]$match.Groups['records_us'].Value `
        + [long]$match.Groups['roots'].Value + [long]$match.Groups['post'].Value `
        + [long]$match.Groups['residual'].Value
    $recordSum = [long]$match.Groups['route'].Value + [long]$match.Groups['construct'].Value `
        + [long]$match.Groups['read'].Value + [long]$match.Groups['commit'].Value `
        + [long]$match.Groups['record_residual'].Value
    if ($phaseSum -ne [long]$match.Groups['body'].Value `
            -or $recordSum -ne [long]$match.Groups['records_us'].Value) { $phaseAccounting = $false }
}
[long]$directBytes = 0
[long]$directSamples = 0
foreach ($match in $directMatches) {
    $directBytes += [long]$match.Groups['bytes'].Value
    $directSamples += [long]$match.Groups['direct'].Value
}
$markerGate = $phaseMatches.Count -eq 42 -and $totals.records -eq 980 -and $phaseAccounting
$directGate = $directMatches.Count -eq 42 -and $directBytes -eq 736620 -and $directSamples -eq 42
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and [bool]$result.correctness_gate_passed -and [int]$result.fatal_lines -eq 0 `
    -and [int]$result.total_object_instances_accepted -eq 108 -and [bool]$result.memory_floor_passed
$passed = $correctnessGate -and $markerGate -and $directGate
$fields = [ordered]@{
    work_package = $OutputWorkPackage
    nif_parse_phase_markers = $phaseMatches.Count
    nif_parse_phase_records = $totals.records
    nif_parse_body_sum_us = $totals.body
    nif_parse_header_sum_us = $totals.header
    nif_parse_records_sum_us = $totals.records_us
    nif_parse_route_sum_us = $totals.route
    nif_parse_construct_sum_us = $totals.construct
    nif_parse_read_sum_us = $totals.read
    nif_parse_commit_sum_us = $totals.commit
    nif_parse_record_residual_sum_us = $totals.record_residual
    nif_parse_roots_sum_us = $totals.roots
    nif_parse_post_sum_us = $totals.post
    nif_parse_residual_sum_us = $totals.residual
    nif_parse_phase_accounting_passed = $phaseAccounting
    nif_parse_phase_gate_passed = $markerGate
    direct_prebuffer_hash_samples = $directSamples
    direct_prebuffer_hash_bytes = $directBytes
    direct_prebuffer_hash_gate_passed = $directGate
    nif_parser_behavior_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_shared_nif_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $passed
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1256_PARSE_PHASE markers={0}/42 records={1}/980 body_us={2} read_us={3} ' +
    'accounting={4} correctness={5} passed={6}') -f
    $phaseMatches.Count,$totals.records,$totals.body,$totals.read,$phaseAccounting,$correctnessGate,$passed)
if (-not $passed) { exit 1 }
