[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [Parameter(Mandatory = $true)] [string] $StageRoot,
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [Parameter(Mandatory = $true)]
    [ValidateSet('control', 'candidate')] [string] $Variant,
    [ValidateRange(60, 1200)] [int] $TimeoutSeconds = 1200,
    [ValidateRange(30, 1200)] [int] $PostSessionGraceSeconds = 1200,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Recompiler (LLVM)',
    [switch] $ReuseEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$stage = Join-Path $StageRoot 'stage'
$identityPath = Join-Path $StageRoot 'result.json'
$eboot = Join-Path $stage 'USRDIR\EBOOT.BIN'
$sentinel = Join-Path $stage `
    'USRDIR\openmw\wp1180-cloud-gradient-composite.enabled'
$expectedEboot = `
    '05da0aafde2e5b73c0da6926ea3f3ca67112c5a31ec171a100a3932696238a33'
foreach ($required in @($Rpcs3Exe, $identityPath, $eboot)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1180 targeted input is missing: $required"
    }
}
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
$sentinelPresent = Test-Path -LiteralPath $sentinel -PathType Leaf
if ($identity.work_package -ne 'WP-1180' `
        -or $identity.wp1180_cloud_gradient_variant -ne $Variant `
        -or -not [bool]$identity.same_eboot_as_wp1180_pair `
        -or $sentinelPresent -ne ($Variant -eq 'candidate') `
        -or [bool]$identity.release_behavior_promoted `
        -or [bool]$identity.physical_ps3_evidence `
        -or [bool]$identity.hardware_test_requested `
        -or (Get-FileHash -LiteralPath $eboot `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1180 targeted stage identity drifted'
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestGameRoot = [IO.Path]::GetFullPath((Join-Path $rpcs3Root 'dev_hdd0\game'))
$guestTitle = [IO.Path]::GetFullPath((Join-Path $guestGameRoot 'OMWP00010'))
$guestTmp = [IO.Path]::GetFullPath((Join-Path $rpcs3Root 'dev_hdd0\tmp'))
$captures = [ordered]@{
    'openmw_ps3_wp961_door_transition_ready.txt' = 'door-transition-ready.txt'
    'openmw_ps3_wp961_door_transition_readback.txt' = 'door-transition-readback.txt'
    'openmw_ps3_wp961_door_transition_frame.ppm' = 'door-transition-frame.ppm'
}
if (-not $guestTitle.StartsWith(
        $guestGameRoot + [IO.Path]::DirectorySeparatorChar,
        [StringComparison]::OrdinalIgnoreCase)) {
    throw "Unsafe RPCS3 installed-title path: $guestTitle"
}
if (-not $ReuseEvidence -and (Test-Path -LiteralPath $guestTitle)) {
    throw "RPCS3 OMWP00010 already exists: $guestTitle"
}
if (-not $ReuseEvidence `
        -and (Get-Process -Name rpcs3 -ErrorAction SilentlyContinue)) {
    throw 'RPCS3 is already running before isolated WP1180 targeted evidence'
}

$junctionCreated = $false
$baseExitCode = 1
try {
    if (-not $ReuseEvidence) {
        New-Item -ItemType Directory -Path $guestGameRoot -Force | Out-Null
        New-Item -ItemType Directory -Path $guestTmp -Force | Out-Null
        foreach ($name in $captures.Keys) {
            Remove-Item -LiteralPath (Join-Path $guestTmp $name) `
                -Force -ErrorAction SilentlyContinue
        }
        $junction = New-Item -ItemType Junction -Path $guestTitle -Target $stage
        $junctionCreated = $true
        $junctionTarget = [IO.Path]::GetFullPath([string]@($junction.Target)[0])
        if ($junction.LinkType -ne 'Junction' `
                -or -not $junctionTarget.Equals(
                    $stage, [StringComparison]::OrdinalIgnoreCase)) {
            throw 'WP1180 targeted title junction drifted'
        }
    }

    $baseRunner = Join-Path $PSScriptRoot `
        'run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1'
    $arguments = @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $baseRunner,
        '-Rpcs3Exe', $Rpcs3Exe,
        '-StageRoot', $StageRoot,
        '-EvidenceDirectory', $EvidenceDirectory,
        '-PpuDecoder', $PpuDecoder,
        '-TimeoutSeconds', $TimeoutSeconds,
        '-PostSessionGraceSeconds', $PostSessionGraceSeconds
    )
    if ($ReuseEvidence) {
        $arguments += '-ReuseEvidence'
    }
    $hostExe = (Get-Process -Id $PID).Path
    & $hostExe @arguments
    $baseExitCode = $LASTEXITCODE
}
finally {
    if ($junctionCreated -and (Test-Path -LiteralPath $guestTitle)) {
        $junction = Get-Item -LiteralPath $guestTitle -Force
        $junctionTarget = [IO.Path]::GetFullPath([string]@($junction.Target)[0])
        if ($junction.LinkType -ne 'Junction' `
                -or -not $junctionTarget.Equals(
                    $stage, [StringComparison]::OrdinalIgnoreCase)) {
            throw 'Refusing to remove an unexpected RPCS3 title path'
        }
        [IO.Directory]::Delete($guestTitle)
    }
}

foreach ($entry in $captures.GetEnumerator()) {
    $source = Join-Path $guestTmp $entry.Key
    if (Test-Path -LiteralPath $source -PathType Leaf) {
        Copy-Item -LiteralPath $source `
            -Destination (Join-Path $EvidenceDirectory $entry.Value) -Force
    }
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
$doorReadbackPath = Join-Path $EvidenceDirectory 'door-transition-readback.txt'
$doorFramePath = Join-Path $EvidenceDirectory 'door-transition-frame.ppm'
foreach ($required in @(
        $resultPath, $ttyPath, $doorReadbackPath, $doorFramePath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1180 targeted evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = Get-Content -LiteralPath $ttyPath -Raw
$doorReadback = Get-Content -LiteralPath $doorReadbackPath -Raw
$doorCapture = [regex]::Match($doorReadback,
    'status=captured width=(?<width>[0-9]+) height=(?<height>[0-9]+) .*?' +
    'different=(?<different>[0-9]+) nonblack=(?<nonblack>[0-9]+) .*?' +
    'world_nonblack=(?<world>[0-9]+).*?image_written=1 passed=1')
$candidateMarker = $tty -match (
    'OPENMW_PS3_WP1180_CLOUD_GRADIENT_COMPOSITE schema=1 ' +
    'enabled=1 release_default=0 sky_pass=2')
$markerCorrect = $candidateMarker -eq ($Variant -eq 'candidate')
$baseGatePassed = [bool]$result.wp1055_gate_passed
$targetedFrameGate = [bool]$result.required_content_loaded `
    -and [bool]$result.new_game_start_observed `
    -and [bool]$result.cell_activation_observed `
    -and [bool]$result.native_world_active_observed `
    -and [bool]$result.native_world_marker_file_observed `
    -and [bool]$result.native_world_present_trace_observed `
    -and [bool]$result.native_world_presented `
    -and [int]$result.native_world_present_world_draws -gt 0 `
    -and [bool]$result.native_world_readback_marker_observed `
    -and [bool]$result.native_world_readback_image_observed `
    -and [bool]$result.native_world_readback_independent_valid `
    -and [bool]$result.native_world_readback_independent_passed `
    -and $doorCapture.Success `
    -and [int]$doorCapture.Groups['width'].Value -eq 1280 `
    -and [int]$doorCapture.Groups['height'].Value -eq 720 `
    -and [int]$doorCapture.Groups['nonblack'].Value -gt 900000 `
    -and [int]$doorCapture.Groups['world'].Value -gt 650000 `
    -and [bool]$result.wp1055_route_stages_ordered `
    -and [int]$result.wp1055_complete_count -eq 1 `
    -and [int]$result.wp1055_failure_count -eq 0 `
    -and [int]$result.wp1055_std_bad_alloc_count -eq 0 `
    -and [int]$result.fatal_lines -eq 0
$gatePassed = $targetedFrameGate -and $markerCorrect
$variantUpper = $Variant.ToUpperInvariant()
$fields = [ordered]@{
    work_package = "WP-1180-CLOUD-GRADIENT-TARGETED-$variantUpper"
    variant = $Variant
    wp1180_targeted_base_exit_code = $baseExitCode
    wp1180_targeted_base_gate_passed = $baseGatePassed
    wp1180_targeted_frame_gate_passed = $targetedFrameGate
    wp1180_targeted_candidate_marker_observed = $candidateMarker
    wp1180_targeted_variant_marker_correct = $markerCorrect
    wp1180_targeted_door_frame_sha256 = (
        Get-FileHash -LiteralPath $doorFramePath -Algorithm SHA256
    ).Hash.ToLowerInvariant()
    wp1180_targeted_door_nonblack_pixels = $(if ($doorCapture.Success) {
        [int]$doorCapture.Groups['nonblack'].Value } else { 0 })
    wp1180_targeted_door_world_nonblack_pixels = $(if ($doorCapture.Success) {
        [int]$doorCapture.Groups['world'].Value } else { 0 })
    wp1180_targeted_gate_passed = $gatePassed
    wp1180_ppu_decoder_requested = $PpuDecoder
    diagnostic_only = $true
    release_behavior_promoted = $false
    physical_ps3_evidence = $false
    hardware_test_requested = $false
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
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP1180_TARGETED variant={0} parent={1} frame={2} marker={3} ' +
    'door_nonblack={4} fatal={5} gate={6}') -f $Variant, [int]$baseGatePassed,
    [int]$targetedFrameGate, [int]$markerCorrect,
    $fields.wp1180_targeted_door_nonblack_pixels,
    [int]$result.fatal_lines, [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
