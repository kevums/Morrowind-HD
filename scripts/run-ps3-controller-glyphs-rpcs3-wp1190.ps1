[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [Parameter(Mandatory = $true)] [string] $StageRoot,
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(60, 1200)] [int] $TimeoutSeconds = 600,
    [ValidateRange(30, 1200)] [int] $PostSessionGraceSeconds = 45,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(1, 8)] [int] $MaxLlvmCompileThreads = 2,
    [string] $ExpectedWorkPackage = 'WP-1190-PS3-CONTROLLER-GLYPHS',
    [string] $ExpectedEbootSha256 = `
        '75ffef12b8f0194bc24c0f856304b595b7197166bea51af2287456e48c4e149d',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$stage = Join-Path $StageRoot 'stage'
$eboot = Join-Path $stage 'USRDIR\EBOOT.BIN'
$identityPath = Join-Path $StageRoot 'result.json'
$sentinel = Join-Path $stage `
    'USRDIR\openmw\wp1182-post-chargen-visible-ui.enabled'
foreach ($required in @($Rpcs3Exe, $eboot, $identityPath, $sentinel)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1190 input is missing: $required"
    }
}
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
$expectedEboot = $ExpectedEbootSha256.ToLowerInvariant()
if ($identity.work_package -ne $ExpectedWorkPackage `
        -or -not [bool]$identity.ps3_controller_presentation_required `
        -or -not [bool]$identity.bindings_unchanged `
        -or [bool]$identity.parked_wp1183_included `
        -or [bool]$identity.physical_ps3_evidence `
        -or [bool]$identity.hardware_test_requested `
        -or (Get-FileHash -LiteralPath $eboot `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1190 stage identity drifted'
}

if (Test-Path -LiteralPath $EvidenceDirectory) {
    if (@(Get-ChildItem -LiteralPath $EvidenceDirectory -Force).Count -ne 0) {
        throw "WP1190 evidence directory must be new or empty: $EvidenceDirectory"
    }
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestGameRoot = Join-Path $rpcs3Root 'dev_hdd0\game'
$guestTitle = Join-Path $guestGameRoot 'OMWP00010'
$stageFull = [IO.Path]::GetFullPath($stage)
$redirectedGuestTitles = @()
$packagesRoot = Join-Path $env:LOCALAPPDATA 'Packages'
if (Test-Path -LiteralPath $packagesRoot -PathType Container) {
    $rpcs3Leaf = Split-Path -Leaf $rpcs3Root
    $redirectedGuestTitles = @(Get-ChildItem -LiteralPath $packagesRoot `
        -Directory -Filter 'OpenAI.Codex_*' -ErrorAction SilentlyContinue |
        ForEach-Object {
            Join-Path $_.FullName `
                "LocalCache\Local\$rpcs3Leaf\dev_hdd0\game\OMWP00010"
        })
}

function Remove-ExactStageJunction([string] $Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return }
    $item = Get-Item -LiteralPath $Path -Force
    $rawTarget = [string]@($item.Target)[0]
    if (-not $rawTarget -and $item.Attributes.HasFlag(
            [IO.FileAttributes]::ReparsePoint)) {
        # Codex app virtualization can leave a transient logical proxy after
        # its concrete LocalCache junction has already been removed.
        return
    }
    $target = [IO.Path]::GetFullPath($rawTarget)
    if ($item.LinkType -ne 'Junction' -or -not $target.Equals(
            $stageFull, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Refusing to remove unexpected RPCS3 title path: $Path"
    }
    [IO.Directory]::Delete($Path)
}

foreach ($redirectedTitle in $redirectedGuestTitles) {
    if (Test-Path -LiteralPath $redirectedTitle) {
        $redirectedItem = Get-Item -LiteralPath $redirectedTitle -Force
        $redirectedTarget = [string]@($redirectedItem.Target)[0]
        if ($redirectedItem.LinkType -eq 'Junction' -and $redirectedTarget `
                -and [IO.Path]::GetFullPath($redirectedTarget).Equals(
                    $stageFull, [StringComparison]::OrdinalIgnoreCase)) {
            [IO.Directory]::Delete($redirectedTitle)
        }
        else {
            throw "RPCS3 OMWP00010 already exists: $redirectedTitle"
        }
    }
}
if (Test-Path -LiteralPath $guestTitle) {
    throw "RPCS3 OMWP00010 already exists: $guestTitle"
}

