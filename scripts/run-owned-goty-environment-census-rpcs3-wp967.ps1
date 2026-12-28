[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $SkyEboot,

    [Parameter(Mandatory = $true)]
    [string] $TerrainEboot,

    [Parameter(Mandatory = $true)]
    [string] $CombinedEboot,

    [Parameter(Mandatory = $true)]
    [string] $SkyEvidenceDirectory,

    [Parameter(Mandatory = $true)]
    [string] $TerrainEvidenceDirectory,

    [Parameter(Mandatory = $true)]
    [string] $CombinedEvidenceDirectory,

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
    '2639c14d98c457a20915f1a44404c2717bac372c8e37d632d07d22598638e400'
$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-door-activation-rpcs3-wp961.ps1'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$PythonExe = [IO.Path]::GetFullPath($PythonExe)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)

foreach ($required in @(
    $Rpcs3Exe,
    $PythonExe,
    $baseRunner,
    $SkyEboot,
    $TerrainEboot,
    $CombinedEboot
)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required WP-967 file is missing: $required"
    }
}

function Invoke-Wp967Variant {
    param(
        [Parameter(Mandatory = $true)]
        [ValidateSet('sky-only', 'terrain-only', 'combined')]
        [string] $Mode,

        [Parameter(Mandatory = $true)]
        [string] $Eboot,

        [Parameter(Mandatory = $true)]
        [string] $VariantEvidenceDirectory
    )

    $Eboot = [IO.Path]::GetFullPath($Eboot)
    $VariantEvidenceDirectory = [IO.Path]::GetFullPath(
        $VariantEvidenceDirectory)
    $arguments = @(
        '-NoProfile',
        '-ExecutionPolicy', 'Bypass',
        '-File', $baseRunner,
        '-Rpcs3Exe', $Rpcs3Exe,
        '-Eboot', $Eboot,
        '-EvidenceDirectory', $VariantEvidenceDirectory,
        '-PythonExe', $PythonExe,
        '-ExpectedEbootSha256', $expectedEbootSha256,
        '-ExpectedStageWorkPackage', 'WP-967',
        '-TimeoutSeconds', $TimeoutSeconds,
        '-PostSessionGraceSeconds', $PostSessionGraceSeconds
    )
    if ($ForceInitial1080p) { $arguments += '-ForceInitial1080p' }
    if ($UsePpuInterpreter) { $arguments += '-UsePpuInterpreter' }
    $baseExitCode = 0
    if (-not $ReuseEvidence) {
        $hostExe = (Get-Process -Id $PID).Path
        $baseOutput = & $hostExe @arguments
        $baseExitCode = $LASTEXITCODE
        $baseOutput | ForEach-Object { Write-Host $_ }
    }

    $resultPath = Join-Path $VariantEvidenceDirectory 'result.json'
    $ttyPath = Join-Path $VariantEvidenceDirectory 'TTY.log'
    $verificationPath = Join-Path $VariantEvidenceDirectory `
        'door-transition-frame-verification.json'
    foreach ($required in @($resultPath, $ttyPath, $verificationPath)) {
        if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
            throw "WP-967 $Mode evidence is incomplete: $required"
        }
    }
    $stageRoot = Split-Path -Parent (
        Split-Path -Parent (Split-Path -Parent $Eboot))
    $stageResultPath = Join-Path $stageRoot 'result.json'
    if (-not (Test-Path -LiteralPath $stageResultPath -PathType Leaf)) {
        throw "WP-967 $Mode stage metadata is missing: $stageResultPath"
    }

    $result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
    $stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
    $ttyText = Get-Content -LiteralPath $ttyPath -Raw
    $verification = Get-Content -LiteralPath $verificationPath -Raw |
        ConvertFrom-Json
    $routeSky = $Mode -in @('sky-only', 'combined')
    $routeTerrain = $Mode -in @('terrain-only', 'combined')
    $stageMatched = (
        $stage.work_package -eq 'WP-967' -and
        $stage.environment_census_mode -eq $Mode -and
        $stage.eboot_sha256 -eq $expectedEbootSha256 -and
        [bool]$stage.route_sky_natively -eq $routeSky -and
        [bool]$stage.route_terrain_natively -eq $routeTerrain -and
        [bool]$stage.owner_content_linked_not_copied -and
        [bool]$stage.payload_manifest_excludes_game_content -and
        -not [bool]$stage.physical_ps3_evidence
    )
    $skyRouteObserved = [bool]($ttyText -match (
        '(?m)^OPENMW_PS3_ENVIRONMENT_BIN_ROUTE schema=1 category=sky ' +
        "bin=-1 native=$([int]$routeSky)\r?$"))
    $terrainRouteObserved = [bool]($ttyText -match (
        '(?m)^OPENMW_PS3_ENVIRONMENT_BIN_ROUTE schema=1 category=terrain ' +
        "base_bin=0 blend_bin=1 native=$([int]$routeTerrain)\r?$"))
    $censusPattern = [regex]::new(
        '(?m)^OPENMW_PS3_WP967_ENVIRONMENT_CENSUS schema=1 ' +
        'sky_leaves=(?<sky_leaves>[0-9]+) ' +
        'sky_rejected=(?<sky_rejected>[0-9]+) ' +
        'sky_emitted=(?<sky_emitted>[0-9]+) ' +
        'sky_resource_visited=(?<sky_resource_visited>[0-9]+) ' +
        'sky_submitted=(?<sky_submitted>[0-9]+) ' +
        'sky_last=(?<sky_last>[0-9]+) ' +
        'terrain_base_leaves=(?<base_leaves>[0-9]+) ' +
        'terrain_base_rejected=(?<base_rejected>[0-9]+) ' +
        'terrain_base_emitted=(?<base_emitted>[0-9]+) ' +
        'terrain_base_resource_visited=(?<base_resource_visited>[0-9]+) ' +
        'terrain_base_submitted=(?<base_submitted>[0-9]+) ' +
        'terrain_base_last=(?<base_last>[0-9]+) ' +
        'terrain_blend_leaves=(?<blend_leaves>[0-9]+) ' +
        'terrain_blend_rejected=(?<blend_rejected>[0-9]+) ' +
        'terrain_blend_emitted=(?<blend_emitted>[0-9]+) ' +
        'terrain_blend_resource_visited=(?<blend_resource_visited>[0-9]+) ' +
        'terrain_blend_submitted=(?<blend_submitted>[0-9]+) ' +
        'terrain_blend_last=(?<blend_last>[0-9]+)\r?$')
    $census = $censusPattern.Match($ttyText)
    $group = {
        param([string] $Name)
        [uint64]$census.Groups[$Name].Value
    }
    $expectedTerrainReason = if ($Mode -eq 'sky-only') { 32 } else { 20 }
    $censusMatched = (
        $census.Success -and
        (& $group 'sky_leaves') -eq 0 -and
        (& $group 'sky_rejected') -eq 0 -and
        (& $group 'sky_emitted') -eq 0 -and
        (& $group 'sky_resource_visited') -eq 0 -and
        (& $group 'sky_submitted') -eq 0 -and
        (& $group 'sky_last') -eq 0 -and
        (& $group 'base_leaves') -eq 16 -and
        (& $group 'base_rejected') -eq 16 -and
        (& $group 'base_emitted') -eq 0 -and
        (& $group 'base_resource_visited') -eq 0 -and
        (& $group 'base_submitted') -eq 0 -and
        (& $group 'base_last') -eq $expectedTerrainReason -and
        (& $group 'blend_leaves') -eq 33 -and
        (& $group 'blend_rejected') -eq 33 -and
        (& $group 'blend_emitted') -eq 0 -and
        (& $group 'blend_resource_visited') -eq 0 -and
        (& $group 'blend_submitted') -eq 0 -and
        (& $group 'blend_last') -eq $expectedTerrainReason
    )
    $frameMatched = (
        [bool]$verification.passed -and
        $verification.width -eq 1280 -and
        $verification.height -eq 720 -and
        [uint64]$verification.world_region_nonblack_pixels -ge 600000
    )
    $badAlloc = [bool]($ttyText -match 'std::bad_alloc')
    $fatal = [bool]($ttyText -match
        '(?im)(OPENMW_PS3_FATAL|Segmentation fault|Unhandled exception)')
    $enomem = [bool]($ttyText -match '(?i)ENOMEM')
    $basePassed = $baseExitCode -eq 0 -and
        [bool]$result.wp961_gate_passed -and
        $result.eboot_sha256 -eq $expectedEbootSha256
    $passed = $basePassed -and $stageMatched -and $skyRouteObserved -and
        $terrainRouteObserved -and $censusMatched -and $frameMatched -and
        -not $badAlloc -and -not $fatal -and -not $enomem -and
        $result.cell_enomem_lines -eq 0

    [pscustomobject]@{
        mode = $Mode
        evidence = $VariantEvidenceDirectory
        base_exit_code = $baseExitCode
        base_passed = $basePassed
        stage_matched = $stageMatched
        sky_route_observed = $skyRouteObserved
        terrain_route_observed = $terrainRouteObserved
        census_matched = $censusMatched
        sky_leaves = $(if ($census.Success) { & $group 'sky_leaves' } else { 0 })
        terrain_base_leaves = $(if ($census.Success) { & $group 'base_leaves' } else { 0 })
        terrain_base_rejected = $(if ($census.Success) { & $group 'base_rejected' } else { 0 })
        terrain_base_submitted = $(if ($census.Success) { & $group 'base_submitted' } else { 0 })
        terrain_base_last_reason = $(if ($census.Success) { & $group 'base_last' } else { 0 })
        terrain_blend_leaves = $(if ($census.Success) { & $group 'blend_leaves' } else { 0 })
        terrain_blend_rejected = $(if ($census.Success) { & $group 'blend_rejected' } else { 0 })
        terrain_blend_submitted = $(if ($census.Success) { & $group 'blend_submitted' } else { 0 })
        terrain_blend_last_reason = $(if ($census.Success) { & $group 'blend_last' } else { 0 })
        frame_matched = $frameMatched
        frame_sha256 = [string]$verification.sha256
        frame_first_rgb = [string]$verification.first_rgb
        world_region_bright_pixels = [uint64]$verification.world_region_bright_pixels
        world_region_nonblack_pixels = [uint64]$verification.world_region_nonblack_pixels
        post_transition_frame_world_draws = [uint64]$result.wp961_post_transition_frame_world_draws
        bad_alloc_observed = $badAlloc
        fatal_observed = $fatal
        enomem_observed = $enomem
        passed = $passed
    }
}

$sky = Invoke-Wp967Variant -Mode 'sky-only' -Eboot $SkyEboot `
    -VariantEvidenceDirectory $SkyEvidenceDirectory
$terrain = Invoke-Wp967Variant -Mode 'terrain-only' -Eboot $TerrainEboot `
    -VariantEvidenceDirectory $TerrainEvidenceDirectory
$combined = Invoke-Wp967Variant -Mode 'combined' -Eboot $CombinedEboot `
    -VariantEvidenceDirectory $CombinedEvidenceDirectory

$framesDistinct = (
    $sky.frame_sha256 -ne $terrain.frame_sha256 -and
    $terrain.frame_sha256 -ne $combined.frame_sha256
)
$terrainFailureLocalized = (
    $terrain.terrain_base_last_reason -eq 20 -and
    $terrain.terrain_blend_last_reason -eq 20 -and
    $terrain.terrain_base_submitted -eq 0 -and
    $terrain.terrain_blend_submitted -eq 0 -and
    $combined.terrain_base_last_reason -eq 20 -and
    $combined.terrain_blend_last_reason -eq 20
)
$gatePassed = $sky.passed -and $terrain.passed -and $combined.passed -and
    $terrainFailureLocalized

New-Item -ItemType Directory -Path $EvidenceDirectory -Force | Out-Null
$formalResult = [ordered]@{
    schema_version = 1
    work_package = 'WP-967'
    expected_eboot_sha256 = $expectedEbootSha256
    sky_only = $sky
    terrain_only = $terrain
    combined = $combined
    framebuffers_distinct_observed = $framesDistinct
    framebuffers_distinct_used_as_gate = $false
    clear_color_is_stable_route_discriminator = $false
    clear_color_used_as_gate = $false
    terrain_failure_localized_to_blending_enabled = $terrainFailureLocalized
    blending_enabled_reject_reason = 20
    diagnostic_route_suppressed_reason = 32
    terrain_base_native_submission_gate = 'open'
    terrain_blendmap_native_submission_gate = 'open'
    correct_exterior_rendering_claimed = $false
    malformed_stretched_geometry_observed = $true
    wp966_yellow_orange_band_reproduced = $false
    single_player_physical_start_to_visible_world = 'pending_wp955'
    tes3mp_physical_start_to_visible_world = 'open_not_tested'
    physical_ps3_evidence = $false
    rpcs3_is_physical_ps3_evidence = $false
    hardware_package_created = $false
    hardware_test_requested = $false
    wp967_gate_passed = $gatePassed
    wp967_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
}
$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$formalResult | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $resultPath `
    -Encoding utf8
$formalResult.GetEnumerator() | ForEach-Object {
    '{0}={1}' -f $_.Key, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP967_ENVIRONMENT_CENSUS sky={0}/{1}/{2} ' +
    'terrain={3}/{4}/{5} combined={6}/{7}/{8} ' +
    'base_reject={9}/{10} blend_reject={11}/{12} submitted={13}/{14} ' +
    'first={15}/{16}/{17} malformed={18} band={19} physical={20} gate={21}') -f
    [int]$sky.base_passed, [int]$sky.stage_matched, [int]$sky.census_matched,
    [int]$terrain.base_passed, [int]$terrain.stage_matched,
    [int]$terrain.census_matched, [int]$combined.base_passed,
    [int]$combined.stage_matched, [int]$combined.census_matched,
    $terrain.terrain_base_rejected, $terrain.terrain_base_leaves,
    $terrain.terrain_blend_rejected, $terrain.terrain_blend_leaves,
    $terrain.terrain_base_submitted, $terrain.terrain_blend_submitted,
    $sky.frame_first_rgb, $terrain.frame_first_rgb, $combined.frame_first_rgb,
    1, 0, 0, [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
