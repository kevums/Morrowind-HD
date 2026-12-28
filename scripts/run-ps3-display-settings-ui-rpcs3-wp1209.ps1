[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1209-ps3-display-settings-ui-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 300,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 150,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 = `
        'ab9c18435a0c6888831a422c94a852d2fd26999c82486602df7780d4a89363d0',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $ExpectedStageWorkPackage = `
        'WP-1209-PS3-DISPLAY-SETTINGS-UI-CANDIDATE',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $RunnerWorkPackage = 'WP-1209',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $ResultWorkPackagePrefix = 'WP-1209',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot `
    'run-ps3-resolved-distant-model-cache-rpcs3-wp1208.ps1'
$expectedEboot = $ExpectedEbootSha256
$expectedStageWorkPackage = $ExpectedStageWorkPackage
$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$recordPath = Join-Path $rpcs3Root `
    'dev_hdd0\home\00000001\savedata\OPENMWPS3-INPUT\INPUTCFG'
$recordTool = Join-Path $PSScriptRoot `
    '..\tools\write_ps3_pregame_display_record_wp1209.py'
foreach ($required in @($Rpcs3Exe, $baseRunner, $recordPath, $recordTool)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1209 input is missing: $required"
    }
}

$stageResultPath = Join-Path $StageRoot 'result.json'
$layoutPath = Join-Path $StageRoot `
    'stage\USRDIR\openmw\resources\vfs\mygui\openmw_settings_window.layout'
$stageResult = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$layout = [string](Get-Content -LiteralPath $layoutPath -Raw)
$layoutContract = [bool]$stageResult.ps3_display_settings_ui `
    -and $stageResult.display_profile_choice_count -eq 5 `
    -and $stageResult.stereo_depth_minimum_step -eq 0 `
    -and $stageResult.stereo_depth_maximum_step -eq 20 `
    -and $layout -match 'name="Ps3DisplayTab"' `
    -and ([regex]::Matches($layout, 'name="Ps3DisplayProfile"').Count -eq 1) `
    -and ([regex]::Matches($layout, 'name="Ps3StereoDepth"').Count -eq 1) `
    -and $layout -match '720p / 30 Frame Packed 3D'

$originalRecord = [IO.File]::ReadAllBytes($recordPath)
$originalRecordHash = (Get-FileHash -LiteralPath $recordPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$baseExitCode = 1
$stdout = ''
$stderr = ''
$recordAudit = $null
try {
    $python = (Get-Command python).Source
    $recordAuditText = & $python $recordTool `
        --input $recordPath --output $recordPath `
        --profile side-by-side-1080p30 --depth-step 10
    if ($LASTEXITCODE -ne 0) {
        throw 'WP1209 failed to write the diagnostic display record'
    }
    $recordAudit = $recordAuditText | ConvertFrom-Json
    if ([int]$recordAudit.profile_code -ne 4 `
            -or [int]$recordAudit.depth_step -ne 10) {
        throw 'WP1209 display-record audit drifted'
    }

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
            '-ExpectedStageWorkPackage', $expectedStageWorkPackage,
            '-RunnerWorkPackage', $RunnerWorkPackage,
            '-ResultWorkPackagePrefix', $ResultWorkPackagePrefix)) {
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
}
finally {
    [IO.File]::WriteAllBytes($recordPath, $originalRecord)
}
$restoredRecordHash = (Get-FileHash -LiteralPath $recordPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$recordRestored = $restoredRecordHash -eq $originalRecordHash
if ($stdout) { Write-Output $stdout }
if ($stderr) { Write-Error $stderr -ErrorAction Continue }

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1209 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$bootProfileObserved = $tty -match `
    'OPENMW_PS3_NATIVE_BOOT_PROFILE_READY schema=1 .*display_profile=4 stereo_depth=10 '
$openMwUiSurvived = [bool]$result.engine_loop_observed `
    -and [bool]$result.ps3_controller_ui_observed `
    -and [int]$result.fatal_lines -eq 0
$gatePassed = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and $layoutContract -and $bootProfileObserved -and $openMwUiSurvived `
    -and $recordRestored
$fields = [ordered]@{
    work_package = "$ResultWorkPackagePrefix-PS3-DISPLAY-SETTINGS-UI-RPCS3"
    ps3_display_settings_layout_contract_passed = $layoutContract
    ps3_display_profile_choices = 5
    ps3_stereo_depth_steps = 21
    diagnostic_saved_display_profile = [int]$recordAudit.profile_code
    diagnostic_saved_stereo_depth_step = [int]$recordAudit.depth_step
    ps3_display_boot_profile_observed = $bootProfileObserved
    original_pregame_record_sha256 = $originalRecordHash
    restored_pregame_record_sha256 = $restoredRecordHash
    pregame_record_restored = $recordRestored
    ps3_openmw_ui_runtime_survived = $openMwUiSurvived
    settings_change_requires_restart = $true
    settings_savedata_interaction_physically_pending = $true
    wp1208_resolved_model_cache_runner_exit_code = $baseExitCode
    ps3_display_settings_gate_passed = $gatePassed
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
} | Set-Content -LiteralPath (Join-Path $EvidenceDirectory `
    'ps3-display-settings-result.txt') -Encoding utf8
Write-Output (('{0}_DISPLAY_SETTINGS layout={1} choices=5 ' +
    'depth_steps=21 boot={2} ui_survived={3} passed={4}') -f
    $RunnerWorkPackage, $layoutContract, $bootProfileObserved,
    $openMwUiSurvived, $gatePassed)
if (-not $gatePassed) { exit 1 }
