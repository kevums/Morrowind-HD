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
    '6650ae404ae2c9e7f7996d7d5953cabf5aca61d1a39be1a1092e64a6c7757802'
$expectedSavePath = `
    '/dev_hdd0/game/OMWP00010/USRDIR/userdata/openmw/saves/player/Autosave.omwsave'
$identityPath = Join-Path $StageRoot 'result.json'
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
$sentinel = Join-Path $StageRoot `
    'stage\USRDIR\openmw\wp1191-distant-object-quality.enabled'
foreach ($required in @($Rpcs3Exe, $identityPath, $eboot, $sentinel)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1191 input is missing: $required"
    }
}
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne 'WP-1191-DISTANT-OBJECT-QUALITY' `
        -or $identity.graphics_quality_preset -ne 'Balanced' `
        -or [int]$identity.distant_object_percent -ne 75 `
        -or -not [bool]$identity.load_savegame_configured `
        -or $identity.load_savegame_path -ne $expectedSavePath `
        -or [bool]$identity.native_menu_input_required `
        -or -not [bool]$identity.loaded_save_exterior_settling_required `
        -or -not [bool]$identity.wp1120_natural_control_required `
        -or -not [bool]$identity.compact_water_grid_required `
        -or [bool]$identity.parked_wp1183_included `
        -or (Get-FileHash -LiteralPath $eboot `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1191 stage identity drifted'
}
if (Test-Path -LiteralPath $EvidenceDirectory) {
    if (@(Get-ChildItem -LiteralPath $EvidenceDirectory -Force).Count -ne 0) {
        throw "WP1191 evidence directory must be new or empty: $EvidenceDirectory"
    }
}

$baseRunner = Join-Path $PSScriptRoot `
    'run-native-menu-action-trace-rpcs3-wp1171.ps1'
$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$helperOut = Join-Path ([IO.Path]::GetTempPath()) ("wp1191-exterior-{0}.out" -f [guid]::NewGuid())
$helperErr = Join-Path ([IO.Path]::GetTempPath()) ("wp1191-exterior-{0}.err" -f [guid]::NewGuid())
$helperArgs = @(
    ('"{0}"' -f (Join-Path $PSScriptRoot 'wp1191-vgamepad-exterior-entry.py')),
    '--handoff-marker', ('"{0}"' -f (Join-Path $rpcs3Root 'dev_hdd0\tmp\openmw_ps3_wp625_handoff_trace.txt')),
    '--module-root', ('"{0}"' -f (Join-Path $PSScriptRoot '..\.cache\wp1170-vgamepad')),
    '--timeout-seconds', [string]$TimeoutSeconds)
$helperProcess = Start-Process -FilePath (Get-Command python).Source `
    -ArgumentList $helperArgs -PassThru -WindowStyle Hidden `
    -RedirectStandardOutput $helperOut -RedirectStandardError $helperErr
$readyDeadline = [DateTime]::UtcNow.AddSeconds(20)
do { Start-Sleep -Milliseconds 100 } while (-not $helperProcess.HasExited `
    -and (-not (Test-Path $helperOut) -or (Get-Content $helperOut -Raw) -notmatch 'WP1191_EXTERIOR_HELPER_READY') `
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
        '-ExpectedWorkPackage', 'WP-1191-DISTANT-OBJECT-QUALITY',
        '-ExpectedEbootSha256', $expectedEboot,
        '-RunnerWorkPackage', 'WP-1191',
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
        throw "WP1191 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$qualityMarker = $tty -match (
    'OPENMW_PS3_WP1191_DISTANT_OBJECT_QUALITY schema=1 ' +
    'percent=75 activation_radius=3072 retirement_radius=3584 ' +
    'resident_target=124 near_radius=2048 far_natural_only=1 ' +
    'memory_floor=12582912')
$residencyMatches = [regex]::Matches(
    $tty,
    'OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE schema=1 ' +
    'activation_radius=3072\.0 retirement_radius=3584\.0')
$waterMarker = $tty -match `
    'OPENMW_PS3_WP1188_COMPACT_WATER_GRID schema=1 prepared=1'
$loadMarker = $tty -match `
    'OPENMW_PS3_WP1187_LOADED_SAVE_EXTERIOR_SETTLING schema=2 armed=1 source=load_game'
$saveRead = $tty -match 'Reading save file Autosave\.omwsave'
$fatalLines = @($tty -split "`r?`n" | Where-Object {
    $_ -match 'std::bad_alloc|Segmentation fault|Aborted|ENOMEM'
})
$runtimeBoundaryPassed = [bool]$result.renderer_handoff_ready `
    -and [bool]$result.engine_entry_observed `
    -and [bool]$result.required_content_loaded `
    -and [bool]$result.engine_loop_observed `
    -and [bool]$result.process_alive_after_grace `
    -and -not [bool]$result.timed_out `
    -and [int]$result.fatal_lines -eq 0
$gatePassed = $runtimeBoundaryPassed -and $saveRead -and $qualityMarker `
    -and $residencyMatches.Count -gt 0 -and $waterMarker -and $loadMarker `
    -and $fatalLines.Count -eq 0
$fields = [ordered]@{
    work_package = 'WP-1191-DISTANT-OBJECT-QUALITY'
    base_runner_exit_code = $baseExitCode
    runtime_boundary_passed = $runtimeBoundaryPassed
    direct_save_read_observed = $saveRead
    balanced_quality_marker_observed = $qualityMarker
    distant_object_percent = 75
    distant_activation_radius = 3072
    distant_retirement_radius = 3584
    distant_resident_target = 124
    near_mixed_detail_radius = 2048
    balanced_residency_updates = $residencyMatches.Count
    compact_water_grid_observed = $waterMarker
    loaded_save_exterior_observed = $loadMarker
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
