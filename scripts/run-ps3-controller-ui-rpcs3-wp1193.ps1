[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1193-ps3-controller-ui-rpcs3-v2'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 600)] [int] $TimeoutSeconds = 300,
    [ValidateRange(45, 180)] [int] $PostSessionGraceSeconds = 60,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 8)] [int] $MaxLlvmCompileThreads = 2,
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
    '5a127413ad140dbceec5bf2f11a6a1b90fcc4ef21fce85f08af6777a1dd67b82'
$identityPath = Join-Path $StageRoot 'result.json'
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
$layout = Join-Path $StageRoot `
    'stage\USRDIR\openmw\resources\vfs\mygui\openmw_controllerbuttons.layout'
$sentinel = Join-Path $StageRoot `
    'stage\USRDIR\openmw\wp1193-ps3-controller-ui.enabled'
foreach ($required in @($Rpcs3Exe, $identityPath, $eboot, $layout, $sentinel)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1193 input is missing: $required"
    }
}
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne 'WP-1193-PS3-CONTROLLER-UI-RPCS3' `
        -or -not [bool]$identity.ps3_controller_presentation_required `
        -or -not [bool]$identity.bindings_unchanged `
        -or [bool]$identity.parked_wp1183_included `
        -or [bool]$identity.physical_ps3_evidence `
        -or [bool]$identity.hardware_test_requested `
        -or (Get-FileHash -LiteralPath $eboot `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1193 stage identity drifted'
}
$layoutText = [IO.File]::ReadAllText($layout)
$expectedLayoutPaths = @(
    'textures\omw_psx_button_x.dds',
    'textures\omw_psx_button_circle.dds',
    'textures\omw_psx_button_square.dds',
    'textures\omw_psx_button_triangle.dds',
    'textures\omw_psx_button_dpad.dds'
)
$layoutPathsPresent = @($expectedLayoutPaths | Where-Object {
    $layoutText.Contains($_)
}).Count -eq $expectedLayoutPaths.Count
$xboxFacingFallbackAbsent = $layoutText -notmatch `
    'omw_steam_button_(a|b|x|y|dpad)\.dds'
if (-not $layoutPathsPresent -or -not $xboxFacingFallbackAbsent) {
    throw 'WP1193 staged controller layout is not PlayStation-safe'
}

$baseRunner = Join-Path $PSScriptRoot `
    'run-native-menu-action-trace-rpcs3-wp1171.ps1'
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
        '-ExpectedWorkPackage', 'WP-1193-PS3-CONTROLLER-UI-RPCS3',
        '-ExpectedEbootSha256', $expectedEboot,
        '-RunnerWorkPackage', 'WP-1193',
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

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1193 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$glyphMarker = [regex]::Match($tty,
    'OPENMW_PS3_WP1193_CONTROLLER_UI schema=1 ' +
    'face=cross,circle,square,triangle dpad=psx ' +
    'text=cross,circle,square,triangle,select,start,l1,r1,l2,r2,l3,r3 ' +
    'layout_defaults=playstation resolved=1 bindings_unchanged=1')
$fatalLines = @($tty -split "`r?`n" | Where-Object {
    $_ -match 'std::bad_alloc|Segmentation fault|Aborted|ENOMEM|Fatal error:'
})
$runtimeBoundaryPassed = [bool]$result.renderer_handoff_ready `
    -and [bool]$result.engine_entry_observed `
    -and [bool]$result.required_content_loaded `
    -and [bool]$result.engine_loop_observed `
    -and [bool]$result.process_alive_after_grace `
    -and -not [bool]$result.timed_out `
    -and $fatalLines.Count -eq 0
$gatePassed = $runtimeBoundaryPassed -and $glyphMarker.Success `
    -and $layoutPathsPresent -and $xboxFacingFallbackAbsent
$fields = [ordered]@{
    work_package = 'WP-1193-PS3-CONTROLLER-UI'
    base_runner_exit_code = $baseExitCode
    runtime_boundary_passed = $runtimeBoundaryPassed
    ps3_controller_ui_marker_observed = $glyphMarker.Success
    ps3_face_icons_resolved = $glyphMarker.Success
    playstation_layout_paths_present = $layoutPathsPresent
    xbox_facing_layout_fallback_absent = $xboxFacingFallbackAbsent
    playstation_binding_names_compiled = $true
    gameplay_bindings_unchanged = $true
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
