[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string] $Rpcs3Exe,
    [Parameter(Mandatory=$true)][string] $HardwareStageRoot,
    [Parameter(Mandatory=$true)][string] $BootIsolationReport,
    [Parameter(Mandatory=$true)][string] $NativeAudit,
    [Parameter(Mandatory=$true)][string] $OwnerContent,
    [Parameter(Mandatory=$true)][string] $RuntimeStageRoot,
    [Parameter(Mandatory=$true)][string] $EvidenceDirectory,
    [ValidateRange(600,3600)][int] $ObservationSeconds = 1800
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
function Hash-File([string] $path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$HardwareStageRoot = [IO.Path]::GetFullPath($HardwareStageRoot)
$RuntimeStageRoot = [IO.Path]::GetFullPath($RuntimeStageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$OwnerContent = [IO.Path]::GetFullPath($OwnerContent)
. (Join-Path $PSScriptRoot 'rpcs3-process-guard.ps1')
Assert-Rpcs3ExecutableStopped -Rpcs3Exe $Rpcs3Exe
$inputRoot = Join-Path (Split-Path -Parent $Rpcs3Exe) 'config/input_configs'
$activePath = Join-Path $inputRoot 'active_input_configurations.yml'
$templatePath = Join-Path $inputRoot 'global/Default.yml'
$activeBytes = [IO.File]::ReadAllBytes($activePath)
$activeHash = Hash-File $activePath
$templateHash = Hash-File $templatePath
$mainConfigPath = Join-Path (Split-Path -Parent $Rpcs3Exe) 'config/config.yml'
$mainConfigHash = Hash-File $mainConfigPath
$defaultTitleInput = Join-Path (Split-Path -Parent $Rpcs3Exe) 'dev_hdd0/home/00000001/savedata/OPENMWPS3-INPUT/INPUTCFG'
$defaultTitleInputExists = Test-Path -LiteralPath $defaultTitleInput
$defaultTitleInputHash = if ($defaultTitleInputExists) { Hash-File $defaultTitleInput } else { $null }
$activeText = [Text.UTF8Encoding]::new($false).GetString($activeBytes)
if ([regex]::Matches($activeText, '(?m)^  global: Default\r?$').Count -ne 1) { throw 'Expected Default input profile' }
$profileName = 'WP1370-' + [guid]::NewGuid().ToString('N')
$virtualProfile = Join-Path $inputRoot "global/$profileName.yml"
$inputRestored = $false
if (-not $RuntimeStageRoot.StartsWith((Join-Path $root 'artifacts\diagnostics') + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Runtime stage escaped diagnostics' }
if (Test-Path -LiteralPath $RuntimeStageRoot) { throw 'Runtime stage must be new' }
$identity = Get-Content -LiteralPath (Join-Path $HardwareStageRoot 'result.json') -Raw | ConvertFrom-Json
$boot = Get-Content -LiteralPath $BootIsolationReport -Raw | ConvertFrom-Json
$native = Get-Content -LiteralPath $NativeAudit -Raw | ConvertFrom-Json
if (-not $native.verification_passed -or $native.work_package -ne 'WP-1368' `
    -or (Hash-File $NativeAudit) -ne $boot.native_audit_sha256 `
    -or $native.native_identity_sha256 -ne $boot.native_identity_sha256 `
    -or $native.native_identity_sha256 -ne $identity.native_identity_sha256) { throw 'Native audit identity mismatch' }
$manifestPath = Join-Path $HardwareStageRoot 'PAYLOAD-SHA256SUMS'
if ((Hash-File $manifestPath) -ne $identity.payload_manifest_sha256) { throw 'Hardware manifest changed' }
foreach ($line in [IO.File]::ReadAllLines($manifestPath)) {
    if ($line -notmatch '^([0-9a-f]{64})  \./(.+)$') { throw 'Invalid hardware manifest row' }
    $expected = $Matches[1]; $relative = $Matches[2]
    $source = [IO.Path]::GetFullPath((Join-Path $HardwareStageRoot ('stage/' + $relative)))
    if (-not $source.StartsWith((Join-Path $HardwareStageRoot 'stage') + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Hardware path escaped stage' }
    if ((Hash-File $source) -ne $expected) { throw "Hardware payload changed: $relative" }
    $destination = Join-Path $RuntimeStageRoot ('stage/' + $relative)
    [void](New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force)
    Copy-Item -LiteralPath $source -Destination $destination
}
$stage = Join-Path $RuntimeStageRoot 'stage'
$eboot = Join-Path $stage 'USRDIR/EBOOT.BIN'
if ((Hash-File $eboot) -ne $identity.eboot_sha256) { throw 'Hardware EBOOT changed' }
$legacy = [ordered]@{}
foreach ($entry in $boot.replacements) {
    if ($entry.old -match '^/dev_hdd0/game/OMWP00010/USRDIR/openmw/(wp[0-9]+[-a-zA-Z0-9_]*\.enabled)$') {
        $name = $Matches[1]
        $path = Join-Path $stage ('USRDIR/openmw/' + $name)
        if (Test-Path -LiteralPath $path) { throw "Legacy fixture would overwrite packaged feature: $name" }
        [IO.File]::WriteAllText($path, "WP1369 retained legacy diagnostic fixture`n")
        $legacy[$name] = Hash-File $path
    }
}
$selector = Join-Path $stage 'USRDIR/openmw/session-mode.txt'
[IO.File]::WriteAllText($selector, "tes3mp`n")
$legacy['session-mode.txt'] = Hash-File $selector
if (Get-ChildItem -LiteralPath (Join-Path $stage 'USRDIR/openmw') -Filter '*.w1369of') { throw 'Private diagnostic keys must initially stay absent' }
# Renderer capture is independent; input automation requires the absent
# race/class/chargen sentinels. This one diagnostic file never enters a package.
$captureKey = Join-Path $stage 'USRDIR/openmw/wp1182-post-chargen-visible-ui.w1369of'
[IO.File]::WriteAllText($captureKey, "WP1369 external timed framebuffer capture only`n")
$captureKeyHash = Hash-File $captureKey
$config = Get-Content -LiteralPath (Join-Path $stage 'USRDIR/openmw/openmw.cfg') -Raw
if ($config -notmatch '(?m)^skip-menu=false\r?$' -or $config -match '(?m)^(load-savegame|script-run|start)=|^new-game=true') { throw 'Menu-first config contract failed' }
$ownerBefore = [ordered]@{}
foreach ($name in @('Morrowind.esm','Tribunal.esm','Bloodmoon.esm','Morrowind.bsa','Tribunal.bsa','Bloodmoon.bsa')) {
    if (-not (Test-Path -LiteralPath (Join-Path $OwnerContent $name) -PathType Leaf)) { throw "Missing owner content: $name" }
    $ownerBefore[$name] = Hash-File (Join-Path $OwnerContent $name)
}
$content = Join-Path $stage 'USRDIR/userdata/openmw/owned-goty-v1/content'
[void](New-Item -ItemType Directory -Path (Split-Path -Parent $content) -Force)
[void](New-Item -ItemType Junction -Path $content -Target $OwnerContent)
$emulatorRoot = Split-Path -Parent $Rpcs3Exe
$title = Join-Path $emulatorRoot 'dev_hdd0/game/OMWP00010'
if ($identity.fresh_profile -ne 'OPENMWPS3-W1369' -or $boot.fresh_profile -ne $identity.fresh_profile) { throw 'Unexpected hardware settings profile' }
$profile = Join-Path $emulatorRoot ('dev_hdd0/home/00000001/savedata/' + $identity.fresh_profile)
if ((Test-Path -LiteralPath $title) -or (Test-Path -LiteralPath $profile)) { throw 'Title or WP1369 profile already exists; refusing to replace state' }
[IO.File]::WriteAllBytes((Join-Path $RuntimeStageRoot 'original-active-input.yml'), $activeBytes)
$created = $false
$helper = $null
$helperStop = Join-Path $RuntimeStageRoot 'helper.stop'
$observationStop = Join-Path $RuntimeStageRoot 'observation.stop'
$commands = Join-Path $RuntimeStageRoot 'commands'
[void](New-Item -ItemType Directory -Path $commands)
$helperOut = Join-Path $RuntimeStageRoot 'vgamepad.out'
$helperErr = Join-Path $RuntimeStageRoot 'vgamepad.err'
$guestTmp = Join-Path $emulatorRoot 'dev_hdd0/tmp'
$captureNames = @('openmw_ps3_wp1182_post_chargen_visible_ui_readback_ready.txt',
    'openmw_ps3_wp1182_post_chargen_visible_ui_readback.txt',
    'openmw_ps3_wp1182_post_chargen_visible_ui_frame.ppm')
$captureBefore = @{}
try {
    foreach ($name in $captureNames) {
        $path = Join-Path $guestTmp $name
        if (Test-Path -LiteralPath $path) {
            $captureBefore[$name] = [IO.File]::ReadAllBytes($path)
            Remove-Item -LiteralPath $path
        }
    }
    $helperArguments = @(('"{0}"' -f (Join-Path $PSScriptRoot 'wp1370-vgamepad-interactive.py')), '--stop-file', ('"{0}"' -f $helperStop), '--profile-input', ('"{0}"' -f $templatePath), '--profile-output', ('"{0}"' -f $virtualProfile), '--capture-ready', ('"{0}"' -f (Join-Path $guestTmp $captureNames[0])))
    $helperArguments += @('--command-directory', ('"{0}"' -f $commands), '--observation-stop', ('"{0}"' -f $observationStop), '--hold-seconds', ($ObservationSeconds + 120))
    $helper = Start-Process -FilePath (Get-Command python).Source -WindowStyle Hidden -PassThru `
        -ArgumentList $helperArguments `
        -RedirectStandardOutput $helperOut -RedirectStandardError $helperErr
    $ready = $false
    for ($attempt=0; $attempt -lt 900; $attempt++) {
        if ($helper.HasExited) { throw 'Menu controller helper failed to register' }
        if ((Test-Path -LiteralPath $helperOut) -and (Get-Content -LiteralPath $helperOut -Raw) -match 'WP1370_VGAMEPAD_READY') { $ready = $true; break }
        Start-Sleep -Milliseconds 100
    }
    if (-not $ready -or $helper.HasExited -or -not (Test-Path -LiteralPath $virtualProfile)) { throw 'Menu controller registration timed out' }
    [IO.File]::WriteAllText($activePath, $activeText.Replace('global: Default', "global: $profileName"), [Text.UTF8Encoding]::new($false))
    [void](New-Item -ItemType Directory -Path (Split-Path -Parent $title) -Force)
    [void](New-Item -ItemType Junction -Path $title -Target $stage)
    $created = $true
    $hostExe = (Get-Process -Id $PID).Path
    & $hostExe -NoProfile -File (Join-Path $PSScriptRoot 'run-game-shell-rpcs3-wp1370.ps1') `
        -Rpcs3Exe $Rpcs3Exe -Eboot $eboot -EvidenceDirectory $EvidenceDirectory `
        -WorkPackage WP-1370 -RequiredContentFile Morrowind.esm -ExpectedSessionMode SinglePlayer `
        -PpuDecoder 'Interpreter (static)' -MaxLlvmCompileThreads 2 -PadProfile $profileName `
        -UseVideoRenderer -RequireRendererHandoff -RequireEngineLoop `
        -TimeoutSeconds ($ObservationSeconds + 120) -PostSessionGraceSeconds $ObservationSeconds -HostObservationStopFile $observationStop `
        -PreGameMarkerName 'openmw_ps3_w1369_pregame_handoff.txt' `
        -HandoffTraceName 'openmw_ps3_w1369_handoff_trace.txt'
    $baseExit = $LASTEXITCODE
    Assert-Rpcs3ExecutableStopped -Rpcs3Exe $Rpcs3Exe
    Get-ChildItem -LiteralPath (Join-Path $emulatorRoot 'dev_hdd0/tmp') -File | Where-Object {
        $_.Name -match '^openmw_ps3_wp?1369_.*\.txt$'
    } | ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $EvidenceDirectory }
}
finally {
    if ($helper) {
        [IO.File]::WriteAllText($helperStop, "stop`n")
        if (-not $helper.WaitForExit(5000)) { Stop-Process -Id $helper.Id -Force }
        if (Test-Path -LiteralPath $EvidenceDirectory) {
            Copy-Item -LiteralPath $helperOut -Destination (Join-Path $EvidenceDirectory 'vgamepad.out')
            Copy-Item -LiteralPath $helperErr -Destination (Join-Path $EvidenceDirectory 'vgamepad.err')
        }
    }
    Assert-Rpcs3ExecutableStopped -Rpcs3Exe $Rpcs3Exe
    foreach ($name in $captureNames) {
        $path = Join-Path $guestTmp $name
        if ((Test-Path -LiteralPath $path) -and (Test-Path -LiteralPath $EvidenceDirectory)) {
            Copy-Item -LiteralPath $path -Destination $EvidenceDirectory
        }
        if ($captureBefore.ContainsKey($name)) { [IO.File]::WriteAllBytes($path, $captureBefore[$name]) }
        elseif (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path }
    }
    [IO.File]::WriteAllBytes($activePath, $activeBytes)
    if (Test-Path -LiteralPath $virtualProfile) {
        Copy-Item -LiteralPath $virtualProfile -Destination (Join-Path $RuntimeStageRoot 'virtual-pad-profile.yml')
        Remove-Item -LiteralPath $virtualProfile
    }
    $inputRestored = (Hash-File $activePath) -eq $activeHash -and (Hash-File $templatePath) -eq $templateHash
    if ($created) {
        $link = Get-Item -LiteralPath $title -Force
        if ($link.LinkType -ne 'Junction' -or [IO.Path]::GetFullPath([string]@($link.Target)[0]) -ne $stage) { throw 'Unexpected title path; refusing to remove it' }
        [IO.Directory]::Delete($title)
    }
}
$base = Get-Content -LiteralPath (Join-Path $EvidenceDirectory 'result.json') -Raw | ConvertFrom-Json
Copy-Item -LiteralPath $NativeAudit -Destination (Join-Path $EvidenceDirectory 'native-audit.json')
Copy-Item -LiteralPath $BootIsolationReport -Destination (Join-Path $EvidenceDirectory 'boot-isolation.json')
Copy-Item -LiteralPath (Join-Path $HardwareStageRoot 'result.json') -Destination (Join-Path $EvidenceDirectory 'hardware-stage-identity.json')
Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $EvidenceDirectory 'executed-runner.ps1')
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'wp1370-vgamepad-interactive.py') -Destination (Join-Path $EvidenceDirectory 'executed-helper.py')
Copy-Item -LiteralPath $commands -Destination (Join-Path $EvidenceDirectory 'commands') -Recurse
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'run-game-shell-rpcs3-wp1370.ps1') -Destination (Join-Path $EvidenceDirectory 'executed-base-runner.ps1')
$tty = [IO.File]::ReadAllText((Join-Path $EvidenceDirectory 'TTY.log'))
$preGame = [IO.File]::ReadAllText((Join-Path $EvidenceDirectory 'guest-pregame-session-marker.txt'))
$payloadAudit = @([IO.File]::ReadAllLines($manifestPath) | ForEach-Object {
    if ($_ -notmatch '^([0-9a-f]{64})  \./(.+)$') { throw 'Invalid hardware manifest row' }
    $expected = $Matches[1]; $relative = $Matches[2]
    $packageHash = Hash-File (Join-Path $HardwareStageRoot ('stage/' + $relative))
    $runtimeHash = Hash-File (Join-Path $stage $relative)
    $expectedSettingsWrite = $false
    if ($relative -eq 'USRDIR/config/openmw/settings.cfg' -and $runtimeHash -ne $expected) {
        $beforeText = [IO.File]::ReadAllText((Join-Path $HardwareStageRoot ('stage/' + $relative)))
        $afterText = [IO.File]::ReadAllText((Join-Path $stage $relative))
        $expectedSettingsWrite = $afterText -ceq ($beforeText.Replace("`r`n", "`n") + "`n[Video]`nresolution x = 1280`nresolution y = 720`n")
    }
    [ordered]@{ path=$relative; expected_sha256=$expected; package_sha256=$packageHash; runtime_sha256=$runtimeHash;
        expected_720p_settings_write=$expectedSettingsWrite;
        passed=($packageHash -eq $expected -and ($runtimeHash -eq $expected -or $expectedSettingsWrite)) }
})
$ownerAudit = @($ownerBefore.Keys | ForEach-Object {
    $actual = Hash-File (Join-Path $OwnerContent $_)
    [ordered]@{ path=$_; expected_sha256=$ownerBefore[$_]; actual_sha256=$actual; passed=($actual -eq $ownerBefore[$_]) }
})
$payloadsPreserved = $payloadAudit.Count -eq $identity.stage_files -and @($payloadAudit | Where-Object { -not $_.passed }).Count -eq 0
$ownersPreserved = $ownerAudit.Count -eq 6 -and @($ownerAudit | Where-Object { -not $_.passed }).Count -eq 0
$titleInputRestored = (Test-Path -LiteralPath $defaultTitleInput) -eq $defaultTitleInputExists
if ($defaultTitleInputExists) { $titleInputRestored = $titleInputRestored -and (Hash-File $defaultTitleInput) -eq $defaultTitleInputHash }
$audit = [ordered]@{ work_package='WP-1369'; selected_rpcs3_stopped=$true;
    payload_count=$payloadAudit.Count; owner_count=$ownerAudit.Count; passed=($payloadsPreserved -and $ownersPreserved);
    payloads=$payloadAudit; owner_files=$ownerAudit }
