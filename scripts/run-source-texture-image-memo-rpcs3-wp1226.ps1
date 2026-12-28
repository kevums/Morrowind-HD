[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1226-source-texture-image-memo-rpcs3-v1'),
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
$baseRunner = Join-Path $PSScriptRoot 'run-distant-resource-chain-rpcs3-wp1225.ps1'
$controlReportPath = Join-Path $PSScriptRoot '..\reports\renderer\wp1225-distant-resource-chain-timing.json'
$expectedEboot = '078e247637fd89b40f6c1750650debd9dd7714eee0026ddd608c67ca686778a0'
$expectedConfig = 'd53ba1fe2af95f06c29e298e08305378c8fc43dccb55a1299d27f34d4fd25d8a'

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
        '-ExpectedStageWorkPackage', 'WP-1226-SOURCE-TEXTURE-IMAGE-MEMO-CANDIDATE',
        '-RunnerWorkPackage', 'WP-1226',
        '-ResultWorkPackagePrefix', 'WP-1226')) {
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
foreach ($required in @($resultPath,$ttyPath,$controlReportPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1226 evidence input missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$control = Get-Content -LiteralPath $controlReportPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
if ($control.work_package -ne 'WP-1225-DISTANT-RESOURCE-CHAIN-TIMING' `
        -or -not [bool]$control.passed_correctness -or [bool]$control.comparison_contract.cross_run_speed_claim) {
    throw 'WP1226 control report identity drifted'
}
$pattern = 'OPENMW_PS3_WP1226_SOURCE_TEXTURE_MEMO schema=1 sample=(?<sample>\d+) ' +
    'requests=(?<requests>\d+) hits=(?<hits>\d+) misses=(?<misses>\d+) entries=(?<entries>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$rows = @($matches | ForEach-Object {
    [pscustomobject]@{
        sample = [int]$_.Groups['sample'].Value
        requests = [int]$_.Groups['requests'].Value
        hits = [int]$_.Groups['hits'].Value
        misses = [int]$_.Groups['misses'].Value
        entries = [int]$_.Groups['entries'].Value
    }
})
[long]$requests = 0
[long]$hits = 0
[long]$misses = 0
[long]$entries = 0
foreach ($row in $rows) {
    $requests += $row.requests
    $hits += $row.hits
    $misses += $row.misses
    $entries += $row.entries
}
$samples = @($rows | ForEach-Object sample | Sort-Object -Unique)
$memoAccounting = $rows.Count -gt 0 -and @($rows | Where-Object {
    $_.requests -ne ($_.hits + $_.misses) -or $_.entries -ne $_.misses
}).Count -eq 0
$longboat = @($rows | Where-Object sample -eq 16)
$candidateNif = [long]$result.nifTotal_sum
$candidateOsg = [long]$result.osgConvert_sum
$candidateImage = [long]$result.image_sum
$candidateTotal = $candidateNif + $candidateOsg
$controlTotal = [long]$control.aggregate_us.nif_plus_osg
$configMatched = [string]$result.rpcs3_config_sha256_effective -eq $expectedConfig `
    -and [string]$control.comparison_contract.effective_config_sha256 -eq $expectedConfig
$requestReduction = 100.0 * ([long]$control.image_cache.requests - [long]$result.imageRequests_sum) / [long]$control.image_cache.requests
$imageReduction = 100.0 * ([long]$control.aggregate_us.image - $candidateImage) / [long]$control.aggregate_us.image
$osgReduction = 100.0 * ([long]$control.aggregate_us.osg_convert - $candidateOsg) / [long]$control.aggregate_us.osg_convert
$totalReduction = 100.0 * ($controlTotal - $candidateTotal) / $controlTotal
$timingGate = $baseExitCode -eq 0 -and [bool]$result.passed -and $matches.Count -eq 42 `
    -and $samples.Count -eq 42 -and $memoAccounting -and $longboat.Count -eq 1 `
    -and $longboat[0].requests -eq 43 -and $longboat[0].hits -eq 33 `
    -and $longboat[0].misses -eq 10 -and $longboat[0].entries -eq 10 `
    -and $configMatched -and [long]$result.imageRequests_sum -lt [long]$control.image_cache.requests `
    -and $candidateImage -lt [long]$control.aggregate_us.image `
    -and $candidateOsg -lt [long]$control.aggregate_us.osg_convert `
    -and $candidateTotal -lt $controlTotal -and [int]$result.fatal_lines -eq 0
$fields = [ordered]@{
    work_package = 'WP-1226-SOURCE-TEXTURE-IMAGE-MEMO-RPCS3'
    source_texture_memo_markers = $matches.Count
    source_texture_requests = $requests
    source_texture_hits = $hits
    source_texture_misses = $misses
    source_texture_entries = $entries
    source_texture_accounting_passed = $memoAccounting
    longboat_source_texture_requests = if ($longboat.Count -eq 1) { $longboat[0].requests } else { $null }
    longboat_source_texture_hits = if ($longboat.Count -eq 1) { $longboat[0].hits } else { $null }
    longboat_source_texture_misses = if ($longboat.Count -eq 1) { $longboat[0].misses } else { $null }
    config_matched_control = $configMatched
    image_request_reduction_percent = [math]::Round($requestReduction,2)
    image_time_reduction_percent = [math]::Round($imageReduction,2)
    osg_convert_reduction_percent = [math]::Round($osgReduction,2)
    nif_plus_osg_reduction_percent = [math]::Round($totalReduction,2)
    production_policy_promoted = $timingGate
    candidate_set_changed = $false
    physical_ps3_evidence = $false
    inherited_resource_chain_runner_exit_code = $baseExitCode
    passed = $timingGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1226_SOURCE_TEXTURE_MEMO samples={0} memo={1}/{2}/{3} image_requests={4} ' +
    'image_reduction={5}% osg_reduction={6}% total_reduction={7}% passed={8}') -f
    $matches.Count,$requests,$hits,$misses,$result.imageRequests_sum,$fields.image_time_reduction_percent,
    $fields.osg_convert_reduction_percent,$fields.nif_plus_osg_reduction_percent,$timingGate)
if (-not $timingGate) { exit 1 }