$junctionCreated = $false
$shellExitCode = 1
try {
    New-Item -ItemType Directory -Path $guestGameRoot -Force | Out-Null
    $junction = New-Item -ItemType Junction -Path $guestTitle -Target $stageFull
    $junctionCreated = $true
    $verifiedJunction = $false
    foreach ($candidate in @($junction) + @($redirectedGuestTitles |
            Where-Object { Test-Path -LiteralPath $_ } |
            ForEach-Object { Get-Item -LiteralPath $_ -Force })) {
        $candidateTarget = [string]@($candidate.Target)[0]
        if ($candidate.LinkType -eq 'Junction' -and $candidateTarget `
                -and [IO.Path]::GetFullPath($candidateTarget).Equals(
                    $stageFull, [StringComparison]::OrdinalIgnoreCase)) {
            $verifiedJunction = $true
            break
        }
    }
    if (-not $verifiedJunction) {
        throw 'WP1190 title junction drifted'
    }

    $shellRunner = Join-Path $PSScriptRoot 'run-game-shell-rpcs3-wp705.ps1'
    $hostExe = (Get-Process -Id $PID).Path
    $startInfo = [Diagnostics.ProcessStartInfo]::new()
    $startInfo.FileName = $hostExe
    $startInfo.UseShellExecute = $false
    $startInfo.RedirectStandardOutput = $true
    $startInfo.RedirectStandardError = $true
    foreach ($argument in @(
            '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $shellRunner,
            '-Rpcs3Exe', $Rpcs3Exe,
            '-Eboot', $eboot,
            '-EvidenceDirectory', $EvidenceDirectory,
            '-TimeoutSeconds', [string]$TimeoutSeconds,
            '-PostSessionGraceSeconds', [string]$PostSessionGraceSeconds,
            '-WorkPackage', 'WP-1190',
            '-RequiredContentFile', 'Morrowind.esm',
            '-ExpectedSessionMode', 'SinglePlayer',
            '-PpuDecoder', $PpuDecoder,
            '-MaxLlvmCompileThreads', [string]$MaxLlvmCompileThreads,
            '-UseVideoRenderer', '-RequireRendererHandoff', '-RequireEngineLoop')) {
        [void]$startInfo.ArgumentList.Add([string]$argument)
    }
    if ($ShowWindow) {
        [void]$startInfo.ArgumentList.Add('-ShowWindow')
    }
    $shellProcess = [Diagnostics.Process]::Start($startInfo)
    $shellStdoutTask = $shellProcess.StandardOutput.ReadToEndAsync()
    $shellStderrTask = $shellProcess.StandardError.ReadToEndAsync()
    $shellProcess.WaitForExit()
    $shellExitCode = $shellProcess.ExitCode
    $shellStdout = $shellStdoutTask.GetAwaiter().GetResult()
    $shellStderr = $shellStderrTask.GetAwaiter().GetResult()
    if ($shellStdout) { Write-Output $shellStdout }
    if ($shellStderr) { Write-Error $shellStderr -ErrorAction Continue }
}
finally {
    if ($junctionCreated) {
        foreach ($redirectedTitle in $redirectedGuestTitles) {
            Remove-ExactStageJunction $redirectedTitle
        }
        Remove-ExactStageJunction $guestTitle
    }
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1190 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$glyphMarker = [regex]::Match($tty,
    'OPENMW_PS3_WP1190_CONTROLLER_GLYPHS schema=1 ' +
    'platform=ps3 presentation=playstation ' +
    'face=cross,circle,square,triangle dpad=psx ' +
    'shoulders=l1,r1 triggers=l2,r2 bindings_unchanged=1')
$fatalLines = @($tty -split "`r?`n" | Where-Object {
    $_ -match 'std::bad_alloc|Segmentation fault|Aborted'
})
$runtimeBoundaryPassed = [bool]$result.renderer_handoff_ready `
    -and [bool]$result.engine_entry_observed `
    -and [bool]$result.required_content_loaded `
    -and [bool]$result.engine_loop_observed `
    -and [bool]$result.process_alive_after_grace `
    -and -not [bool]$result.timed_out `
    -and [int]$result.fatal_lines -eq 0
$gatePassed = $runtimeBoundaryPassed -and $glyphMarker.Success `
    -and $fatalLines.Count -eq 0

$fields = [ordered]@{
    work_package = 'WP-1190-PS3-CONTROLLER-GLYPHS'
    base_runner_exit_code = $shellExitCode
    base_runner_passed = [bool]$result.passed
    runtime_boundary_passed = $runtimeBoundaryPassed
    ps3_controller_glyph_marker_observed = $glyphMarker.Success
    ps3_controller_presentation = 'playstation'
    face_glyphs = 'cross,circle,square,triangle'
    dpad_glyphs = 'psx'
    shoulder_glyphs = 'l1,r1'
    trigger_glyphs = 'l2,r2'
    bindings_unchanged = $true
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
