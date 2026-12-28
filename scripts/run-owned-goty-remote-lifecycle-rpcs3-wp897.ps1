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

    [ValidateRange(60, 900)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 300)]
    [int] $PostSessionGraceSeconds = 300,

    [ValidateSet('--stock-world-lifecycle-delayed',
        '--stock-world-lifecycle-current-delayed',
        '--stock-world-lifecycle-exterior-settled',
        '--stock-world-lifecycle-exterior-confirmed',
        '--stock-world-lifecycle-exterior-sustained')]
    [string] $AnchorMode = '--stock-world-lifecycle-delayed',

    [switch] $UsePpuInterpreter,

    [switch] $ReuseEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-remote-actor-rpcs3-wp896.ps1'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$AnchorExe = [IO.Path]::GetFullPath($AnchorExe)

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$markers = [ordered]@{
    'guest-remote-actor-update.txt' = Join-Path $rpcs3Root `
        'dev_hdd0\tmp\openmw_ps3_wp897_remote_actor_update.txt'
    'guest-remote-actor-update-render.txt' = Join-Path $rpcs3Root `
        'dev_hdd0\tmp\openmw_ps3_wp897_remote_actor_update_render.txt'
    'guest-remote-actor-disconnect.txt' = Join-Path $rpcs3Root `
        'dev_hdd0\tmp\openmw_ps3_wp897_remote_actor_disconnect.txt'
}
$baseExitCode = 0
if (-not $ReuseEvidence) {
    foreach ($path in $markers.Values) {
        Remove-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue
    }

    $arguments = @(
        '-NoProfile',
        '-ExecutionPolicy', 'Bypass',
        '-File', $baseRunner,
        '-Rpcs3Exe', $Rpcs3Exe,
        '-Eboot', $Eboot,
        '-EvidenceDirectory', $EvidenceDirectory,
        '-AnchorExe', $AnchorExe,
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

    if (Test-Path -LiteralPath $EvidenceDirectory -PathType Container) {
        foreach ($entry in $markers.GetEnumerator()) {
            if (Test-Path -LiteralPath $entry.Value -PathType Leaf) {
                Copy-Item -LiteralPath $entry.Value `
                    -Destination (Join-Path $EvidenceDirectory $entry.Key) -Force
            }
        }
    }
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-897 base evidence is incomplete: $resultPath"
}

function Read-Evidence([string] $Name) {
    $path = Join-Path $EvidenceDirectory $Name
    if (Test-Path -LiteralPath $path -PathType Leaf) {
        return [string](Get-Content -LiteralPath $path -Raw)
    }
    return ''
}

$anchorText = Read-Evidence 'stock-world-anchor.log'
$ttyText = Read-Evidence 'TTY.log'
$sceneText = Read-Evidence 'guest-remote-actor-scene.txt'
$updateText = Read-Evidence 'guest-remote-actor-update.txt'
$updateRenderText = Read-Evidence 'guest-remote-actor-update-render.txt'
$disconnectText = Read-Evidence 'guest-remote-actor-disconnect.txt'

$anchorUpdatePattern = [regex]::new(
    'OPENMW_PS3_TES3MP_WORLD_LIFECYCLE_UPDATE schema=1 ' +
    'peer_guid=(?<guid>[0-9]+) delta_y=(?<delta>-?[0-9.]+) ' +
    'health_current=(?<health>-?[0-9.]+) ' +
    'position_sends=(?<positions>[0-9]+) stats_sends=(?<stats>[0-9]+) passed=1')
$anchorUpdateMatch = $anchorUpdatePattern.Match($anchorText)
$expectedLifecycleDelta = if (
    $AnchorMode -eq '--stock-world-lifecycle-exterior-sustained') {
    4.0
} else {
    24.0
}
$anchorUpdatePassed = $anchorUpdateMatch.Success `
    -and [double]$anchorUpdateMatch.Groups['delta'].Value -eq `
        $expectedLifecycleDelta `
    -and [double]$anchorUpdateMatch.Groups['health'].Value -eq 73.25 `
    -and [uint64]$anchorUpdateMatch.Groups['positions'].Value -gt 0 `
    -and [uint64]$anchorUpdateMatch.Groups['stats'].Value -gt 0

$scenePattern = [regex]::new(
    'OPENMW_PS3_TES3MP_REMOTE_ACTOR_SCENE schema=1 ' +
    'guid=(?<guid>[0-9]+) actor_creates=(?<creates>[0-9]+) ' +
    'references=(?<references>[0-9]+) node=1')
$sceneMatch = $scenePattern.Match($sceneText)

$updatePattern = [regex]::new(
    'OPENMW_PS3_TES3MP_REMOTE_ACTOR_UPDATE schema=1 ' +
    'guid=(?<guid>[0-9]+) target_y=(?<target>-?[0-9.]+) ' +
    'applied_y=(?<applied>-?[0-9.]+) ' +
    'health_expected=(?<expected>-?[0-9.]+) ' +
    'health_applied=(?<applied_health>-?[0-9.]+) ' +
    'interpolated_frames=(?<frames>[0-9]+) ' +
    'stats_updates=(?<stats>[0-9]+) passed=1')
$updateMatch = $updatePattern.Match($updateText)
$updateMarkerPassed = $updateMatch.Success `
    -and $sceneMatch.Success `
    -and [uint64]$updateMatch.Groups['frames'].Value -gt 0 `
    -and [uint64]$updateMatch.Groups['stats'].Value -gt 0 `
    -and [Math]::Abs(
        [double]$updateMatch.Groups['expected'].Value -
        [double]$updateMatch.Groups['applied_health'].Value) -le 0.001 `
    -and $updateMatch.Groups['guid'].Value -eq `
        $sceneMatch.Groups['guid'].Value
$updateTtyPassed = $updatePattern.IsMatch($ttyText)

$updateRenderPattern = [regex]::new(
    'OPENMW_PS3_TES3MP_REMOTE_ACTOR_UPDATE_RENDER schema=1 ' +
    'visited=(?<visited>[0-9]+) submitted=(?<submitted>[0-9]+) ' +
    'geometry_uploads=(?<uploads>[0-9]+) passed=1')
$updateRenderMatch = $updateRenderPattern.Match($updateRenderText)
$updateRenderMarkerPassed = $updateRenderMatch.Success `
    -and [uint64]$updateRenderMatch.Groups['visited'].Value -gt 0 `
    -and [uint64]$updateRenderMatch.Groups['submitted'].Value -gt 0 `
    -and [uint64]$updateRenderMatch.Groups['uploads'].Value -gt 0
