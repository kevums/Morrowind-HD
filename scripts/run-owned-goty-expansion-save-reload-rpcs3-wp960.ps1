[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(60, 900)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 300)]
    [int] $PostSessionGraceSeconds = 300,

    [switch] $ForceInitial1080p,

    [switch] $UsePpuInterpreter,

    [switch] $ReuseEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$expectedEbootSha256 = `
    '0f081b029a7c486e2bc6a9a1bbcedcac82a90f2313444eb38ce56eca17d7153d'
$initialCell = 'Unknown Shipwreck, Cabin'
$targetCell = 'Mournhold Temple'
$saveDescription = 'WP960 Expansion Reload'
$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-graphics-quality-rpcs3-wp957.ps1'

$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-ExpectedEbootSha256', $expectedEbootSha256,
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
if ($ForceInitial1080p) {
    $arguments += '-ForceInitial1080p'
}
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}
if ($ReuseEvidence) {
    $arguments += '-ReuseEvidence'
}

$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-960 base evidence is incomplete: $resultPath"
}
$stageRoot = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $Eboot))
$stageResultPath = Join-Path $stageRoot 'result.json'
if (-not (Test-Path -LiteralPath $stageResultPath -PathType Leaf)) {
    throw "WP-960 stage metadata is missing: $stageResultPath"
}

$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$stageMatched = (
    $stage.work_package -eq 'WP-960' -and
    $stage.eboot_sha256 -eq $expectedEbootSha256 -and
    $stage.initial_cell -eq $initialCell -and
    $stage.target_cell -eq $targetCell -and
    $stage.target_cell_reference_count -eq 5 -and
    $stage.save_description -eq $saveDescription -and
    [bool]$stage.transition_uses_engine_console -and
    $stage.transition_script -eq 'USRDIR/openmw/wp960-expansion-transition.txt' -and
    $stage.transition_script_content -eq 'coc "Mournhold Temple"' -and
    -not [bool]$stage.direct_target_start -and
    [bool]$stage.save_reload_automation_compiled -and
    -not [bool]$stage.save_reload_automation_release_default -and
    [bool]$stage.owner_content_linked_not_copied -and
    [bool]$stage.payload_manifest_excludes_game_content
)

$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
$ttyText = if (Test-Path -LiteralPath $ttyPath -PathType Leaf) {
    Get-Content -LiteralPath $ttyPath -Raw
} else { '' }
$markerPrefix = 'OPENMW_PS3_WP960_EXPANSION_SAVE_RELOAD schema=1 stage='
$markerMatches = @([regex]::Matches($ttyText, (
    '(?m)^OPENMW_PS3_WP960_EXPANSION_SAVE_RELOAD schema=1 stage=(\S+)(?: .*)?\r?$'
)))
$markerStages = @($markerMatches | ForEach-Object { $_.Groups[1].Value })
$expectedStages = @(
    'transition_requested',
    'transition_complete',
    'save_requested',
    'save_complete',
    'reload_requested',
    'reload_complete'
)
$ordered = $true
$previousIndex = -1
foreach ($stageName in $expectedStages) {
    $index = $ttyText.IndexOf(
        "$markerPrefix$stageName", $previousIndex + 1, [StringComparison]::Ordinal
    )
    if ($index -lt 0) {
        $ordered = $false
        break
    }
    $previousIndex = $index
}
$errorMarkerObserved = [bool]($ttyText -match (
    '(?m)^OPENMW_PS3_WP960_EXPANSION_SAVE_RELOAD schema=1 stage=error .*$'
))
$saveMatch = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP960_EXPANSION_SAVE_RELOAD schema=1 stage=save_complete ' +
    'frame=(\d+) bytes=(\d+)\r?$'
))
$saveFrame = if ($saveMatch.Success) { [int]$saveMatch.Groups[1].Value } else { -1 }
$saveBytes = if ($saveMatch.Success) { [long]$saveMatch.Groups[2].Value } else { 0L }
$reloadRequestedMatch = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP960_EXPANSION_SAVE_RELOAD schema=1 stage=reload_requested ' +
    'frame=(\d+)\r?$'
))
$reloadCompleteMatch = [regex]::Match($ttyText, (
    '(?m)^OPENMW_PS3_WP960_EXPANSION_SAVE_RELOAD schema=1 stage=reload_complete ' +
    'frame=(\d+)\r?$'
))
$reloadRequestedFrame = if ($reloadRequestedMatch.Success) {
    [int]$reloadRequestedMatch.Groups[1].Value
} else { -1 }
$reloadCompleteFrame = if ($reloadCompleteMatch.Success) {
    [int]$reloadCompleteMatch.Groups[1].Value
} else { -1 }

$initialLoadCount = [regex]::Matches($ttyText, (
    '(?m)^\[[^\r\n]* I\] Loading cell ' + [regex]::Escape($initialCell) + '\r?$'
)).Count
$targetLoadCount = [regex]::Matches($ttyText, (
    '(?m)^\[[^\r\n]* I\] Loading cell ' + [regex]::Escape($targetCell) + '\r?$'
)).Count
$saveWriteObserved = [bool]($ttyText -match (
    "Writing saved game '" + [regex]::Escape($saveDescription) + "' for character 'player'"
))
$saveCompletedObserved = [bool]($ttyText -match (
    "'" + [regex]::Escape($saveDescription) + "' is saved in [0-9.]+ms"
))
$saveLoadObserved = [bool]($ttyText -match (
    "Loading saved game '" + [regex]::Escape($saveDescription) + "' for character 'player'"
))
$stdBadAllocObserved = [bool]($ttyText -match 'std::bad_alloc')

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$basePassed = $baseExitCode -eq 0 -and [bool]$result.wp957_gate_passed
$gatePassed = (
    $basePassed -and $stageMatched -and $ordered -and
    $markerStages.Count -eq $expectedStages.Count -and
    -not $errorMarkerObserved -and $saveBytes -gt 0 -and
    $reloadRequestedFrame -gt $saveFrame -and
    $reloadCompleteFrame -gt $reloadRequestedFrame -and
    $initialLoadCount -ge 1 -and $targetLoadCount -ge 2 -and
    $saveWriteObserved -and $saveCompletedObserved -and $saveLoadObserved -and
    [bool]$result.native_world_active_observed -and
    [bool]$result.native_world_readback_independent_passed -and
    -not $stdBadAllocObserved -and
    ($result.cell_enomem_lines -eq 0 -or
        [bool]$result.cell_enomem_recovered_after_native_world)
)

$result.work_package = 'WP-960'
$fields = [ordered]@{
    wp957_runner_exit_code = $baseExitCode
    wp957_gate_passed_for_save_reload = $basePassed
    wp960_stage_metadata_matched = $stageMatched
    wp960_initial_cell = $initialCell
    wp960_target_cell = $targetCell
    wp960_save_description = $saveDescription
    wp960_marker_stage_count = $markerStages.Count
    wp960_marker_stage_sequence = $markerStages -join ','
    wp960_marker_sequence_ordered = $ordered
    wp960_error_marker_observed = $errorMarkerObserved
    wp960_initial_cell_load_count = $initialLoadCount
    wp960_target_cell_load_count = $targetLoadCount
    wp960_save_frame = $saveFrame
    wp960_save_bytes = $saveBytes
    wp960_save_write_observed = $saveWriteObserved
    wp960_save_completed_observed = $saveCompletedObserved
    wp960_reload_requested_frame = $reloadRequestedFrame
    wp960_reload_complete_frame = $reloadCompleteFrame
    wp960_exact_save_load_observed = $saveLoadObserved
    rpcs3_is_physical_ps3_evidence = $false
    wp960_gate_passed = $gatePassed
    wp960_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $gatePassed
$result | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP960_EXPANSION_SAVE_RELOAD base={0} stage={1} markers={2} ' +
    'ordered={3} initial_loads={4} target_loads={5} save_bytes={6} ' +
    'reload={7}->{8} save_log={9} load_log={10} world={11} gate={12}') -f
    [int]$basePassed,
    [int]$stageMatched,
    $markerStages.Count,
    [int]$ordered,
    $initialLoadCount,
    $targetLoadCount,
    $saveBytes,
    $reloadRequestedFrame,
    $reloadCompleteFrame,
    [int]($saveWriteObserved -and $saveCompletedObserved),
    [int]$saveLoadObserved,
    [int][bool]$result.native_world_active_observed,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
