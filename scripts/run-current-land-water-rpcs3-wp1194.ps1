[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1194-current-land-water-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 480,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 300,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [ValidatePattern('^WP-[0-9]+(-[A-Z0-9]+)*$')]
    [string] $ExpectedWorkPackage = 'WP-1194-CURRENT-LAND-WATER-VISUAL',
    [ValidatePattern('^WP-[0-9]+$')]
    [string] $RunnerWorkPackage = 'WP-1194',
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 =
        '5a127413ad140dbceec5bf2f11a6a1b90fcc4ef21fce85f08af6777a1dd67b82',
    [ValidateSet('true', 'false')]
    [string] $ExpectedDistantTerrain = 'false',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$expectedEboot = $ExpectedEbootSha256
$expectedSave = `
    '07c8dd42e2d728a291f64bb39e1dcbd0e08f607b64c4056d86c68d6236f00974'
$expectedSavePath = `
    '/dev_hdd0/game/OMWP00010/USRDIR/userdata/openmw/saves/player/Autosave.omwsave'
$identityPath = Join-Path $StageRoot 'result.json'
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
$save = Join-Path $StageRoot `
    'stage\USRDIR\userdata\openmw\saves\player\Autosave.omwsave'
$settingsPath = Join-Path $StageRoot 'stage\USRDIR\config\openmw\settings.cfg'
$sentinel = Join-Path $StageRoot `
    'stage\USRDIR\openmw\wp1194-current-land-water-visual.enabled'
foreach ($required in @(
        $Rpcs3Exe, $identityPath, $eboot, $save, $settingsPath, $sentinel)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1194 input is missing: $required"
    }
}
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
$settings = [IO.File]::ReadAllText($settingsPath)
$distantTerrainEnabled = $settings -match `
    '(?m)^distant terrain\s*=\s*true\s*$'
$expectedDistantTerrainEnabled = $ExpectedDistantTerrain -eq 'true'
if ($identity.work_package -ne $ExpectedWorkPackage `
        -or -not [bool]$identity.load_savegame_configured `
        -or $identity.load_savegame_path -ne $expectedSavePath `
        -or -not [bool]$identity.compact_water_grid_required `
        -or -not [bool]$identity.shared_water_frames_required `
        -or -not [bool]$identity.scalable_distant_objects_required `
        -or [bool]$identity.parked_wp1183_included `
        -or [bool]$identity.physical_ps3_evidence `
        -or (Get-FileHash -LiteralPath $eboot `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot `
        -or (Get-FileHash -LiteralPath $save `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedSave `
        -or $distantTerrainEnabled -ne $expectedDistantTerrainEnabled) {
    throw 'WP1194 stage identity drifted'
}
if (Test-Path -LiteralPath $EvidenceDirectory) {
    if (@(Get-ChildItem -LiteralPath $EvidenceDirectory -Force).Count -ne 0) {
        throw "WP1194 evidence directory must be new or empty: $EvidenceDirectory"
    }
}

$baseRunner = Join-Path $PSScriptRoot `
    'run-native-menu-action-trace-rpcs3-wp1171.ps1'
$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$helperOut = Join-Path ([IO.Path]::GetTempPath()) `
    ("wp1194-exterior-{0}.out" -f [guid]::NewGuid())
$helperErr = Join-Path ([IO.Path]::GetTempPath()) `
    ("wp1194-exterior-{0}.err" -f [guid]::NewGuid())
$helperArgs = @(
    ('"{0}"' -f (Join-Path $PSScriptRoot 'wp1194-vgamepad-exterior-entry.py')),
    '--handoff-marker', ('"{0}"' -f (Join-Path $rpcs3Root `
        'dev_hdd0\tmp\openmw_ps3_wp625_handoff_trace.txt')),
    '--module-root', ('"{0}"' -f (Join-Path $PSScriptRoot '..\.cache\wp1170-vgamepad')),
    '--timeout-seconds', [string]$TimeoutSeconds)
$waitForNativeWorld = $env:OPENMW_PS3_EXTERIOR_WAIT_FOR_WORLD -eq '1'
if ($waitForNativeWorld) {
    $helperArgs += @('--world-marker', ('"{0}"' -f (Join-Path $rpcs3Root `
        'dev_hdd0\tmp\openmw_ps3_wp790_native_world_active.txt')))
}
$helperProcess = Start-Process -FilePath (Get-Command python).Source `
    -ArgumentList $helperArgs -PassThru -WindowStyle Hidden `
    -RedirectStandardOutput $helperOut -RedirectStandardError $helperErr
