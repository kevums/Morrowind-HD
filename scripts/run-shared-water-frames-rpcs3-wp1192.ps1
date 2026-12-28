[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [Parameter(Mandatory = $true)] [string] $StageRoot,
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 480,
    [ValidateRange(30, 1200)] [int] $PostSessionGraceSeconds = 240,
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
$expectedEboot = `
    '947a7287632597bb85ecbac0da7280032fc44375b3f4452cee7efa3cc64cde5d'
$expectedSavePath = `
    '/dev_hdd0/game/OMWP00010/USRDIR/userdata/openmw/saves/player/Autosave.omwsave'
$identityPath = Join-Path $StageRoot 'result.json'
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
$sentinel = Join-Path $StageRoot `
    'stage\USRDIR\openmw\wp1192-shared-water-frames.enabled'
foreach ($required in @($Rpcs3Exe, $identityPath, $eboot, $sentinel)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1192 input is missing: $required"
    }
}
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne 'WP-1192-SHARED-WATER-FRAMES' `
        -or -not [bool]$identity.shared_water_frames_required `
        -or -not [bool]$identity.separate_world_local_states_required `
        -or -not [bool]$identity.separate_world_local_controllers_required `
        -or -not [bool]$identity.load_savegame_configured `
        -or $identity.load_savegame_path -ne $expectedSavePath `
        -or [bool]$identity.native_menu_input_required `
        -or -not [bool]$identity.compact_water_grid_required `
        -or [bool]$identity.parked_wp1183_included `
        -or (Get-FileHash -LiteralPath $eboot `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1192 stage identity drifted'
}
if (Test-Path -LiteralPath $EvidenceDirectory) {
    if (@(Get-ChildItem -LiteralPath $EvidenceDirectory -Force).Count -ne 0) {
        throw "WP1192 evidence directory must be new or empty: $EvidenceDirectory"
    }
}

$baseRunner = Join-Path $PSScriptRoot `
    'run-native-menu-action-trace-rpcs3-wp1171.ps1'
$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$helperOut = Join-Path ([IO.Path]::GetTempPath()) `
    ("wp1192-exterior-{0}.out" -f [guid]::NewGuid())
$helperErr = Join-Path ([IO.Path]::GetTempPath()) `
    ("wp1192-exterior-{0}.err" -f [guid]::NewGuid())
$helperArgs = @(
    ('"{0}"' -f (Join-Path $PSScriptRoot 'wp1192-vgamepad-exterior-entry.py')),
    '--tty-log', ('"{0}"' -f (Join-Path $rpcs3Root 'log\TTY.log')),
    '--module-root', ('"{0}"' -f (Join-Path $PSScriptRoot '..\.cache\wp1170-vgamepad')),
    '--timeout-seconds', [string]$TimeoutSeconds)
$helperProcess = Start-Process -FilePath (Get-Command python).Source `
    -ArgumentList $helperArgs -PassThru -WindowStyle Hidden `
    -RedirectStandardOutput $helperOut -RedirectStandardError $helperErr
$readyDeadline = [DateTime]::UtcNow.AddSeconds(20)
do { Start-Sleep -Milliseconds 100 } while (-not $helperProcess.HasExited `
    -and (-not (Test-Path $helperOut) -or (Get-Content $helperOut -Raw) -notmatch 'WP1192_EXTERIOR_HELPER_READY') `
    -and [DateTime]::UtcNow -lt $readyDeadline)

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
        '-ExpectedWorkPackage', 'WP-1192-SHARED-WATER-FRAMES',
        '-ExpectedEbootSha256', $expectedEboot,
        '-RunnerWorkPackage', 'WP-1192',
        '-PpuDecoder', $PpuDecoder,
        '-MaxLlvmCompileThreads', [string]$MaxLlvmCompileThreads,
        '-TimeoutSeconds', [string]$TimeoutSeconds,
        '-PostSessionGraceSeconds', [string]$PostSessionGraceSeconds,
        '-PadProfile', $PadProfile)) {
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
if (-not $helperProcess.HasExited) { [void]$helperProcess.WaitForExit(5000) }
if (-not $helperProcess.HasExited) { Stop-Process -Id $helperProcess.Id -Force }
if (Test-Path $EvidenceDirectory) {
    Copy-Item $helperOut (Join-Path $EvidenceDirectory 'vgamepad-exterior.out') -Force
    Copy-Item $helperErr (Join-Path $EvidenceDirectory 'vgamepad-exterior.err') -Force
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1192 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$sharedMatch = [regex]::Match(
    $tty,
    'OPENMW_PS3_WP1192_SHARED_WATER_FRAMES schema=1 ' +
    'frames=(\d+) texture_objects=shared world_local_states=separate ' +
    'world_local_controllers=separate')
$sharedFrameCount = if ($sharedMatch.Success) {
    [int]$sharedMatch.Groups[1].Value
} else { 0 }
$compactWater = $tty -match `
    'OPENMW_PS3_WP1188_COMPACT_WATER_GRID schema=1 prepared=1'
$distantQuality = $tty -match `
    'OPENMW_PS3_WP1191_DISTANT_OBJECT_QUALITY schema=1 percent=75'
$loadMarker = $tty -match `
    'OPENMW_PS3_WP1187_LOADED_SAVE_EXTERIOR_SETTLING schema=2 armed=1 source=load_game'
$saveRead = $tty -match 'Reading save file Autosave\.omwsave'
$exteriorCell = $tty -match (
    'OPENMW_PS3_EXTERIOR_REFERENCE_STAGING schema=1 cell_x=16 cell_y=4' +
    '|OPENMW_PS3_WP1055_RACE_TRAVERSAL_STATE schema=1 .*' +
    'cell_type=exterior .*grid_x=16 grid_y=4')
$fatalLines = @($tty -split "`r?`n" | Where-Object {
    $_ -match 'std::bad_alloc|Segmentation fault|Aborted|ENOMEM'
})
$runtimeBoundaryPassed = [bool]$result.renderer_handoff_ready `
    -and [bool]$result.engine_entry_observed `
    -and [bool]$result.required_content_loaded `
    -and [bool]$result.engine_loop_observed `
    -and [bool]$result.native_world_active_observed `
    -and [bool]$result.process_alive_after_grace `
    -and -not [bool]$result.timed_out `
    -and [int]$result.fatal_lines -eq 0
$gatePassed = $runtimeBoundaryPassed -and $saveRead `
    -and $sharedFrameCount -gt 0 -and $compactWater -and $distantQuality `
    -and $loadMarker -and $fatalLines.Count -eq 0
$fields = [ordered]@{
    work_package = 'WP-1192-SHARED-WATER-FRAMES'
    base_runner_exit_code = $baseExitCode
    runtime_boundary_passed = $runtimeBoundaryPassed
    direct_save_read_observed = $saveRead
    shared_water_frames_observed = $sharedMatch.Success
    shared_water_frame_count = $sharedFrameCount
    separate_world_local_states_observed = $sharedMatch.Success
    separate_world_local_controllers_observed = $sharedMatch.Success
    compact_water_grid_observed = $compactWater
    distant_object_quality_observed = $distantQuality
    loaded_save_exterior_observed = $loadMarker
    exterior_cell_16_4_observed = $exteriorCell
    exterior_route_required = $false
    exterior_continuity_evidence = 'reports/runtime/wp1191-distant-object-quality-rpcs3-0007'
    fatal_lines = $fatalLines.Count
    passed = $gatePassed
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText(
    $resultPath,
    ($result | ConvertTo-Json -Depth 10) + "`n",
    [Text.UTF8Encoding]::new($false))
$fields.GetEnumerator() | ForEach-Object {
    '{0}={1}' -f $_.Key, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8
Get-Content -LiteralPath $resultTextPath
if (-not $gatePassed) { exit 1 }
