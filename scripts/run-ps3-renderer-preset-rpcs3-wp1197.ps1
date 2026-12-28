[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1197-adaptive-object-paging-rpcs3-v3'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateSet('Performance', 'Balanced', 'Quality')]
    [string] $Preset,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 300,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 150,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [ValidatePattern('^WP-[0-9]+(-[A-Z0-9]+)*$')]
    [string] $ExpectedStageWorkPackage =
        'WP-1197-ADAPTIVE-OBJECT-PAGING-CANDIDATE',
    [ValidatePattern('^WP-[0-9]+$')]
    [string] $RunnerWorkPackage = 'WP-1197',
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 =
        '1a319e265a23c9cd6063adb5103e12b18884af0031857209ee7404043160a6d5',
    [ValidatePattern('^WP-[0-9]+$')]
    [string] $ResultWorkPackagePrefix = 'WP-1197',
    [ValidateRange(1, 128)]
    [int] $ExpectedCoarseCandidates = 8,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$recordPath = Join-Path $rpcs3Root `
    'dev_hdd0\home\00000001\savedata\OPENMWPS3-INPUT\INPUTCFG'
$recordTool = Join-Path $PSScriptRoot `
    '..\tools\write_ps3_pregame_quality_record_wp1197.py'
$baseRunner = Join-Path $PSScriptRoot `
    'run-current-land-water-rpcs3-wp1194.ps1'
$expectedEboot = $ExpectedEbootSha256
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
foreach ($required in @($Rpcs3Exe, $recordPath, $recordTool, $baseRunner, $eboot)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1197 input is missing: $required"
    }
}
if ((Get-FileHash -LiteralPath $eboot `
        -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1197 EBOOT identity drifted'
}
if (@(Get-Process -Name rpcs3 -ErrorAction SilentlyContinue).Count -ne 0) {
    throw 'RPCS3 is already running; the pre-game record cannot be changed safely.'
}
if (Test-Path -LiteralPath $EvidenceDirectory) {
    if (@(Get-ChildItem -LiteralPath $EvidenceDirectory -Force).Count -ne 0) {
        throw "WP1197 evidence directory must be new or empty: $EvidenceDirectory"
    }
}

