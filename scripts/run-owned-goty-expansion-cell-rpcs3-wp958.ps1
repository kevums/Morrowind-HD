[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('tribunal', 'bloodmoon')]
    [string] $Expansion,

    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(60, 900)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 300)]
    [int] $PostSessionGraceSeconds = 240,

    [switch] $ForceInitial1080p,

    [switch] $UsePpuInterpreter
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$targets = @{
    tribunal = @{
        Master = 'Tribunal.esm'
        Cell = 'Mournhold Temple'
        LoadedField = 'owned_goty_tribunal_loaded'
    }
    bloodmoon = @{
        Master = 'Bloodmoon.esm'
        Cell = 'Raven Rock, Mine Entrance'
        LoadedField = 'owned_goty_bloodmoon_loaded'
    }
}
$target = $targets[$Expansion]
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
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
if ($ForceInitial1080p) {
    $arguments += '-ForceInitial1080p'
}
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}

$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-958 base evidence is incomplete: $resultPath"
}

$stageRoot = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $Eboot))
$stageResultPath = Join-Path $stageRoot 'result.json'
if (-not (Test-Path -LiteralPath $stageResultPath -PathType Leaf)) {
    throw "WP-958 stage metadata is missing: $stageResultPath"
}
$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$stageTargetMatched = (
    $stage.work_package -eq 'WP-958' -and
    $stage.target_expansion -eq $Expansion -and
    $stage.target_master -eq $target.Master -and
    $stage.target_cell -eq $target.Cell -and
    [bool]$stage.target_cell_is_interior -and
    [bool]$stage.exact_wp957_engine_image -and
    [bool]$stage.owner_content_linked_not_copied -and
    [bool]$stage.payload_manifest_excludes_game_content
)

$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
$ttyText = if (Test-Path -LiteralPath $ttyPath -PathType Leaf) {
    Get-Content -LiteralPath $ttyPath -Raw
} else { '' }
$exactCellPattern = (
    '(?m)^\[[^\r\n]* I\] Loading cell ' +
    [regex]::Escape($target.Cell) + '\r?$'
)
$exactCellObserved = [bool]($ttyText -match $exactCellPattern)

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$masterProperty = $result.PSObject.Properties[$target.LoadedField]
$targetMasterLoaded = $null -ne $masterProperty -and [bool]$masterProperty.Value
$basePassed = $baseExitCode -eq 0 -and [bool]$result.wp957_gate_passed
$visibleWorldPassed = (
    [bool]$result.native_world_active_observed -and
    [bool]$result.native_world_presented -and
    [bool]$result.native_world_readback_passed -and
    $result.native_world_readback_world_region_nonblack_pixels -gt 0
)
$gatePassed = (
    $basePassed -and $stageTargetMatched -and $targetMasterLoaded -and
    $exactCellObserved -and $visibleWorldPassed
)

$result.work_package = 'WP-958'
$fields = [ordered]@{
    wp957_runner_exit_code = $baseExitCode
    wp957_graphics_quality_gate_passed = $basePassed
    target_expansion = $Expansion
    target_master = $target.Master
    target_master_loaded = $targetMasterLoaded
    target_cell = $target.Cell
    target_cell_stage_metadata_matched = $stageTargetMatched
    target_cell_activation_observed = $exactCellObserved
    target_cell_visible_world_passed = $visibleWorldPassed
    exact_wp957_engine_image = $true
    owner_content_linked_not_copied = [bool]$stage.owner_content_linked_not_copied
    payload_manifest_excludes_game_content = `
        [bool]$stage.payload_manifest_excludes_game_content
    rpcs3_is_physical_ps3_evidence = $false
    wp958_gate_passed = $gatePassed
    wp958_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP958_EXPANSION_CELL expansion={0} master={1} cell={2} ' +
    'base={3} stage={4} loaded={5} activated={6} visible={7} gate={8}') -f
    $Expansion,
    $target.Master,
    $target.Cell,
    [int]$basePassed,
    [int]$stageTargetMatched,
    [int]$targetMasterLoaded,
    [int]$exactCellObserved,
    [int]$visibleWorldPassed,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
