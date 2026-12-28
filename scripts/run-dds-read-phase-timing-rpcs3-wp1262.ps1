[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1262-dds-read-phase-timing-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 = '4ba6e2a43a8b3fc8502dfc0f45556e1c187518e8b86528dfdedd7e13f660c013',
    [string] $ExpectedStageWorkPackage = 'WP-1262-DDS-READ-PHASE-TIMING',
    [string] $RunnerWorkPackage = 'WP-1262',
    [string] $ResultWorkPackagePrefix = 'WP-1262',
    [string] $InheritedSharedOutputWorkPackage = 'WP-1262-INHERITED-SHARED-NIF-RPCS3',
    [string] $InheritedPhaseOutputWorkPackage = 'WP-1262-INHERITED-NIF-PARSE-PHASE-RPCS3',
    [string] $InheritedRecordClassOutputWorkPackage = 'WP-1262-INHERITED-NIF-RECORD-CLASS-RPCS3',
    [string] $InheritedNiTriShapeOutputWorkPackage = 'WP-1262-INHERITED-NITRISHAPEDATA-PHASE-RPCS3',
    [string] $InheritedBufferOutputWorkPackage = 'WP-1262-INHERITED-NIF-BUFFER-PHASE-RPCS3',
    [string] $InheritedFusedOutputWorkPackage = 'WP-1262-INHERITED-FUSED-NIF-LITTLE-ENDIAN-READ-RPCS3',
    [string] $OutputWorkPackage = 'WP-1262-DDS-READ-PHASE-TIMING-RPCS3',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-fused-nif-little-endian-read-timing-rpcs3-wp1261.ps1'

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
        '-ExpectedEbootSha256', $ExpectedEbootSha256,
        '-ExpectedStageWorkPackage', $ExpectedStageWorkPackage,
        '-RunnerWorkPackage', $RunnerWorkPackage,
        '-ResultWorkPackagePrefix', $ResultWorkPackagePrefix,
        '-InheritedSharedOutputWorkPackage', $InheritedSharedOutputWorkPackage,
        '-InheritedPhaseOutputWorkPackage', $InheritedPhaseOutputWorkPackage,
        '-InheritedRecordClassOutputWorkPackage', $InheritedRecordClassOutputWorkPackage,
        '-InheritedNiTriShapeOutputWorkPackage', $InheritedNiTriShapeOutputWorkPackage,
        '-InheritedBufferOutputWorkPackage', $InheritedBufferOutputWorkPackage,
        '-OutputWorkPackage', $InheritedFusedOutputWorkPackage)) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1262 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$parentPattern = 'OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE schema=1 sample=(?<sample>\d+) ' +
    'requests=(?<requests>\d+) hits=(?<hits>\d+) misses=(?<misses>\d+) .*?' +
    'decode_us=(?<decode>\d+)'
$ddsPattern = 'OPENMW_PS3_WP1262_DDS_READ_PHASE schema=1 sample=(?<sample>\d+) ' +
    'request=(?<request>\d+) width=(?<width>\d+) height=(?<height>\d+) ' +
    'fourcc=(?<fourcc>[0-9a-fA-F]{8}) mips=(?<mips>\d+) bytes=(?<bytes>\d+) ' +
    'options_us=(?<options>\d+) header_us=(?<header>\d+) classify_us=(?<classify>\d+) ' +
    'layout_us=(?<layout>\d+) alloc_us=(?<alloc>\d+) payload_us=(?<payload>\d+) ' +
    'image_us=(?<image>\d+) alpha_us=(?<alpha>\d+) residual_us=(?<residual>\d+) total_us=(?<total>\d+)'
