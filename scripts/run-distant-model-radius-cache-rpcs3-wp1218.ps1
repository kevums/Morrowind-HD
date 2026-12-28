[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1218-distant-model-radius-cache-rpcs3-v2'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 300,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 150,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')] [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')] [string] $PadProfile = 'Default',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-world-phase-timing-rpcs3-wp1211.ps1'
$expectedEboot = '85174f19f59a5ffa8d60371c3a56331385f05694b65fa716c672435f69cbd355'
$hostExe = (Get-Process -Id $PID).Path
$startInfo = [Diagnostics.ProcessStartInfo]::new()
$startInfo.FileName = $hostExe
$startInfo.UseShellExecute = $false
$startInfo.RedirectStandardOutput = $true
$startInfo.RedirectStandardError = $true
foreach ($argument in @(
        '-NoProfile','-ExecutionPolicy','Bypass','-File',$baseRunner,
        '-Rpcs3Exe',$Rpcs3Exe,'-StageRoot',$StageRoot,'-EvidenceDirectory',$EvidenceDirectory,
        '-TimeoutSeconds',[string]$TimeoutSeconds,'-PostSessionGraceSeconds',[string]$PostSessionGraceSeconds,
        '-PpuDecoder',$PpuDecoder,'-MaxLlvmCompileThreads',[string]$MaxLlvmCompileThreads,'-PadProfile',$PadProfile,
        '-ExpectedEbootSha256',$expectedEboot,
        '-ExpectedStageWorkPackage','WP-1218-DISTANT-MODEL-RADIUS-CACHE-DIAGNOSTIC',
        '-RunnerWorkPackage','WP-1218','-ResultWorkPackagePrefix','WP-1218')) {
    [void]$startInfo.ArgumentList.Add([string]$argument)
}
if ($ShowWindow) { [void]$startInfo.ArgumentList.Add('-ShowWindow') }
$process = [Diagnostics.Process]::Start($startInfo)
$stdoutTask = $process.StandardOutput.ReadToEndAsync()
$stderrTask = $process.StandardError.ReadToEndAsync()
$process.WaitForExit()
$baseExitCode = $process.ExitCode
$stdout = $stdoutTask.GetAwaiter().GetResult()
$stderr = $stderrTask.GetAwaiter().GetResult()
if ($stdout) { Write-Output $stdout }
if ($stderr) { Write-Error $stderr -ErrorAction Continue }

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
$result = Get-Content $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content $ttyPath -Raw)
$timingMatches = [regex]::Matches($tty,
    'OPENMW_PS3_WP1217_OBJECT_CHUNK_TIMING schema=1 sample=\d+ total_us=(?<total>\d+) .*?selection_us=(?<selection>\d+) .*?template_us=(?<template>\d+) .*?accepted_instances=(?<accepted>\d+) candidate_set=unchanged')
$cacheMatches = [regex]::Matches($tty,
    'OPENMW_PS3_WP1218_MODEL_RADIUS_CACHE_CHUNK schema=2 sample=\d+ requests=(?<requests>\d+) hits=(?<hits>\d+) misses=(?<misses>\d+) entries=(?<entries>\d+) template_requests=(?<templates>\d+) template_requests_avoided=(?<avoided>\d+) early_radius_rejects=(?<early>\d+) radius_rejects=(?<rejects>\d+) request_accounting=1 candidate_set=unchanged')
[long]$total = 0; [long]$selection = 0; [long]$template = 0; [long]$accepted = 0
foreach ($match in $timingMatches) {
    $total += [long]$match.Groups['total'].Value
    $selection += [long]$match.Groups['selection'].Value
    $template += [long]$match.Groups['template'].Value
    $accepted += [long]$match.Groups['accepted'].Value
}
[long]$requests = 0; [long]$hits = 0; [long]$misses = 0; [long]$templates = 0; [long]$avoided = 0
foreach ($match in $cacheMatches) {
    $requests += [long]$match.Groups['requests'].Value
    $hits += [long]$match.Groups['hits'].Value
    $misses += [long]$match.Groups['misses'].Value
    $templates += [long]$match.Groups['templates'].Value
    $avoided += [long]$match.Groups['avoided'].Value
}
$baselineTotal = 910753L; $baselineSelection = 698278L; $baselineTemplate = 678606L
$timingGate = $baseExitCode -eq 0 -and [bool]$result.passed -and $timingMatches.Count -gt 0 `
    -and $cacheMatches.Count -eq $timingMatches.Count -and $avoided -gt 0 -and $accepted -eq 108 `
    -and $requests -eq ($hits + $misses) -and [int]$result.fatal_lines -eq 0
$performanceImproved = $total -lt $baselineTotal -and $selection -lt $baselineSelection -and $template -lt $baselineTemplate
$fields = [ordered]@{
    work_package = 'WP-1218-DISTANT-MODEL-RADIUS-CACHE-RPCS3'
    object_chunk_timing_markers = $timingMatches.Count
    model_radius_cache_markers = $cacheMatches.Count
    model_radius_requests = $requests
    model_radius_hits = $hits
    model_radius_misses = $misses
    template_requests = $templates
    template_requests_avoided = $avoided
    accepted_instances = $accepted
    total_sum_us = $total
    selection_sum_us = $selection
    template_sum_us = $template
    baseline_total_sum_us = $baselineTotal
    baseline_selection_sum_us = $baselineSelection
    baseline_template_sum_us = $baselineTemplate
    total_reduction_percent = [math]::Round((1.0 - $total / $baselineTotal) * 100.0, 2)
    selection_reduction_percent = [math]::Round((1.0 - $selection / $baselineSelection) * 100.0, 2)
    template_reduction_percent = [math]::Round((1.0 - $template / $baselineTemplate) * 100.0, 2)
    performance_improved = $performanceImproved
    candidate_set_changed = $false
    physical_ps3_evidence = $false
    passed = $timingGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath, ($result | ConvertTo-Json -Depth 10) + "`n", [Text.UTF8Encoding]::new($false))
Write-Output (('WP1218_RADIUS_CACHE samples={0} avoided={1} accepted={2} total={3}us ({4}%) ' +
    'selection={5}us ({6}%) template={7}us ({8}%) improved={9} passed={10}') -f
    $timingMatches.Count,$avoided,$accepted,$total,$fields.total_reduction_percent,
    $selection,$fields.selection_reduction_percent,$template,$fields.template_reduction_percent,
    $performanceImproved,$timingGate)
if (-not $timingGate) { exit 1 }
