[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1196-ps3-distant-objects-rpcs3-v2'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 300,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 150,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$baseRunner = Join-Path $PSScriptRoot `
    'run-current-land-water-rpcs3-wp1194.ps1'
& $baseRunner `
    -Rpcs3Exe $Rpcs3Exe `
    -StageRoot $StageRoot `
    -EvidenceDirectory $EvidenceDirectory `
    -TimeoutSeconds $TimeoutSeconds `
    -PostSessionGraceSeconds $PostSessionGraceSeconds `
    -PpuDecoder $PpuDecoder `
    -MaxLlvmCompileThreads $MaxLlvmCompileThreads `
    -PadProfile $PadProfile `
    -ExpectedWorkPackage 'WP-1196-PS3-DISTANT-OBJECTS-CANDIDATE' `
    -RunnerWorkPackage 'WP-1196' `
    -ExpectedEbootSha256 `
        '29451258397cb08e18214af34aab9ae1df14bd81f98f91f58fe19079835ee8d2' `
    -ExpectedDistantTerrain 'true' `
    -ShowWindow:$ShowWindow
$baseExitCode = 0

$resultPath = Join-Path ([IO.Path]::GetFullPath($EvidenceDirectory)) `
    'result.json'
$ttyPath = Join-Path ([IO.Path]::GetFullPath($EvidenceDirectory)) 'TTY.log'
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$availableMatches = [regex]::Matches($tty, 'available=(?<bytes>[0-9]+)')
$minimumAvailable = $null
if ($availableMatches.Count -gt 0) {
    $minimumAvailable = ($availableMatches | ForEach-Object {
        [long]$_.Groups['bytes'].Value
    } | Measure-Object -Minimum).Minimum
}
$configObserved = $tty -match (
    'OPENMW_PS3_WP1196_BOUNDED_OBJECT_PAGING schema=1 ' +
    'active_grid=0 merge_factor=250\.000 min_size=0\.02000 ' +
    'min_size_merge_factor=1\.000 min_size_cost_multiplier=25\.000 ' +
    'maximum_candidate_refs_per_chunk=256 maximum_instances_per_chunk=64 ' +
    'maximum_templates_per_chunk=32 maximum_vertex_instances_per_chunk=131072')
$boundedTerrain = $tty -match (
    'OPENMW_PS3_WP1195_BOUNDED_DISTANT_TERRAIN schema=1 ' +
    'minimum_chunk_cells=1\.000')
$chunkPattern = (
    '(?m)^OPENMW_PS3_WP1196_OBJECT_CHUNK schema=1 [^\r\n]*' +
    'refs_collected=(?<collected>[0-9]+) refs_after_cap=(?<after>[0-9]+) ' +
    'candidate_ref_drops=(?<candidate_drops>[0-9]+) ' +
    'accepted_instances=(?<instances>[0-9]+) accepted_templates=(?<templates>[0-9]+) ' +
    'accepted_vertex_instances=(?<vertices>[0-9]+) ' +
    'instance_budget_drops=(?<instance_drops>[0-9]+) ' +
    'template_budget_drops=(?<template_drops>[0-9]+) ' +
    'vertex_budget_drops=(?<vertex_drops>[0-9]+) ' +
    'output_children=(?<children>[0-9]+)')
$chunkMatches = [regex]::Matches($tty, $chunkPattern)
$totalAcceptedInstances = 0
$maximumAcceptedInstances = 0
$maximumAcceptedTemplates = 0
$maximumAcceptedVertexInstances = 0L
$objectChunksWithOutput = 0
$candidateDrops = 0
$instanceDrops = 0
$templateDrops = 0
$vertexDrops = 0
foreach ($match in $chunkMatches) {
    $instances = [int]$match.Groups['instances'].Value
    $templates = [int]$match.Groups['templates'].Value
    $vertices = [long]$match.Groups['vertices'].Value
    $totalAcceptedInstances += $instances
    $maximumAcceptedInstances = [Math]::Max($maximumAcceptedInstances, $instances)
    $maximumAcceptedTemplates = [Math]::Max($maximumAcceptedTemplates, $templates)
    $maximumAcceptedVertexInstances = [Math]::Max(
        $maximumAcceptedVertexInstances, $vertices)
    if ([int]$match.Groups['children'].Value -gt 0) {
        ++$objectChunksWithOutput
    }
    $candidateDrops += [int]$match.Groups['candidate_drops'].Value
    $instanceDrops += [int]$match.Groups['instance_drops'].Value
    $templateDrops += [int]$match.Groups['template_drops'].Value
    $vertexDrops += [int]$match.Groups['vertex_drops'].Value
}
$terrainBaseMatches = [regex]::Matches($tty,
    '(?m)^OPENMW_PS3_WP968_TERRAIN_BASE_CENSUS schema=1 [^\r\n]*' +
    'resource_submitted=(?<count>[0-9]+)')
$terrainBaseSubmitted = 0
foreach ($match in $terrainBaseMatches) {
    $terrainBaseSubmitted = [Math]::Max(
        $terrainBaseSubmitted, [int]$match.Groups['count'].Value)
}
$memoryFloorPassed = $null -ne $minimumAvailable `
    -and [long]$minimumAvailable -ge 12582912
$candidatePassed = [bool]$result.passed -and $configObserved `
    -and $boundedTerrain -and $memoryFloorPassed `
    -and ($chunkMatches.Count -gt 0) -and ($totalAcceptedInstances -gt 0) `
    -and ($objectChunksWithOutput -gt 0) -and ($terrainBaseSubmitted -gt 0)
$fields = [ordered]@{
    distant_object_paging_candidate = $true
    object_paging_enabled = $true
    object_paging_active_grid_enabled = $false
    base_viewing_distance = 16384
    bounded_object_paging_config_observed = $configObserved
    bounded_quadtree_marker_observed = $boundedTerrain
    object_chunk_markers = $chunkMatches.Count
    total_object_instances_accepted = $totalAcceptedInstances
    maximum_object_instances_per_chunk = $maximumAcceptedInstances
    maximum_object_templates_per_chunk = $maximumAcceptedTemplates
    maximum_object_vertex_instances_per_chunk = $maximumAcceptedVertexInstances
    object_chunks_with_output = $objectChunksWithOutput
    candidate_reference_budget_drops = $candidateDrops
    instance_budget_drops = $instanceDrops
    template_budget_drops = $templateDrops
    vertex_budget_drops = $vertexDrops
    terrain_base_resource_submitted = $terrainBaseSubmitted
    minimum_available_bytes = $minimumAvailable
    memory_floor_bytes = 12582912
    memory_floor_passed = $memoryFloorPassed
    visual_land_present = $null
    visual_water_present = $null
    visual_distant_objects_present = $null
    visual_water_land_order_correct = $null
    candidate_promoted = $false
    passed = $candidatePassed
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText(
    $resultPath,
    ($result | ConvertTo-Json -Depth 10) + "`n",
    [Text.UTF8Encoding]::new($false))

Write-Output (('WP1196_DISTANT_OBJECTS minimum_available={0} chunks={1} ' +
    'accepted_instances={2} output_chunks={3} terrain_base_submitted={4} ' +
    'passed={5}') -f $minimumAvailable, $chunkMatches.Count,
    $totalAcceptedInstances, $objectChunksWithOutput, $terrainBaseSubmitted,
    $candidatePassed)
if ($baseExitCode -ne 0 -or -not $candidatePassed) { exit 1 }
