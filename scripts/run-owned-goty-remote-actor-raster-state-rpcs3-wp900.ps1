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

    [switch] $UsePpuInterpreter
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-remote-actor-ab-rpcs3-wp898.ps1'
$verifier = Join-Path (Split-Path -Parent $PSScriptRoot) `
    'tools\verify_remote_actor_raster_state_frames_wp900.py'
$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', ([IO.Path]::GetFullPath($Rpcs3Exe)),
    '-Eboot', ([IO.Path]::GetFullPath($Eboot)),
    '-EvidenceDirectory', ([IO.Path]::GetFullPath($EvidenceDirectory)),
    '-AnchorExe', ([IO.Path]::GetFullPath($AnchorExe)),
    '-PythonExe', ([IO.Path]::GetFullPath($PythonExe)),
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}

$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$updatePath = Join-Path $EvidenceDirectory `
    'guest-remote-actor-update-render.txt'
$verificationPath = Join-Path $EvidenceDirectory `
    'remote-actor-ab-verification.json'
$rasterVerificationPath = Join-Path $EvidenceDirectory `
    'remote-actor-raster-state-verification.json'
foreach ($required in @($resultPath, $updatePath, $verificationPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-900 base evidence is incomplete: $required"
    }
}

$updateText = Get-Content -LiteralPath $updatePath -Raw
$preservedMatch = [regex]::Match($updateText,
    'diagnostic_raster_preserved_draws=(?<draws>[0-9]+)')
$preservedDraws = if ($preservedMatch.Success) {
    [uint64]$preservedMatch.Groups['draws'].Value
} else { 0 }
$presentImage = Join-Path $EvidenceDirectory 'guest-remote-actor-present.ppm'
$absentImage = Join-Path $EvidenceDirectory 'guest-remote-actor-absent.ppm'
& ([IO.Path]::GetFullPath($PythonExe)) $verifier `
    --present $presentImage --absent $absentImage `
    --output $rasterVerificationPath
$rasterVerifierExitCode = $LASTEXITCODE
$verification = Get-Content -LiteralPath $rasterVerificationPath -Raw `
    | ConvertFrom-Json
$differingPixels = [uint64]$verification.differing_pixels
$classification = [string]$verification.classification

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$infrastructurePassed = [bool]$result.wp897_base_gate_passed `
    -and [bool]$result.remote_actor_ab_projection_stable `
    -and [bool]$result.remote_actor_ab_diagnostic_highlight_passed `
    -and [bool]$result.remote_actor_ab_readbacks_passed `
    -and [bool]$result.remote_actor_ab_result_passed `
    -and [bool]$result.remote_actor_ab_present_tty_passed `
    -and [bool]$result.remote_actor_ab_suppressed_tty_passed `
    -and [bool]$result.stock_server_preserved `
    -and [uint32]$result.fatal_lines -eq 0
$gatePassed = $infrastructurePassed -and $preservedDraws -gt 0 `
    -and $rasterVerifierExitCode -eq 0 `
    -and $classification -ne 'inconclusive'

$result.work_package = 'WP-900'
$fields = [ordered]@{
    wp898_base_runner_exit_code = $baseExitCode
    wp900_infrastructure_passed = $infrastructurePassed
    remote_actor_diagnostic_raster_preserved_draws = $preservedDraws
    remote_actor_raster_state_classification = $classification
    remote_actor_raster_state_differing_pixels = $differingPixels
    remote_actor_raster_state_verifier_exit_code = $rasterVerifierExitCode
    remote_actor_raster_state_edge_clipped_localized = $(
        [bool]$verification.edge_clipped_localized)
    remote_actor_visible_with_resolved_raster_state = $(
        $classification -eq 'visible_with_resolved_raster_state')
    remote_actor_eliminated_by_resolved_raster_state = $(
        $classification -eq 'eliminated_by_resolved_raster_state')
    wp900_gate_passed = $gatePassed
    wp900_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP900_REMOTE_ACTOR_RASTER_STATE infrastructure={0} ' +
    'preserved_draws={1} differing={2} classification={3} gate={4}') -f
    [int]$infrastructurePassed,
    $preservedDraws,
    $differingPixels,
    $classification,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
