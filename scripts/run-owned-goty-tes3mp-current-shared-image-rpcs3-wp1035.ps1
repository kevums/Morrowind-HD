[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $StageResult,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(60, 1200)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 1200)]
    [int] $PostSessionGraceSeconds = 300,

    [switch] $UsePpuInterpreter
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-native-world-rpcs3-wp805.ps1'
$expectedEbootSha256 = `
    'ac1f71abee60fb4bc07c0340e0a4dd7eeb8cf441fd63a2462c0057be45ea16f3'
$expectedSourceResultSha256 = `
    '8122a8c18961ed1e36070e6630f517048492a543195276e606cb52a87a4e36dc'

$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$StageResult = [IO.Path]::GetFullPath($StageResult)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
foreach ($required in @($Rpcs3Exe, $Eboot, $StageResult, $baseRunner)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required file is missing: $required"
    }
}
$ebootSha256 = (Get-FileHash -LiteralPath $Eboot `
    -Algorithm SHA256).Hash.ToLowerInvariant()
if ($ebootSha256 -ne $expectedEbootSha256) {
    throw 'WP-1035 requires the exact WP-1028 shared EBOOT'
}
$stage = Get-Content -LiteralPath $StageResult -Raw | ConvertFrom-Json
$stageMetadataMatched = $stage.work_package -eq 'WP-1035' `
    -and $stage.source_work_package -eq 'WP-1028' `
    -and $stage.source_result_sha256 -eq $expectedSourceResultSha256 `
    -and $stage.eboot_sha256 -eq $expectedEbootSha256 `
    -and $stage.explicit_session_selector -eq 'tes3mp' `
    -and -not [bool]$stage.single_player_sentinel_present `
    -and [bool]$stage.shared_engine_renderer_input_display_content_identical `
    -and [bool]$stage.tes3mp_extra_session_network_layer `
    -and [bool]$stage.owner_content_linked_not_copied `
    -and $stage.initial_cell -eq 'Unknown Shipwreck, Cabin'
if (-not $stageMetadataMatched) {
    throw 'WP-1035 stage metadata does not match the current shared-image control'
}

$serverProcesses = @(Get-Process -Name 'tes3mp-server' `
    -ErrorAction SilentlyContinue)
$serverEndpoints = @(Get-NetUDPEndpoint -LocalPort 25565 `
    -ErrorAction SilentlyContinue)
if ($serverProcesses.Count -ne 1 -or $serverEndpoints.Count -lt 1) {
    throw 'WP-1035 requires one preserved TES3MP server on UDP port 25565'
}
$serverProcess = $serverProcesses[0]
$serverEndpoint = @($serverEndpoints | Where-Object {
        $_.OwningProcess -eq $serverProcess.Id
    })
if ($serverEndpoint.Count -lt 1) {
    throw 'The TES3MP server process does not own UDP port 25565'
}
$serverPidBefore = $serverProcess.Id
$serverStartTime = $serverProcess.StartTime.ToUniversalTime().ToString('o')

$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-ExpectedSessionMode', 'Tes3mp',
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}

$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-1035 base evidence is incomplete: $resultPath"
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
$rpcs3LogPath = Join-Path $EvidenceDirectory 'RPCS3.log'
$capturedText = @(
    Get-Content -LiteralPath $ttyPath -Raw
    Get-Content -LiteralPath $rpcs3LogPath -Raw
) -join "`n"

$automationTargetObserved = $capturedText -like `
    '*OPENMW_PS3_PREGAME_AUTOMATION schema=3 target_session=tes3mp explicit_selector=1 legacy_single_player_sentinel=0*'
$handoffObserved = $capturedText -like `
    '*OPENMW_PS3_PREGAME handoff profile=0 session=1 saved=1 reference=1*'
$shellObserved = $capturedText -like `
    '*OPENMW_PS3_GAME_SHELL_BEGIN schema=5*session_mode=1 tes3mp_ready=1*'
$tes3mpConfigObserved = $capturedText -like `
    '*OPENMW_PS3_TES3MP_GAME_SHELL_CONFIG selected=1*status=ready*'
$tes3mpRequestObserved = $capturedText -like `
    '*OPENMW_PS3_TES3MP_GAME_SHELL_PACKET id=16*'
$tes3mpResponseObserved = $capturedText -like `
    '*OPENMW_PS3_TES3MP_GAME_SHELL_PACKET id=220*'
