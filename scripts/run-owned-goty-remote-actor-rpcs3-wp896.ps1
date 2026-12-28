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

    [ValidateSet('--stock-world-anchor-delayed',
        '--stock-world-lifecycle-delayed',
        '--stock-world-lifecycle-current-delayed',
        '--stock-world-lifecycle-exterior-settled',
        '--stock-world-lifecycle-exterior-confirmed',
        '--stock-world-lifecycle-exterior-sustained')]
    [string] $AnchorMode = '--stock-world-anchor-delayed',

    [switch] $UsePpuInterpreter
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-session-visible-world-rpcs3-wp895.ps1'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$AnchorExe = [IO.Path]::GetFullPath($AnchorExe)
foreach ($required in @($Rpcs3Exe, $Eboot, $AnchorExe)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required file is missing: $required"
    }
}

$listeners = @(Get-NetUDPEndpoint -LocalPort 25565 `
    -ErrorAction SilentlyContinue)
if ($listeners.Count -ne 1) {
    throw 'WP-896 requires exactly one preserved TES3MP UDP/25565 server.'
}
$serverPid = [int]$listeners[0].OwningProcess
$serverProcess = Get-Process -Id $serverPid -ErrorAction Stop
$serverPath = [IO.Path]::GetFullPath($serverProcess.Path)

function Read-SharedText([string] $Path) {
    $stream = [IO.File]::Open($Path, [IO.FileMode]::Open,
        [IO.FileAccess]::Read, [IO.FileShare]::ReadWrite)
    try {
        $reader = [IO.StreamReader]::new($stream, [Text.Encoding]::UTF8,
            $true, 4096, $true)
        try { return $reader.ReadToEnd() }
        finally { $reader.Dispose() }
    }
    finally { $stream.Dispose() }
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestSceneMarker = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp896_remote_actor_scene.txt'
$guestRenderMarker = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp896_remote_actor_render.txt'
Remove-Item -LiteralPath $guestSceneMarker -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $guestRenderMarker -Force -ErrorAction SilentlyContinue

$anchorStdout = [IO.Path]::GetTempFileName()
$anchorStderr = [IO.Path]::GetTempFileName()
$expectedAnchorDelay = switch ($AnchorMode) {
    '--stock-world-lifecycle-current-delayed' { 120000 }
    '--stock-world-lifecycle-exterior-settled' { 165000 }
    '--stock-world-lifecycle-exterior-confirmed' { 165000 }
    '--stock-world-lifecycle-exterior-sustained' { 165000 }
    default { 150000 }
}
$anchorProcess = $null
$baseExitCode = 1
try {
    $anchorProcess = Start-Process -FilePath $AnchorExe `
        -ArgumentList $AnchorMode `
        -WorkingDirectory (Split-Path -Parent $AnchorExe) `
        -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput $anchorStdout `
        -RedirectStandardError $anchorStderr

    $anchorDeadline = [DateTime]::UtcNow.AddSeconds(30)
    $anchorStarted = $false
    while (-not $anchorProcess.HasExited `
            -and [DateTime]::UtcNow -lt $anchorDeadline) {
        $anchorText = Read-SharedText $anchorStdout
        $anchorStarted = $anchorText -like (
            '*OPENMW_PS3_TES3MP_WORLD_ANCHOR_BEGIN schema=1*' +
            "startup_delay_ms=$expectedAnchorDelay ready_linger_ms=15000*")
        if ($anchorStarted) { break }
        Start-Sleep -Milliseconds 100
        $anchorProcess.Refresh()
    }
    if (-not $anchorStarted) {
        throw 'WP-896 delayed stock world anchor did not start.'
    }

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
}
finally {
    if ($null -ne $anchorProcess -and -not $anchorProcess.HasExited) {
        [void]$anchorProcess.WaitForExit(10000)
        $anchorProcess.Refresh()
    }
    if ($null -ne $anchorProcess -and -not $anchorProcess.HasExited) {
        $actual = Get-Process -Id $anchorProcess.Id -ErrorAction SilentlyContinue
        if ($actual -and [IO.Path]::GetFullPath($actual.Path) -eq $AnchorExe) {
            Stop-Process -Id $actual.Id -Force
            $actual.WaitForExit()
        }
    }
    if (Test-Path -LiteralPath $EvidenceDirectory -PathType Container) {
        Copy-Item -LiteralPath $anchorStdout `
            -Destination (Join-Path $EvidenceDirectory 'stock-world-anchor.log') `
            -Force
        Copy-Item -LiteralPath $anchorStderr `
            -Destination (Join-Path $EvidenceDirectory `
                'stock-world-anchor-stderr.log') -Force
        if (Test-Path -LiteralPath $guestSceneMarker -PathType Leaf) {
            Copy-Item -LiteralPath $guestSceneMarker `
                -Destination (Join-Path $EvidenceDirectory `
                    'guest-remote-actor-scene.txt') -Force
        }
        if (Test-Path -LiteralPath $guestRenderMarker -PathType Leaf) {
            Copy-Item -LiteralPath $guestRenderMarker `
                -Destination (Join-Path $EvidenceDirectory `
                    'guest-remote-actor-render.txt') -Force
        }
    }
    Remove-Item -LiteralPath $anchorStdout -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $anchorStderr -Force -ErrorAction SilentlyContinue
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-896 base evidence is incomplete: $resultPath"
}

