[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [Parameter(Mandatory = $true)]
    [string] $AnchorExe,

    [Parameter(Mandatory = $true)]
    [string] $PythonExe,

    [ValidateRange(60, 900)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 300)]
    [int] $PostSessionGraceSeconds = 300,

    [ValidateSet('--stock-world-lifecycle-delayed',
        '--stock-world-lifecycle-current-delayed',
        '--stock-world-lifecycle-exterior-settled',
        '--stock-world-lifecycle-exterior-confirmed')]
    [string] $AnchorMode = '--stock-world-lifecycle-delayed',

    [switch] $UsePpuInterpreter
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-remote-lifecycle-rpcs3-wp897.ps1'
$verifier = Join-Path (Split-Path -Parent $PSScriptRoot) `
    'tools\verify_remote_actor_ab_frames_wp898.py'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$AnchorExe = [IO.Path]::GetFullPath($AnchorExe)
$PythonExe = [IO.Path]::GetFullPath($PythonExe)
foreach ($required in @($Rpcs3Exe, $Eboot, $AnchorExe, $PythonExe, $verifier)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required file is missing: $required"
    }
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestArtifacts = [ordered]@{
    'guest-remote-actor-suppress.request' = Join-Path $rpcs3Root `
        'dev_hdd0\tmp\openmw_ps3_wp898_remote_actor_suppress.request'
    'guest-remote-actor-suppressed-render.txt' = Join-Path $rpcs3Root `
        'dev_hdd0\tmp\openmw_ps3_wp898_remote_actor_suppressed_render.txt'
    'guest-remote-actor-present.txt' = Join-Path $rpcs3Root `
        'dev_hdd0\tmp\openmw_ps3_wp898_remote_actor_present.txt'
    'guest-remote-actor-present.ppm' = Join-Path $rpcs3Root `
        'dev_hdd0\tmp\openmw_ps3_wp898_remote_actor_present.ppm'
    'guest-remote-actor-absent.txt' = Join-Path $rpcs3Root `
        'dev_hdd0\tmp\openmw_ps3_wp898_remote_actor_absent.txt'
    'guest-remote-actor-absent.ppm' = Join-Path $rpcs3Root `
        'dev_hdd0\tmp\openmw_ps3_wp898_remote_actor_absent.ppm'
    'guest-remote-actor-ab.txt' = Join-Path $rpcs3Root `
        'dev_hdd0\tmp\openmw_ps3_wp898_remote_actor_ab.txt'
}
foreach ($path in $guestArtifacts.Values) {
    Remove-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue
}

$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-AnchorExe', $AnchorExe,
    '-AnchorMode', $AnchorMode,
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}
$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

