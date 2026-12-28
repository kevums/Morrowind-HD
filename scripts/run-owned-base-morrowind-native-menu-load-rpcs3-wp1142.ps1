[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $StageRoot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(300, 1200)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(120, 600)]
    [int] $PostSessionGraceSeconds = 300,

    [switch] $MenuInputVisuallyObserved,

    [switch] $LoadedFrameVisuallyObserved,

    [switch] $ReuseEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$repositoryRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$stageResultPath = Join-Path $StageRoot 'result.json'
$manifestPath = Join-Path $StageRoot 'PAYLOAD-SHA256SUMS'
$configPath = Join-Path $StageRoot 'stage\USRDIR\openmw\openmw.cfg'
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
$savePath = Join-Path $StageRoot `
    'stage\USRDIR\userdata\openmw\saves\player\Autosave.omwsave'
foreach ($required in @(
        $Rpcs3Exe, $stageResultPath, $manifestPath, $configPath, $eboot,
        $savePath
    )) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-1142 menu-load input is missing: $required"
    }
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$configText = Get-Content -LiteralPath $configPath -Raw
$saveSha256 = (Get-FileHash -LiteralPath $savePath `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$stageMatched = $stage.work_package -eq 'WP-1142-NATIVE-MENU-LOAD' `
    -and $stage.stage_mode -eq 'menu' `
    -and [bool]$stage.same_eboot_as_wp1141 `
    -and [bool]$stage.base_morrowind_only `
    -and [bool]$stage.single_player_first `
    -and -not [bool]$stage.tes3mp_session_layer_compiled `
    -and -not [bool]$stage.network_layer_expected `
    -and [bool]$stage.wp1141_atmosphere_fade_release_default `
    -and [bool]$stage.wp1141_enable_sentinel_absent `
    -and [bool]$stage.openmw_main_menu_authoritative `
    -and -not [bool]$stage.openmw_skip_menu `
    -and -not [bool]$stage.openmw_new_game_automatic `
    -and [bool]$stage.menu_route_automation_removed `
    -and $configText -match '(?m)^skip-menu=false\r?$' `
    -and $configText -match '(?m)^new-game=false\r?$' `
    -and $configText -notmatch '(?m)^start=' `
    -and $saveSha256 -eq [string]$stage.fixture_save_sha256 `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq [string]$stage.eboot_sha256 `
    -and (Get-FileHash -LiteralPath $manifestPath -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq [string]$stage.payload_manifest_sha256
if (-not $stageMatched) {
    throw 'WP-1142 menu-load stage identity drifted'
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestReadbackMarker = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp800_native_world_readback.txt'
$guestReadbackImage = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp800_native_world_frame.ppm'
$guestWorldDrawTrace = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp800_native_world_draw.txt'
if (-not $ReuseEvidence) {
    Remove-Item -LiteralPath $guestReadbackMarker -Force `
        -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $guestReadbackImage -Force `
        -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $guestWorldDrawTrace -Force `
        -ErrorAction SilentlyContinue
}

$baseExitCode = 0
if (-not $ReuseEvidence) {
    $baseRunner = Join-Path $PSScriptRoot 'run-game-shell-rpcs3-wp705.ps1'
    $arguments = @(
        '-NoProfile',
        '-ExecutionPolicy', 'Bypass',
        '-File', $baseRunner,
        '-Rpcs3Exe', $Rpcs3Exe,
        '-Eboot', $eboot,
        '-EvidenceDirectory', $EvidenceDirectory,
        '-TimeoutSeconds', $TimeoutSeconds,
        '-PostSessionGraceSeconds', $PostSessionGraceSeconds,
        '-WorkPackage', 'WP-1142',
        '-RequiredContentFile', 'Morrowind.esm',
        '-ExpectedSessionMode', 'SinglePlayer',
        '-UseVideoRenderer',
        '-ShowWindow',
        '-RequireRendererHandoff',
        '-RequireEngineLoop',
        '-RequireNativeWorldActive',
        '-RequireNativeWorldMarkerFile'
    )
    $hostExe = (Get-Process -Id $PID).Path
    & $hostExe @arguments
    $baseExitCode = $LASTEXITCODE
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-1142 menu-load evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = Get-Content -LiteralPath $ttyPath -Raw
if ($ReuseEvidence -and
        $result.PSObject.Properties.Name -contains `
            'wp1142_load_base_runner_exit_code') {
    $baseExitCode = [int]$result.wp1142_load_base_runner_exit_code
}

$capturedMarker = Join-Path $EvidenceDirectory `
    'guest-native-world-readback.txt'
$capturedImage = Join-Path $EvidenceDirectory 'guest-native-world-frame.ppm'
$capturedDraw = Join-Path $EvidenceDirectory 'guest-native-world-draw.txt'
if (-not $ReuseEvidence) {
    if (Test-Path -LiteralPath $guestReadbackMarker -PathType Leaf) {
        Copy-Item -LiteralPath $guestReadbackMarker `
            -Destination $capturedMarker -Force
    }
    if (Test-Path -LiteralPath $guestReadbackImage -PathType Leaf) {
        Copy-Item -LiteralPath $guestReadbackImage `
            -Destination $capturedImage -Force
    }
    if (Test-Path -LiteralPath $guestWorldDrawTrace -PathType Leaf) {
        Copy-Item -LiteralPath $guestWorldDrawTrace `
            -Destination $capturedDraw -Force
    }
}

