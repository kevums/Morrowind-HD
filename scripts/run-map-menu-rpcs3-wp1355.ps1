[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [string] $StageRoot = (Join-Path $PSScriptRoot '../artifacts/diagnostics/wp1310-nearby-town-rpcs3-v1'),
    [ValidatePattern('^[0-9a-f]{64}$')] [string] $ExpectedEbootSha256 = 'b52058814353bed758d5214618c37853a29f6932bde5e85da01391ca8de50277',
    [ValidatePattern('^WP-[0-9]+$')] [string] $WorkPackage = 'WP-1310',
    [ValidateRange(120,1200)] [int] $TimeoutSeconds = 480,
    [ValidateRange(60,1200)] [int] $PostSessionGraceSeconds = 300,
    [switch] $CaptureParticleShaders,
    [switch] $CaptureUntexturedShader,
    [switch] $CaptureLaterScene,
    [switch] $DrawWeapon,
    [switch] $DrawWeaponAfterLaterCapture,
    [switch] $SelectMapTab,
    [ValidateRange(0,3)] [double] $WalkBeforeMenuSeconds = 0
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if (-not $CaptureLaterScene) { throw 'Map-menu probe requires later captures' }
if ($DrawWeaponAfterLaterCapture -and (-not $DrawWeapon -or -not $CaptureLaterScene)) { throw 'Delayed draw requires DrawWeapon and CaptureLaterScene' }
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
. (Join-Path $PSScriptRoot 'rpcs3-process-guard.ps1')
Assert-Rpcs3ExecutableStopped -Rpcs3Exe $Rpcs3Exe
$expectedEboot = $ExpectedEbootSha256
function Hash-File([string] $path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
if (Test-Path -LiteralPath $EvidenceDirectory) { throw 'Evidence directory must be new' }
$identity = Get-Content -LiteralPath (Join-Path $StageRoot 'result.json') -Raw | ConvertFrom-Json
if ($identity.work_package -ne ($WorkPackage + '-NEARBY-TOWN') -or $identity.eboot_sha256 -ne $expectedEboot `
    -or $identity.distant_terrain_enabled -or $identity.object_paging_enabled `
    -or (Hash-File (Join-Path $StageRoot 'PAYLOAD-SHA256SUMS')) -ne $identity.payload_manifest_sha256) { throw 'Town stage identity drifted' }
foreach ($row in [IO.File]::ReadAllLines((Join-Path $StageRoot 'PAYLOAD-SHA256SUMS'))) {
    if ($row -notmatch '^([0-9a-f]{64})  \./(.+)$' -or (Hash-File (Join-Path $StageRoot "stage/$($Matches[2])")) -ne $Matches[1]) { throw 'Town payload changed' }
}
$rpcRoot = Split-Path -Parent $Rpcs3Exe
$mainConfigPath = Join-Path $rpcRoot 'config/config.yml'
$mainConfigBytes = [IO.File]::ReadAllBytes($mainConfigPath)
$mainConfigHash = Hash-File $mainConfigPath
$inputRoot = Join-Path $rpcRoot 'config/input_configs'
$activePath = Join-Path $inputRoot 'active_input_configurations.yml'
$template = Join-Path $inputRoot 'global/Default.yml'
$profileName = 'WP1310-' + [guid]::NewGuid().ToString('N')
$profilePath = Join-Path $inputRoot "global/$profileName.yml"
$activeBytes = [IO.File]::ReadAllBytes($activePath)
$activeHash = Hash-File $activePath
$templateHash = Hash-File $template
$activeText = [Text.UTF8Encoding]::new($false).GetString($activeBytes)
if ([regex]::Matches($activeText, '(?m)^  global: Default\r?$').Count -ne 1) { throw 'Expected Default profile' }
$recordPath = Join-Path $rpcRoot 'dev_hdd0/home/00000001/savedata/OPENMWPS3-INPUT/INPUTCFG'
$recordBytes = [IO.File]::ReadAllBytes($recordPath)
$recordHash = Hash-File $recordPath
$guestTmp = Join-Path $rpcRoot 'dev_hdd0/tmp'
$traces = @('openmw_ps3_wp1298_nearby_readback.txt','openmw_ps3_wp1298_nearby_frame.ppm')
if ($CaptureParticleShaders) {
    $traces += @('openmw_ps3_wp1318_particle_fire.shaderbin','openmw_ps3_wp1318_particle_smoke.shaderbin')
}
if ($CaptureUntexturedShader) {
    $traces += 'openmw_ps3_wp1321_untextured.shaderbin'
}
if ($CaptureLaterScene) {
    if (-not $identity.later_scene_capture_requested -or -not (Test-Path -LiteralPath (
        Join-Path $StageRoot 'stage/USRDIR/openmw/wp1324-later-scene-capture.enabled'))) { throw 'Later capture was not staged' }
    foreach ($ordinal in 1..3) {
        $traces += @("openmw_ps3_wp1324_later_$ordinal.txt", "openmw_ps3_wp1324_later_$ordinal.ppm")
    }
}
$traceBefore = @{}
$helperStem = Join-Path ([IO.Path]::GetTempPath()) ('wp1310-idle-' + [guid]::NewGuid().ToString('N'))
$helperOut = $helperStem + '.out'
$helperErr = $helperStem + '.err'
$helper = $null
$runtimeStopped = $false
$filesSafeToRestore = $false
$baseExit = $null
$failure = $null
try {
    foreach ($name in $traces) {
        $path = Join-Path $guestTmp $name
        if (Test-Path -LiteralPath $path) { $traceBefore[$name] = [IO.File]::ReadAllBytes($path); Remove-Item -LiteralPath $path -Force }
    }
    & python (Join-Path $PSScriptRoot '../tools/write_ps3_pregame_quality_record_wp1197.py') --input $recordPath --output $recordPath --preset balanced
    if ($LASTEXITCODE -ne 0) { throw 'Failed to set fixture quality' }
    & python (Join-Path $PSScriptRoot '../tools/write_ps3_pregame_display_record_wp1209.py') --input $recordPath --output $recordPath --profile 720p60 --depth-step 10
    if ($LASTEXITCODE -ne 0) { throw 'Failed to set fixture display' }
    $helperArgs = @(
        ('"{0}"' -f (Join-Path $PSScriptRoot 'wp1355-vgamepad-map-menu.py')),
        '--module-root', ('"{0}"' -f (Join-Path $PSScriptRoot '../.cache/wp1170-vgamepad')),
        '--profile-input', ('"{0}"' -f $template), '--profile-output', ('"{0}"' -f $profilePath),
        '--hold-seconds', [string]([Math]::Min(1200, $TimeoutSeconds + 120)))
    if ($DrawWeapon) {
        if (-not $identity.PSObject.Properties['equipped_weapon_fixture'] -or -not $identity.equipped_weapon_fixture) { throw 'Draw input requires a staged equipped-weapon fixture' }
        $drawMarker = if ($DrawWeaponAfterLaterCapture) { 'openmw_ps3_wp1324_later_1.txt' } else { 'openmw_ps3_wp1298_nearby_readback.txt' }
        $helperArgs += @('--draw-after-marker', ('"{0}"' -f (Join-Path $guestTmp $drawMarker)))
    }
    $helperArgs += @('--menu-markers-directory', ('"{0}"' -f $guestTmp))
    if ($SelectMapTab) { $helperArgs += '--select-map-tab' }
    if ($WalkBeforeMenuSeconds -gt 0) {
        $helperArgs += @('--walk-before-menu-seconds', $WalkBeforeMenuSeconds.ToString([Globalization.CultureInfo]::InvariantCulture))
    }
    $helper = Start-Process -FilePath (Get-Command python).Source -ArgumentList $helperArgs -WindowStyle Hidden `
        -PassThru -RedirectStandardOutput $helperOut -RedirectStandardError $helperErr
    $readyDeadline = [DateTime]::UtcNow.AddSeconds(90)
    $ready = $false
    do {
        if ((Test-Path -LiteralPath $helperOut) -and (Get-Content -LiteralPath $helperOut -Raw) -match 'WP1310_IDLE_PAD_READY') { $ready = $true; break }
        Start-Sleep -Milliseconds 100
    } while (-not $helper.HasExited -and [DateTime]::UtcNow -lt $readyDeadline)
    if (-not $ready -or $helper.HasExited -or -not (Test-Path -LiteralPath $profilePath)) { throw "Idle controller not ready; logs: $helperOut ; $helperErr" }
    [IO.File]::WriteAllText($activePath, $activeText.Replace('global: Default', "global: $profileName"), [Text.UTF8Encoding]::new($false))
    & (Join-Path $PSScriptRoot 'run-native-menu-action-trace-rpcs3-wp1171.ps1') `
        -Rpcs3Exe $Rpcs3Exe -StageRoot $StageRoot -EvidenceDirectory $EvidenceDirectory `
        -ExpectedWorkPackage ($WorkPackage + '-NEARBY-TOWN') -RunnerWorkPackage $WorkPackage -ExpectedEbootSha256 $expectedEboot `
        -PpuDecoder 'Interpreter (static)' -MaxLlvmCompileThreads 2 -PadProfile $profileName `
        -TimeoutSeconds $TimeoutSeconds -PostSessionGraceSeconds $PostSessionGraceSeconds
    $baseExit = $LASTEXITCODE
    Assert-Rpcs3ExecutableStopped -Rpcs3Exe $Rpcs3Exe
    $runtimeStopped = $true
}
catch { $failure = $_.Exception.Message }
finally {
    if ($helper -and -not $helper.HasExited) { Stop-Process -Id $helper.Id -Force }
    [void][IO.Directory]::CreateDirectory($EvidenceDirectory)
    try { Assert-Rpcs3ExecutableStopped -Rpcs3Exe $Rpcs3Exe; $filesSafeToRestore = $true }
    catch { $failure = "Selected RPCS3 remains active; original state retained in evidence. $failure" }
    if ($filesSafeToRestore) {
        foreach ($name in $traces) {
            $path = Join-Path $guestTmp $name
            if ($runtimeStopped -and (Test-Path -LiteralPath $path)) { Copy-Item -LiteralPath $path -Destination (Join-Path $EvidenceDirectory $name) }
            if ($traceBefore.ContainsKey($name)) { [IO.File]::WriteAllBytes($path, $traceBefore[$name]) }
            elseif (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Force }
        }
        # The nested host can fail before its finally block restores this file.
        [IO.File]::WriteAllBytes($mainConfigPath, $mainConfigBytes)
        [IO.File]::WriteAllBytes($recordPath, $recordBytes)
        [IO.File]::WriteAllBytes($activePath, $activeBytes)
        if (Test-Path -LiteralPath $profilePath) { Copy-Item -LiteralPath $profilePath -Destination (Join-Path $EvidenceDirectory 'virtual-pad-profile.yml'); Remove-Item -LiteralPath $profilePath -Force }
    }
    else {
        [IO.File]::WriteAllBytes((Join-Path $EvidenceDirectory 'original-config.yml'), $mainConfigBytes)
        [IO.File]::WriteAllBytes((Join-Path $EvidenceDirectory 'original-INPUTCFG'), $recordBytes)
        [IO.File]::WriteAllBytes((Join-Path $EvidenceDirectory 'original-active-input.yml'), $activeBytes)
        foreach ($name in $traceBefore.Keys) { [IO.File]::WriteAllBytes((Join-Path $EvidenceDirectory ('original-' + $name)), $traceBefore[$name]) }
    }
    if (Test-Path -LiteralPath $helperOut) { Copy-Item -LiteralPath $helperOut -Destination (Join-Path $EvidenceDirectory 'idle-pad.out') }
    if (Test-Path -LiteralPath $helperErr) { Copy-Item -LiteralPath $helperErr -Destination (Join-Path $EvidenceDirectory 'idle-pad.err') }
}
$restored = $filesSafeToRestore -and (Hash-File $mainConfigPath) -eq $mainConfigHash -and (Hash-File $activePath) -eq $activeHash -and (Hash-File $template) -eq $templateHash -and (Hash-File $recordPath) -eq $recordHash
$result = [ordered]@{
    work_package = $WorkPackage + '-NEARBY-TOWN'
    expected_eboot_sha256 = $expectedEboot
    base_exit_code = $baseExit
    runtime_stopped = $runtimeStopped
    input_state_restored = $restored
    main_config_sha256_before = $mainConfigHash
    main_config_sha256_after = if ($filesSafeToRestore) { Hash-File $mainConfigPath } else { $null }
    active_config_sha256 = if ($filesSafeToRestore) { Hash-File $activePath } else { $null }
    default_profile_sha256 = if ($filesSafeToRestore) { Hash-File $template } else { $null }
    record_sha256 = if ($filesSafeToRestore) { Hash-File $recordPath } else { $null }
    temporary_profile_removed = -not (Test-Path -LiteralPath $profilePath)
    failure = $failure
    runtime_collected = $runtimeStopped -and $restored -and -not $failure
    map_menu_probe = $true
    map_tab_requested = [bool]$SelectMapTab
    all_nearby_rendering_accepted = $false
    physical_ps3_evidence = $false
    particle_shader_capture_requested = [bool]$CaptureParticleShaders
    untextured_shader_capture_requested = [bool]$CaptureUntexturedShader
    later_scene_capture_requested = [bool]$CaptureLaterScene
    draw_weapon_input_requested = [bool]$DrawWeapon
    draw_weapon_after_later_capture_requested = [bool]$DrawWeaponAfterLaterCapture
}
[IO.File]::WriteAllText((Join-Path $EvidenceDirectory 'wp1310-runner-result.json'), ($result | ConvertTo-Json) + "`n", [Text.UTF8Encoding]::new($false))
$result | ConvertTo-Json
if (-not $result.runtime_collected) { exit 1 }
# A collected diagnostic is separate from the base runner's menu-action gate.
# Renderer acceptance is reported in the evidence, never implied by this exit.
exit 0
