[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1202-coarse-candidate-refill-rpcs3-v1'),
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
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 = `
        '77704533f3f35cc91f51a9d03415eaf4337bb3e667f19f8bd91be4a1b42aead1',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $ExpectedStageWorkPackage = `
        'WP-1202-COARSE-CANDIDATE-REFILL-CANDIDATE',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $RunnerWorkPackage = 'WP-1202',
    [ValidatePattern('^[A-Z0-9-]+$')]
    [string] $ResultWorkPackagePrefix = 'WP-1202',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot `
    'run-ps3-nearest-first-realization-rpcs3-wp1201.ps1'
$expectedEboot = $ExpectedEbootSha256
$expectedStageWorkPackage = $ExpectedStageWorkPackage
$expectedInstances = @{ Performance = 0; Balanced = 108; Quality = 144 }[$Preset]
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
$identityPath = Join-Path $StageRoot 'result.json'
foreach ($required in @($Rpcs3Exe, $baseRunner, $eboot, $identityPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1202 input is missing: $required"
    }
}
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne $expectedStageWorkPackage `
        -or $identity.candidate_refill_scope -ne 'coarse_chunks_only' `
        -or [int]$identity.previous_coarse_candidate_pool -ne 8 `
        -or [int]$identity.coarse_candidate_pool -ne 32 `
        -or [int]$identity.coarse_instance_budget -ne 2 `
        -or [int]$identity.coarse_template_budget -ne 4 `
        -or [int]$identity.coarse_vertex_budget -ne 8192 `
        -or [bool]$identity.candidate_refill_coverage_reduced `
        -or -not [bool]$identity.active_grid_candidate_pool_unchanged `
        -or (Get-FileHash -LiteralPath $eboot `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1202 stage identity drifted'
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
        '-Preset', $Preset,
        '-TimeoutSeconds', [string]$TimeoutSeconds,
        '-PostSessionGraceSeconds', [string]$PostSessionGraceSeconds,
        '-PpuDecoder', $PpuDecoder,
        '-MaxLlvmCompileThreads', [string]$MaxLlvmCompileThreads,
        '-PadProfile', $PadProfile,
        '-ExpectedStageWorkPackage', $expectedStageWorkPackage,
        '-RunnerWorkPackage', $RunnerWorkPackage,
        '-ExpectedEbootSha256', $expectedEboot,
        '-ResultWorkPackagePrefix', $ResultWorkPackagePrefix,
        '-ExpectedCoarseCandidates', '32',
        '-ExpectedPagedObjectInstances', [string]$expectedInstances)) {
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
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1202 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$globalPolicyObserved = $tty -match (
    'OPENMW_PS3_WP1202_COARSE_CANDIDATE_REFILL schema=1 ' +
    'coarse_candidate_pool=32 previous_pool=8 target_instances=2 ' +
    'template_budget=4 vertex_budget=8192 bounded=1 coverage_reduced=0')
$chunkPattern = (
    '(?m)^OPENMW_PS3_WP1202_CANDIDATE_REFILL_CHUNK schema=1 sample=[0-9]+ ' +
    'size_cells=(?<size>[0-9.]+) candidate_pool=(?<pool>[0-9]+) ' +
    'refs_examined=(?<examined>[0-9]+) accepted_instances=(?<accepted>[0-9]+) ' +
    'target_instances=(?<target>[0-9]+) cached_size_rejects=(?<cached>[0-9]+) ' +
    'radius_rejects=(?<radius>[0-9]+) hidden_marker_rejects=(?<hidden>[0-9]+) ' +
    'missing_model_rejects=(?<model>[0-9]+) disabled_rejects=(?<disabled>[0-9]+) ' +
    'template_budget_rejects=(?<templates>[0-9]+) ' +
    'vertex_budget_rejects=(?<vertices>[0-9]+) bounded=1')
$chunkMatches = [regex]::Matches($tty, $chunkPattern)
$coarseChunks = 0
$coarseInstances = 0
$coarseCandidatesExamined = 0
$coarseRadiusRejects = 0
$totalCandidatesExamined = 0
$totalEligibilityRejects = 0
$boundedChunkContractObserved = $chunkMatches.Count -gt 0
foreach ($match in $chunkMatches) {
    $size = [double]$match.Groups['size'].Value
    $pool = [int]$match.Groups['pool'].Value
    $examined = [int]$match.Groups['examined'].Value
    $accepted = [int]$match.Groups['accepted'].Value
    $target = [int]$match.Groups['target'].Value
    $cached = [int]$match.Groups['cached'].Value
    $radius = [int]$match.Groups['radius'].Value
    $hidden = [int]$match.Groups['hidden'].Value
    $model = [int]$match.Groups['model'].Value
    $disabled = [int]$match.Groups['disabled'].Value
    $templates = [int]$match.Groups['templates'].Value
    $vertices = [int]$match.Groups['vertices'].Value
    $expectedPoolLimit = if ($size -le 1.0) { 48 } else { 32 }
    $expectedTarget = if ($size -le 1.0) { 16 } elseif ($size -le 2.0) { 8 } else { 2 }
    $boundedChunkContractObserved = $boundedChunkContractObserved `
        -and $pool -le $expectedPoolLimit -and $examined -le $pool `
        -and $target -eq $expectedTarget -and $accepted -le $target
    $totalCandidatesExamined += $examined
    $totalEligibilityRejects += $cached + $radius + $hidden + $model + $disabled
    if ($size -gt 2.0) {
        ++$coarseChunks
        $coarseInstances += $accepted
        $coarseCandidatesExamined += $examined
        $coarseRadiusRejects += $radius
        $boundedChunkContractObserved = $boundedChunkContractObserved `
            -and $pool -eq 32 -and $target -eq 2
    }
}
$chunkExpectationMet = if ($Preset -eq 'Performance') {
    $chunkMatches.Count -eq 0 -and $coarseChunks -eq 0
} elseif ($Preset -eq 'Balanced') {
    $boundedChunkContractObserved -and $coarseChunks -eq 0
} else {
    $boundedChunkContractObserved -and $coarseChunks -eq 2 `
        -and $coarseInstances -eq 4 -and $coarseCandidatesExamined -gt 16 `
        -and $coarseRadiusRejects -gt 0
}
$coverageExpectationMet = [int]$result.total_object_instances_accepted -eq $expectedInstances
$fatalLines = @($tty -split "`r?`n" | Where-Object {
    $_ -match 'std::bad_alloc|Segmentation fault|Aborted|ENOMEM|Fatal error:'
})
$gatePassed = $baseExitCode -eq 0 `
    -and [bool]$result.nearest_first_realization_gate_passed `
    -and [bool]$result.visible_water_gate_passed `
    -and [bool]$result.ps3_controller_ui_observed `
    -and [bool]$result.distant_terrain_enabled `
    -and $globalPolicyObserved -and $chunkExpectationMet `
    -and $coverageExpectationMet -and $fatalLines.Count -eq 0
