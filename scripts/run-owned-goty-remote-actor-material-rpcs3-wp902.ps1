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
    'run-owned-goty-remote-actor-ab-rpcs3-wp898.ps1'
$verifier = Join-Path (Split-Path -Parent $PSScriptRoot) `
    'tools\verify_remote_actor_material_frames_wp902.py'
$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', ([IO.Path]::GetFullPath($Rpcs3Exe)),
    '-Eboot', ([IO.Path]::GetFullPath($Eboot)),
    '-EvidenceDirectory', ([IO.Path]::GetFullPath($EvidenceDirectory)),
    '-AnchorExe', ([IO.Path]::GetFullPath($AnchorExe)),
    '-PythonExe', ([IO.Path]::GetFullPath($PythonExe)),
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

$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$updatePath = Join-Path $EvidenceDirectory `
    'guest-remote-actor-update-render.txt'
$materialVerificationPath = Join-Path $EvidenceDirectory `
    'remote-actor-material-verification.json'
foreach ($required in @($resultPath, $updatePath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-902 base evidence is incomplete: $required"
    }
}

$updateText = Get-Content -LiteralPath $updatePath -Raw
function Read-DrawCount([string] $Name) {
    $match = [regex]::Match($updateText, $Name + '=(?<draws>[0-9]+)')
    if ($match.Success) {
        return [uint64]$match.Groups['draws'].Value
    }
    return [uint64]0
}
$diagnosticDraws = Read-DrawCount 'diagnostic_draws'
$diagnosticTextureUploads = Read-DrawCount 'diagnostic_texture_uploads'
$preservedRasterDraws = Read-DrawCount 'diagnostic_raster_preserved_draws'
$sourceTextureDraws = Read-DrawCount 'diagnostic_source_texture_draws'
$materialDraws = Read-DrawCount 'diagnostic_material_preserved_draws'
$presentImage = Join-Path $EvidenceDirectory 'guest-remote-actor-present.ppm'
$absentImage = Join-Path $EvidenceDirectory 'guest-remote-actor-absent.ppm'
& ([IO.Path]::GetFullPath($PythonExe)) $verifier `
    --present $presentImage --absent $absentImage `
    --output $materialVerificationPath
$materialVerifierExitCode = $LASTEXITCODE
$verification = Get-Content -LiteralPath $materialVerificationPath -Raw `
    | ConvertFrom-Json
$differingPixels = [uint64]$verification.differing_pixels
$classification = [string]$verification.classification

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$infrastructurePassed = [bool]$result.wp897_base_gate_passed `
    -and [bool]$result.remote_actor_ab_projection_stable `
    -and [bool]$result.remote_actor_ab_readbacks_passed `
    -and [bool]$result.remote_actor_ab_result_passed `
    -and [bool]$result.remote_actor_ab_present_tty_passed `
    -and [bool]$result.remote_actor_ab_suppressed_tty_passed `
    -and [bool]$result.stock_server_preserved `
    -and [uint32]$result.fatal_lines -eq 0
$gatePassed = $infrastructurePassed `
    -and $diagnosticDraws -gt 0 `
    -and $diagnosticTextureUploads -eq 0 `
    -and $preservedRasterDraws -gt 0 `
    -and $sourceTextureDraws -gt 0 `
    -and $materialDraws -gt 0 `
    -and $materialVerifierExitCode -eq 0 `
    -and $classification -ne 'inconclusive'

$result.work_package = 'WP-902'
$fields = [ordered]@{
    wp898_base_runner_exit_code = $baseExitCode
    wp902_infrastructure_passed = $infrastructurePassed
    remote_actor_diagnostic_draws = $diagnosticDraws
    remote_actor_diagnostic_texture_uploads = $diagnosticTextureUploads
    remote_actor_diagnostic_raster_preserved_draws = $preservedRasterDraws
    remote_actor_diagnostic_source_texture_draws = $sourceTextureDraws
    remote_actor_diagnostic_material_preserved_draws = $materialDraws
    remote_actor_material_classification = $classification
    remote_actor_material_differing_pixels = $differingPixels
    remote_actor_material_verifier_exit_code = $materialVerifierExitCode
    remote_actor_material_edge_clipped_localized = $(
        [bool]$verification.edge_clipped_localized)
    remote_actor_visible_with_source_material = $(
        $classification -eq `
            'visible_with_ordinary_material_and_lighting')
    remote_actor_eliminated_by_source_material = $(
        $classification -eq 'eliminated_by_ordinary_material_and_lighting')
    wp902_gate_passed = $gatePassed
    wp902_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP902_REMOTE_ACTOR_MATERIAL infrastructure={0} ' +
    'material_draws={1} differing={2} classification={3} gate={4}') -f
    [int]$infrastructurePassed,
    $materialDraws,
    $differingPixels,
    $classification,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
