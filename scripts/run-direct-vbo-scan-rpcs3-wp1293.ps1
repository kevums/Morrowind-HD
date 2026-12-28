[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1293-direct-vbo-scan-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [string] $ControlEvidenceDirectory = (Join-Path $PSScriptRoot '..\reports\runtime\wp1275-dds-header-shared-phase-rpcs3-0001'),
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')] [string] $PadProfile = 'Default',
    [switch] $ShowWindow
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$expectedEboot = '4676ad6cd3aef01ee859b6d07a159398d76df004a570484d6598329813660afe'
$baseRunner = Join-Path $PSScriptRoot 'run-osg-setter-subphase-profile-rpcs3-wp1289.ps1'
$start = [Diagnostics.ProcessStartInfo]::new()
$start.FileName = (Get-Process -Id $PID).Path
$start.UseShellExecute = $false
$start.RedirectStandardOutput = $true
$start.RedirectStandardError = $true
foreach ($argument in @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $baseRunner,
        '-Rpcs3Exe', $Rpcs3Exe, '-StageRoot', $StageRoot,
        '-EvidenceDirectory', $EvidenceDirectory,
        '-ControlEvidenceDirectory', $ControlEvidenceDirectory,
        '-TimeoutSeconds', [string]$TimeoutSeconds,
        '-PostSessionGraceSeconds', [string]$PostSessionGraceSeconds,
        '-PpuDecoder', $PpuDecoder, '-MaxLlvmCompileThreads', [string]$MaxLlvmCompileThreads,
        '-PadProfile', $PadProfile, '-ExpectedEbootSha256', $expectedEboot,
        '-ExpectedStageWorkPackage', 'WP-1293-DIRECT-VBO-SCAN')) {
    [void]$start.ArgumentList.Add([string]$argument)
}
if ($ShowWindow) { [void]$start.ArgumentList.Add('-ShowWindow') }
$process = [Diagnostics.Process]::Start($start)
$stdout = $process.StandardOutput.ReadToEndAsync()
$stderr = $process.StandardError.ReadToEndAsync()
$process.WaitForExit()
$baseExitCode = $process.ExitCode
Write-Output $stdout.GetAwaiter().GetResult()
$errorText = $stderr.GetAwaiter().GetResult()
if ($errorText) { Write-Error $errorText -ErrorAction Continue }
$resultPath = Join-Path $EvidenceDirectory 'result.json'
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$passed = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and $result.eboot_sha256 -eq $expectedEboot
$fields = [ordered]@{
    work_package = 'WP-1293-DIRECT-VBO-SCAN-RPCS3'
    direct_vbo_scan_candidate = $true
    optimization = 'same-order existing-VBO search without temporary ArrayList allocation or ref_ptr traffic'
    production_policy_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    hardware_fps_claim = $false
    inherited_wp1289_runner_exit_code = $baseExitCode
    correctness_gate_passed = $passed
    passed = $passed
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 12)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output "WP1293_DIRECT_VBO_SCAN passed=$passed inherited_exit=$baseExitCode"
if (-not $passed) { exit 1 }