$anchorText = [string](Get-Content -LiteralPath (Join-Path $EvidenceDirectory `
    'stock-world-anchor.log') -Raw)
$ttyText = [string](Get-Content -LiteralPath (Join-Path $EvidenceDirectory `
    'TTY.log') -Raw)
$sceneText = if (Test-Path -LiteralPath (Join-Path $EvidenceDirectory `
        'guest-remote-actor-scene.txt') -PathType Leaf) {
    [string](Get-Content -LiteralPath (Join-Path $EvidenceDirectory `
        'guest-remote-actor-scene.txt') -Raw)
} else { '' }
$renderText = if (Test-Path -LiteralPath (Join-Path $EvidenceDirectory `
        'guest-remote-actor-render.txt') -PathType Leaf) {
    [string](Get-Content -LiteralPath (Join-Path $EvidenceDirectory `
        'guest-remote-actor-render.txt') -Raw)
} else { '' }

$readyMatch = [regex]::Match($anchorText,
    'OPENMW_PS3_TES3MP_WORLD_ANCHOR_READY schema=1 ' +
    'peer_guid=(?<guid>[0-9]+) cell=(?<cell>.+?) ' +
    'x=(?<x>-?[0-9.]+) y=(?<y>-?[0-9.]+) z=(?<z>-?[0-9.]+) ' +
    'position_sends=(?<positions>[0-9]+) cell_sends=(?<cells>[0-9]+) ' +
    'cell_state_sends=(?<states>[0-9]+)')
$anchorReady = $readyMatch.Success `
    -and $readyMatch.Groups['cell'].Value -in @(
        'Unknown Shipwreck, Cabin', '16,4') `
    -and [uint64]$readyMatch.Groups['positions'].Value -gt 0 `
    -and [uint64]$readyMatch.Groups['cells'].Value -gt 0 `
    -and [uint64]$readyMatch.Groups['states'].Value -gt 0
