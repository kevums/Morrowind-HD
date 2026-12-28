[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1245-lazy-composite-updater-rpcs3-v1'),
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
$expectedEboot = 'ee3eb85a7ec9de995645ff205859d7a92795302391fce5d335bf419cda173e4e'
$expectedLongboatHash = 'd7454375ef9ea723'
$prebufferLimit = 262144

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
        '-ExpectedStageWorkPackage', 'WP-1245-LAZY-COMPOSITE-UPDATER-CANDIDATE',
        '-RunnerWorkPackage', 'WP-1245',
        '-ResultWorkPackagePrefix', 'WP-1245')) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1245 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN schema=1 sample=(?<sample>\d+) ' +
    'path_fnv1a64=(?<path>[0-9a-f]{16}) .*? prebuffer_bytes=(?<bytes>\d+) ' +
    'lazy_composite=(?<opportunities>\d+)/(?<allocations>\d+)/(?<controllers>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$rows = @($matches | ForEach-Object {
    [pscustomobject]@{
        sample = [int]$_.Groups['sample'].Value
        path = $_.Groups['path'].Value
        bytes = [int]$_.Groups['bytes'].Value
        opportunities = [long]$_.Groups['opportunities'].Value
        allocations = [long]$_.Groups['allocations'].Value
        controllers = [long]$_.Groups['controllers'].Value
    }
})
$samples = @($rows | ForEach-Object sample | Sort-Object -Unique)
$prebuffered = @($rows | Where-Object { $_.bytes -gt 0 -and $_.bytes -le $prebufferLimit })
$longboat = @($rows | Where-Object path -eq $expectedLongboatHash)
$cacheMarkers = [regex]::Matches($tty,'OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE schema=1 entries=9')
[long]$opportunities = 0
[long]$allocations = 0
[long]$controllers = 0
foreach ($row in $rows) {
    $opportunities += $row.opportunities
    $allocations += $row.allocations
    $controllers += $row.controllers
}
$avoided = $opportunities - $allocations
$avoidance = if ($opportunities -gt 0) { 100.0 * $avoided / $opportunities } else { 0.0 }
$populationGate = $matches.Count -eq 42 -and $samples.Count -eq 42 -and $longboat.Count -eq 1 `
    -and $opportunities -eq 376 -and $allocations -eq 0 -and $controllers -eq 0 `
    -and $longboat[0].opportunities -eq 89 -and $longboat[0].allocations -eq 0 `
    -and $longboat[0].controllers -eq 0
$prebufferGate = $prebuffered.Count -eq 42 -and $longboat.Count -eq 1 `
    -and $longboat[0].bytes -eq 204380
$cacheGate = $cacheMarkers.Count -eq 1
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed -and [int]$result.fatal_lines -eq 0 `
    -and [bool]$result.direct_save_read_observed -and [bool]$result.compact_water_grid_observed `
    -and [bool]$result.stereo_fixed_ui_gate_passed -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [bool]$result.memory_floor_passed
$runGate = $correctnessGate -and $populationGate -and $prebufferGate -and $cacheGate
$fields = [ordered]@{
    work_package = 'WP-1245-LAZY-COMPOSITE-UPDATER-RPCS3'
    lazy_composite_markers = $matches.Count
    distinct_lazy_composite_samples = $samples.Count
    composite_updater_opportunities = $opportunities
    composite_updater_allocations = $allocations
    composite_updater_allocations_avoided = $avoided
    composite_controller_count = $controllers
    composite_updater_allocation_avoidance_percent = [math]::Round($avoidance,2)
    longboat_opportunities = if ($longboat.Count -eq 1) { $longboat[0].opportunities } else { $null }
    longboat_allocations = if ($longboat.Count -eq 1) { $longboat[0].allocations } else { $null }
    longboat_controllers = if ($longboat.Count -eq 1) { $longboat[0].controllers } else { $null }
    retained_semantic_texture_type_cache_markers = $cacheMarkers.Count
    prebuffered_samples = $prebuffered.Count
    allocation_avoidance_gate_passed = $populationGate
    correctness_gate_passed = $correctnessGate
    prebuffer_gate_passed = $prebufferGate
    retained_semantic_cache_gate_passed = $cacheGate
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
Write-Output (('WP1245_LAZY_COMPOSITE samples={0}/42 opportunities={1} allocations={2} avoided={3} ' +
    'controllers={4} avoidance={5}% longboat={6}/{7}/{8} correctness={9} passed={10}') -f
    $matches.Count,$opportunities,$allocations,$avoided,$controllers,
    $fields.composite_updater_allocation_avoidance_percent,$fields.longboat_opportunities,
    $fields.longboat_allocations,$fields.longboat_controllers,$correctnessGate,$runGate)
if (-not $runGate) { exit 1 }
