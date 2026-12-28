[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1195-ps3-distant-terrain-rpcs3-v1'),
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
    -ExpectedWorkPackage 'WP-1195-PS3-DISTANT-TERRAIN-CANDIDATE' `
    -RunnerWorkPackage 'WP-1195' `
    -ExpectedEbootSha256 `
        'a0dc5a703af6a1c94f09af866a452484a83b73f1c3fabe60d4d01f210afffa10' `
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
$terrainSubmissions = [regex]::Matches($tty,
    'OPENMW_PS3_WP970_TERRAIN_BLEND_NATIVE').Count
$boundedQuadtree = $tty -match (
    'OPENMW_PS3_WP1195_BOUNDED_DISTANT_TERRAIN schema=1 ' +
    'minimum_chunk_cells=1\.000')
$boundedTree = $tty -match (
    'OPENMW_PS3_WP1195_DISTANT_TERRAIN_TREE schema=1 ' +
    'root_size_cells=[0-9.]+ .*minimum_chunk_cells=1\.000')
$viewMatches = [regex]::Matches($tty,
    '(?m)^OPENMW_PS3_WP1195_DISTANT_TERRAIN_VIEW schema=1 [^\r\n]*' +
    'entries=(?<entries>[0-9]+) rendering_groups=(?<groups>[0-9]+) ' +
    'rendering_children=(?<children>[0-9]+)')
$maximumViewEntries = 0
$maximumRenderingGroups = 0
$maximumRenderingChildren = 0
foreach ($match in $viewMatches) {
    $maximumViewEntries = [Math]::Max(
        $maximumViewEntries, [int]$match.Groups['entries'].Value)
    $maximumRenderingGroups = [Math]::Max(
        $maximumRenderingGroups, [int]$match.Groups['groups'].Value)
    $maximumRenderingChildren = [Math]::Max(
        $maximumRenderingChildren, [int]$match.Groups['children'].Value)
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
$candidatePassed = [bool]$result.passed -and $boundedQuadtree `
    -and $boundedTree -and $memoryFloorPassed `
    -and ($maximumViewEntries -gt 0) -and ($maximumRenderingChildren -gt 0) `
    -and ($terrainBaseSubmitted -gt 0)
$fields = [ordered]@{
    distant_terrain_candidate = $true
    terrain_only_quadtree_configured = $true
    object_paging_disabled = $true
    base_viewing_distance = 12288
    balanced_nominal_viewing_distance = 9216
    minimum_available_bytes = $minimumAvailable
    terrain_native_submission_markers = $terrainSubmissions
    bounded_quadtree_marker_observed = $boundedQuadtree
    bounded_quadtree_tree_marker_observed = $boundedTree
    distant_terrain_view_markers = $viewMatches.Count
    maximum_distant_terrain_view_entries = $maximumViewEntries
    maximum_distant_terrain_rendering_groups = $maximumRenderingGroups
    maximum_distant_terrain_rendering_children = $maximumRenderingChildren
    terrain_base_census_observed = $terrainBaseMatches.Count -gt 0
    terrain_base_resource_submitted = $terrainBaseSubmitted
    memory_floor_bytes = 12582912
    memory_floor_passed = $memoryFloorPassed
    visual_broad_terrain_present = $null
    visual_horizon_improved = $null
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

Write-Output (('WP1195_DISTANT_TERRAIN minimum_available={0} ' +
    'terrain_submissions={1} terrain_base_submitted={2} bounded={3} ' +
    'view_entries={4} rendering_children={5} passed={6}') -f
    $minimumAvailable, $terrainSubmissions, $terrainBaseSubmitted,
    $boundedQuadtree, $maximumViewEntries, $maximumRenderingChildren,
    $candidatePassed)
if ($baseExitCode -ne 0 -or -not $candidatePassed) { exit 1 }
