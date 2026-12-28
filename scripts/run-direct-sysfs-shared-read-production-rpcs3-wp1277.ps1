[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1277-direct-sysfs-shared-read-production-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [switch] $ShowWindow,
    [switch] $AnalyzeExisting
)
$env:OPENMW_PS3_WP1266_PRODUCTION_RUN_EBOOT_SHA256 = '798651f54104c1b2df687f3c186aa67a7da18c81409e33b819d4f58f8ee63871'
$env:OPENMW_PS3_WP1266_PRODUCTION_RUN_STAGE_WORK_PACKAGE = 'WP-1277-DIRECT-SYSFS-SHARED-READ-PRODUCTION-CANDIDATE'
$env:OPENMW_PS3_WP1266_PRODUCTION_RUN_RUNNER_WORK_PACKAGE = 'WP-1277'
$env:OPENMW_PS3_WP1266_PRODUCTION_RUN_RESULT_PREFIX = 'WP-1277'
$env:OPENMW_PS3_WP1266_PRODUCTION_RUN_OUTPUT_WORK_PACKAGE = 'WP-1277-DIRECT-SYSFS-SHARED-READ-PRODUCTION-RPCS3'
$env:OPENMW_PS3_WP1266_PRODUCTION_RUN_REQUIRE_UNBUFFERED = '1'
$env:OPENMW_PS3_WP1266_PRODUCTION_RUN_REQUIRE_DIRECT_SYSFS = '1'
$arguments = @{
    Rpcs3Exe = $Rpcs3Exe
    StageRoot = $StageRoot
    EvidenceDirectory = $EvidenceDirectory
    TimeoutSeconds = $TimeoutSeconds
    PostSessionGraceSeconds = $PostSessionGraceSeconds
    PpuDecoder = $PpuDecoder
    MaxLlvmCompileThreads = $MaxLlvmCompileThreads
    PadProfile = $PadProfile
}
if ($ShowWindow) { $arguments.ShowWindow = $true }
if ($AnalyzeExisting) { $arguments.AnalyzeExisting = $true }
& (Join-Path $PSScriptRoot 'run-small-dds-16k-stream-buffer-production-rpcs3-wp1266.ps1') @arguments
exit $LASTEXITCODE