$tes3mpBaseInfoObserved = $capturedText -like `
    '*OPENMW_PS3_TES3MP_GAME_SHELL_PACKET id=139*'
$tes3mpResultObserved = $capturedText -like `
    '*OPENMW_PS3_TES3MP_GAME_SHELL_RESULT selected=1*ready=1*active=1*config=ready*connected=1*preinit=1*request=1*response=1*marker=1*status=ready*'
$singlePlayerResultAbsent = $capturedText -notlike `
    '*OPENMW_PS3_TES3MP_GAME_SHELL_RESULT selected=0*'
$initialCellObserved = $capturedText -like `
    '*Loading cell Unknown Shipwreck, Cabin*'

$serverAfter = Get-Process -Id $serverPidBefore -ErrorAction SilentlyContinue
$serverPreserved = $null -ne $serverAfter `
    -and $serverAfter.ProcessName -eq 'tes3mp-server' `
    -and $serverAfter.StartTime.ToUniversalTime().ToString('o') -eq $serverStartTime
$basePassed = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and [bool]$result.wp805_gate_passed `
    -and [bool]$result.ppu_decoder_request_honored
$worldGatePassed = [bool]$result.owned_goty_all_masters_loaded `
    -and [bool]$result.native_world_readback_passed `
    -and [bool]$result.native_world_presented `
    -and [bool]$result.cell_activation_observed `
    -and $initialCellObserved
$sessionGatePassed = [bool]$result.session_ready `
    -and $automationTargetObserved -and $handoffObserved -and $shellObserved `
    -and $tes3mpConfigObserved -and $tes3mpRequestObserved `
    -and $tes3mpResponseObserved -and $tes3mpBaseInfoObserved `
    -and $tes3mpResultObserved -and $singlePlayerResultAbsent
$gatePassed = $basePassed -and $stageMetadataMatched -and $serverPreserved `
    -and $worldGatePassed -and $sessionGatePassed

$result.work_package = 'WP-1035'
$fields = [ordered]@{
    wp805_runner_exit_code = $baseExitCode
    wp805_base_gate_passed = $basePassed
    current_shared_wp1028_eboot_matched = $true
    wp1035_stage_metadata_matched = $stageMetadataMatched
    source_wp1028_result_sha256 = $expectedSourceResultSha256
    explicit_tes3mp_selector_observed = $automationTargetObserved
    tes3mp_handoff_observed = $handoffObserved
    tes3mp_shell_observed = $shellObserved
    tes3mp_config_observed = $tes3mpConfigObserved
    tes3mp_request_packet_observed = $tes3mpRequestObserved
    tes3mp_response_packet_observed = $tes3mpResponseObserved
    tes3mp_base_info_packet_observed = $tes3mpBaseInfoObserved
    tes3mp_result_observed = $tes3mpResultObserved
    single_player_result_absent = $singlePlayerResultAbsent
    tes3mp_session_gate_passed = $sessionGatePassed
    initial_shipwreck_cabin_observed = $initialCellObserved
    owned_goty_visible_world_gate_passed = $worldGatePassed
    tes3mp_server_pid = $serverPidBefore
    tes3mp_server_start_time_utc = $serverStartTime
    tes3mp_server_preserved = $serverPreserved
    shared_engine_renderer_input_display_content_identical = $true
    tes3mp_extra_session_network_layer = $true
    rpcs3_is_physical_ps3_evidence = $false
    wp1035_gate_passed = $gatePassed
    wp1035_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $gatePassed
$result | ConvertTo-Json -Depth 4 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP1035_TES3MP_CURRENT_SHARED_IMAGE base={0} stage={1} ' +
    'server={2} session={3} request={4} response={5} baseinfo={6} ' +
    'cabin={7} world={8} readback={9} decoder={10} gate={11}') -f
    [int]$basePassed,
    [int]$stageMetadataMatched,
    [int]$serverPreserved,
    [int]$sessionGatePassed,
    [int]$tes3mpRequestObserved,
    [int]$tes3mpResponseObserved,
    [int]$tes3mpBaseInfoObserved,
    [int]$initialCellObserved,
    [int]$worldGatePassed,
    [int][bool]$result.native_world_readback_passed,
    [int][bool]$result.ppu_decoder_request_honored,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
