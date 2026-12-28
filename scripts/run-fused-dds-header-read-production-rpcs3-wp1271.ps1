[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1271-fused-dds-header-read-production-rpcs3-v1'),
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
$env:OPENMW_PS3_WP1266_PRODUCTION_RUN_EBOOT_SHA256 = 'e0bd2ceb0c1d7a10d69c2409d66ab29ca372fa418b5b4c4537810f05b22de388'
$env:OPENMW_PS3_WP1266_PRODUCTION_RUN_STAGE_WORK_PACKAGE = 'WP-1271-FUSED-DDS-HEADER-READ-PRODUCTION-CANDIDATE'
$env:OPENMW_PS3_WP1266_PRODUCTION_RUN_RUNNER_WORK_PACKAGE = 'WP-1271'
$env:OPENMW_PS3_WP1266_PRODUCTION_RUN_RESULT_PREFIX = 'WP-1271'
$env:OPENMW_PS3_WP1266_PRODUCTION_RUN_OUTPUT_WORK_PACKAGE = 'WP-1271-FUSED-DDS-HEADER-READ-PRODUCTION-RPCS3'
$env:OPENMW_PS3_WP1266_PRODUCTION_RUN_REQUIRE_UNBUFFERED = '1'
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
