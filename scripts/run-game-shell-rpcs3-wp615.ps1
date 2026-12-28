[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(180, 1800)]
    [int] $TimeoutSeconds = 300,

    [ValidateRange(30, 300)]
    [int] $PostMarkerSeconds = 150,

    [switch] $UsePpuInterpreter
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$baseRunner = Join-Path $PSScriptRoot 'run-game-shell-rpcs3-wp470.ps1'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestFilterMarker = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp615_filter.txt'
Remove-Item -LiteralPath $guestFilterMarker -Force -ErrorAction SilentlyContinue

$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostMarkerSeconds', $PostMarkerSeconds,
    '-ContinuePastLoaderBoundary',
    '-EvidenceWorkPackage', 'WP-615',
    '-NativeRsxSink',
    '-NativeFrameLifecycle'
)
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}

$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-615 base evidence is incomplete: $required"
    }
}

$ttyText = Get-Content -LiteralPath $ttyPath -Raw
$shellMatch = [regex]::Match($ttyText,
    'OPENMW_PS3_GAME_SHELL_BEGIN schema=5[^\r\n]+')
$filterMatch = [regex]::Match($ttyText,
    'OPENMW_PS3_PRESENTATION_FILTER_ACTIVE schema=1[^\r\n]+')

function Get-StatusField {
    param(
        [Parameter(Mandatory = $true)]
        [string] $Line,
        [Parameter(Mandatory = $true)]
        [string] $Name
    )
    $match = [regex]::Match($Line,
        '(?:^|\s)' + [regex]::Escape($Name) + '=(\d+)')
    if ($match.Success) {
        return [int]$match.Groups[1].Value
    }
    return -1
}

$shellLine = if ($shellMatch.Success) { $shellMatch.Value } else { '' }
$filterLine = if ($filterMatch.Success) { $filterMatch.Value } else { '' }
$shellReady = $shellMatch.Success `
    -and (Get-StatusField $shellLine 'boundary_reset') -eq 1 `
    -and (Get-StatusField $shellLine 'file_marker') -eq 1 `
    -and (Get-StatusField $shellLine 'rsx_context_handoff') -eq 1 `
    -and (Get-StatusField $shellLine 'native_rsx_device') -eq 1 `
    -and (Get-StatusField $shellLine 'native_rsx_sink') -eq 1 `
    -and (Get-StatusField $shellLine 'frame_lifecycle') -eq 1 `
    -and (Get-StatusField $shellLine 'pregame_marker') -eq 1
$crtSelected = (Get-StatusField $shellLine 'presentation_filter') -eq 2
$preGameBuffersReused = (Get-StatusField $shellLine `
    'reused_pregame_buffers') -eq 1
$filterActive = $filterMatch.Success `
    -and (Get-StatusField $filterLine 'mode') -eq 2 `
    -and (Get-StatusField $filterLine 'frame_packed') -eq 0 `
    -and (Get-StatusField $filterLine 'passes') -eq 1 `
    -and (Get-StatusField $filterLine 'draws') -eq 1 `
    -and (Get-StatusField $filterLine 'copies') -eq 0 `
    -and (Get-StatusField $filterLine 'samples_scene') -eq 0 `
    -and (Get-StatusField $filterLine 'fixed_ui') -eq 1
$markerCopied = $false
if (Test-Path -LiteralPath $guestFilterMarker -PathType Leaf) {
    Copy-Item -LiteralPath $guestFilterMarker `
        -Destination (Join-Path $EvidenceDirectory `
            'guest-presentation-filter-marker.txt') -Force
    $markerCopied = $true
}

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$gatePassed = $baseExitCode -eq 0 -and $shellReady -and $crtSelected `
    -and $preGameBuffersReused -and $filterActive -and $markerCopied `
    -and [int]$result.fatal_lines -eq 0
$result.work_package = 'WP-615'
$fields = [ordered]@{
    base_runner_exit_code = $baseExitCode
    schema5_shell_status_observed = $shellMatch.Success
    complete_game_shell_observed = $shellReady
    presentation_filter_mode = (Get-StatusField $shellLine `
        'presentation_filter')
    crt_selected = $crtSelected
    pregame_display_buffers_reused = $preGameBuffersReused
    filter_active_observed = $filterActive
    filter_marker_copied = $markerCopied
    filter_passes = (Get-StatusField $filterLine 'passes')
    filter_draws = (Get-StatusField $filterLine 'draws')
    filter_intermediate_copies = (Get-StatusField $filterLine 'copies')
    filter_samples_presented_image = (Get-StatusField $filterLine `
        'samples_scene')
    fixed_ui_preserved = (Get-StatusField $filterLine 'fixed_ui') -eq 1
    wp615_gate_passed = $gatePassed
    wp615_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result | ConvertTo-Json -Depth 4 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

$summary = 'WP615_PRESENTATION_FILTER shell={0} reused={1} crt={2} ' +
    'filter={3} marker={4} gate={5}'
Write-Output ($summary -f
        [int]$shellReady,
        [int]$preGameBuffersReused,
        [int]$crtSelected,
        [int]$filterActive,
        [int]$markerCopied,
        [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
