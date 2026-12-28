[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1259-nif-buffer-phase-timing-rpcs3-v5'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 = '46d37c876c726e1e529147dc41e595233815af932c828830388d733a5eca0220',
    [string] $ExpectedStageWorkPackage = 'WP-1259-NIF-BUFFER-PHASE-TIMING',
    [string] $RunnerWorkPackage = 'WP-1259',
    [string] $ResultWorkPackagePrefix = 'WP-1259',
    [string] $InheritedSharedOutputWorkPackage = 'WP-1259-INHERITED-SHARED-NIF-RPCS3',
    [string] $InheritedPhaseOutputWorkPackage = 'WP-1259-INHERITED-NIF-PARSE-PHASE-RPCS3',
    [string] $InheritedRecordClassOutputWorkPackage = 'WP-1259-INHERITED-NIF-RECORD-CLASS-RPCS3',
    [string] $InheritedNiTriShapeOutputWorkPackage = 'WP-1259-INHERITED-NITRISHAPEDATA-PHASE-RPCS3',
    [string] $OutputWorkPackage = 'WP-1259-NIF-BUFFER-PHASE-TIMING-RPCS3',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-nitrishapedata-phase-timing-rpcs3-wp1258.ps1'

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
        '-OutputWorkPackage', $InheritedNiTriShapeOutputWorkPackage)) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "$RunnerWorkPackage evidence missing: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$parentPattern = 'OPENMW_PS3_WP1258_NITRISHAPEDATA_PHASE schema=1 sample=(?<sample>\d+) .*?' +
    ' vertices_us=(?<vertices>\d+) .*? normals_us=(?<normals>\d+) .*? colors_us=(?<colors>\d+) .*?' +
    ' uv_us=(?<uv>\d+) .*? triangle_indices_us=(?<triangle_indices>\d+)'
$bufferPattern = 'OPENMW_PS3_WP1259_NIF_BUFFER_PHASE schema=1 sample=(?<sample>\d+) tag=(?<tag>[a-z_]+) ' +
    'vector_calls=(?<vector_calls>\d+) read_calls=(?<read_calls>\d+) ' +
    'vector_elements=(?<vector_elements>\d+) primitive_elements=(?<primitive_elements>\d+) ' +
    'vector_bytes=(?<vector_bytes>\d+) read_bytes=(?<read_bytes>\d+) parent_us=(?<parent>\d+) ' +
    'resize_us=(?<resize>\d+) stream_us=(?<stream>\d+) endian_us=(?<endian>\d+) residual_us=(?<residual>\d+)'
$parentMatches = [regex]::Matches($tty,$parentPattern)
$bufferMatches = [regex]::Matches($tty,$bufferPattern)
$tagContract = [ordered]@{
    vertices = [ordered]@{ vector_size = 12; primitive_size = 4 }
    normals = [ordered]@{ vector_size = 12; primitive_size = 4 }
    colors = [ordered]@{ vector_size = 16; primitive_size = 4 }
    uv = [ordered]@{ vector_size = 8; primitive_size = 4 }
    triangle_indices = [ordered]@{ vector_size = 2; primitive_size = 2 }
}
$parents = @{}
foreach ($match in $parentMatches) {
    $sample = [int]$match.Groups['sample'].Value
    foreach ($tag in $tagContract.Keys) {
        $parents["$sample|$tag"] = [long]$match.Groups[$tag].Value
    }
}
$tagTotals = @{}
foreach ($tag in $tagContract.Keys) {
    $tagTotals[$tag] = [ordered]@{
        tag = $tag
        vector_calls = [long]0
        read_calls = [long]0
        vector_elements = [long]0
        primitive_elements = [long]0
        bytes = [long]0
        parent_us = [long]0
        resize_us = [long]0
        stream_us = [long]0
        endian_us = [long]0
        residual_us = [long]0
    }
}
$seen = @{}
$accountingPassed = $true
foreach ($match in $bufferMatches) {
    $sample = [int]$match.Groups['sample'].Value
    $tag = [string]$match.Groups['tag'].Value
    $key = "$sample|$tag"
    if (-not $tagContract.Contains($tag) -or $seen.ContainsKey($key) -or -not $parents.ContainsKey($key)) {
        $accountingPassed = $false
        continue
    }
    $seen[$key] = $true
    $vectorCalls = [long]$match.Groups['vector_calls'].Value
    $readCalls = [long]$match.Groups['read_calls'].Value
    $vectorElements = [long]$match.Groups['vector_elements'].Value
    $primitiveElements = [long]$match.Groups['primitive_elements'].Value
    $vectorBytes = [long]$match.Groups['vector_bytes'].Value
    $readBytes = [long]$match.Groups['read_bytes'].Value
    $parent = [long]$match.Groups['parent'].Value
    $resize = [long]$match.Groups['resize'].Value
    $stream = [long]$match.Groups['stream'].Value
    $endian = [long]$match.Groups['endian'].Value
    $residual = [long]$match.Groups['residual'].Value
    $contract = $tagContract[$tag]
    if ($vectorCalls -ne $readCalls -or $vectorBytes -ne $readBytes `
            -or $vectorBytes -ne $vectorElements * [long]$contract.vector_size `
            -or $readBytes -ne $primitiveElements * [long]$contract.primitive_size `
            -or $parent -ne [long]$parents[$key] `
            -or $resize + $stream + $endian + $residual -ne $parent) {
        $accountingPassed = $false
    }
    $totals = $tagTotals[$tag]
    $totals['vector_calls'] += $vectorCalls
    $totals['read_calls'] += $readCalls
    $totals['vector_elements'] += $vectorElements
    $totals['primitive_elements'] += $primitiveElements
    $totals['bytes'] += $readBytes
    $totals['parent_us'] += $parent
    $totals['resize_us'] += $resize
    $totals['stream_us'] += $stream
    $totals['endian_us'] += $endian
    $totals['residual_us'] += $residual
}
$sampleCoverage = $true
foreach ($parentMatch in $parentMatches) {
    $sample = [int]$parentMatch.Groups['sample'].Value
    foreach ($tag in $tagContract.Keys) {
        if (-not $seen.ContainsKey("$sample|$tag")) { $sampleCoverage = $false }
    }
}
$totalsList = @($tagContract.Keys | ForEach-Object { [pscustomobject]$tagTotals[$_] })
$parentSum = [long](($totalsList | Measure-Object -Property parent_us -Sum).Sum)
$resizeSum = [long](($totalsList | Measure-Object -Property resize_us -Sum).Sum)
$streamSum = [long](($totalsList | Measure-Object -Property stream_us -Sum).Sum)
$endianSum = [long](($totalsList | Measure-Object -Property endian_us -Sum).Sum)
$residualSum = [long](($totalsList | Measure-Object -Property residual_us -Sum).Sum)
$expectedParentSum = [long]$result.nitrishapedata_vertices_sum_us `
    + [long]$result.nitrishapedata_normals_sum_us + [long]$result.nitrishapedata_colors_sum_us `
    + [long]$result.nitrishapedata_uv_sum_us + [long]$result.nitrishapedata_triangle_indices_sum_us