if (Test-Path -LiteralPath $EvidenceDirectory -PathType Container) {
    foreach ($entry in $guestArtifacts.GetEnumerator()) {
        if (Test-Path -LiteralPath $entry.Value -PathType Leaf) {
            Copy-Item -LiteralPath $entry.Value `
                -Destination (Join-Path $EvidenceDirectory $entry.Key) -Force
        }
    }
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-898 base evidence is incomplete: $resultPath"
}

function Read-Evidence([string] $Name) {
    $path = Join-Path $EvidenceDirectory $Name
    if (Test-Path -LiteralPath $path -PathType Leaf) {
        return [string](Get-Content -LiteralPath $path -Raw)
    }
    return ''
}

$ttyText = Read-Evidence 'TTY.log'
$updateRenderText = Read-Evidence 'guest-remote-actor-update-render.txt'
$suppressedRenderText = Read-Evidence 'guest-remote-actor-suppressed-render.txt'
$presentText = Read-Evidence 'guest-remote-actor-present.txt'
$absentText = Read-Evidence 'guest-remote-actor-absent.txt'
$abText = Read-Evidence 'guest-remote-actor-ab.txt'
$presentImage = Join-Path $EvidenceDirectory 'guest-remote-actor-present.ppm'
$absentImage = Join-Path $EvidenceDirectory 'guest-remote-actor-absent.ppm'

$updatePattern = [regex]::new(
    'OPENMW_PS3_TES3MP_REMOTE_ACTOR_UPDATE_RENDER schema=1 ' +
    'visited=(?<visited>[0-9]+) submitted=(?<submitted>[0-9]+) ' +
    'geometry_uploads=(?<uploads>[0-9]+) passed=1 ' +
    'first_sequence=(?<sequence>[0-9]+) ' +
    'first_matrix_hash=(?<matrix>[0-9a-fA-F]{16}) ' +
    'first_projection_hash=(?<projection>[0-9a-fA-F]{16}) ' +
    'diagnostic_draws=(?<diagnostic_draws>[0-9]+) ' +
    'diagnostic_texture_uploads=(?<diagnostic_uploads>[0-9]+)')
$updateMatch = $updatePattern.Match($updateRenderText)
$suppressedPattern = [regex]::new(
    'OPENMW_PS3_TES3MP_REMOTE_ACTOR_SUPPRESSED_RENDER schema=1 ' +
    'suppressed=1 first_sequence=(?<sequence>[0-9]+) ' +
    'first_matrix_hash=(?<matrix>[0-9a-fA-F]{16}) ' +
    'first_projection_hash=(?<projection>[0-9a-fA-F]{16}) passed=1')
$suppressedMatch = $suppressedPattern.Match($suppressedRenderText)
$projectionStable = $updateMatch.Success -and $suppressedMatch.Success `
    -and $updateMatch.Groups['sequence'].Value -eq `
        $suppressedMatch.Groups['sequence'].Value `
    -and $updateMatch.Groups['projection'].Value.ToLowerInvariant() -eq `
        $suppressedMatch.Groups['projection'].Value.ToLowerInvariant()
$fullMatrixStable = $updateMatch.Success -and $suppressedMatch.Success `
    -and $updateMatch.Groups['matrix'].Value.ToLowerInvariant() -eq `
        $suppressedMatch.Groups['matrix'].Value.ToLowerInvariant()
$diagnosticHighlightPassed = $updateMatch.Success `
    -and [uint64]$updateMatch.Groups['diagnostic_draws'].Value -gt 0 `
    -and [uint64]$updateMatch.Groups['diagnostic_uploads'].Value -eq 1

$readbackPattern = [regex]::new(
    'OPENMW_PS3_NATIVE_WORLD_READBACK schema=2 status=captured ' +
    'width=(?<width>[0-9]+) height=(?<height>[0-9]+) .*' +
    'image_written=1 passed=1')
$presentMatch = $readbackPattern.Match($presentText)
$absentMatch = $readbackPattern.Match($absentText)
$readbacksPassed = $presentMatch.Success -and $absentMatch.Success `
    -and $presentMatch.Groups['width'].Value -eq `
        $absentMatch.Groups['width'].Value `
    -and $presentMatch.Groups['height'].Value -eq `
        $absentMatch.Groups['height'].Value `
    -and (Test-Path -LiteralPath $presentImage -PathType Leaf) `
    -and (Test-Path -LiteralPath $absentImage -PathType Leaf)

$abPattern = [regex]::new(
    'OPENMW_PS3_TES3MP_REMOTE_ACTOR_AB schema=1 present=1 absent=1 ' +
    'buffer=(?<buffer>[0-9]+) suppress_removed=1 passed=1')
$abPassed = $abPattern.IsMatch($abText) -and $abPattern.IsMatch($ttyText)
$presentTtyPassed = $ttyText -like `
    '*OPENMW_PS3_TES3MP_REMOTE_ACTOR_AB_CAPTURE schema=1 phase=present*captured=1 suppress_requested=1*'
$suppressedTtyPassed = $suppressedPattern.IsMatch($ttyText)

$verificationPath = Join-Path $EvidenceDirectory `
    'remote-actor-ab-verification.json'
$verifierExitCode = 1
if ($readbacksPassed) {
    & $PythonExe $verifier --present $presentImage --absent $absentImage `
        --output $verificationPath
    $verifierExitCode = $LASTEXITCODE
}
$verification = if (Test-Path -LiteralPath $verificationPath -PathType Leaf) {
    Get-Content -LiteralPath $verificationPath -Raw | ConvertFrom-Json
} else { $null }
$pixelsPassed = $verifierExitCode -eq 0 -and $null -ne $verification `
    -and [bool]$verification.passed

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$basePassed = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and [bool]$result.wp897_gate_passed `
    -and [bool]$result.stock_server_preserved
$gatePassed = $basePassed -and $projectionStable `
    -and $diagnosticHighlightPassed -and $readbacksPassed `
    -and $abPassed -and $presentTtyPassed -and $suppressedTtyPassed `
    -and $pixelsPassed

$result.work_package = 'WP-898'
$fields = [ordered]@{
    base_runner_exit_code = $baseExitCode
    wp897_base_gate_passed = $basePassed
    remote_actor_ab_projection_stable = $projectionStable
    remote_actor_ab_full_matrix_stable = $fullMatrixStable
    remote_actor_ab_diagnostic_highlight_passed = $diagnosticHighlightPassed
    remote_actor_ab_first_sequence = $(
        if ($updateMatch.Success) {
            [uint64]$updateMatch.Groups['sequence'].Value
        } else { 0 })
    remote_actor_ab_first_matrix_hash = $(
        if ($updateMatch.Success) {
            $updateMatch.Groups['matrix'].Value.ToLowerInvariant()
        } else { '' })
    remote_actor_ab_first_projection_hash = $(
        if ($updateMatch.Success) {
            $updateMatch.Groups['projection'].Value.ToLowerInvariant()
        } else { '' })
    remote_actor_ab_diagnostic_draws = $(if ($updateMatch.Success) {
        [uint64]$updateMatch.Groups['diagnostic_draws'].Value } else { 0 })
    remote_actor_ab_present_marker_passed = $presentMatch.Success
    remote_actor_ab_absent_marker_passed = $absentMatch.Success
    remote_actor_ab_readbacks_passed = $readbacksPassed
    remote_actor_ab_result_passed = $abPassed
    remote_actor_ab_present_tty_passed = $presentTtyPassed
    remote_actor_ab_suppressed_tty_passed = $suppressedTtyPassed
    remote_actor_ab_verifier_exit_code = $verifierExitCode
    remote_actor_ab_pixels_passed = $pixelsPassed
    remote_actor_ab_width = $(if ($null -ne $verification) {
        [uint32]$verification.width } else { 0 })
    remote_actor_ab_height = $(if ($null -ne $verification) {
        [uint32]$verification.height } else { 0 })
    remote_actor_ab_differing_pixels = $(if ($null -ne $verification) {
        [uint64]$verification.differing_pixels } else { 0 })
    remote_actor_ab_rgb_absolute_delta = $(if ($null -ne $verification) {
        [uint64]$verification.rgb_absolute_delta } else { 0 })
    remote_actor_ab_world_region_fraction = $(if ($null -ne $verification) {
        [double]$verification.world_region_fraction } else { 0.0 })
    remote_actor_ab_present_sha256 = $(if ($null -ne $verification) {
        [string]$verification.present_sha256 } else { '' })
    remote_actor_ab_absent_sha256 = $(if ($null -ne $verification) {
        [string]$verification.absent_sha256 } else { '' })
    wp898_gate_passed = $gatePassed
    wp898_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $gatePassed
$result | ConvertTo-Json -Depth 5 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP898_OWNED_GOTY_REMOTE_ACTOR_AB base={0} projection={1} ' +
    'highlight={2} readbacks={3} pixels={4} differing={5} ' +
    'server_preserved={6} gate={7}') -f
    [int]$basePassed,
    [int]$projectionStable,
    [int]$diagnosticHighlightPassed,
    [int]$readbacksPassed,
    [int]$pixelsPassed,
    [uint64]$(if ($null -ne $verification) {
        $verification.differing_pixels } else { 0 }),
    [int][bool]$result.stock_server_preserved,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
