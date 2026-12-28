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
    [int] $PostSessionGraceSeconds = 180,

    [switch] $UsePpuInterpreter
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-native-world-rpcs3-wp805.ps1'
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
    throw "WP-875 base evidence is incomplete: $resultPath"
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$ttyText = Get-Content -LiteralPath `
    (Join-Path $EvidenceDirectory 'TTY.log') -Raw
$rpcs3Text = Get-Content -LiteralPath `
    (Join-Path $EvidenceDirectory 'RPCS3.log') -Raw
# RPCS3.log mirrors guest TTY output. Never concatenate both streams for an
# ordered gate because a failed sequence could continue into the mirrored copy.
$capturedText = if ($ttyText) { $ttyText } else { $rpcs3Text }
$automationTriggered = $capturedText -like `
    '*OPENMW_PS3_CAMERA_AUTOMATION schema=1 stage=triggered mode=third_person*'
$thirdPersonBegin = $capturedText -like `
    '*OPENMW_PS3_CAMERA_VIEW_CHANGE schema=1 stage=begin mode=third_person*'
$thirdPersonAnimationReady = $capturedText -like `
    '*OPENMW_PS3_CAMERA_VIEW_CHANGE schema=1 stage=animation_ready mode=third_person*'
$thirdPersonTrackingReady = $capturedText -like `
    '*OPENMW_PS3_CAMERA_VIEW_CHANGE schema=1 stage=tracking_node_ready mode=third_person*'
$thirdPersonComplete = $capturedText -like `
    '*OPENMW_PS3_CAMERA_VIEW_CHANGE schema=1 stage=complete mode=third_person*'
$thirdPersonNpcBegin = $capturedText -like `
    '*OPENMW_PS3_NPC_VIEW_CHANGE schema=1 stage=begin old=1 new=0*'
$npcRebuildComplete = $capturedText -match (
    '(?s)OPENMW_PS3_CAMERA_AUTOMATION schema=1 stage=triggered mode=third_person.*' +
    'OPENMW_PS3_NPC_VIEW_CHANGE schema=1 stage=begin old=1 new=0.*' +
    'OPENMW_PS3_NPC_VIEW_CHANGE schema=1 stage=rebuild_complete')
$orderedTransition = $capturedText -match (
    '(?s)OPENMW_PS3_CAMERA_AUTOMATION schema=1 stage=triggered mode=third_person.*' +
    'OPENMW_PS3_CAMERA_VIEW_CHANGE schema=1 stage=begin mode=third_person.*' +
    'OPENMW_PS3_NPC_VIEW_CHANGE schema=1 stage=begin old=1 new=0.*' +
    'OPENMW_PS3_NPC_VIEW_CHANGE schema=1 stage=old_parts_releasing.*' +
    'OPENMW_PS3_NPC_VIEW_CHANGE schema=1 stage=rebuild_complete.*' +
    'OPENMW_PS3_CAMERA_VIEW_CHANGE schema=1 stage=animation_ready mode=third_person.*' +
    'OPENMW_PS3_CAMERA_VIEW_CHANGE schema=1 stage=tracking_node_ready mode=third_person.*' +
    'OPENMW_PS3_CAMERA_VIEW_CHANGE schema=1 stage=complete mode=third_person')
$badAllocSource = if ($ttyText) { $ttyText } else { $rpcs3Text }
$badAllocLines = @($badAllocSource -split "`r?`n" | Where-Object {
    $_ -match 'OPENMW_PS3_(CAMERA|RENDERING|WORLD|FRAME)_BAD_ALLOC' `
        -or $_ -match 'Error in frame: std::bad_alloc'
})
$basePassed = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and [bool]$result.wp805_gate_passed
$gatePassed = $basePassed -and $automationTriggered -and $thirdPersonBegin `
    -and $thirdPersonNpcBegin `
    -and $thirdPersonAnimationReady -and $thirdPersonTrackingReady `
    -and $thirdPersonComplete -and $npcRebuildComplete -and $orderedTransition `
    -and $badAllocLines.Count -eq 0

$result.work_package = 'WP-875'
$fields = [ordered]@{
    base_runner_exit_code = $baseExitCode
    wp805_base_gate_passed = $basePassed
    third_person_automation_triggered = $automationTriggered
    third_person_begin_observed = $thirdPersonBegin
    third_person_npc_begin_observed = $thirdPersonNpcBegin
    third_person_animation_ready = $thirdPersonAnimationReady
    third_person_tracking_node_ready = $thirdPersonTrackingReady
    third_person_complete = $thirdPersonComplete
    third_person_npc_rebuild_complete = $npcRebuildComplete
    third_person_transition_ordered = $orderedTransition
    third_person_bad_alloc_lines = $badAllocLines.Count
    third_person_bad_alloc_count_source = $(if ($ttyText) { 'TTY.log' } else { 'RPCS3.log' })
    wp875_gate_passed = $gatePassed
    wp875_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP875_THIRD_PERSON base={0} trigger={1} begin={2} animation={3} ' +
    'tracking={4} npc_rebuild={5} complete={6} ordered={7} bad_alloc={8} gate={9}') -f
    [int]$basePassed,
    [int]$automationTriggered,
    [int]$thirdPersonBegin,
    [int]$thirdPersonAnimationReady,
    [int]$thirdPersonTrackingReady,
    [int]$npcRebuildComplete,
    [int]$thirdPersonComplete,
    [int]$orderedTransition,
    $badAllocLines.Count,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
