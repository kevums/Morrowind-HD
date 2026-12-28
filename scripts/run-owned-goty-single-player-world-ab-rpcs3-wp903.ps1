[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [Parameter(Mandatory = $true)]
    [string] $PythonExe,

    [ValidateRange(60, 900)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 300)]
    [int] $PostSessionGraceSeconds = 300,

    [switch] $UsePpuInterpreter
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-session-visible-world-rpcs3-wp895.ps1'
$verifier = Join-Path (Split-Path -Parent $PSScriptRoot) `
    'tools\verify_single_player_world_frames_wp903.py'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$PythonExe = [IO.Path]::GetFullPath($PythonExe)
foreach ($required in @($Rpcs3Exe, $Eboot, $PythonExe, $verifier)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required file is missing: $required"
    }
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestArtifacts = [ordered]@{
    'guest-single-player-world-ready.txt' = Join-Path $rpcs3Root `
        'dev_hdd0\tmp\openmw_ps3_wp903_single_player_world_ready.txt'
    'guest-single-player-world-suppress.request' = Join-Path $rpcs3Root `
        'dev_hdd0\tmp\openmw_ps3_wp903_single_player_world_suppress.request'
    'guest-single-player-world-suppressed.txt' = Join-Path $rpcs3Root `
        'dev_hdd0\tmp\openmw_ps3_wp903_single_player_world_suppressed.txt'
    'guest-single-player-world-present.txt' = Join-Path $rpcs3Root `
        'dev_hdd0\tmp\openmw_ps3_wp903_single_player_world_present.txt'
    'guest-single-player-world-present.ppm' = Join-Path $rpcs3Root `
        'dev_hdd0\tmp\openmw_ps3_wp903_single_player_world_present.ppm'
    'guest-single-player-world-absent.txt' = Join-Path $rpcs3Root `
        'dev_hdd0\tmp\openmw_ps3_wp903_single_player_world_absent.txt'
    'guest-single-player-world-absent.ppm' = Join-Path $rpcs3Root `
        'dev_hdd0\tmp\openmw_ps3_wp903_single_player_world_absent.ppm'
    'guest-single-player-world-ab.txt' = Join-Path $rpcs3Root `
        'dev_hdd0\tmp\openmw_ps3_wp903_single_player_world_ab.txt'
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
    '-ExpectedSessionMode', 'SinglePlayer',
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
    throw "WP-903 base evidence is incomplete: $resultPath"
}
function Read-Evidence([string] $Name) {
    $path = Join-Path $EvidenceDirectory $Name
    if (Test-Path -LiteralPath $path -PathType Leaf) {
        return [string](Get-Content -LiteralPath $path -Raw)
    }
    return ''
}
$ttyText = Read-Evidence 'TTY.log'
$readyText = Read-Evidence 'guest-single-player-world-ready.txt'
$suppressedText = Read-Evidence 'guest-single-player-world-suppressed.txt'
$presentText = Read-Evidence 'guest-single-player-world-present.txt'
$absentText = Read-Evidence 'guest-single-player-world-absent.txt'
$abText = Read-Evidence 'guest-single-player-world-ab.txt'
$presentImage = Join-Path $EvidenceDirectory 'guest-single-player-world-present.ppm'
$absentImage = Join-Path $EvidenceDirectory 'guest-single-player-world-absent.ppm'

$renderPattern = [regex]::new(
    'OPENMW_PS3_SINGLE_PLAYER_WORLD_AB_RENDER schema=1 ' +
    'phase=(?<phase>present|suppressed) draws=(?<draws>[0-9]+) ' +
    'first_sequence=(?<sequence>[0-9]+) ' +
    'first_projection_hash=(?<projection>[0-9a-fA-F]{16}) passed=1')
$readyMatch = $renderPattern.Match($readyText)
$suppressedMatch = $renderPattern.Match($suppressedText)
$identityStable = $readyMatch.Success -and $suppressedMatch.Success `
    -and $readyMatch.Groups['phase'].Value -eq 'present' `
    -and $suppressedMatch.Groups['phase'].Value -eq 'suppressed' `
    -and $readyMatch.Groups['sequence'].Value -eq `
        $suppressedMatch.Groups['sequence'].Value
$drawControlsPassed = $readyMatch.Success -and $suppressedMatch.Success `
    -and [uint64]$readyMatch.Groups['draws'].Value -gt 0 `
    -and [uint64]$readyMatch.Groups['draws'].Value -eq `
        [uint64]$suppressedMatch.Groups['draws'].Value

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
    'OPENMW_PS3_SINGLE_PLAYER_WORLD_AB schema=1 present=1 absent=1 ' +
    'buffer=(?<buffer>[0-9]+) suppress_removed=1 passed=1')
