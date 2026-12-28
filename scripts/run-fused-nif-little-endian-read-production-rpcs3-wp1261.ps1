[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1261-fused-nif-little-endian-read-production-rpcs3-v1'),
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
$baseRunner = Join-Path $PSScriptRoot 'run-world-phase-timing-rpcs3-wp1211.ps1'
$expectedEboot = '9279b0e9aea7314ac067ed15ea729ecbbd76153e81a85a6d7be4a2433bdcfc23'
$stageWorkPackage = 'WP-1261-FUSED-NIF-LITTLE-ENDIAN-READ-PRODUCTION-CANDIDATE'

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
        '-RunnerWorkPackage', 'WP-1261',
        '-ResultWorkPackagePrefix', 'WP-1261')) {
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
        throw "WP1261 production evidence missing: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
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
    'OPENMW_PS3_WP1261_NIF_FUSED_LE_READ'
)
$diagnosticMarkersObserved = @($forbiddenMarkers | Where-Object { $tty.Contains($_) })
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and [int]$result.fatal_lines -eq 0 -and [bool]$result.direct_save_read_observed `
    -and [bool]$result.compact_water_grid_observed -and [bool]$result.shared_water_frames_observed `
    -and [bool]$result.stereo_fixed_ui_gate_passed `
    -and [int]$result.total_object_instances_accepted -eq 108 -and [bool]$result.memory_floor_passed
$productionGate = $correctnessGate -and $cursorEnable -gt 0 -and $cursorSubmit -gt 0 `
    -and $cursorDraw -gt 0 -and $textureCache -eq 1 -and $diagnosticMarkersObserved.Count -eq 0
$fields = [ordered]@{
    work_package = 'WP-1261-FUSED-NIF-LITTLE-ENDIAN-READ-PRODUCTION-RPCS3'
    production_candidate = $true
    diagnostics_stripped = $diagnosticMarkersObserved.Count -eq 0
    diagnostic_markers_observed = @($diagnosticMarkersObserved)
    software_cursor_enable_markers = $cursorEnable
    software_cursor_submit_markers = $cursorSubmit
    software_cursor_draw_markers = $cursorDraw
    semantic_texture_type_cache_markers = $textureCache
    inherited_world_phase_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    production_gate_passed = $productionGate
    hardware_package_created = $false
    physical_ps3_evidence = $false
    passed = $productionGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1261_PRODUCTION_RPCS3 cursor={0}/{1}/{2} texture_cache={3} ' +
    'diagnostic_markers={4} instances={5} minimum_available={6} correctness={7} passed={8}') -f
    $cursorEnable,$cursorSubmit,$cursorDraw,$textureCache,$diagnosticMarkersObserved.Count,
    [int]$result.total_object_instances_accepted,[long]$result.minimum_available_bytes,
    $correctnessGate,$productionGate)
if (-not $productionGate) { exit 1 }
