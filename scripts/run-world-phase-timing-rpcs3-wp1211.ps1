[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1211-world-phase-timing-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 300,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 150,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 = `
        'aa7daa83aaee2d45bf3fab5ac200bff983ac17d93d49c4a420f9f863b1d84c7e',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $ExpectedStageWorkPackage = `
        'WP-1211-WORLD-PHASE-TIMING-CANDIDATE',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $RunnerWorkPackage = 'WP-1211',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $ResultWorkPackagePrefix = 'WP-1211',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot `
    'run-stereo-ui-mrt-rpcs3-wp1210.ps1'
$expectedEboot = $ExpectedEbootSha256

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
        '-ExpectedStageWorkPackage', $ExpectedStageWorkPackage,
        '-RunnerWorkPackage', $RunnerWorkPackage,
        '-ResultWorkPackagePrefix', $ResultWorkPackagePrefix)) {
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
        throw "WP1211 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = (
    'OPENMW_PS3_WP1211_WORLD_PHASE_TIMING schema=1 ' +
    'invocation=(?<invocation>[0-9]+) eye=(?<eye>[0-9]+) ' +
    'bins=(?<bins>[0-9]+) leaves=(?<leaves>[0-9]+) draws=(?<draws>[0-9]+) ' +
    'left_draws=(?<left>[0-9]+) right_draws=(?<right>[0-9]+) ' +
    'untagged_draws=(?<untagged>[0-9]+) ' +
    'geometry_uploads=(?<geometryUploads>[0-9]+) geometry_hits=(?<geometryHits>[0-9]+) ' +
    'texture_uploads=(?<textureUploads>[0-9]+) texture_hits=(?<textureHits>[0-9]+) ' +
    '(?:program_lookups=(?<programLookups>[0-9]+) ' +
    'program_hits=(?<programHits>[0-9]+) ' +
    'program_lookup_slots=(?<programSlots>[0-9]+) ' +
    'program_front_lookups=(?<programFrontLookups>[0-9]+) ' +
    'program_front_hits=(?<programFrontHits>[0-9]+) )?' +
    '(?:geometry_lookup_slots=(?<geometrySlots>[0-9]+) ' +
    'geometry_front_lookups=(?<geometryFrontLookups>[0-9]+) ' +
    'geometry_front_hits=(?<geometryFrontHits>[0-9]+) ' +
    '(?:geometry_describe_bypasses=(?<geometryDescribeBypasses>[0-9]+) )?' +
    'texture_lookup_slots=(?<textureSlots>[0-9]+) ' +
    'texture_front_lookups=(?<textureFrontLookups>[0-9]+) ' +
    'texture_front_hits=(?<textureFrontHits>[0-9]+) )?' +
    'sync_us=(?<sync>[0-9]+) extract_submit_us=(?<extract>[0-9]+) ' +
    'finish_us=(?<finish>[0-9]+) total_us=(?<total>[0-9]+) ' +
    'finish_ok=(?<finishOk>[01])')
$matches = [regex]::Matches($tty, $pattern)
$buckets = @{
    '0' = [ordered]@{ count = 0L; draws = 0L; geometry_uploads = 0L; geometry_hits = 0L; texture_uploads = 0L; texture_hits = 0L; program_lookups = 0L; program_hits = 0L; program_lookup_slots = 0L; program_front_lookups = 0L; program_front_hits = 0L; geometry_lookup_slots = 0L; geometry_front_lookups = 0L; geometry_front_hits = 0L; geometry_describe_bypasses = 0L; texture_lookup_slots = 0L; texture_front_lookups = 0L; texture_front_hits = 0L; sync_us = 0L; extract_submit_us = 0L; finish_us = 0L; total_us = 0L }
    '1' = [ordered]@{ count = 0L; draws = 0L; geometry_uploads = 0L; geometry_hits = 0L; texture_uploads = 0L; texture_hits = 0L; program_lookups = 0L; program_hits = 0L; program_lookup_slots = 0L; program_front_lookups = 0L; program_front_hits = 0L; geometry_lookup_slots = 0L; geometry_front_lookups = 0L; geometry_front_hits = 0L; geometry_describe_bypasses = 0L; texture_lookup_slots = 0L; texture_front_lookups = 0L; texture_front_hits = 0L; sync_us = 0L; extract_submit_us = 0L; finish_us = 0L; total_us = 0L }
    '255' = [ordered]@{ count = 0L; draws = 0L; geometry_uploads = 0L; geometry_hits = 0L; texture_uploads = 0L; texture_hits = 0L; program_lookups = 0L; program_hits = 0L; program_lookup_slots = 0L; program_front_lookups = 0L; program_front_hits = 0L; geometry_lookup_slots = 0L; geometry_front_lookups = 0L; geometry_front_hits = 0L; geometry_describe_bypasses = 0L; texture_lookup_slots = 0L; texture_front_lookups = 0L; texture_front_hits = 0L; sync_us = 0L; extract_submit_us = 0L; finish_us = 0L; total_us = 0L }
}
$allFinished = $matches.Count -gt 0
foreach ($match in $matches) {
    $eye = $match.Groups['eye'].Value
    if (-not $buckets.ContainsKey($eye)) { continue }
    $bucket = $buckets[$eye]
    $bucket.count += 1
    $bucket.draws += [int64]$match.Groups['draws'].Value
    $bucket.geometry_uploads += [int64]$match.Groups['geometryUploads'].Value
    $bucket.geometry_hits += [int64]$match.Groups['geometryHits'].Value
    $bucket.texture_uploads += [int64]$match.Groups['textureUploads'].Value
    $bucket.texture_hits += [int64]$match.Groups['textureHits'].Value
    if ($match.Groups['programLookups'].Success) {
        $bucket.program_lookups += [int64]$match.Groups['programLookups'].Value
        $bucket.program_hits += [int64]$match.Groups['programHits'].Value
        $bucket.program_lookup_slots += [int64]$match.Groups['programSlots'].Value
        $bucket.program_front_lookups += [int64]$match.Groups['programFrontLookups'].Value
        $bucket.program_front_hits += [int64]$match.Groups['programFrontHits'].Value
    }
    if ($match.Groups['geometrySlots'].Success) {
        $bucket.geometry_lookup_slots += [int64]$match.Groups['geometrySlots'].Value
        $bucket.geometry_front_lookups += [int64]$match.Groups['geometryFrontLookups'].Value
        $bucket.geometry_front_hits += [int64]$match.Groups['geometryFrontHits'].Value
        if ($match.Groups['geometryDescribeBypasses'].Success) {
            $bucket.geometry_describe_bypasses += `
                [int64]$match.Groups['geometryDescribeBypasses'].Value
        }
        $bucket.texture_lookup_slots += [int64]$match.Groups['textureSlots'].Value
        $bucket.texture_front_lookups += [int64]$match.Groups['textureFrontLookups'].Value
        $bucket.texture_front_hits += [int64]$match.Groups['textureFrontHits'].Value
    }
    $bucket.sync_us += [int64]$match.Groups['sync'].Value
    $bucket.extract_submit_us += [int64]$match.Groups['extract'].Value
    $bucket.finish_us += [int64]$match.Groups['finish'].Value
    $bucket.total_us += [int64]$match.Groups['total'].Value
    $allFinished = $allFinished -and $match.Groups['finishOk'].Value -eq '1'
}
$left = $buckets['0']
$right = $buckets['1']
$timingGate = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and $matches.Count -gt 0 -and $left.count -gt 0 -and $right.count -gt 0 `
    -and $left.draws -gt 0 -and $right.draws -gt 0 `
    -and $left.extract_submit_us -gt 0 -and $right.extract_submit_us -gt 0 `
    -and $allFinished
$fields = [ordered]@{
    work_package = "$ResultWorkPackagePrefix-WORLD-PHASE-TIMING-RPCS3"
    world_phase_timing_markers = $matches.Count
    world_phase_left = $left
    world_phase_right = $right
    world_phase_untagged = $buckets['255']
    world_phase_all_finishes_succeeded = $allFinished
    world_phase_visual_policy_changed = $false
    inherited_stereo_ui_mrt_runner_exit_code = $baseExitCode
    world_phase_timing_gate_passed = $timingGate
    passed = $timingGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText(
    $resultPath,
    ($result | ConvertTo-Json -Depth 10) + "`n",
    [Text.UTF8Encoding]::new($false))
Write-Output (('WP1211_WORLD_PHASE markers={0} left={1}us/{2}draws ' +
    'right={3}us/{4}draws untagged={5} passed={6}') -f
    $matches.Count, $left.extract_submit_us, $left.draws,
    $right.extract_submit_us, $right.draws,
    $buckets['255'].count, $timingGate)
if (-not $timingGate) { exit 1 }
