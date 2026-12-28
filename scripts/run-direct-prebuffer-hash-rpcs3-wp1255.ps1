[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1255-direct-prebuffer-hash-rpcs3-v1'),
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
$baseRunner = Join-Path $PSScriptRoot 'run-shared-constrained-bsa-nif-rpcs3-wp1254.ps1'
$expectedEboot = 'b80ed936fad007164330ec2df339cc7ff6ca5c20404595467979f8ca7c623b1b'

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
        '-ExpectedStageWorkPackage', 'WP-1255-DIRECT-PREBUFFER-HASH-CANDIDATE',
        '-RunnerWorkPackage', 'WP-1255',
        '-ResultWorkPackagePrefix', 'WP-1255',
        '-OutputWorkPackage', 'WP-1255-INHERITED-SHARED-NIF-RPCS3')) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1255 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN schema=1 sample=\d+ ' +
    '[^\r\n]* prebuffer_bytes=(?<bytes>\d+) direct_prebuffer_hash=(?<direct>[01])'
$matches = [regex]::Matches($tty,$pattern)
[long]$bytes = 0
[long]$direct = 0
foreach ($match in $matches) {
    $bytes += [long]$match.Groups['bytes'].Value
    $direct += [long]$match.Groups['direct'].Value
}
$directGate = $matches.Count -eq 42 -and $bytes -eq 736620 -and $direct -eq 42
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and [bool]$result.correctness_gate_passed -and [int]$result.fatal_lines -eq 0 `
    -and [int]$result.total_object_instances_accepted -eq 108 -and [bool]$result.memory_floor_passed
$candidateGate = $correctnessGate -and $directGate
$fields = [ordered]@{
    work_package = 'WP-1255-DIRECT-PREBUFFER-HASH-RPCS3'
    direct_prebuffer_hash_markers = $matches.Count
    direct_prebuffer_hash_samples = $direct
    direct_prebuffer_hash_bytes = $bytes
    direct_prebuffer_hash_gate_passed = $directGate
    hash_algorithm_changed = $false
    nif_parser_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_shared_nif_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $candidateGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1255_DIRECT_HASH samples={0}/42 bytes={1} hash_us={2} nif_us={3} ' +
    'correctness={4} passed={5}') -f
    $direct,$bytes,$result.hash_sum,$result.nifTotal_sum,$correctnessGate,$candidateGate)
if (-not $candidateGate) { exit 1 }