$anchorEnded = $anchorText -like `
    '*OPENMW_PS3_TES3MP_WORLD_ANCHOR_END schema=1 passed=1 ready=1*remote_guid=1*malformed=0 losses=0*'

$scenePattern = [regex]::new(
    'OPENMW_PS3_TES3MP_REMOTE_ACTOR_SCENE schema=1 ' +
    'guid=(?<guid>[0-9]+) actor_creates=(?<creates>[0-9]+) ' +
    'references=(?<references>[0-9]+) node=1')
$sceneMatch = $scenePattern.Match($sceneText)
$sceneMarkerPassed = $sceneMatch.Success `
    -and [uint64]$sceneMatch.Groups['creates'].Value -gt 0 `
    -and [uint64]$sceneMatch.Groups['references'].Value -gt 0
$sceneTtyPassed = $scenePattern.IsMatch($ttyText)

$renderPattern = [regex]::new(
    'OPENMW_PS3_TES3MP_REMOTE_ACTOR_RENDER schema=1 ' +
    'visited=(?<visited>[0-9]+) submitted=(?<submitted>[0-9]+) ' +
    'geometry_uploads=(?<uploads>[0-9]+) passed=1')
$renderMatch = $renderPattern.Match($renderText)
$renderMarkerPassed = $renderMatch.Success `
    -and [uint64]$renderMatch.Groups['visited'].Value -gt 0 `
    -and [uint64]$renderMatch.Groups['submitted'].Value -gt 0 `
    -and [uint64]$renderMatch.Groups['uploads'].Value -gt 0
$renderTtyPassed = $renderPattern.IsMatch($ttyText)

$serverAfter = Get-Process -Id $serverPid -ErrorAction SilentlyContinue
$serverPreserved = $null -ne $serverAfter `
    -and [IO.Path]::GetFullPath($serverAfter.Path) -eq $serverPath
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$basePassed = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and [bool]$result.wp895_gate_passed
$gatePassed = $basePassed -and $anchorReady -and $anchorEnded `
    -and $sceneMarkerPassed -and $sceneTtyPassed `
    -and $renderMarkerPassed -and $renderTtyPassed -and $serverPreserved

$result.work_package = 'WP-896'
$fields = [ordered]@{
    base_runner_exit_code = $baseExitCode
    wp895_base_gate_passed = $basePassed
    expected_session_mode = 'Tes3mp'
    stock_world_anchor_mode = $AnchorMode
    stock_world_anchor_startup_delay_ms = $expectedAnchorDelay
    stock_world_anchor_ready = $anchorReady
    stock_world_anchor_ended_cleanly = $anchorEnded
    stock_world_anchor_peer_guid = $(
        if ($readyMatch.Success) { $readyMatch.Groups['guid'].Value } else { '' })
    stock_world_anchor_cell = $(
        if ($readyMatch.Success) { $readyMatch.Groups['cell'].Value } else { '' })
    remote_actor_scene_marker_passed = $sceneMarkerPassed
    remote_actor_scene_tty_passed = $sceneTtyPassed
    remote_actor_render_marker_passed = $renderMarkerPassed
    remote_actor_render_tty_passed = $renderTtyPassed
    remote_actor_draws_visited = $(
        if ($renderMatch.Success) { [uint64]$renderMatch.Groups['visited'].Value } else { 0 })
    remote_actor_draws_submitted = $(
        if ($renderMatch.Success) { [uint64]$renderMatch.Groups['submitted'].Value } else { 0 })
    remote_actor_geometry_uploads = $(
        if ($renderMatch.Success) { [uint64]$renderMatch.Groups['uploads'].Value } else { 0 })
    stock_server_pid_before = $serverPid
    stock_server_path_before = $serverPath
    stock_server_preserved = $serverPreserved
    wp896_gate_passed = $gatePassed
    wp896_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP896_OWNED_GOTY_REMOTE_ACTOR base={0} anchor={1} ' +
    'scene={2} render={3} submitted={4} server_preserved={5} gate={6}') -f
    [int]$basePassed,
    [int]($anchorReady -and $anchorEnded),
    [int]($sceneMarkerPassed -and $sceneTtyPassed),
    [int]($renderMarkerPassed -and $renderTtyPassed),
    [uint64]$(if ($renderMatch.Success) {
        $renderMatch.Groups['submitted'].Value
    } else { 0 }),
    [int]$serverPreserved,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