$nativeBootCount = @([regex]::Matches(
        $tty,
        '(?m)^OPENMW_PS3_NATIVE_BOOT_PROFILE_READY schema=1 ' +
        'selector_presented=0 initial_black_presented=1 '
    )).Count
$gameShellCount = @([regex]::Matches(
        $tty,
        '(?m)^OPENMW_PS3_GAME_SHELL_BEGIN schema=5 [^\r\n]*' +
        'pregame=0 boot_profile=headless selector_presented=0 ' +
        'initial_black_presented=1 '
    )).Count
$legacySelectorCount = @([regex]::Matches(
        $tty, '(?m)^OPENMW_PS3_PREGAME_FRAME '
    )).Count
$newGameCount = @([regex]::Matches(
        $tty, '(?m)^.*Starting a new game\s*$'
    )).Count
$readSaveCount = @([regex]::Matches(
        $tty, '(?m)^.*Reading save file Autosave\.omwsave\s*$'
    )).Count
$loadSaveCount = @([regex]::Matches(
        $tty,
        "(?m)^.*Loading saved game 'Autosave' for character 'player'\s*$"
    )).Count
$loadedCells = @([regex]::Matches(
        $tty, '(?m)^.*Loading cell (.+?)\r?$'
    ) | ForEach-Object { $_.Groups[1].Value.Trim() })
$fixtureCellCount = @($loadedCells | Where-Object {
        $_ -eq 'Unknown Shipwreck, Cabin'
    }).Count
$nonRecoverableFatalLines = @($tty -split "`r?`n" | Where-Object {
        $_ -match 'Fatal error:|Failed to load saved game:|Unknown function|' +
            'Access violation|JIT: Out of memory|PPU Trap!|' +
            'Emulation has been frozen'
    })

$worldMarkerPath = Join-Path $EvidenceDirectory `
    'guest-native-world-active.txt'
$worldMarker = if (Test-Path -LiteralPath $worldMarkerPath -PathType Leaf) {
    Get-Content -LiteralPath $worldMarkerPath -Raw
} else { '' }
$worldMarkerObserved = $worldMarker -match `
    '^OPENMW_PS3_NATIVE_WORLD_ACTIVE schema=1 '
$worldDraws = if ($worldMarker -match '\bsubmitted=(\d+)\b') {
    [int]$Matches[1]
} else { 0 }
$geometryUploads = if ($worldMarker -match '\bgeometry_uploads=(\d+)\b') {
    [int]$Matches[1]
} else { 0 }

$frameVerificationPath = Join-Path $EvidenceDirectory `
    'native-world-frame-verification.json'
$frameValid = $false
$framePassed = $false
$frameNonBlack = 0L
$frameWorldNonBlack = 0L
$frameSha256 = ''
if (Test-Path -LiteralPath $capturedImage -PathType Leaf) {
    $verifier = Join-Path $repositoryRoot `
        'tools\verify_native_world_frame_readback.py'
    $verificationJson = & python $verifier --image $capturedImage
    $verificationExitCode = $LASTEXITCODE
    $verificationJson | Set-Content -LiteralPath $frameVerificationPath `
        -Encoding utf8
    $verification = $verificationJson | ConvertFrom-Json
    $frameValid = [bool]$verification.valid
    $framePassed = $verificationExitCode -eq 0 `
        -and [bool]$verification.passed
    $frameNonBlack = [long]$verification.nonblack_pixels
    $frameWorldNonBlack = [long]$verification.world_region_nonblack_pixels
    $frameSha256 = [string]$verification.sha256
}