$helperStartup = [Diagnostics.Stopwatch]::StartNew()
$readyDeadline = [DateTime]::UtcNow.AddSeconds(90)
$helperReady = $false
do {
    if ((Test-Path -LiteralPath $helperOut) -and
        (Get-Content -LiteralPath $helperOut -Raw) -match 'WP1194_EXTERIOR_HELPER_READY') {
        $helperReady = $true
        break
    }
    Start-Sleep -Milliseconds 100
} while (-not $helperProcess.HasExited -and [DateTime]::UtcNow -lt $readyDeadline)
if (-not $helperReady -or $helperProcess.HasExited) {
    if (-not $helperProcess.HasExited) { Stop-Process -Id $helperProcess.Id -Force }
    throw "WP1194 controller helper was not ready within 90 seconds. Logs: $helperOut ; $helperErr"
}
if ($env:OPENMW_PS3_EXTERIOR_PAD_PROFILE_OUTPUT -and
    -not (Test-Path -LiteralPath $env:OPENMW_PS3_EXTERIOR_PAD_PROFILE_OUTPUT -PathType Leaf)) {
    Stop-Process -Id $helperProcess.Id -Force
    throw 'WP1194 helper reported ready without creating the requested controller profile'
}
Write-Output ("WP1310_CONTROLLER_HELPER_READY elapsed_ms={0}" -f $helperStartup.ElapsedMilliseconds)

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
        '-ExpectedWorkPackage', $ExpectedWorkPackage,
        '-ExpectedEbootSha256', $expectedEboot,
        '-RunnerWorkPackage', $RunnerWorkPackage,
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
        throw "WP1194 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$saveRead = $tty -match 'Reading save file Autosave\.omwsave'
$waterGrid = $tty -match `
    'OPENMW_PS3_WP1188_COMPACT_WATER_GRID schema=1 prepared=1'
$sharedWater = $tty -match `
    'OPENMW_PS3_WP1192_SHARED_WATER_FRAMES schema=1 frames=32'
$distantQuality = $tty -match (
    'OPENMW_PS3_WP1191_DISTANT_OBJECT_QUALITY schema=1 percent=75 ' +
    'activation_radius=3072 retirement_radius=3584 resident_target=124')
$controllerUi = $tty -match `
    'OPENMW_PS3_WP1193_CONTROLLER_UI schema=1 .* resolved=1 bindings_unchanged=1'
$exteriorCell = $tty -match (
    'OPENMW_PS3_EXTERIOR_REFERENCE_STAGING schema=1 cell_x=16 cell_y=4' +
    '|OPENMW_PS3_WP1055_RACE_TRAVERSAL_STATE schema=1 .*' +
    'cell_type=exterior .*grid_x=16 grid_y=4')
$fatalLines = @($tty -split "`r?`n" | Where-Object {
    $_ -match 'std::bad_alloc|Segmentation fault|Aborted|ENOMEM|Fatal error:'
})
$runtimeBoundaryPassed = [bool]$result.renderer_handoff_ready `
    -and [bool]$result.engine_entry_observed `
    -and [bool]$result.required_content_loaded `
    -and [bool]$result.engine_loop_observed `
    -and [bool]$result.native_world_active_observed `
    -and [bool]$result.process_alive_after_grace `
    -and -not [bool]$result.timed_out `
    -and [int]$result.fatal_lines -eq 0
$gatePassed = $runtimeBoundaryPassed -and $saveRead -and $waterGrid `
    -and $sharedWater -and $distantQuality -and $controllerUi `
    -and $exteriorCell -and $fatalLines.Count -eq 0
$nativeWorldInputReady = $waitForNativeWorld -and (Test-Path $helperOut) `
    -and ([IO.File]::ReadAllText($helperOut).Contains('WP1296_EXTERIOR_HELPER_NATIVE_WORLD_READY'))
if ($waitForNativeWorld) {
    $gatePassed = $gatePassed -and $nativeWorldInputReady -and $helperProcess.HasExited `
        -and $helperProcess.ExitCode -eq 0
}
$fields = [ordered]@{
    work_package = $ExpectedWorkPackage
    base_runner_exit_code = $baseExitCode
    runtime_boundary_passed = $runtimeBoundaryPassed
    direct_save_read_observed = $saveRead
    compact_water_grid_observed = $waterGrid
    shared_water_frames_observed = $sharedWater
    balanced_distant_object_quality_observed = $distantQuality
    ps3_controller_ui_observed = $controllerUi
    exterior_cell_16_4_observed = $exteriorCell
    exterior_helper_wait_for_native_world = $waitForNativeWorld
    exterior_helper_native_world_ready = $nativeWorldInputReady
    exterior_helper_sha256 = (Get-FileHash (Join-Path $PSScriptRoot 'wp1194-vgamepad-exterior-entry.py') -Algorithm SHA256).Hash.ToLowerInvariant()
    distant_terrain_enabled = $distantTerrainEnabled
    visual_land_present = $null
    visual_water_present = $null
    visual_distant_objects_present = $null
    visual_water_occludes_land = $null
    visual_classification = 'pending_direct_window_inspection'
    physical_ps3_evidence = $false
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
