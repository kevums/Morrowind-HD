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

    [ValidateRange(60, 1200)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 1200)]
    [int] $PostSessionGraceSeconds = 300,

    [switch] $ForceInitial1080p,

    [switch] $UsePpuInterpreter,

    [switch] $ReuseEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$expectedEbootSha256 = `
    'f0330c816679a1904048bedbedf07ccd82ec26ecaacbe781a938c83cee8ce497'
$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-door-activation-rpcs3-wp961.ps1'
$baselineEvidence = `
    'reports/runtime/wp965-owned-multi-cell-roaming-rpcs3-0011'
$baselineFirstRgb = 'f5ebe0'
$baselineWorldBrightPixels = [uint64]317608
$baselineWorldNonblackPixels = [uint64]675141

$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$PythonExe = [IO.Path]::GetFullPath($PythonExe)
foreach ($required in @($Rpcs3Exe, $Eboot, $PythonExe, $baseRunner)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required file is missing: $required"
    }
}

$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-PythonExe', $PythonExe,
    '-ExpectedEbootSha256', $expectedEbootSha256,
    '-ExpectedStageWorkPackage', 'WP-966',
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
if ($ForceInitial1080p) { $arguments += '-ForceInitial1080p' }
if ($UsePpuInterpreter) { $arguments += '-UsePpuInterpreter' }
if ($ReuseEvidence) { $arguments += '-ReuseEvidence' }

