[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1271-fused-dds-header-read-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [string] $ControlEvidenceDirectory = (Join-Path $PSScriptRoot '..\reports\runtime\wp1268-unbuffered-shared-bsa-reader-rpcs3-0001'),
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 = '9985d754bb67e1b6277fabef1e3afe1c522140f939a7f00cb4cd0453ac248142',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $ExpectedStageWorkPackage = 'WP-1271-FUSED-DDS-HEADER-READ',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $RunnerWorkPackage = 'WP-1271',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $OutputWorkPackage = 'WP-1271-FUSED-DDS-HEADER-READ-RPCS3',
    [switch] $AnalyzeExisting,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$ControlEvidenceDirectory = [IO.Path]::GetFullPath($ControlEvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-dds-header-phase-breakdown-rpcs3-wp1270.ps1'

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
            '-RunnerWorkPackage', $RunnerWorkPackage,
            '-OutputWorkPackage', "$RunnerWorkPackage-INHERITED-DDS-HEADER-PHASE-BREAKDOWN-RPCS3")) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1271 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$fusedHeaderPattern = 'OPENMW_PS3_WP1271_FUSED_DDS_HEADER schema=1 sample=(?<sample>\d+) request=(?<request>\d+) ' +
    'requested=(?<requested>\d+) returned=(?<returned>\d+) complete=(?<complete>[01])'
$fusedHeaderMatches = [regex]::Matches($tty,$fusedHeaderPattern)
$pairs = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
$requestedBytes = [long]0
$returnedBytes = [long]0
$complete = 0
$accountingPassed = $fusedHeaderMatches.Count -eq 42
foreach ($match in $fusedHeaderMatches) {
    $sample = [int]$match.Groups['sample'].Value
    $request = [int]$match.Groups['request'].Value
    $requested = [long]$match.Groups['requested'].Value
    $returned = [long]$match.Groups['returned'].Value
    $isComplete = [int]$match.Groups['complete'].Value
    if ($sample -lt 1 -or $sample -gt 42 -or $request -lt 1 `
            -or -not $pairs.Add("$sample/$request") -or $requested -ne 128 `
            -or $returned -ne $requested -or $isComplete -ne 1) {
        $accountingPassed = $false
    }
    $requestedBytes += $requested
    $returnedBytes += $returned
    if ($isComplete -eq 1) { ++$complete }
}
$accountingPassed = $accountingPassed -and $requestedBytes -eq 5376 `
    -and $returnedBytes -eq 5376 -and $complete -eq 42
$same177 = [bool]$result.same_177_stream_identity_passed
$inheritedPassed = if ($AnalyzeExisting) {
    [bool]$result.correctness_gate_passed -and [bool]$result.header_phase_accounting_passed `
        -and [bool]$result.fused_payload_accounting_passed -and [bool]$result.unbuffered_mode_passed
} else {
    [bool]$result.passed
}
$correctnessGate = $baseExitCode -eq 0 -and $inheritedPassed -and $accountingPassed -and $same177 `
    -and [int]$result.candidate_prefix_calls -eq 199 -and [long]$result.candidate_prefix_bytes -eq 1591136 `
    -and [int]$result.fatal_lines -eq 0 -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [bool]$result.memory_floor_passed
$fields = [ordered]@{
    work_package = $OutputWorkPackage
    fused_header_markers = $fusedHeaderMatches.Count
    fused_header_requested_bytes = $requestedBytes
    fused_header_returned_bytes = $returnedBytes
    fused_header_complete = $complete
    fused_header_accounting_passed = $accountingPassed
    same_177_stream_identity_passed = $same177
    fused_dds_header_read = $true
    performance_gate_pending_replicates = $true
    production_policy_changed = $false
    archive_request_shape_changed = $true
    dds_decoder_read_schedule_changed = $true
    dds_decoder_output_contract_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_wp1270_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $correctnessGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1271_FUSED_DDS_HEADER markers={0} requested={1} returned={2} complete={3} ' +
    'identity={4} header_us={5} accounting={6} passed={7}') -f
    $fusedHeaderMatches.Count,$requestedBytes,$returnedBytes,$complete,$same177,
    $result.header_phase_total_us,$accountingPassed,$correctnessGate)
if (-not $correctnessGate) { exit 1 }