$qualityCode = @{ Performance = 0; Balanced = 1; Quality = 2 }[$Preset]
$shadowBudget = @{ Performance = 1; Balanced = 2; Quality = 3 }[$Preset]
$terrainPercent = @{ Performance = 50; Balanced = 75; Quality = 100 }[$Preset]
$objectPercent = @{ Performance = 50; Balanced = 75; Quality = 100 }[$Preset]
$rippleDivisor = @{ Performance = 4; Balanced = 2; Quality = 1 }[$Preset]
$filterAllowed = @{ Performance = 0; Balanced = 1; Quality = 1 }[$Preset]
$activationRadius = @{ Performance = 2048; Balanced = 3072; Quality = 4096 }[$Preset]
$retirementRadius = @{ Performance = 2560; Balanced = 3584; Quality = 4608 }[$Preset]
$residentTarget = @{ Performance = 96; Balanced = 124; Quality = 152 }[$Preset]
$originalRecord = [IO.File]::ReadAllBytes($recordPath)
$originalRecordHash = (Get-FileHash -LiteralPath $recordPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$recordAuditText = ''
$baseExitCode = 1
try {
    $python = (Get-Command python).Source
    $recordAuditText = & $python $recordTool `
        --input $recordPath --output $recordPath `
        --preset $Preset.ToLowerInvariant()
    if ($LASTEXITCODE -ne 0) {
        throw 'WP1197 failed to write the requested pre-game quality record'
    }
    $recordAudit = $recordAuditText | ConvertFrom-Json
    if ([int]$recordAudit.quality_code -ne $qualityCode `
            -or $recordAudit.preset -ne $Preset.ToLowerInvariant()) {
        throw 'WP1197 pre-game record audit drifted'
    }

    $hostExe = (Get-Process -Id $PID).Path
    $startInfo = [Diagnostics.ProcessStartInfo]::new()
    $startInfo.FileName = $hostExe
    $startInfo.UseShellExecute = $false
    $startInfo.RedirectStandardOutput = $true
    $startInfo.RedirectStandardError = $true
    foreach ($argument in @(
            '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $baseRunner,
            '-Rpcs3Exe', $Rpcs3Exe,
            '-StageRoot', $StageRoot,
            '-EvidenceDirectory', $EvidenceDirectory,
            '-TimeoutSeconds', [string]$TimeoutSeconds,
            '-PostSessionGraceSeconds', [string]$PostSessionGraceSeconds,
            '-PpuDecoder', $PpuDecoder,
            '-MaxLlvmCompileThreads', [string]$MaxLlvmCompileThreads,
            '-PadProfile', $PadProfile,
            '-ExpectedWorkPackage', $ExpectedStageWorkPackage,
            '-RunnerWorkPackage', $RunnerWorkPackage,
            '-ExpectedEbootSha256', $expectedEboot,
            '-ExpectedDistantTerrain', 'true')) {
        [void]$startInfo.ArgumentList.Add([string]$argument)
    }
    if ($ShowWindow) { [void]$startInfo.ArgumentList.Add('-ShowWindow') }
    $baseProcess = [Diagnostics.Process]::Start($startInfo)
    $stdoutTask = $baseProcess.StandardOutput.ReadToEndAsync()
    $stderrTask = $baseProcess.StandardError.ReadToEndAsync()
    $baseProcess.WaitForExit()
    $baseExitCode = $baseProcess.ExitCode
    $stdout = $stdoutTask.GetAwaiter().GetResult()
    $stderr = $stderrTask.GetAwaiter().GetResult()
    if ($stdout) { Write-Output $stdout }
    if ($stderr) { Write-Error $stderr -ErrorAction Continue }
}
finally {
    [IO.File]::WriteAllBytes($recordPath, $originalRecord)
}

$restoredRecordHash = (Get-FileHash -LiteralPath $recordPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$recordRestored = $restoredRecordHash -eq $originalRecordHash
$resultPath = Join-Path $EvidenceDirectory 'result.json'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
$markerPath = Join-Path $EvidenceDirectory 'guest-pregame-session-marker.txt'
foreach ($required in @($resultPath, $ttyPath, $markerPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1197 evidence is incomplete: $required"
    }
}
[IO.File]::WriteAllText(
    (Join-Path $EvidenceDirectory 'pregame-quality-record-audit.json'),
    $recordAuditText.TrimEnd() + "`n", [Text.UTF8Encoding]::new($false))

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$marker = [string](Get-Content -LiteralPath $markerPath -Raw)
$handoffObserved = $marker -match (
    'OPENMW_PS3_NATIVE_PREGAME_HANDOFF_READY schema=1 ' +
    ".*graphics_quality=$qualityCode .*session_mode=0")
$consumerObserved = $tty -match (
    'OPENMW_PS3_GRAPHICS_QUALITY_APPLIED schema=1 ' +
    "shadow_budget=$shadowBudget terrain_budget_percent=$terrainPercent " +
    "water_ripple_divisor=$rippleDivisor filter_allowed=$filterAllowed")
$objectQualityObserved = $tty -match (
    'OPENMW_PS3_WP1191_DISTANT_OBJECT_QUALITY schema=1 ' +
    "percent=$objectPercent activation_radius=$activationRadius " +
    "retirement_radius=$retirementRadius resident_target=$residentTarget " +
    'near_radius=2048 far_natural_only=1 memory_floor=12582912')
$boundedConfigObserved = $tty -match (
    'OPENMW_PS3_WP1196_BOUNDED_OBJECT_PAGING schema=1 ' +
    'active_grid=0 merge_factor=250\.000 min_size=0\.02000 ' +
    'min_size_merge_factor=1\.000 min_size_cost_multiplier=25\.000 ' +
    'maximum_candidate_refs_per_chunk=256 maximum_instances_per_chunk=64 ' +
    'maximum_templates_per_chunk=32 maximum_vertex_instances_per_chunk=131072')
$adaptiveConfigObserved = $tty -match (
    'OPENMW_PS3_WP1197_ADAPTIVE_OBJECT_PAGING schema=1 ' +
    'cell1_candidates=48 cell1_instances=16 cell1_templates=10 cell1_vertices=32768 ' +
    'cell2_candidates=32 cell2_instances=8 cell2_templates=8 cell2_vertices=16384 ' +
    "coarse_candidates=$ExpectedCoarseCandidates coarse_instances=2 " +
    'coarse_templates=4 coarse_vertices=8192')
$boundedTerrainObserved = $tty -match (
    'OPENMW_PS3_WP1195_BOUNDED_DISTANT_TERRAIN schema=1 ' +
    'minimum_chunk_cells=1\.000')
$terrainViewMatch = [regex]::Match(
    $tty,
    '(?m)^OPENMW_PS3_WP1195_DISTANT_TERRAIN_VIEW schema=1 [^\r\n]*' +
    'view_distance=(?<distance>[0-9]+(?:\.[0-9]+))')
$observedTerrainViewDistance = if ($terrainViewMatch.Success) {
    [double]::Parse(
        $terrainViewMatch.Groups['distance'].Value,
        [Globalization.CultureInfo]::InvariantCulture)
} else { $null }
$availableMatches = [regex]::Matches($tty, 'available=(?<bytes>[0-9]+)')
$minimumAvailable = $null
if ($availableMatches.Count -gt 0) {
    $minimumAvailable = ($availableMatches | ForEach-Object {
        [long]$_.Groups['bytes'].Value
    } | Measure-Object -Minimum).Minimum
}
$chunkPattern = (
    '(?m)^OPENMW_PS3_WP1196_OBJECT_CHUNK schema=1 [^\r\n]*' +
    'candidate_budget=(?<candidate_budget>[0-9]+) ' +
    'instance_budget=(?<instance_budget>[0-9]+) ' +
    'template_budget=(?<template_budget>[0-9]+) ' +
    'vertex_budget=(?<vertex_budget>[0-9]+) [^\r\n]*' +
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
$observedInstanceBudgets = [Collections.Generic.HashSet[int]]::new()
foreach ($match in $chunkMatches) {
    $instances = [int]$match.Groups['instances'].Value
    $templates = [int]$match.Groups['templates'].Value
    $vertices = [long]$match.Groups['vertices'].Value
    [void]$observedInstanceBudgets.Add(
        [int]$match.Groups['instance_budget'].Value)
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
$pagedObjectChunksRequired = $Preset -ne 'Performance'
$pagedObjectChunkExpectationMet = -not $pagedObjectChunksRequired `
    -or ($chunkMatches.Count -gt 0 `
        -and $totalAcceptedInstances -gt 0 `
        -and $objectChunksWithOutput -gt 0)
$rendererBoundaryPassed = [bool]$result.runtime_boundary_passed `
    -and [bool]$result.direct_save_read_observed `
    -and [bool]$result.compact_water_grid_observed `
    -and [bool]$result.shared_water_frames_observed `
    -and [bool]$result.ps3_controller_ui_observed `
    -and [bool]$result.exterior_cell_16_4_observed `
    -and [bool]$result.distant_terrain_enabled `
    -and $boundedConfigObserved -and $adaptiveConfigObserved `
    -and $boundedTerrainObserved -and $terrainBaseSubmitted -gt 0 `
    -and $memoryFloorPassed `
    -and [int]$result.fatal_lines -eq 0
$gatePassed = $rendererBoundaryPassed -and $handoffObserved -and $consumerObserved `
    -and $objectQualityObserved -and $null -ne $observedTerrainViewDistance `
    -and $pagedObjectChunkExpectationMet -and $recordRestored
$fields = [ordered]@{
    work_package = "$ResultWorkPackagePrefix-$($Preset.ToUpperInvariant())-RENDERER-PRESET"
    graphics_quality_preset = $Preset
    graphics_quality_code = $qualityCode
    expected_shadow_budget = $shadowBudget
    expected_terrain_percent = $terrainPercent
    expected_distant_object_percent = $objectPercent
    expected_water_ripple_update_divisor = $rippleDivisor
    expected_presentation_filter_allowed = [bool]$filterAllowed
    expected_distant_activation_radius = $activationRadius
    expected_distant_retirement_radius = $retirementRadius
    expected_distant_resident_target = $residentTarget
    pregame_quality_handoff_observed = $handoffObserved
    live_quality_consumer_observed = $consumerObserved
    distant_object_quality_observed = $objectQualityObserved
    bounded_object_paging_config_observed = $boundedConfigObserved
    adaptive_object_paging_config_observed = $adaptiveConfigObserved
    bounded_quadtree_marker_observed = $boundedTerrainObserved
    observed_terrain_view_distance = $observedTerrainViewDistance
    paged_object_chunks_required = $pagedObjectChunksRequired
    paged_object_chunk_expectation_met = $pagedObjectChunkExpectationMet
    paged_object_chunks_observed = $chunkMatches.Count
    paged_object_instances_observed = $totalAcceptedInstances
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
    observed_instance_budgets = @($observedInstanceBudgets | Sort-Object)
    terrain_base_resource_submitted = $terrainBaseSubmitted
    minimum_available_bytes = $minimumAvailable
    memory_floor_bytes = 12582912
    memory_floor_passed = $memoryFloorPassed
    original_pregame_record_sha256 = $originalRecordHash
    restored_pregame_record_sha256 = $restoredRecordHash
    pregame_record_restored = $recordRestored
    wp1194_runner_exit_code = $baseExitCode
    renderer_boundary_passed = $rendererBoundaryPassed
    preset_gate_passed = $gatePassed
    passed = $gatePassed
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText(
    $resultPath,
    ($result | ConvertTo-Json -Depth 10) + "`n",
    [Text.UTF8Encoding]::new($false))
$fields.GetEnumerator() | ForEach-Object {
    '{0}={1}' -f $_.Key, $_.Value
} | Set-Content -LiteralPath (Join-Path $EvidenceDirectory 'preset-result.txt') `
    -Encoding utf8
Write-Output (('WP1197_PRESET preset={0} terrain_percent={1} ' +
    'view_distance={2} minimum_available={3} instances={4} passed={5}') -f
    $Preset, $terrainPercent, $observedTerrainViewDistance,
    $minimumAvailable, $totalAcceptedInstances,
    $gatePassed)
if (-not $gatePassed) { exit 1 }