$parentMatches = [regex]::Matches($tty,$parentPattern)
$ddsMatches = [regex]::Matches($tty,$ddsPattern)
$parents = @{}
foreach ($match in $parentMatches) {
    $sample = [int]$match.Groups['sample'].Value
    $parents[$sample] = [ordered]@{
        requests = [int]$match.Groups['requests'].Value
        misses = [int]$match.Groups['misses'].Value
        decode_us = [long]$match.Groups['decode'].Value
    }
}
$phaseNames = @('options','header','classify','layout','alloc','payload','image','alpha','residual')
$phaseTotals = [ordered]@{}
foreach ($phase in $phaseNames) { $phaseTotals[$phase] = [long]0 }
$seen = @{}
$countBySample = @{}
$totalBySample = @{}
$formatCounts = [ordered]@{ DXT1 = 0; DXT3 = 0; other = 0 }
$formatBytes = [ordered]@{ DXT1 = [long]0; DXT3 = [long]0; other = [long]0 }
$dxt1AlphaUs = [long]0
$dxt3AlphaUs = [long]0
$bytesTotal = [long]0
$totalUs = [long]0
$longboatSignatures = 0
$accountingPassed = $true
foreach ($match in $ddsMatches) {
    $sample = [int]$match.Groups['sample'].Value
    $request = [int]$match.Groups['request'].Value
    $key = "$sample|$request"
    if ($seen.ContainsKey($key) -or -not $parents.ContainsKey($sample) `
            -or $request -lt 1 -or $request -gt [int]$parents[$sample].requests) {
        $accountingPassed = $false
        continue
    }
    $seen[$key] = $true
    if (-not $countBySample.ContainsKey($sample)) {
        $countBySample[$sample] = 0
        $totalBySample[$sample] = [long]0
    }
    ++$countBySample[$sample]
    $entryTotal = [long]$match.Groups['total'].Value
    $entryAccounted = [long]0
    foreach ($phase in $phaseNames) {
        $value = [long]$match.Groups[$phase].Value
        $phaseTotals[$phase] += $value
        $entryAccounted += $value
    }
    if ($entryAccounted -ne $entryTotal) { $accountingPassed = $false }
    $totalBySample[$sample] += $entryTotal
    $totalUs += $entryTotal
    $bytes = [long]$match.Groups['bytes'].Value
    $bytesTotal += $bytes
    $fourcc = $match.Groups['fourcc'].Value.ToLowerInvariant()
    $format = if ($fourcc -eq '31545844') { 'DXT1' } elseif ($fourcc -eq '33545844') { 'DXT3' } else { 'other' }
    ++$formatCounts[$format]
    $formatBytes[$format] += $bytes
    if ($format -eq 'DXT1') { $dxt1AlphaUs += [long]$match.Groups['alpha'].Value }
    if ($format -eq 'DXT3') { $dxt3AlphaUs += [long]$match.Groups['alpha'].Value }
    if ([int]$match.Groups['width'].Value -eq 512 -and [int]$match.Groups['height'].Value -eq 512 `
            -and $format -eq 'DXT3' -and [int]$match.Groups['mips'].Value -eq 7 -and $bytes -eq 349504) {
        ++$longboatSignatures
    }
}
foreach ($sample in $parents.Keys) {
    $observedCount = if ($countBySample.ContainsKey($sample)) { [int]$countBySample[$sample] } else { 0 }
    $observedTotal = if ($totalBySample.ContainsKey($sample)) { [long]$totalBySample[$sample] } else { [long]0 }
    if ($observedCount -ne [int]$parents[$sample].misses `
            -or $observedTotal -gt [long]$parents[$sample].decode_us) {
        $accountingPassed = $false
    }
}
$expectedMisses = [int](($parents.Values | ForEach-Object { $_.misses } | Measure-Object -Sum).Sum)
$expectedDecodeUs = [long](($parents.Values | ForEach-Object { $_.decode_us } | Measure-Object -Sum).Sum)
$coveragePassed = $parentMatches.Count -eq 42 -and $parents.Count -eq 42 `
    -and $ddsMatches.Count -eq 42 -and $seen.Count -eq 42 -and $expectedMisses -eq 42 `
    -and $formatCounts.DXT1 -eq 37 -and $formatCounts.DXT3 -eq 5 -and $formatCounts.other -eq 0 `
    -and $bytesTotal -eq 928800 -and $longboatSignatures -eq 1 -and $totalUs -le $expectedDecodeUs
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and [bool]$result.fused_nif_read_coverage_passed -and [int]$result.fatal_lines -eq 0 `
    -and [int]$result.total_object_instances_accepted -eq 108 -and [bool]$result.memory_floor_passed
$passed = $correctnessGate -and $coveragePassed -and $accountingPassed
$phaseRows = @($phaseNames | ForEach-Object {
    [pscustomobject][ordered]@{ phase = $_; us = [long]$phaseTotals[$_] }
})
$dominant = @($phaseRows | Sort-Object -Property @{Expression='us';Descending=$true})[0]
$fields = [ordered]@{
    work_package = $OutputWorkPackage
    dds_read_phase_markers = $ddsMatches.Count
    dds_read_parent_samples = $parentMatches.Count
    dds_read_distinct_routes = $seen.Count
    dds_read_bytes = $bytesTotal
    dds_read_formats = @(
        [pscustomobject][ordered]@{ format = 'DXT1'; images = $formatCounts.DXT1; bytes = $formatBytes.DXT1; alpha_us = $dxt1AlphaUs },
        [pscustomobject][ordered]@{ format = 'DXT3'; images = $formatCounts.DXT3; bytes = $formatBytes.DXT3; alpha_us = $dxt3AlphaUs }
    )
    dds_read_phase_totals = $phaseRows
    dds_read_total_us = $totalUs
    inherited_image_decode_us = $expectedDecodeUs
    dds_read_uninstrumented_decode_us = $expectedDecodeUs - $totalUs
    dds_read_dominant_phase = [string]$dominant.phase
    dds_read_dominant_phase_us = [long]$dominant.us
    dds_read_longboat_signature_count = $longboatSignatures
    dds_read_accounting_passed = $accountingPassed
    dds_read_coverage_passed = $coveragePassed
    performance_candidate_pending = $true
    dds_decoder_behavior_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_fused_nif_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $passed
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
$summaryPrefix = $RunnerWorkPackage.Replace('-','')
Write-Output (('{0}_DDS_READ_PHASE markers={1}/42 bytes={2}/928800 DXT1={3}/37 DXT3={4}/5 ' +
    'total_us={5} parent_decode_us={6} dominant={7}:{8} accounting={9} correctness={10} passed={11}') -f
    $summaryPrefix,$ddsMatches.Count,$bytesTotal,$formatCounts.DXT1,$formatCounts.DXT3,$totalUs,$expectedDecodeUs,
    $dominant.phase,$dominant.us,$accountingPassed,$correctnessGate,$passed)
if (-not $passed) { exit 1 }
