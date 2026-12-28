[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1266-small-dds-16k-stream-buffer-production-rpcs3-v1'),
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

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-world-phase-timing-rpcs3-wp1211.ps1'
$expectedEboot = if ($env:OPENMW_PS3_WP1266_PRODUCTION_RUN_EBOOT_SHA256) {
    $env:OPENMW_PS3_WP1266_PRODUCTION_RUN_EBOOT_SHA256
} else { '324c8c7182e6169e8f7dcb0c72a7affa36280568bda0c6b4382b12fb8e87a994' }
$stageWorkPackage = if ($env:OPENMW_PS3_WP1266_PRODUCTION_RUN_STAGE_WORK_PACKAGE) {
    $env:OPENMW_PS3_WP1266_PRODUCTION_RUN_STAGE_WORK_PACKAGE
} else { 'WP-1266-SMALL-DDS-16K-STREAM-BUFFER-PRODUCTION-CANDIDATE' }
$runnerWorkPackage = if ($env:OPENMW_PS3_WP1266_PRODUCTION_RUN_RUNNER_WORK_PACKAGE) {
    $env:OPENMW_PS3_WP1266_PRODUCTION_RUN_RUNNER_WORK_PACKAGE
} else { 'WP-1266' }
$resultPrefix = if ($env:OPENMW_PS3_WP1266_PRODUCTION_RUN_RESULT_PREFIX) {
    $env:OPENMW_PS3_WP1266_PRODUCTION_RUN_RESULT_PREFIX
} else { 'WP-1266' }
$outputWorkPackage = if ($env:OPENMW_PS3_WP1266_PRODUCTION_RUN_OUTPUT_WORK_PACKAGE) {
    $env:OPENMW_PS3_WP1266_PRODUCTION_RUN_OUTPUT_WORK_PACKAGE
} else { 'WP-1266-SMALL-DDS-16K-STREAM-BUFFER-PRODUCTION-RPCS3' }
$requireUnbuffered = $env:OPENMW_PS3_WP1266_PRODUCTION_RUN_REQUIRE_UNBUFFERED -eq '1'
$requireDirectSysFs = $env:OPENMW_PS3_WP1266_PRODUCTION_RUN_REQUIRE_DIRECT_SYSFS -eq '1'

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
            '-TimeoutSeconds', [string]$TimeoutSeconds,
            '-PostSessionGraceSeconds', [string]$PostSessionGraceSeconds,
            '-PpuDecoder', $PpuDecoder,
            '-MaxLlvmCompileThreads', [string]$MaxLlvmCompileThreads,
            '-PadProfile', $PadProfile,
            '-ExpectedEbootSha256', $expectedEboot,
            '-ExpectedStageWorkPackage', $stageWorkPackage,
            '-RunnerWorkPackage', $runnerWorkPackage,
            '-ResultWorkPackagePrefix', $resultPrefix)) {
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
$stageResultPath = Join-Path $StageRoot 'result.json'
foreach ($required in @($resultPath,$ttyPath,$stageResultPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1266 production evidence missing: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$stageResult = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$cursorEnable = [regex]::Matches($tty,
    'OPENMW_PS3_SOFTWARE_CURSOR schema=2 enabled=1 renderer=rsx_fixed_ui hardware_cursor=0').Count
$cursorSubmit = [regex]::Matches($tty,
    'OPENMW_PS3_SOFTWARE_CURSOR_SUBMIT schema=2 .* accepted=1').Count
$cursorDraw = [regex]::Matches($tty,
    'OPENMW_PS3_SOFTWARE_CURSOR_DRAW schema=2 stage=rsx_draw submitted=1 .* count=6').Count
$textureCache = [regex]::Matches($tty,
    'OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE schema=1 entries=9').Count
$forbiddenMarkers = @(
    'OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE',
    'OPENMW_PS3_WP1250_VFS_OPEN_BREAKDOWN',
    'OPENMW_PS3_WP1254_SHARED_BSA_NIF_ROUTE',
    'OPENMW_PS3_WP1256_NIF_PARSE_PHASE',
    'OPENMW_PS3_WP1257_NIF_RECORD_CLASS',
    'OPENMW_PS3_WP1258_NITRISHAPEDATA_PHASE',
    'OPENMW_PS3_WP1259_NIF_BUFFER_PHASE',
    'OPENMW_PS3_WP1261_NIF_FUSED_LE_READ',
    'OPENMW_PS3_WP1262_DDS_READ_PHASE',
    'OPENMW_PS3_WP1263_SHARED_BSA_READ_PHASE',
    'OPENMW_PS3_WP1265_DDS_LOGICAL',
    'OPENMW_PS3_WP1266_SMALL_DDS_STREAM_BUFFER',
    'OPENMW_PS3_WP1267_FUSED_DDS_PAYLOAD',
    'OPENMW_PS3_WP1268_SHARED_BSA_UNBUFFERED',
    'OPENMW_PS3_WP1270_DDS_HEADER_PHASE',
    'OPENMW_PS3_WP1271_FUSED_DDS_HEADER',
    'OPENMW_PS3_WP1277_DIRECT_SYSFS_SHARED_READ',
    'OPENMW_PS3_WP1278_CURRENT_OSG_GRAPH_PHASE',
    'OPENMW_PS3_WP1281_OSG_ARRAY_PROFILE',
    'OPENMW_PS3_WP1282_NIGEOMETRY_RESIDUAL_PROFILE',
    'OPENMW_PS3_WP1283_OSG_ARRAY_SETTER_PROFILE',
    'OPENMW_PS3_WP1288_OSG_SETTER_CLOCK_CONTROL',
    'OPENMW_PS3_WP1289_OSG_SETTER_SUBPHASE_PROFILE',
    'OPENMW_PS3_WP1290_VBO_INTERNAL_PROFILE'
)
$diagnosticMarkersObserved = @($forbiddenMarkers | Where-Object { $tty.Contains($_) })
$policyContract = $stageResult.work_package -eq $stageWorkPackage `
    -and [bool]$stageResult.small_dds_16k_stream_buffer `
    -and [int]$stageResult.small_dds_stream_limit_bytes -eq 16384 `
    -and [int]$stageResult.default_stream_buffer_bytes -eq 8192
if ($requireUnbuffered) {
    $policyContract = $policyContract `
        -and [string]$stageResult.shared_bsa_stdio_mode -eq 'unbuffered' `
        -and [int]$stageResult.shared_bsa_stdio_buffer_bytes -eq 0
}
if ($requireDirectSysFs) {
    $policyContract = $policyContract `
        -and [bool]$stageResult.direct_sysfs_shared_read `
        -and [string]$stageResult.shared_bsa_seek_backend -eq 'sysFsLseek' `
        -and [string]$stageResult.shared_bsa_read_backend -eq 'sysFsRead'
}
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and [int]$result.fatal_lines -eq 0 -and [bool]$result.direct_save_read_observed `
    -and [bool]$result.compact_water_grid_observed -and [bool]$result.shared_water_frames_observed `
    -and [bool]$result.stereo_fixed_ui_gate_passed `
    -and [int]$result.total_object_instances_accepted -eq 108 -and [bool]$result.memory_floor_passed
$productionGate = $correctnessGate -and $policyContract `
    -and $cursorEnable -gt 0 -and $cursorSubmit -gt 0 -and $cursorDraw -gt 0 `
    -and $textureCache -eq 1 -and $diagnosticMarkersObserved.Count -eq 0
$fields = [ordered]@{
    work_package = $outputWorkPackage
    production_candidate = $true
    small_dds_policy_contract_passed = $policyContract
    unbuffered_shared_bsa_policy_required = $requireUnbuffered
    direct_sysfs_shared_bsa_policy_required = $requireDirectSysFs
    diagnostics_stripped = $diagnosticMarkersObserved.Count -eq 0
    diagnostic_markers_observed = @($diagnosticMarkersObserved)
    software_cursor_enable_markers = $cursorEnable
    software_cursor_submit_markers = $cursorSubmit
    software_cursor_draw_markers = $cursorDraw
    semantic_texture_type_cache_markers = $textureCache
    inherited_world_phase_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    production_gate_passed = $productionGate
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    passed = $productionGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1266_PRODUCTION_RPCS3 cursor={0}/{1}/{2} texture_cache={3} ' +
    'diagnostic_markers={4} policy={5} instances={6} minimum_available={7} correctness={8} passed={9}') -f
    $cursorEnable,$cursorSubmit,$cursorDraw,$textureCache,$diagnosticMarkersObserved.Count,$policyContract,
    [int]$result.total_object_instances_accepted,[long]$result.minimum_available_bytes,
    $correctnessGate,$productionGate)
if (-not $productionGate) { exit 1 }