$updateRenderTtyPassed = $updateRenderPattern.IsMatch($ttyText)

$disconnectPattern = [regex]::new(
    'OPENMW_PS3_TES3MP_REMOTE_ACTOR_DISCONNECT schema=1 ' +
    'guid=(?<guid>[0-9]+) disconnects=(?<disconnects>[0-9]+) ' +
    'actor_deletes=(?<deletes>[0-9]+) references=(?<references>[0-9]+) ' +
    'tracked=(?<tracked>[0-9]+) passed=1')
$disconnectMatch = $disconnectPattern.Match($disconnectText)
$disconnectMarkerPassed = $disconnectMatch.Success `
    -and $sceneMatch.Success `
    -and [uint64]$disconnectMatch.Groups['disconnects'].Value -gt 0 `
    -and [uint64]$disconnectMatch.Groups['deletes'].Value -gt 0 `
    -and [uint64]$disconnectMatch.Groups['references'].Value -eq 0 `
    -and [uint64]$disconnectMatch.Groups['tracked'].Value -eq 0 `
    -and $disconnectMatch.Groups['guid'].Value -eq `
        $sceneMatch.Groups['guid'].Value
$disconnectTtyPassed = $disconnectPattern.IsMatch($ttyText)

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$basePassed = $baseExitCode -eq 0 `
    -and [bool]$result.wp896_gate_passed `
    -and [bool]$result.stock_server_preserved
$gatePassed = $basePassed -and $anchorUpdatePassed `
    -and $updateMarkerPassed -and $updateTtyPassed `
    -and $updateRenderMarkerPassed -and $updateRenderTtyPassed `
    -and $disconnectMarkerPassed -and $disconnectTtyPassed

$result.work_package = 'WP-897'
$fields = [ordered]@{
    base_runner_exit_code = $baseExitCode
    wp896_base_gate_passed = $basePassed
    expected_session_mode = 'Tes3mp'
    stock_world_lifecycle_update_passed = $anchorUpdatePassed
    stock_world_lifecycle_delta_y = $expectedLifecycleDelta
    stock_world_lifecycle_peer_guid = $(
        if ($anchorUpdateMatch.Success) {
            $anchorUpdateMatch.Groups['guid'].Value
        } else { '' })
    remote_actor_guid = $(
        if ($sceneMatch.Success) { $sceneMatch.Groups['guid'].Value } else { '' })
    remote_actor_update_marker_passed = $updateMarkerPassed
    remote_actor_update_tty_passed = $updateTtyPassed
    remote_actor_interpolated_frames = $(
        if ($updateMatch.Success) {
            [uint64]$updateMatch.Groups['frames'].Value
        } else { 0 })
    remote_actor_stats_updates = $(
        if ($updateMatch.Success) {
            [uint64]$updateMatch.Groups['stats'].Value
        } else { 0 })
    remote_actor_updated_render_marker_passed = $updateRenderMarkerPassed
    remote_actor_updated_render_tty_passed = $updateRenderTtyPassed
    remote_actor_updated_draws_visited = $(
        if ($updateRenderMatch.Success) {
            [uint64]$updateRenderMatch.Groups['visited'].Value
        } else { 0 })
    remote_actor_updated_draws_submitted = $(
        if ($updateRenderMatch.Success) {
            [uint64]$updateRenderMatch.Groups['submitted'].Value
        } else { 0 })
    remote_actor_updated_geometry_uploads = $(
        if ($updateRenderMatch.Success) {
            [uint64]$updateRenderMatch.Groups['uploads'].Value
        } else { 0 })
    remote_actor_disconnect_marker_passed = $disconnectMarkerPassed
    remote_actor_disconnect_tty_passed = $disconnectTtyPassed
    remote_actor_disconnects = $(
        if ($disconnectMatch.Success) {
            [uint64]$disconnectMatch.Groups['disconnects'].Value
        } else { 0 })
    remote_actor_deletes = $(
        if ($disconnectMatch.Success) {
            [uint64]$disconnectMatch.Groups['deletes'].Value
        } else { 0 })
    remote_actor_tracked_after_disconnect = $(
        if ($disconnectMatch.Success) {
            [uint64]$disconnectMatch.Groups['tracked'].Value
        } else { [uint64]::MaxValue })
    wp897_gate_passed = $gatePassed
    wp897_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP897_OWNED_GOTY_REMOTE_LIFECYCLE base={0} anchor_update={1} ' +
    'actor_update={2} updated_render={3} disconnect={4} server_preserved={5} ' +
    'gate={6}') -f
    [int]$basePassed,
    [int]$anchorUpdatePassed,
    [int]($updateMarkerPassed -and $updateTtyPassed),
    [int]($updateRenderMarkerPassed -and $updateRenderTtyPassed),
    [int]($disconnectMarkerPassed -and $disconnectTtyPassed),
    [int][bool]$result.stock_server_preserved,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