$baseGate = [bool]$result.renderer_handoff_ready `
    -and [bool]$result.engine_entry_observed `
    -and [bool]$result.required_content_loaded `
    -and $nonRecoverableFatalLines.Count -eq 0
$menuGate = $nativeBootCount -eq 1 `
    -and $gameShellCount -eq 1 `
    -and $legacySelectorCount -eq 0 `
    -and $newGameCount -eq 0 `
    -and $readSaveCount -eq 1 `
    -and $loadSaveCount -eq 1 `
    -and $fixtureCellCount -ge 1 `
    -and $worldMarkerObserved `
    -and $worldDraws -gt 0 `
    -and $geometryUploads -gt 0 `
    -and $frameValid `
    -and $framePassed `
    -and $frameNonBlack -gt 0 `
    -and $frameWorldNonBlack -gt 0 `
    -and [bool]$MenuInputVisuallyObserved `
    -and [bool]$LoadedFrameVisuallyObserved
$passed = $stageMatched -and $baseGate -and $menuGate

$result.work_package = 'WP-1142-NATIVE-MENU-LOAD'
$fields = [ordered]@{
    wp1142_load_base_runner_exit_code = $baseExitCode
    wp1142_load_stage_matched = $stageMatched
    wp1142_load_native_boot_count = $nativeBootCount
    wp1142_load_headless_game_shell_count = $gameShellCount
    wp1142_load_legacy_selector_count = $legacySelectorCount
    wp1142_load_new_game_start_count = $newGameCount
    wp1142_load_read_save_count = $readSaveCount
    wp1142_load_saved_game_count = $loadSaveCount
    wp1142_load_expected_fixture_cell = 'Unknown Shipwreck, Cabin'
    wp1142_load_fixture_cell_count = $fixtureCellCount
    wp1142_load_loaded_cells = $loadedCells
    wp1142_load_world_marker_observed = $worldMarkerObserved
    wp1142_load_world_draws = $worldDraws
    wp1142_load_geometry_uploads = $geometryUploads
    wp1142_load_frame_valid = $frameValid
    wp1142_load_frame_passed = $framePassed
    wp1142_load_frame_nonblack_pixels = $frameNonBlack
    wp1142_load_frame_world_nonblack_pixels = $frameWorldNonBlack
    wp1142_load_frame_sha256 = $frameSha256
    wp1142_load_readback_phase = 'first_loaded_frame_pre_settle'
    wp1142_load_readback_world_geometry_claimed = $false
    wp1142_load_menu_input_visually_observed = [bool]$MenuInputVisuallyObserved
    wp1142_load_frame_visually_observed = [bool]$LoadedFrameVisuallyObserved
    wp1142_load_settled_exterior_visual_observed = [bool]$LoadedFrameVisuallyObserved
    wp1142_load_nonrecoverable_fatal_count = $nonRecoverableFatalLines.Count
    wp1142_load_base_gate_passed = $baseGate
    wp1142_load_menu_gate_passed = $menuGate
    wp1142_load_same_eboot_as_wp1141 = $true
    wp1142_load_base_morrowind_only = $true
    wp1142_load_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    wp1142_load_gate_passed = $passed
    wp1142_load_gate_exit_code = $(if ($passed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.engine_loop_observed = $worldMarkerObserved
$result.cell_activation_observed = $fixtureCellCount -ge 1
$result.native_world_active_observed = $worldMarkerObserved
$result.fatal_lines = $nonRecoverableFatalLines.Count
$result.passed = $passed
$result | ConvertTo-Json -Depth 10 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP1142_NATIVE_MENU_LOAD stage={0} boot={1} shell={2} ' +
    'read={3} load={4} fixture={5} draws={6} uploads={7} frame={8} ' +
    'fatal={9} gate={10}') -f
    [int]$stageMatched,
    $nativeBootCount,
    $gameShellCount,
    $readSaveCount,
    $loadSaveCount,
    $fixtureCellCount,
    $worldDraws,
    $geometryUploads,
    [int]$framePassed,
    $nonRecoverableFatalLines.Count,
    [int]$passed)
exit $(if ($passed) { 0 } else { 1 })