$abPassed = $abPattern.IsMatch($abText) -and $abPattern.IsMatch($ttyText)
$presentTtyPassed = $ttyText -like `
    '*OPENMW_PS3_SINGLE_PLAYER_WORLD_AB_CAPTURE schema=1 phase=present*captured=1 suppress_requested=1*'
$suppressedTtyPassed = $ttyText -like `
    '*OPENMW_PS3_SINGLE_PLAYER_WORLD_AB_RENDER schema=1 phase=suppressed*passed=1*'

$verificationPath = Join-Path $EvidenceDirectory `
    'single-player-world-ab-verification.json'
$verifierExitCode = 1
if ($readbacksPassed) {
    & $PythonExe $verifier --present $presentImage --absent $absentImage `
        --output $verificationPath
    $verifierExitCode = $LASTEXITCODE
}
$verification = if (Test-Path -LiteralPath $verificationPath -PathType Leaf) {
    Get-Content -LiteralPath $verificationPath -Raw | ConvertFrom-Json
} else { $null }
$classification = if ($null -ne $verification) {
    [string]$verification.classification
} else { 'inconclusive' }

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$infrastructurePassed = $baseExitCode -eq 0 -and [bool]$result.wp895_gate_passed `
    -and [string]$result.expected_session_mode -eq 'SinglePlayer' `
    -and [bool]$result.single_player_skipped_network `
    -and [bool]$result.process_alive_after_grace `
    -and [uint32]$result.fatal_lines -eq 0
$classified = $verifierExitCode -eq 0 -and $classification -ne 'inconclusive'
$visible = $classification -eq 'ordinary_single_player_owner_world_visible'
$gatePassed = $infrastructurePassed -and $identityStable `
    -and $drawControlsPassed -and $readbacksPassed -and $abPassed `
    -and $presentTtyPassed -and $suppressedTtyPassed `
    -and $classified -and $visible

$result.work_package = 'WP-903'
$fields = [ordered]@{
    wp895_base_runner_exit_code = $baseExitCode
    wp903_infrastructure_passed = $infrastructurePassed
    single_player_world_identity_stable = $identityStable
    single_player_world_draw_controls_passed = $drawControlsPassed
    single_player_world_first_sequence = $(if ($readyMatch.Success) {
        [uint64]$readyMatch.Groups['sequence'].Value } else { 0 })
    single_player_world_first_projection_hash = $(if ($readyMatch.Success) {
        $readyMatch.Groups['projection'].Value.ToLowerInvariant() } else { '' })
    single_player_world_present_draws = $(if ($readyMatch.Success) {
        [uint64]$readyMatch.Groups['draws'].Value } else { 0 })
    single_player_world_suppressed_draws = $(if ($suppressedMatch.Success) {
        [uint64]$suppressedMatch.Groups['draws'].Value } else { 0 })
    single_player_world_readbacks_passed = $readbacksPassed
    single_player_world_ab_result_passed = $abPassed
    single_player_world_present_tty_passed = $presentTtyPassed
    single_player_world_suppressed_tty_passed = $suppressedTtyPassed
    single_player_world_verifier_exit_code = $verifierExitCode
    single_player_world_classification = $classification
    single_player_world_classified = $classified
    single_player_world_differing_pixels = $(if ($null -ne $verification) {
        [uint64]$verification.differing_pixels } else { 0 })
    single_player_world_rgb_absolute_delta = $(if ($null -ne $verification) {
        [uint64]$verification.rgb_absolute_delta } else { 0 })
    single_player_world_present_sha256 = $(if ($null -ne $verification) {
        [string]$verification.present_sha256 } else { '' })
    single_player_world_absent_sha256 = $(if ($null -ne $verification) {
        [string]$verification.absent_sha256 } else { '' })
    ordinary_single_player_owner_world_visible = $visible
    wp903_gate_passed = $gatePassed
    wp903_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP903_SINGLE_PLAYER_WORLD_AB infrastructure={0} ' +
    'identity={1} draws={2} readbacks={3} classification={4} ' +
    'differing={5} gate={6}') -f
    [int]$infrastructurePassed,
    [int]$identityStable,
    [int]$drawControlsPassed,
    [int]$readbacksPassed,
    $classification,
    [uint64]$(if ($null -ne $verification) {
        $verification.differing_pixels } else { 0 }),
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
