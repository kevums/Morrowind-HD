[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1216-rsx-software-cursor-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 300,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 150,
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
$baseRunner = Join-Path $PSScriptRoot `
    'run-world-phase-timing-rpcs3-wp1211.ps1'
$expectedEboot = `
    'fca7fbf5ad81849658383bc303656d20cbe232f548af773bb856b1144cc5cb29'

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
        '-ExpectedStageWorkPackage', 'WP-1216-RSX-SOFTWARE-CURSOR-CANDIDATE',
        '-RunnerWorkPackage', 'WP-1216',
        '-ResultWorkPackagePrefix', 'WP-1216')) {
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
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1216 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$enableMarkers = [regex]::Matches(
    $tty,
    'OPENMW_PS3_SOFTWARE_CURSOR schema=2 enabled=1 renderer=rsx_fixed_ui hardware_cursor=0').Count
$submitMarkers = [regex]::Matches(
    $tty,
    'OPENMW_PS3_SOFTWARE_CURSOR_SUBMIT schema=2 .* accepted=1').Count
$drawMatches = [regex]::Matches(
    $tty,
    'OPENMW_PS3_SOFTWARE_CURSOR_DRAW schema=2 stage=rsx_draw submitted=1 stereo_mrt=(?<mrt>[01]) .* count=6')
$drawMarkers = $drawMatches.Count
$monoDrawMarkers = @($drawMatches | Where-Object { $_.Groups['mrt'].Value -eq '0' }).Count
$stereoMrtDrawMarkers = @($drawMatches | Where-Object { $_.Groups['mrt'].Value -eq '1' }).Count
$cursorGate = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and $enableMarkers -gt 0 -and $submitMarkers -gt 0 `
    -and $drawMarkers -gt 0 -and [int]$result.fatal_lines -eq 0
$fields = [ordered]@{
    work_package = 'WP-1216-RSX-SOFTWARE-CURSOR-RPCS3'
    software_cursor_enable_markers = $enableMarkers
    software_cursor_submit_markers = $submitMarkers
    software_cursor_rsx_draw_markers = $drawMarkers
    software_cursor_mono_draw_markers = $monoDrawMarkers
    software_cursor_stereo_mrt_draw_markers = $stereoMrtDrawMarkers
    explicit_rsx_cursor_packet_gate_passed = $cursorGate
    physical_cursor_visibility_pending = $true
    inherited_world_phase_runner_exit_code = $baseExitCode
    passed = $cursorGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText(
    $resultPath,
    ($result | ConvertTo-Json -Depth 10) + "`n",
    [Text.UTF8Encoding]::new($false))
Write-Output (('WP1216_RSX_CURSOR enable={0} submit={1} draw={2} ' +
    'mono={3} stereo_mrt={4} passed={5}') -f
    $enableMarkers, $submitMarkers, $drawMarkers,
    $monoDrawMarkers, $stereoMrtDrawMarkers, $cursorGate)
if (-not $cursorGate) { exit 1 }
