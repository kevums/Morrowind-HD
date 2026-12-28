[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string] $Rpcs3Exe,
    [Parameter(Mandatory=$true)][string] $StageRoot,
    [Parameter(Mandatory=$true)][string] $EvidenceDirectory,
    [Parameter(Mandatory=$true)][ValidateSet('1291','1292')][string] $ImageVersion,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string] $ExpectedEbootSha256,
    [ValidateRange(60,600)][int] $ObservationSeconds = 90,
    [switch] $AnalyzeExisting
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$stage = Join-Path $StageRoot 'stage'
$eboot = Join-Path $stage 'USRDIR\EBOOT.BIN'
if ((Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() -ne $ExpectedEbootSha256) {
    throw 'Menu upgrade EBOOT identity mismatch'
}
$legacyNames = @(
    'wp1052-canonical-new-game.enabled',
    'wp1054-canonical-name-commit.enabled',
    'wp1055-canonical-race-traversal.enabled',
    'wp1059-canonical-race-selection.enabled',
    'wp1061-canonical-class-choice.enabled',
    'wp1181-canonical-chargen-completion.enabled',
    'wp1182-post-chargen-visible-ui.enabled',
    'wp1204-frame-packed-hardware-request.enabled',
    'wp1205-1080p-side-by-side-request.enabled'
)
$legacyHashes = [ordered]@{}
foreach ($name in $legacyNames) {
    $path = Join-Path $stage ('USRDIR\openmw\' + $name)
    $legacyHashes[$name] = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash
}
if (Get-ChildItem -LiteralPath (Join-Path $stage 'USRDIR\openmw') -Filter '*.w1292of') {
    throw 'Disabled WP1292 test keys must be absent'
}
$config = Get-Content -LiteralPath (Join-Path $stage 'USRDIR\openmw\openmw.cfg') -Raw
if ($config -notmatch '(?m)^skip-menu=false\r?$' -or $config -match '(?m)^(start=|new-game=true)') {
    throw 'Runtime fixture does not request ordinary main-menu boot'
}
$emulatorRoot = Split-Path -Parent $Rpcs3Exe
$title = Join-Path $emulatorRoot 'dev_hdd0\game\OMWP00010'
if (Test-Path -LiteralPath $title) { throw 'RPCS3 title already exists; owner state will not be replaced' }
$created = $false
if (-not $AnalyzeExisting) {
try {
    [void](New-Item -ItemType Directory -Path (Split-Path -Parent $title) -Force)
    [void](New-Item -ItemType Junction -Path $title -Target $stage)
    $created = $true
    $hostExe = (Get-Process -Id $PID).Path
    & $hostExe -NoProfile -File (Join-Path $PSScriptRoot 'run-game-shell-rpcs3-wp705.ps1') `
        -Rpcs3Exe $Rpcs3Exe -Eboot $eboot -EvidenceDirectory $EvidenceDirectory `
        -WorkPackage WP-1292 -RequiredContentFile Morrowind.esm -ExpectedSessionMode SinglePlayer `
        -PpuDecoder 'Interpreter (static)' -MaxLlvmCompileThreads 2 `
        -UseVideoRenderer -RequireRendererHandoff -RequireEngineLoop `
        -TimeoutSeconds ($ObservationSeconds + 120) -PostSessionGraceSeconds $ObservationSeconds `
        -PreGameMarkerName "openmw_ps3_w${ImageVersion}_pregame_handoff.txt" `
        -HandoffTraceName "openmw_ps3_w${ImageVersion}_handoff_trace.txt"
    $baseExit = $LASTEXITCODE
    $guestTmp = Join-Path $emulatorRoot 'dev_hdd0\tmp'
    Get-ChildItem -LiteralPath $guestTmp -File | Where-Object {
        $_.Name -match "^openmw_ps3_wp?${ImageVersion}_.*\.txt$"
    } | ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $EvidenceDirectory }
}
finally {
    if ($created) {
        $link = Get-Item -LiteralPath $title -Force
        if ($link.LinkType -ne 'Junction' -or [IO.Path]::GetFullPath([string]@($link.Target)[0]) -ne $stage) {
            throw 'Refusing to remove an unexpected title path'
        }
        [IO.Directory]::Delete($title)
    }
}
}
$resultPath = Join-Path $EvidenceDirectory 'result.json'
$base = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
if ($base.eboot_sha256 -ne $ExpectedEbootSha256) { throw 'Captured EBOOT identity mismatch' }
if ($AnalyzeExisting) {
    $previous = Get-Content -LiteralPath (Join-Path $EvidenceDirectory 'menu-upgrade-result.json') -Raw | ConvertFrom-Json
    $baseExit = $previous.base_runner_exit_code
    if ($previous.image_version -ne $ImageVersion -or $previous.eboot_sha256 -ne $ExpectedEbootSha256) {
        throw 'Prior menu evaluation identity mismatch'
    }
    foreach ($name in $legacyNames) {
        if ($previous.legacy_file_hashes.$name -ne $legacyHashes[$name]) { throw 'Legacy fixture drifted since capture' }
    }
}
$tty = [string](Get-Content -LiteralPath (Join-Path $EvidenceDirectory 'TTY.log') -Raw)
$activeChargen = $tty -match 'OPENMW_PS3_WP1181_CHARGEN_COMPLETION_CONFIG schema=1 enabled=1'
$activePostChargen = $tty -match 'OPENMW_PS3_WP1182_POST_CHARGEN_VISIBLE_UI_CONFIG schema=1 enabled=1'
$legacyPreserved = $true
foreach ($name in $legacyNames) {
    $path = Join-Path $stage ('USRDIR\openmw\' + $name)
    if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $legacyHashes[$name]) { $legacyPreserved = $false }
}
$autoWorld = $tty -match 'Starting a new game|Loading cell |phase=click name=newgame|CHARGEN_COMPLETION_ACTION'
$preGame = Get-Content -LiteralPath (Join-Path $EvidenceDirectory 'guest-pregame-session-marker.txt') -Raw
$monoGamepad = $preGame -match 'OPENMW_PS3_NATIVE_PREGAME_HANDOFF_READY schema=1 profile=0 ' `
    -and $preGame -match ' display_profile=0 ' -and $preGame -match ' session_mode=0'
$menuObserved = $tty -match 'MENU_ACTION schema=1 phase=layout state=0 chargen=0' `
    -and $tty -match 'MENU_ACTION schema=1 phase=focus_seed name=newgame' `
    -and $tty -match 'Playing "music/special/morrowind title.mp3"'
# This single-player hardware image omits the TES3MP result line required by
# WP705's generic session gate. Preserve its result unmodified; require the
# captured single-player marker, actual menu layout/music, content, successful
# handoff, observed decoder, process survival, and zero fatal/ENOMEM instead.
$runtimePassed = $base.engine_entry_observed -and $base.required_content_loaded `
    -and $base.engine_loop_observed -and $base.process_alive_after_grace `
    -and $base.renderer_handoff_ready -and $base.ppu_decoder_request_honored `
    -and $base.ppu_decoder -eq 'Interpreter (static)' `
    -and $base.fatal_lines -eq 0 -and $base.cell_enomem_lines -eq 0 `
    -and $monoGamepad -and $menuObserved -and -not $base.timed_out `
    -and $base.elapsed_seconds -ge $ObservationSeconds
$passed = $runtimePassed -and $legacyPreserved
if ($ImageVersion -eq '1291') { $passed = $passed -and $activeChargen -and $activePostChargen }
else { $passed = $passed -and -not $activeChargen -and -not $activePostChargen -and -not $autoWorld }
$result = [ordered]@{
    work_package = 'WP-1292-MENU-UPGRADE-ISOLATION-RPCS3'
    image_version = $ImageVersion
    eboot_sha256 = $ExpectedEbootSha256
    base_runner_exit_code = $baseExit
    base_runtime_passed = [bool]$base.passed
    menu_runtime_passed = [bool]$runtimePassed
    menu_layout_and_title_music_observed = $menuObserved
    mono_gamepad_single_player_marker_observed = $monoGamepad
    legacy_files_preserved = $legacyPreserved
    legacy_file_hashes = $legacyHashes
    chargen_automation_enabled = $activeChargen
    post_chargen_automation_enabled = $activePostChargen
    automatic_world_observed = $autoWorld
    observation_seconds = $ObservationSeconds
    physical_ps3_evidence = $false
    passed = [bool]$passed
}
$analysisName = if ($AnalyzeExisting) { 'menu-upgrade-evaluation.json' } else { 'menu-upgrade-result.json' }
[IO.File]::WriteAllText((Join-Path $EvidenceDirectory $analysisName), ($result | ConvertTo-Json -Depth 5) + "`n")
$result | ConvertTo-Json -Depth 5
if (-not $passed) { exit 1 }