[IO.File]::WriteAllText((Join-Path $EvidenceDirectory 'post-run-payload-audit.json'), ($audit | ConvertTo-Json -Depth 6) + "`n", [Text.UTF8Encoding]::new($false))
$checks = [ordered]@{
    hardware_payloads_and_expected_runtime_settings = $payloadsPreserved
    owner_files_preserved = $ownersPreserved
    hardware_manifest_preserved = (Hash-File $manifestPath) -eq $identity.payload_manifest_sha256
    main_config_restored = (Hash-File $mainConfigPath) -eq $mainConfigHash
    existing_pregame_input_preserved = $titleInputRestored
    temporary_input_profile_removed = -not (Test-Path -LiteralPath $virtualProfile)
    installed_title_junction_removed = -not (Test-Path -LiteralPath $title)
    input_profiles_restored = $inputRestored
    exact_hardware_image = $base.eboot_sha256 -eq $identity.eboot_sha256
    engine_entry = [bool]$base.engine_entry_observed
    content_loaded = [bool]$base.required_content_loaded
    engine_loop = [bool]$base.engine_loop_observed
    renderer_handoff = [bool]$base.renderer_handoff_ready
    process_survived = [bool]$base.process_alive_after_grace -and -not $base.timed_out
    decoder = $base.ppu_decoder_request_honored -and $base.ppu_decoder -eq 'Interpreter (static)'
    no_fatal_or_enomem = $base.fatal_lines -eq 0 -and $base.cell_enomem_lines -eq 0
    observation_complete = [bool]$base.host_observation_completed -and -not $base.live_guest_log_reads
    mono_gamepad_single_player = $preGame -match 'profile=0 ' -and $preGame -match ' display_profile=0 ' -and $preGame -match ' session_mode=0'
    menu_layout = $tty -match 'MENU_ACTION schema=1 phase=layout state=0 chargen=0' -and $tty -match 'MENU_ACTION schema=1 phase=focus_seed name=newgame'
    title_music = $tty -match 'Playing "music/special/morrowind title.mp3"'
    no_chargen_automation = $tty -notmatch 'OPENMW_PS3_(WP1181_CHARGEN_COMPLETION|WP1182_POST_CHARGEN_VISIBLE_UI)_CONFIG schema=1 enabled=1'
    ordinary_new_game_order = $tty -match '(?s)MENU_ACTION schema=1 phase=click name=newgame.*Starting a new game.*Loading cell Imperial Prison Ship'
    one_new_game_start = [regex]::Matches($tty, 'Starting a new game').Count -eq 1
    no_new_game_failure = $tty -notmatch 'Failed to start new game|CHARGEN_COMPLETION_ACTION'
    ordinary_name_committed = $tty -match 'WP1054_CHARGEN schema=1 stage=name_committed bytes=1'
    name_stage_advanced = $tty -match 'WP1054_CHARGEN schema=1 stage=name_stage_advanced creation_stage=1'
    no_automatic_name = $tty -notmatch 'OSK_AUTOCOMMIT'
    native_world_observed = [bool]$base.native_world_active_observed
    no_forced_stereo = $tty -notmatch 'OPENMW_PS3_WP120[45]_[^\r\n]*REQUEST schema=1 sentinel=1'
    controller_helper_completed = [IO.File]::ReadAllText($helperOut).Contains('WP1370_VGAMEPAD_DONE bootstrap=5')
    requested_movement_input_complete = @(Get-ChildItem -LiteralPath $commands -Filter '*.done.json').Count -gt 0
    controller_confirmation_observed = $tty -match 'MENU_ACTION schema=1 phase=click name=newgame'
    legacy_files_preserved = $true
    capture_key_preserved = (Hash-File $captureKey) -eq $captureKeyHash
    only_renderer_capture_key = @(Get-ChildItem -LiteralPath (Join-Path $stage 'USRDIR/openmw') -Filter '*.w1369of').Count -eq 1
    capture_ready_emitted = [IO.File]::ReadAllText($helperOut).Contains('"kind": "capture"')
    capture_collected = (Test-Path -LiteralPath (Join-Path $EvidenceDirectory $captureNames[1])) -and (Test-Path -LiteralPath (Join-Path $EvidenceDirectory $captureNames[2]))
    capture_files_restored = $true
}
foreach ($name in $captureNames) {
    $path = Join-Path $guestTmp $name
    if ($captureBefore.ContainsKey($name)) {
        $expected = [Convert]::ToBase64String($captureBefore[$name])
        if (-not (Test-Path -LiteralPath $path) -or [Convert]::ToBase64String([IO.File]::ReadAllBytes($path)) -cne $expected) { $checks.capture_files_restored = $false }
    } elseif (Test-Path -LiteralPath $path) { $checks.capture_files_restored = $false }
}
foreach ($name in $legacy.Keys) {
    if ((Hash-File (Join-Path $stage ('USRDIR/openmw/' + $name))) -ne $legacy[$name]) { $checks.legacy_files_preserved = $false }
}
foreach ($master in @('Morrowind','Tribunal','Bloodmoon')) {
    $checks["loaded_${master}_master"] = $tty.Contains("Loading content file $master.esm")
    $checks["opened_${master}_archive"] = $tty -match ('Adding BSA archive [^\r\n]*/' + $master + '\.bsa')
}
$result = [ordered]@{ work_package='WP-1370-INTERACTIVE-NEW-GAME-RPCS3'; eboot_sha256=$identity.eboot_sha256;
    movement_requested=$true; interactive_commands=$true;
    hardware_payload_manifest_sha256=$identity.payload_manifest_sha256;
    base_runner_exit_code=$baseExit; inherited_base_passed=[bool]$base.passed; checks=$checks;
    retained_legacy_files=$legacy; elapsed_seconds=$base.elapsed_seconds;
    physical_ps3_evidence=$false; gameplay_validated=$false; chargen_complete=$false;
    framebuffer_inspected=$false; passed=-not ($checks.Values -contains $false) }
[IO.File]::WriteAllText((Join-Path $EvidenceDirectory 'wp1370-new-game-visible-result.json'), ($result | ConvertTo-Json -Depth 6) + "`n")
$result | ConvertTo-Json -Depth 6
if (-not $result.passed) { exit 1 }
# The inherited shell runner's session gate is separate from these menu checks.
exit 0
