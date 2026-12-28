[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1296-dialogue-handoff-production-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120,1200)] [int] $TimeoutSeconds = 480,
    [ValidateRange(60,1200)] [int] $PostSessionGraceSeconds = 360
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$expectedEboot = '8b5292296f4b84402fae3d20289d4cc6700602e789072c207de410a186b3ea26'
$helper = Join-Path $PSScriptRoot 'wp1194-vgamepad-exterior-entry.py'
if ((Get-FileHash $helper -Algorithm SHA256).Hash.ToLowerInvariant() -ne 'a2aaa6b11dce9c247107c7ba1e1348d3b40c4b877544596bacc9b1fcd63b43e2') {
    throw 'WP1296 input helper differs from the readiness-controlled full-GOTY run'
}
$stage = Get-Content (Join-Path $StageRoot 'result.json') -Raw | ConvertFrom-Json
if ($stage.fixture_work_package -ne 'WP-1295-FULL-GOTY-REINTEGRATION' `
        -or -not $stage.full_goty_fixture -or -not $stage.dialogue_info_handoff `
        -or -not $stage.fill_journal_uses_runtime_info -or -not $stage.direct_vbo_scan) {
    throw 'WP1296 full-GOTY, dialogue or VBO policy missing'
}
$start = [Diagnostics.ProcessStartInfo]::new()
$start.FileName = (Get-Process -Id $PID).Path
$start.UseShellExecute = $false
$start.RedirectStandardOutput = $true
$start.RedirectStandardError = $true
$start.Environment['OPENMW_PS3_EXTERIOR_WAIT_FOR_WORLD'] = '1'
$settings = @{
    EBOOT_SHA256 = $expectedEboot
    STAGE_WORK_PACKAGE = 'WP-1296-DIALOGUE-HANDOFF-PRODUCTION-CANDIDATE'
    RUNNER_WORK_PACKAGE = 'WP-1296'
    RESULT_PREFIX = 'WP-1296'
    OUTPUT_WORK_PACKAGE = 'WP-1296-DIALOGUE-HANDOFF-PRODUCTION-RPCS3'
    REQUIRE_UNBUFFERED = '1'
    REQUIRE_DIRECT_SYSFS = '1'
}
foreach ($setting in $settings.GetEnumerator()) {
    $start.Environment[('OPENMW_PS3_WP1266_PRODUCTION_RUN_' + $setting.Key)] = $setting.Value
}
foreach ($argument in @('-NoProfile','-ExecutionPolicy','Bypass','-File',
        (Join-Path $PSScriptRoot 'run-small-dds-16k-stream-buffer-production-rpcs3-wp1266.ps1'),
        '-Rpcs3Exe',$Rpcs3Exe,'-StageRoot',$StageRoot,'-EvidenceDirectory',$EvidenceDirectory,
        '-TimeoutSeconds',[string]$TimeoutSeconds,
        '-PostSessionGraceSeconds',[string]$PostSessionGraceSeconds)) {
    [void]$start.ArgumentList.Add([string]$argument)
}
$process = [Diagnostics.Process]::Start($start)
$stdout = $process.StandardOutput.ReadToEndAsync()
$stderr = $process.StandardError.ReadToEndAsync()
$process.WaitForExit()
$baseExit = $process.ExitCode
Write-Output $stdout.GetAwaiter().GetResult()
$errorText = $stderr.GetAwaiter().GetResult()
if ($errorText) { Write-Error $errorText -ErrorAction Continue }
# Preserve result.json from the production runner; write a separate full-GOTY decision.
& python (Join-Path $PSScriptRoot '..\tools\analyze_full_goty_wp1295.py') `
    --stage $StageRoot --evidence $EvidenceDirectory --base-exit-code $baseExit `
    --expected-eboot $expectedEboot --work-package WP-1296-DIALOGUE-HANDOFF-FULL-GOTY-RPCS3 `
    --output-name wp1296-full-goty-result.json
exit $LASTEXITCODE