$coveragePassed = $parentMatches.Count -eq 42 -and $bufferMatches.Count -eq 210 `
    -and $seen.Count -eq 210 -and $sampleCoverage -and $parentSum -eq $expectedParentSum `
    -and [long](($totalsList | Measure-Object -Property bytes -Sum).Sum) -gt 0
$gatePassed = $coveragePassed -and $accountingPassed `
    -and $resizeSum + $streamSum + $endianSum + $residualSum -eq $parentSum
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and [bool]$result.correctness_gate_passed -and [int]$result.fatal_lines -eq 0 `
    -and [int]$result.total_object_instances_accepted -eq 108 -and [bool]$result.memory_floor_passed
$passed = $correctnessGate -and $gatePassed
$fields = [ordered]@{
    work_package = $OutputWorkPackage
    nif_buffer_phase_markers = $bufferMatches.Count
    nif_buffer_phase_samples = $parentMatches.Count
    nif_buffer_phase_tags = $tagContract.Count
    nif_buffer_phase_totals = $totalsList
    nif_buffer_parent_sum_us = $parentSum
    nif_buffer_resize_sum_us = $resizeSum
    nif_buffer_stream_sum_us = $streamSum
    nif_buffer_endian_sum_us = $endianSum
    nif_buffer_residual_sum_us = $residualSum
    nif_buffer_accounting_passed = $accountingPassed
    nif_buffer_coverage_passed = $coveragePassed
    nif_buffer_phase_gate_passed = $gatePassed
    nif_parser_behavior_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_nitrishapedata_runner_exit_code = $baseExitCode
    correctness_gate_passed = $correctnessGate
    passed = $passed
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
$phasePairs = @(
    [pscustomobject]@{ name='resize'; us=$resizeSum },
    [pscustomobject]@{ name='stream'; us=$streamSum },
    [pscustomobject]@{ name='endian'; us=$endianSum },
    [pscustomobject]@{ name='residual'; us=$residualSum }
)
$dominant = @($phasePairs | Sort-Object -Property @{Expression='us';Descending=$true})[0]
Write-Output (('WP1259_NIF_BUFFER markers={0}/210 samples={1}/42 tags={2}/5 bytes={3} parent_us={4} ' +
    'dominant={5}/{6} accounting={7} correctness={8} passed={9}') -f
    $bufferMatches.Count,$parentMatches.Count,$tagContract.Count,
    [long](($totalsList | Measure-Object -Property bytes -Sum).Sum),$parentSum,
    $dominant.name,$dominant.us,$accountingPassed,$correctnessGate,$passed)
if (-not $passed) { exit 1 }
