[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string] $Rpcs3Exe,
    [Parameter(Mandatory=$true)][string] $HardwareStageRoot,
    [Parameter(Mandatory=$true)][string] $NativeIdentity,
    [Parameter(Mandatory=$true)][string] $OwnerContent,
    [Parameter(Mandatory=$true)][string] $RuntimeStageRoot,
    [Parameter(Mandatory=$true)][string] $EvidenceDirectory,
    [ValidateRange(240,3600)][int] $ObservationSeconds = 660,
    [ValidateSet(0)][int] $DisplayProfile = 0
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
$mainConfigBytes = [IO.File]::ReadAllBytes($mainConfigPath)
$defaultTitleInput = Join-Path (Split-Path -Parent $Rpcs3Exe) 'dev_hdd0/home/00000001/savedata/OPENMWPS3-INPUT/INPUTCFG'
$defaultTitleInputExists = Test-Path -LiteralPath $defaultTitleInput
$defaultTitleInputHash = if ($defaultTitleInputExists) { Hash-File $defaultTitleInput } else { $null }
$activeText = [Text.UTF8Encoding]::new($false).GetString($activeBytes)
if ([regex]::Matches($activeText, '(?m)^  global: Default\r?$').Count -ne 1) { throw 'Expected Default input profile' }
$profileName = 'WP1444-' + [guid]::NewGuid().ToString('N')
$virtualProfile = Join-Path $inputRoot "global/$profileName.yml"
$inputRestored = $false
if (-not $RuntimeStageRoot.StartsWith((Join-Path $root 'artifacts\diagnostics') + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Runtime stage escaped diagnostics' }
if (Test-Path -LiteralPath $RuntimeStageRoot) { throw 'Runtime stage must be new' }
$identity = Get-Content -LiteralPath (Join-Path $HardwareStageRoot 'result.json') -Raw | ConvertFrom-Json
$native = Get-Content -LiteralPath $NativeIdentity -Raw | ConvertFrom-Json
if (-not $native.passed -or -not $native.control_reproduced_exactly -or -not $native.inputs_unchanged `
    -or (Hash-File $NativeIdentity) -ne $identity.native_identity_sha256 `
    -or $native.eboot_sha256 -ne $identity.eboot_sha256) { throw 'Native identity mismatch' }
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
$saveFixture = Join-Path $root 'artifacts/diagnostics/wp1442-owner-hill-save-v1/kevy/Hill_Return.omwsave'
$saveExpected = '9787f84259cafcec781881feec15c1b45485bfff0b411ad7c8c636c458ef3485'
if ((Hash-File $saveFixture) -ne $saveExpected) { throw 'Owner save fixture changed' }
$saveCopy = Join-Path $stage 'USRDIR/userdata/openmw/saves/kevy/Hill_Return.omwsave'
if (Test-Path -LiteralPath $saveCopy) { throw 'Unexpected runtime save' }
[void](New-Item -ItemType Directory -Path (Split-Path -Parent $saveCopy) -Force)
Copy-Item -LiteralPath $saveFixture -Destination $saveCopy
if ((Hash-File $saveCopy) -ne $saveExpected) { throw 'Save copy mismatch' }
$eboot = Join-Path $stage 'USRDIR/EBOOT.BIN'
if ((Hash-File $eboot) -ne $identity.eboot_sha256) { throw 'Hardware EBOOT changed' }
$legacy = [ordered]@{}
if (Get-ChildItem -LiteralPath (Join-Path $stage 'USRDIR/openmw') -Filter '*.w1444of') { throw 'Private diagnostic keys must initially stay absent' }
# Renderer capture is independent; input automation requires the absent
# race/class/chargen sentinels. This one diagnostic file never enters a package.
$captureKey = Join-Path $stage 'USRDIR/openmw/wp1182-post-chargen-visible-ui.w1444of'
[IO.File]::WriteAllText($captureKey, "WP1444 externally requested framebuffer capture only`n")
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
if ($identity.fresh_profile -ne 'OPENMWPS3-W1444' -or $native.fresh_profile -ne $identity.fresh_profile) { throw 'Unexpected hardware settings profile' }
$profile = Join-Path $emulatorRoot ('dev_hdd0/home/00000001/savedata/' + $identity.fresh_profile)
if ((Test-Path -LiteralPath $title) -or (Test-Path -LiteralPath $profile)) { throw 'Title or WP1444 profile already exists; refusing to replace state' }
[IO.File]::WriteAllBytes((Join-Path $RuntimeStageRoot 'original-active-input.yml'), $activeBytes)
$created = $false
$createdSelectionProfile = $false
$runtimeMarkersBefore = @{}
$markersPrepared = $false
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
$capturePrepared = $false
try {
    $configuration = [Text.UTF8Encoding]::new($false).GetString($mainConfigBytes)
    foreach ($entry in @(@('3D Display Enabled','true'),@('Resolution','1280x720'))) {
        $pattern = '(?m)^  ' + [regex]::Escape($entry[0]) + ': [^\r\n]+(\r?)$'
        if ([regex]::Matches($configuration, $pattern).Count -ne 1) { throw 'Missing emulator display field' }
        $configuration = [regex]::Replace($configuration, $pattern, ('  ' + $entry[0] + ': ' + $entry[1] + '$1'))
    }
    [IO.File]::WriteAllText($mainConfigPath, $configuration, [Text.UTF8Encoding]::new($false))
    # This is a newly created test profile. The user's existing profile stays intact.
    [void](New-Item -ItemType Directory -Path $profile)
    $createdSelectionProfile = $true
    & python -X utf8 (Join-Path $root 'tools/prepare_traversal_selection_wp1444.py') --source (Split-Path -Parent $defaultTitleInput) --output $profile --profile $DisplayProfile
    if ($LASTEXITCODE -ne 0) { throw 'Test saved-selection preparation failed' }
    Copy-Item -LiteralPath (Join-Path $profile 'INPUTCFG') -Destination (Join-Path $RuntimeStageRoot 'selected-INPUTCFG')
    Copy-Item -LiteralPath (Join-Path $profile 'PARAM.SFO') -Destination (Join-Path $RuntimeStageRoot 'selected-PARAM.SFO')
    foreach ($marker in @(Get-ChildItem -LiteralPath $guestTmp -File | Where-Object { $_.Name -match '^openmw_ps3_wp?(1372|1374|1375|1402|1412|1413|1436|1444)_.*\.txt$' })) {
        $runtimeMarkersBefore[$marker.Name] = [IO.File]::ReadAllBytes($marker.FullName)
    }
    $markersPrepared = $true
    foreach ($name in $runtimeMarkersBefore.Keys) { Remove-Item -LiteralPath (Join-Path $guestTmp $name) }
    foreach ($name in $captureNames) {
        $path = Join-Path $guestTmp $name
        if (Test-Path -LiteralPath $path) {
            $captureBefore[$name] = [IO.File]::ReadAllBytes($path)
        }
    }
    $capturePrepared = $true
    foreach ($name in $captureBefore.Keys) { Remove-Item -LiteralPath (Join-Path $guestTmp $name) }
    $helperArguments = @(('"{0}"' -f (Join-Path $PSScriptRoot 'wp1390-vgamepad-ui.py')), '--stop-file', ('"{0}"' -f $helperStop), '--profile-input', ('"{0}"' -f $templatePath), '--profile-output', ('"{0}"' -f $virtualProfile), '--capture-ready', ('"{0}"' -f (Join-Path $guestTmp $captureNames[0])))
    $helperArguments += @('--command-directory', ('"{0}"' -f $commands), '--observation-stop', ('"{0}"' -f $observationStop), '--hold-seconds', ($ObservationSeconds + 120))
    $helper = Start-Process -FilePath (Get-Command python).Source -WindowStyle Hidden -PassThru `
        -ArgumentList $helperArguments `
        -RedirectStandardOutput $helperOut -RedirectStandardError $helperErr
    $ready = $false
    for ($attempt=0; $attempt -lt 900; $attempt++) {
        if ($helper.HasExited) { throw 'Menu controller helper failed to register' }
        if ((Test-Path -LiteralPath $helperOut) -and (Get-Content -LiteralPath $helperOut -Raw) -match 'WP1390_VGAMEPAD_READY') { $ready = $true; break }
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
        -WorkPackage WP-1444 -RequiredContentFile Morrowind.esm -ExpectedSessionMode SinglePlayer `
        -PpuDecoder 'Interpreter (static)' -MaxLlvmCompileThreads 2 -PadProfile $profileName `
        -UseVideoRenderer -RequireRendererHandoff -RequireEngineLoop `
        -TimeoutSeconds ($ObservationSeconds + 120) -PostSessionGraceSeconds $ObservationSeconds -HostObservationStopFile $observationStop `
        -PreGameMarkerName 'openmw_ps3_w1444_pregame_handoff.txt' `
        -HandoffTraceName 'openmw_ps3_w1444_handoff_trace.txt'
    $baseExit = $LASTEXITCODE
    Assert-Rpcs3ExecutableStopped -Rpcs3Exe $Rpcs3Exe
    Get-ChildItem -LiteralPath (Join-Path $emulatorRoot 'dev_hdd0/tmp') -File | Where-Object {
        $_.Name -match '^openmw_ps3_wp?(1372|1374|1375|1402|1412|1413|1436|1444)_.*\.txt$'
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
    if ($capturePrepared) { foreach ($name in $captureNames) {
        $path = Join-Path $guestTmp $name
        if ((Test-Path -LiteralPath $path) -and (Test-Path -LiteralPath $EvidenceDirectory)) {
            Copy-Item -LiteralPath $path -Destination $EvidenceDirectory
        }
        if ($captureBefore.ContainsKey($name)) { [IO.File]::WriteAllBytes($path, $captureBefore[$name]) }
        elseif (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path }
    } }
    [IO.File]::WriteAllBytes($activePath, $activeBytes)
    if (Test-Path -LiteralPath $virtualProfile) {
        Copy-Item -LiteralPath $virtualProfile -Destination (Join-Path $RuntimeStageRoot 'virtual-pad-profile.yml')
        Remove-Item -LiteralPath $virtualProfile
    }
    [IO.File]::WriteAllBytes($mainConfigPath, $mainConfigBytes)
    if ($markersPrepared) {
        foreach ($marker in @(Get-ChildItem -LiteralPath $guestTmp -File | Where-Object { $_.Name -match '^openmw_ps3_wp?(1372|1374|1375|1402|1412|1413|1436|1444)_.*\.txt$' })) {
            if (Test-Path -LiteralPath $EvidenceDirectory) { Copy-Item -LiteralPath $marker.FullName -Destination $EvidenceDirectory -Force }
            Remove-Item -LiteralPath $marker.FullName
        }
        foreach ($name in $runtimeMarkersBefore.Keys) { [IO.File]::WriteAllBytes((Join-Path $guestTmp $name), $runtimeMarkersBefore[$name]) }
    }
    if ($createdSelectionProfile) {
        if ([IO.Path]::GetFullPath($profile) -ne (Join-Path $emulatorRoot 'dev_hdd0/home/00000001/savedata/OPENMWPS3-W1444')) { throw 'Unexpected selection-profile cleanup target' }
        $profileItem = Get-Item -LiteralPath $profile -Force
        if ($profileItem.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Unexpected profile link' }
        # Only remove the two files this runner created. Unexpected files stop cleanup.
        $profileFiles = @(Get-ChildItem -LiteralPath $profile -Force)
        if (@($profileFiles | Where-Object { $_.PSIsContainer -or $_.Name -notin @('INPUTCFG','PARAM.SFO') }).Count -ne 0) { throw 'Unexpected files in test profile' }
        foreach ($profileFile in $profileFiles) { Remove-Item -LiteralPath $profileFile.FullName }
        [IO.Directory]::Delete($profile)
    }
    $inputRestored = (Hash-File $activePath) -eq $activeHash -and (Hash-File $templatePath) -eq $templateHash
    if ($created) {
        $link = Get-Item -LiteralPath $title -Force
        if ($link.LinkType -ne 'Junction' -or [IO.Path]::GetFullPath([string]@($link.Target)[0]) -ne $stage) { throw 'Unexpected title path; refusing to remove it' }
        [IO.Directory]::Delete($title)
    }
}
$base = Get-Content -LiteralPath (Join-Path $EvidenceDirectory 'result.json') -Raw | ConvertFrom-Json
Copy-Item -LiteralPath $NativeIdentity -Destination (Join-Path $EvidenceDirectory 'native-identity.json')
Copy-Item -LiteralPath (Join-Path $HardwareStageRoot 'result.json') -Destination (Join-Path $EvidenceDirectory 'hardware-stage-identity.json')
Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $EvidenceDirectory 'executed-runner.ps1')
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'wp1390-vgamepad-ui.py') -Destination (Join-Path $EvidenceDirectory 'executed-helper.py')
Copy-Item -LiteralPath (Join-Path $RuntimeStageRoot 'selected-INPUTCFG') -Destination $EvidenceDirectory
Copy-Item -LiteralPath (Join-Path $RuntimeStageRoot 'selected-PARAM.SFO') -Destination $EvidenceDirectory
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'run-game-shell-rpcs3-wp1370.ps1') -Destination (Join-Path $EvidenceDirectory 'executed-base-runner.ps1')
Copy-Item -LiteralPath $commands -Destination (Join-Path $EvidenceDirectory 'commands') -Recurse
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
        $cameraPattern = '(?m)^viewing distance = ([0-9]+(?:\.[0-9]+)?)\r?$'
        $cameraMatches = [regex]::Matches($afterText, $cameraPattern)
        $validCamera = $cameraMatches.Count -eq 1 -and [double]$cameraMatches[0].Groups[1].Value -ge 2048 -and [double]$cameraMatches[0].Groups[1].Value -le 6144
        $normalizedAfter = [regex]::Replace($afterText, $cameraPattern, 'viewing distance = 4096')
        $settingsBase = $beforeText.Replace("`r`n", "`n")
        $videoSuffix = "`n[Video]`nresolution x = 1280`nresolution y = 720`n"
        $saveSuffix = "`n[Saves]`ncharacter = kevy`n"
        $expectedSettingsWrite = $validCamera -and (($normalizedAfter -ceq ($settingsBase + $videoSuffix)) -or ($normalizedAfter -ceq ($settingsBase + $saveSuffix + $videoSuffix)) -or ($normalizedAfter -ceq ($settingsBase + $videoSuffix + $saveSuffix)))
    }
    [ordered]@{ path=$relative; expected_sha256=$expected; package_sha256=$packageHash; runtime_sha256=$runtimeHash;
        expected_720p_settings_write=$expectedSettingsWrite;
        passed=($packageHash -eq $expected -and ($runtimeHash -eq $expected -or $expectedSettingsWrite)) }
})
$ownerAudit = @($ownerBefore.Keys | ForEach-Object {
    $actual = Hash-File (Join-Path $OwnerContent $_)
    [ordered]@{ path=$_; expected_sha256=$ownerBefore[$_]; actual_sha256=$actual; passed=($actual -eq $ownerBefore[$_]) }
})
$payloadsPreserved = $payloadAudit.Count -eq $identity.raw_payloads_verified -and @($payloadAudit | Where-Object { -not $_.passed }).Count -eq 0
$ownersPreserved = $ownerAudit.Count -eq 6 -and @($ownerAudit | Where-Object { -not $_.passed }).Count -eq 0
$titleInputRestored = (Test-Path -LiteralPath $defaultTitleInput) -eq $defaultTitleInputExists
if ($defaultTitleInputExists) { $titleInputRestored = $titleInputRestored -and (Hash-File $defaultTitleInput) -eq $defaultTitleInputHash }
$audit = [ordered]@{ work_package='WP-1444'; selected_rpcs3_stopped=$true;
    payload_count=$payloadAudit.Count; owner_count=$ownerAudit.Count; passed=($payloadsPreserved -and $ownersPreserved);
    payloads=$payloadAudit; owner_files=$ownerAudit }
[IO.File]::WriteAllText((Join-Path $EvidenceDirectory 'post-run-payload-audit.json'), ($audit | ConvertTo-Json -Depth 6) + "`n", [Text.UTF8Encoding]::new($false))
$cellTracePath = Join-Path $EvidenceDirectory 'openmw_ps3_w1402_cell_load_trace.txt'
$cellTrace = if (Test-Path -LiteralPath $cellTracePath) { [IO.File]::ReadAllText($cellTracePath) } else { '' }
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
    selected_gamepad_single_player = $preGame -match 'profile=0 ' -and $preGame -match (' display_profile=' + $DisplayProfile + ' ') -and $preGame -match ' session_mode=0'
    menu_layout = $tty -match 'MENU_ACTION schema=1 phase=focus name=loadgame'
    title_music = $tty -match 'Playing "music/special/morrowind title.mp3"'
    no_chargen_automation = $tty -notmatch 'OPENMW_PS3_(WP1181_CHARGEN_COMPLETION|WP1182_POST_CHARGEN_VISIBLE_UI)_CONFIG schema=1 enabled=1'
    ordinary_load_order = $tty -match '(?s)MENU_ACTION schema=1 phase=click name=loadgame.*Reading save file .*Loading cell Seyda Neen'
    save_loaded = [regex]::Matches($tty, 'Reading save file ').Count -ge 1
    no_new_game_started = $tty -notmatch 'Starting a new game'
    no_save_reload_failure = $tty -notmatch 'Failed to load saved game|OPENMW_PS3_UI_STAGING_OOM|Native UI packet rejected'
    owner_save_preserved = (Hash-File $saveFixture) -eq $saveExpected -and (Hash-File $saveCopy) -eq $saveExpected
    exterior_loaded = $tty -match 'Loading cell Seyda Neen'
    no_automatic_name = $tty -notmatch 'OSK_AUTOCOMMIT'
    native_world_observed = [bool]$base.native_world_active_observed
    no_new_game_exception = $tty -notmatch 'Failed to start new game|NEW_GAME_PROGRESS[^\r\n]*stage=new_game_exception'
    no_forced_stereo = $tty -notmatch 'OPENMW_PS3_WP120[45]_[^\r\n]*REQUEST schema=1 sentinel=1'
    selected_profile_loaded = $tty -match ('OPENMW_PS3_NATIVE_BOOT_PROFILE_READY schema=1 .*display_profile=' + $DisplayProfile + ' stereo_depth=10 ')
    controller_helper_completed = [IO.File]::ReadAllText($helperOut) -match 'WP1390_VGAMEPAD_DONE bootstrap=0 commands=[0-9]+ captured=1 finished=1'
    selection_profile_removed = -not (Test-Path -LiteralPath $profile)
    display_configuration_observed = if ($DisplayProfile -eq 2) { $tty -match 'OPENMW_PS3_VIDEO_MODE_TRANSITION schema=2 passed=1 [^\r\n]*configured=0x81' } else { $tty -match 'OPENMW_PS3_VIDEO_MODE_TRANSITION schema=2 passed=1 [^\r\n]*size=1280x720' }
    legacy_files_preserved = $true
    capture_key_preserved = (Hash-File $captureKey) -eq $captureKeyHash
    only_renderer_capture_key = @(Get-ChildItem -LiteralPath (Join-Path $stage 'USRDIR/openmw') -Filter '*.w1444of').Count -eq 1
    capture_ready_emitted = [IO.File]::ReadAllText($helperOut).Contains('"kind": "capture"')
    capture_collected = (Test-Path -LiteralPath (Join-Path $EvidenceDirectory $captureNames[1])) -and (Test-Path -LiteralPath (Join-Path $EvidenceDirectory $captureNames[2]))
    capture_files_restored = $true
    diagnostic_markers_restored = $true
    gpu_progress_collected = Test-Path -LiteralPath (Join-Path $EvidenceDirectory 'openmw_ps3_w1374_gpu_progress.txt')
    wait_trace_collected = Test-Path -LiteralPath (Join-Path $EvidenceDirectory 'openmw_ps3_w1372_rsx_wait_trace.txt')
}
foreach ($marker in @(Get-ChildItem -LiteralPath $guestTmp -File | Where-Object { $_.Name -match '^openmw_ps3_wp?(1372|1374|1375|1402|1412|1413|1436|1444)_.*\.txt$' })) {
    if (-not $runtimeMarkersBefore.ContainsKey($marker.Name)) { $checks.diagnostic_markers_restored = $false }
}
foreach ($name in $runtimeMarkersBefore.Keys) {
    $path = Join-Path $guestTmp $name
    if (-not (Test-Path -LiteralPath $path) -or [Convert]::ToBase64String([IO.File]::ReadAllBytes($path)) -cne [Convert]::ToBase64String($runtimeMarkersBefore[$name])) { $checks.diagnostic_markers_restored = $false }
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
$result = [ordered]@{ work_package='WP-1444-EXTERIOR-BUDGET'; eboot_sha256=$identity.eboot_sha256;
    display_profile=$DisplayProfile; movement_requested=$true; name_input_requested=$false; interactive_commands=$true; timed_commands=$false;
    hardware_payload_manifest_sha256=$identity.payload_manifest_sha256;
    base_runner_exit_code=$baseExit; inherited_base_passed=[bool]$base.passed; checks=$checks;
    retained_legacy_files=$legacy; elapsed_seconds=$base.elapsed_seconds;
    physical_ps3_evidence=$false; gameplay_validated=$false; chargen_complete=$false;
    framebuffer_inspected=$false; passed=-not ($checks.Values -contains $false) }
[IO.File]::WriteAllText((Join-Path $EvidenceDirectory 'wp1444-traversal-result.json'), ($result | ConvertTo-Json -Depth 6) + "`n")
$result | ConvertTo-Json -Depth 6
if (-not $result.passed) { exit 1 }
# The inherited shell runner's session gate is separate from these New Game checks.
exit 0
