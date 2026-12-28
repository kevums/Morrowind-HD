[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1294-direct-vbo-scan-production-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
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
$expectedEboot = 'b57601a8b0fbaa9428794055ae5772f23852b9a65f8bb9e38344fba8cf14b8e1'
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$stage = Get-Content (Join-Path $StageRoot 'result.json') -Raw | ConvertFrom-Json
if (-not $stage.direct_vbo_scan -or $stage.existing_vbo_lookup -ne 'direct_same_order_scan') {
    throw 'WP1294 direct-VBO stage policy missing'
}
$runner = Join-Path $PSScriptRoot 'run-small-dds-16k-stream-buffer-production-rpcs3-wp1266.ps1'
$start = [Diagnostics.ProcessStartInfo]::new()
$start.FileName = (Get-Process -Id $PID).Path
$start.UseShellExecute = $false
$start.RedirectStandardOutput = $true
$start.RedirectStandardError = $true
$settings = @{
    EBOOT_SHA256 = $expectedEboot
    STAGE_WORK_PACKAGE = 'WP-1294-DIRECT-VBO-SCAN-PRODUCTION-CANDIDATE'
    RUNNER_WORK_PACKAGE = 'WP-1294'
    RESULT_PREFIX = 'WP-1294'
    OUTPUT_WORK_PACKAGE = 'WP-1294-DIRECT-VBO-SCAN-PRODUCTION-RPCS3'
    REQUIRE_UNBUFFERED = '1'
    REQUIRE_DIRECT_SYSFS = '1'
}
foreach ($setting in $settings.GetEnumerator()) {
    $start.Environment[('OPENMW_PS3_WP1266_PRODUCTION_RUN_' + $setting.Key)] = $setting.Value
}
foreach ($argument in @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $runner,
        '-Rpcs3Exe', $Rpcs3Exe, '-StageRoot', $StageRoot,
        '-EvidenceDirectory', $EvidenceDirectory,
        '-TimeoutSeconds', [string]$TimeoutSeconds,
        '-PostSessionGraceSeconds', [string]$PostSessionGraceSeconds,
        '-PpuDecoder', $PpuDecoder, '-MaxLlvmCompileThreads', [string]$MaxLlvmCompileThreads,
        '-PadProfile', $PadProfile)) {
    [void]$start.ArgumentList.Add([string]$argument)
}
if ($ShowWindow) { [void]$start.ArgumentList.Add('-ShowWindow') }
$process = [Diagnostics.Process]::Start($start)
$stdout = $process.StandardOutput.ReadToEndAsync()
$stderr = $process.StandardError.ReadToEndAsync()
$process.WaitForExit()
$baseExit = $process.ExitCode
Write-Output $stdout.GetAwaiter().GetResult()
$errorText = $stderr.GetAwaiter().GetResult()
if ($errorText) { Write-Error $errorText -ErrorAction Continue }
$path = Join-Path $EvidenceDirectory 'result.json'
$result = Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
$passed = $baseExit -eq 0 -and [bool]$result.passed -and $result.eboot_sha256 -eq $expectedEboot
$fields = [ordered]@{
    direct_vbo_scan = $true
    inherited_production_runner_exit_code = $baseExit
    production_implementation_changed = $true
    production_baseline_promoted = $false
    hardware_fps_claim = $false
    passed = $passed
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($path,($result|ConvertTo-Json -Depth 12)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output "WP1294_PRODUCTION_DIRECT_VBO_SCAN passed=$passed inherited_exit=$baseExit"
if (-not $passed) { exit 1 }