$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$verificationPath = Join-Path $EvidenceDirectory `
    'door-transition-frame-verification.json'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-966 base evidence is incomplete: $resultPath"
}
if (-not (Test-Path -LiteralPath $verificationPath -PathType Leaf)) {
    throw "WP-966 frame verification is incomplete: $verificationPath"
}
$stageRoot = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $Eboot))
$stageResultPath = Join-Path $stageRoot 'result.json'
if (-not (Test-Path -LiteralPath $stageResultPath -PathType Leaf)) {
    throw "WP-966 stage metadata is missing: $stageResultPath"
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$stageMatched = (
    $stage.work_package -eq 'WP-966' -and
    $stage.eboot_sha256 -eq $expectedEbootSha256 -and
    $stage.initial_cell -eq 'Unknown Shipwreck, Cabin' -and
    $stage.input_device -eq 'DualShock3' -and
    $stage.ps3_terrain_render_bin -eq 'OpenMWPS3WorldBin' -and
    $stage.ps3_terrain_base_bin -eq 0 -and
    $stage.ps3_terrain_blend_bin -eq 1 -and
    $stage.ps3_sky_render_bin -eq 'OpenMWPS3WorldBin' -and
    $stage.ps3_sky_bin -eq -1 -and
    [bool]$stage.native_descendant_matching_callbacks_accepted -and
    [bool]$stage.desktop_render_bin_types_unchanged -and
    [bool]$stage.owner_content_linked_not_copied -and
    [bool]$stage.payload_manifest_excludes_game_content -and
    -not [bool]$stage.physical_ps3_evidence
)

$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
$ttyText = if (Test-Path -LiteralPath $ttyPath -PathType Leaf) {
    Get-Content -LiteralPath $ttyPath -Raw
} else { '' }
$skyRoute = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_ENVIRONMENT_BIN_ROUTE schema=1 category=sky ' +
    'bin=-1 native=1\r?$'
))
$terrainRoute = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_ENVIRONMENT_BIN_ROUTE schema=1 category=terrain ' +
    'base_bin=0 blend_bin=1 native=1\r?$'
))
$routedDescendant = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_NATIVE_WORLD_ROUTED_BIN schema=1 ' +
    'descendant_callback=1 accepted=1\r?$'
))
$routesOrdered = $skyRoute.Success -and $terrainRoute.Success -and
    $routedDescendant.Success -and $skyRoute.Index -lt $terrainRoute.Index -and
    $terrainRoute.Index -lt $routedDescendant.Index

$verification = Get-Content -LiteralPath $verificationPath -Raw |
    ConvertFrom-Json
$frameVerified = (
    [bool]$verification.passed -and
    $verification.width -eq 1280 -and
    $verification.height -eq 720 -and
    [string]$verification.first_rgb -ne $baselineFirstRgb -and
    [uint64]$verification.world_region_bright_pixels -le 100 -and
    [uint64]$verification.world_region_nonblack_pixels -ge
        $baselineWorldNonblackPixels
)
$brightPixelReduction = $baselineWorldBrightPixels -
    [uint64]$verification.world_region_bright_pixels
$nonblackPixelIncrease =
    [int64]$verification.world_region_nonblack_pixels -
    [int64]$baselineWorldNonblackPixels

$stdBadAllocObserved = [bool]($ttyText -match 'std::bad_alloc')
$fatalObserved = [bool]($ttyText -match
    '(?im)(OPENMW_PS3_FATAL|Segmentation fault|Unhandled exception)')
$enomemObserved = [bool]($ttyText -match '(?i)ENOMEM')
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$basePassed = $baseExitCode -eq 0 -and [bool]$result.wp961_gate_passed
$gatePassed = $basePassed -and $stageMatched -and $routesOrdered -and
    $frameVerified -and -not $stdBadAllocObserved -and -not $fatalObserved -and
    -not $enomemObserved -and $result.cell_enomem_lines -eq 0

$result.work_package = 'WP-966'
$fields = [ordered]@{
    wp961_runner_exit_code = $baseExitCode
    wp961_door_gate_passed_for_environment_routing = $basePassed
    wp965_accepted_baseline = $baselineEvidence
    wp966_stage_metadata_matched = $stageMatched
    wp966_sky_native_bin_route_observed = $skyRoute.Success
    wp966_terrain_native_bin_route_observed = $terrainRoute.Success
    wp966_descendant_callback_route_observed = $routedDescendant.Success
    wp966_environment_route_sequence_ordered = $routesOrdered
    wp966_frame_verified = $frameVerified
    wp966_frame_sha256 = [string]$verification.sha256
    wp966_frame_first_rgb = [string]$verification.first_rgb
    wp966_baseline_first_rgb = $baselineFirstRgb
    wp966_world_region_bright_pixels = `
        [uint64]$verification.world_region_bright_pixels
    wp966_baseline_world_region_bright_pixels = $baselineWorldBrightPixels
    wp966_world_region_bright_pixel_reduction = $brightPixelReduction
    wp966_world_region_nonblack_pixels = `
        [uint64]$verification.world_region_nonblack_pixels
    wp966_baseline_world_region_nonblack_pixels = $baselineWorldNonblackPixels
    wp966_world_region_nonblack_pixel_increase = $nonblackPixelIncrease
    wp966_overbright_background_symptom_resolved = $frameVerified
    wp966_correct_exterior_rendering_claimed = $false
    wp966_malformed_geometry_observed = $true
    wp966_std_bad_alloc_observed = $stdBadAllocObserved
    wp966_fatal_diagnostic_observed = $fatalObserved
    wp966_enomem_observed = $enomemObserved
    wp966_physical_ps3_evidence = $false
    rpcs3_is_physical_ps3_evidence = $false
    wp966_gate_passed = $gatePassed
    wp966_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP966_ENVIRONMENT_BIN_ROUTING base={0} stage={1} ' +
    'sky={2} terrain={3} descendant={4} ordered={5} first={6}/{7} ' +
    'bright={8}/{9} nonblack={10}/{11} malformed={12} physical={13} ' +
    'bad_alloc={14} fatal={15} enomem={16} gate={17}') -f
    [int]$basePassed, [int]$stageMatched, [int]$skyRoute.Success,
    [int]$terrainRoute.Success, [int]$routedDescendant.Success,
    [int]$routesOrdered, $verification.first_rgb, $baselineFirstRgb,
    $verification.world_region_bright_pixels, $baselineWorldBrightPixels,
    $verification.world_region_nonblack_pixels, $baselineWorldNonblackPixels,
    1, 0, [int]$stdBadAllocObserved, [int]$fatalObserved,
    [int]$enomemObserved, [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