$fields = [ordered]@{
    work_package = "$ResultWorkPackagePrefix-$($Preset.ToUpperInvariant())-COARSE-CANDIDATE-REFILL"
    coarse_candidate_refill_preset = $Preset
    coarse_candidate_refill_policy_observed = $globalPolicyObserved
    coarse_candidate_refill_runtime_markers = $chunkMatches.Count
    coarse_candidate_refill_chunk_expectation_met = $chunkExpectationMet
    coarse_candidate_refill_bounded = if ($Preset -eq 'Performance') { $true } else { $boundedChunkContractObserved }
    coarse_candidate_refill_chunks = $coarseChunks
    coarse_candidate_refill_instances = $coarseInstances
    coarse_candidate_refill_candidates_examined = $coarseCandidatesExamined
    coarse_candidate_refill_radius_rejects = $coarseRadiusRejects
    candidate_refill_total_candidates_examined = $totalCandidatesExamined
    candidate_refill_total_eligibility_rejects = $totalEligibilityRejects
    expected_paged_object_instances = $expectedInstances
    coarse_candidate_refill_coverage_expectation_met = $coverageExpectationMet
    wp1201_realization_runner_exit_code = $baseExitCode
    fatal_lines = $fatalLines.Count
    coarse_candidate_refill_gate_passed = $gatePassed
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
} | Set-Content -LiteralPath (Join-Path $EvidenceDirectory `
    'coarse-candidate-refill-result.txt') -Encoding utf8
Write-Output (("${RunnerWorkPackage}_REFILL preset={0} markers={1} coarse_chunks={2} " +
    'coarse_instances={3} coarse_examined={4} radius_rejects={5} ' +
    'instances={6} minimum_available={7} passed={8}') -f
    $Preset, $chunkMatches.Count, $coarseChunks, $coarseInstances,
    $coarseCandidatesExamined, $coarseRadiusRejects,
    $result.total_object_instances_accepted,
    $result.minimum_available_bytes, $gatePassed)
if (-not $gatePassed) { exit 1 }
