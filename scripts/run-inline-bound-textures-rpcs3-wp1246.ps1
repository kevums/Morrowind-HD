[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1246-inline-bound-textures-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-image-load-phase-timing-rpcs3-wp1228.ps1'
$expectedEboot = '547eefc99d65ae56c664b71dfa88ac4c1cc4458780b1db0ff89de1f531d72f4e'
$expectedLongboatHash = 'd7454375ef9ea723'
$prebufferLimit = 262144
$inlineCapacity = 4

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
        '-ExpectedEbootSha256', $expectedEboot,
        '-ExpectedStageWorkPackage', 'WP-1246-INLINE-BOUND-TEXTURES-CANDIDATE',
        '-RunnerWorkPackage', 'WP-1246',
        '-ResultWorkPackagePrefix', 'WP-1246')) {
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

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
foreach ($required in @($resultPath,$ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1246 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN schema=1 sample=(?<sample>\d+) ' +
    'path_fnv1a64=(?<path>[0-9a-f]{16}) .*? prebuffer_bytes=(?<bytes>\d+) ' +
    'bound_texture_profile=(?<entryElements>\d+)/(?<postElements>\d+)/(?<zeroNodes>\d+)/' +
    '(?<oneNodes>\d+)/(?<twoToFourNodes>\d+)/(?<entrySpillNodes>\d+)/' +
    '(?<postSpillNodes>\d+)/(?<maxElements>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$rows = @($matches | ForEach-Object {
    [pscustomobject]@{
        sample = [int]$_.Groups['sample'].Value
        path = $_.Groups['path'].Value
        bytes = [int]$_.Groups['bytes'].Value
        entryElements = [long]$_.Groups['entryElements'].Value
        postElements = [long]$_.Groups['postElements'].Value
        zeroNodes = [long]$_.Groups['zeroNodes'].Value
        oneNodes = [long]$_.Groups['oneNodes'].Value
        twoToFourNodes = [long]$_.Groups['twoToFourNodes'].Value
        entrySpillNodes = [long]$_.Groups['entrySpillNodes'].Value
        postSpillNodes = [long]$_.Groups['postSpillNodes'].Value
        maxElements = [long]$_.Groups['maxElements'].Value
    }
})
$samples = @($rows | ForEach-Object sample | Sort-Object -Unique)
$prebuffered = @($rows | Where-Object { $_.bytes -gt 0 -and $_.bytes -le $prebufferLimit })
$longboat = @($rows | Where-Object path -eq $expectedLongboatHash)
$cacheMarkers = [regex]::Matches($tty,'OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE schema=1 entries=9')
[long]$entryElements = 0
[long]$postElements = 0
[long]$zeroNodes = 0
[long]$oneNodes = 0
[long]$twoToFourNodes = 0
[long]$entrySpillNodes = 0
[long]$postSpillNodes = 0
[long]$maxElements = 0
foreach ($row in $rows) {
    $entryElements += $row.entryElements
    $postElements += $row.postElements
    $zeroNodes += $row.zeroNodes
    $oneNodes += $row.oneNodes
    $twoToFourNodes += $row.twoToFourNodes
    $entrySpillNodes += $row.entrySpillNodes
    $postSpillNodes += $row.postSpillNodes
    if ($row.maxElements -gt $maxElements) { $maxElements = $row.maxElements }
}
$profiledNodes = $zeroNodes + $oneNodes + $twoToFourNodes + $entrySpillNodes
$longboatNodes = if ($longboat.Count -eq 1) {
    $longboat[0].zeroNodes + $longboat[0].oneNodes + $longboat[0].twoToFourNodes + $longboat[0].entrySpillNodes
} else { 0 }
$spillAccounting = ($entrySpillNodes -eq 0 -or $maxElements -gt $inlineCapacity) `
    -and ($postSpillNodes -eq 0 -or $maxElements -gt $inlineCapacity)
$populationGate = $matches.Count -eq 42 -and $samples.Count -eq 42 -and $longboat.Count -eq 1 `
    -and $profiledNodes -eq 376 -and $longboatNodes -eq 89 -and $spillAccounting
$prebufferGate = $prebuffered.Count -eq 42 -and $longboat.Count -eq 1 `
    -and $longboat[0].bytes -eq 204380
$cacheGate = $cacheMarkers.Count -eq 1
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed -and [int]$result.fatal_lines -eq 0 `
    -and [bool]$result.direct_save_read_observed -and [bool]$result.compact_water_grid_observed `
    -and [bool]$result.stereo_fixed_ui_gate_passed -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [bool]$result.memory_floor_passed
$runGate = $correctnessGate -and $populationGate -and $prebufferGate -and $cacheGate
$fields = [ordered]@{
    work_package = 'WP-1246-INLINE-BOUND-TEXTURES-RPCS3'
    bound_texture_profile_markers = $matches.Count
    distinct_bound_texture_samples = $samples.Count
    inline_bound_texture_capacity = $inlineCapacity
    bound_texture_entry_elements = $entryElements
    bound_texture_post_property_elements = $postElements
    bound_texture_zero_entry_nodes = $zeroNodes
    bound_texture_one_entry_nodes = $oneNodes
    bound_texture_two_to_four_entry_nodes = $twoToFourNodes
    bound_texture_entry_spill_nodes = $entrySpillNodes
    bound_texture_post_property_spill_nodes = $postSpillNodes
    bound_texture_profiled_nodes = $profiledNodes
    bound_texture_max_elements = $maxElements
    longboat_profiled_nodes = $longboatNodes
    longboat_entry_elements = if ($longboat.Count -eq 1) { $longboat[0].entryElements } else { $null }
    longboat_post_property_elements = if ($longboat.Count -eq 1) { $longboat[0].postElements } else { $null }
    longboat_entry_spill_nodes = if ($longboat.Count -eq 1) { $longboat[0].entrySpillNodes } else { $null }
    longboat_post_property_spill_nodes = if ($longboat.Count -eq 1) { $longboat[0].postSpillNodes } else { $null }
    longboat_max_elements = if ($longboat.Count -eq 1) { $longboat[0].maxElements } else { $null }
    retained_semantic_texture_type_cache_markers = $cacheMarkers.Count
    prebuffered_samples = $prebuffered.Count
    bound_texture_population_gate_passed = $populationGate
    correctness_gate_passed = $correctnessGate
    prebuffer_gate_passed = $prebufferGate
    retained_semantic_cache_gate_passed = $cacheGate
    heap_spill_fallback_retained = $true
    candidate_set_changed = $false
    visual_policy_changed = $false
    production_policy_promoted = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_image_phase_runner_exit_code = $baseExitCode
    passed = $runGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1246_INLINE_BOUND_TEXTURES samples={0}/42 nodes={1} entry_elements={2} ' +
    'post_elements={3} entry_spills={4} post_spills={5} max={6} longboat_nodes={7} correctness={8} passed={9}') -f
    $matches.Count,$profiledNodes,$entryElements,$postElements,$entrySpillNodes,$postSpillNodes,
    $maxElements,$longboatNodes,$correctnessGate,$runGate)
if (-not $runGate) { exit 1 }
