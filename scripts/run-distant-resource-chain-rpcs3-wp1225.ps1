[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1225-distant-resource-chain-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 = '11389dd97c366776a28649a95d801b874ec846c73170b6a4a7ffa6c2cf43a19d',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $ExpectedStageWorkPackage = 'WP-1225-DISTANT-RESOURCE-CHAIN-DIAGNOSTIC',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $RunnerWorkPackage = 'WP-1225',
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string] $ResultWorkPackagePrefix = 'WP-1225',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-world-phase-timing-rpcs3-wp1211.ps1'
$expectedEboot = $ExpectedEbootSha256
$expectedLongboatHash = 'd7454375ef9ea723'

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
        throw "WP1225 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN schema=1 sample=(?<sample>\d+) ' +
    'path_fnv1a64=(?<path>[0-9a-f]{16}) path_bytes=(?<pathBytes>\d+) nif_total_us=(?<nifTotal>\d+) ' +
    'nif_cache_lookup_us=(?<cacheLookup>\d+) nif_vfs_open_us=(?<vfsOpen>\d+) nif_hash_us=(?<hash>\d+) ' +
    'nif_parse_body_us=(?<parseBody>\d+) nif_cache_insert_us=(?<cacheInsert>\d+) nif_residual_us=(?<nifResidual>\d+) records=(?<records>\d+) ' +
    'osg_convert_us=(?<osgConvert>\d+) image_requests=(?<imageRequests>\d+) image_hits=(?<imageHits>\d+) image_misses=(?<imageMisses>\d+) ' +
    'image_us=(?<image>\d+) osg_graph_us=(?<osgGraph>\d+)'
$matches = [regex]::Matches($tty, $pattern)
$fieldNames = @('nifTotal','cacheLookup','vfsOpen','hash','parseBody','cacheInsert','nifResidual',
    'osgConvert','imageRequests','imageHits','imageMisses','image','osgGraph')
$sums = [ordered]@{}
foreach ($name in $fieldNames) {
    [long]$sum = 0
    foreach ($match in $matches) { $sum += [long]$match.Groups[$name].Value }
    $sums["${name}_sum"] = $sum
}
$rows = @($matches | ForEach-Object {
    [pscustomobject]@{
        sample = [int]$_.Groups['sample'].Value
        path = $_.Groups['path'].Value
        path_bytes = [int]$_.Groups['pathBytes'].Value
        records = [int]$_.Groups['records'].Value
        nif_total_us = [long]$_.Groups['nifTotal'].Value
        nif_hash_us = [long]$_.Groups['hash'].Value
        nif_parse_body_us = [long]$_.Groups['parseBody'].Value
        osg_convert_us = [long]$_.Groups['osgConvert'].Value
        image_requests = [int]$_.Groups['imageRequests'].Value
        image_hits = [int]$_.Groups['imageHits'].Value
        image_misses = [int]$_.Groups['imageMisses'].Value
        image_us = [long]$_.Groups['image'].Value
        osg_graph_us = [long]$_.Groups['osgGraph'].Value
        total_us = [long]$_.Groups['nifTotal'].Value + [long]$_.Groups['osgConvert'].Value
    }
})
$dominant = @($rows | Sort-Object total_us -Descending | Select-Object -First 1)
$longboat = @($rows | Where-Object { $_.path -eq $expectedLongboatHash })
$samples = @($rows | ForEach-Object sample | Sort-Object -Unique)
$imageAccounting = $rows.Count -gt 0 -and @($rows | Where-Object {
    $_.image_requests -ne ($_.image_hits + $_.image_misses) -or
    $_.osg_convert_us -ne ($_.image_us + $_.osg_graph_us)
}).Count -eq 0
$timingGate = $baseExitCode -eq 0 -and [bool]$result.passed -and $matches.Count -eq 42 `
    -and $samples.Count -eq 42 -and $longboat.Count -eq 1 -and $dominant.Count -eq 1 `
    -and $dominant[0].path -eq $expectedLongboatHash -and $imageAccounting `
    -and [int]$result.fatal_lines -eq 0
$fields = [ordered]@{
    work_package = "${ResultWorkPackagePrefix}-DISTANT-RESOURCE-CHAIN-RPCS3"
    distant_resource_chain_markers = $matches.Count
    distinct_resource_chain_samples = $samples.Count
    expected_longboat_path_fnv1a64 = $expectedLongboatHash
    longboat_observed = $longboat.Count -eq 1
    longboat_sample = if ($longboat.Count -eq 1) { $longboat[0].sample } else { $null }
    longboat_records = if ($longboat.Count -eq 1) { $longboat[0].records } else { $null }
    longboat_total_us = if ($longboat.Count -eq 1) { $longboat[0].total_us } else { $null }
    dominant_path_fnv1a64 = if ($dominant.Count -eq 1) { $dominant[0].path } else { $null }
    dominant_is_longboat = $dominant.Count -eq 1 -and $dominant[0].path -eq $expectedLongboatHash
    image_accounting_passed = $imageAccounting
    candidate_set_changed = $false
    physical_ps3_evidence = $false
    inherited_world_phase_runner_exit_code = $baseExitCode
}
foreach ($field in $sums.GetEnumerator()) { $fields[$field.Key] = $field.Value }
$fields['passed'] = $timingGate
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1225_DISTANT_RESOURCE_CHAIN samples={0} longboat_sample={1} longboat_total_us={2} ' +
    'hash_sum_us={3} parse_sum_us={4} image_sum_us={5} graph_sum_us={6} passed={7}') -f
    $matches.Count, $fields.longboat_sample, $fields.longboat_total_us, $sums.hash_sum,
    $sums.parseBody_sum, $sums.image_sum, $sums.osgGraph_sum, $timingGate)
if (-not $timingGate) { exit 1 }
