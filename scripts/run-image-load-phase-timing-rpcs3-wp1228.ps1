[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1228-image-load-phase-timing-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 = '3402071cfa66dcebc0c6f94228bb6ab48357ae0d1513b8d7f114032ee4a9ead2',
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $ExpectedStageWorkPackage = 'WP-1228-IMAGE-LOAD-PHASE-TIMING-DIAGNOSTIC',
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $RunnerWorkPackage = 'WP-1228',
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $ResultWorkPackagePrefix = 'WP-1228',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-distant-resource-chain-rpcs3-wp1225.ps1'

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
foreach ($required in @($resultPath,$ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1228 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE schema=1 sample=(?<sample>\d+) ' +
    'requests=(?<requests>\d+) hits=(?<hits>\d+) misses=(?<misses>\d+) ' +
    'path_us=(?<path>\d+) manager_us=(?<manager>\d+) cache_lookup_us=(?<cache>\d+) ' +
    'vfs_open_us=(?<vfs>\d+) reader_setup_us=(?<reader>\d+) decode_us=(?<decode>\d+) ' +
    'post_us=(?<post>\d+) cache_insert_us=(?<insert>\d+) residual_us=(?<residual>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$rows = @($matches | ForEach-Object {
    [pscustomobject]@{
        sample = [int]$_.Groups['sample'].Value
        requests = [int]$_.Groups['requests'].Value
        hits = [int]$_.Groups['hits'].Value
        misses = [int]$_.Groups['misses'].Value
        path_us = [long]$_.Groups['path'].Value
        manager_us = [long]$_.Groups['manager'].Value
        cache_lookup_us = [long]$_.Groups['cache'].Value
        vfs_open_us = [long]$_.Groups['vfs'].Value
        reader_setup_us = [long]$_.Groups['reader'].Value
        decode_us = [long]$_.Groups['decode'].Value
        post_us = [long]$_.Groups['post'].Value
        cache_insert_us = [long]$_.Groups['insert'].Value
        residual_us = [long]$_.Groups['residual'].Value
    }
})
$totals = [ordered]@{
    requests = [long]0; hits = [long]0; misses = [long]0; path_us = [long]0; manager_us = [long]0
    cache_lookup_us = [long]0; vfs_open_us = [long]0; reader_setup_us = [long]0; decode_us = [long]0
    post_us = [long]0; cache_insert_us = [long]0; residual_us = [long]0
}
foreach ($row in $rows) {
    foreach ($name in @($totals.Keys)) { $totals[$name] += [long]$row.$name }
}
$samples = @($rows | ForEach-Object sample | Sort-Object -Unique)
$accounting = $rows.Count -gt 0 -and @($rows | Where-Object {
    $_.requests -ne ($_.hits + $_.misses) -or $_.manager_us -ne ($_.cache_lookup_us +
        $_.vfs_open_us + $_.reader_setup_us + $_.decode_us + $_.post_us +
        $_.cache_insert_us + $_.residual_us)
}).Count -eq 0
$longboat = @($rows | Where-Object sample -eq 16)
$phaseValues = [ordered]@{
    cache_lookup_us = $totals.cache_lookup_us
    vfs_open_us = $totals.vfs_open_us
    reader_setup_us = $totals.reader_setup_us
    decode_us = $totals.decode_us
    post_us = $totals.post_us
    cache_insert_us = $totals.cache_insert_us
    residual_us = $totals.residual_us
}
$dominant = @($phaseValues.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 1)[0]
$managerShare = if ($totals.manager_us -gt 0) { 100.0 * [long]$dominant.Value / $totals.manager_us } else { 0.0 }
$timingGate = $baseExitCode -eq 0 -and [bool]$result.passed -and $matches.Count -eq 42 `
    -and $samples.Count -eq 42 -and $accounting -and $longboat.Count -eq 1 `
    -and $longboat[0].requests -eq 43 -and $longboat[0].hits -eq 33 `
    -and $longboat[0].misses -eq 10 -and [int]$result.fatal_lines -eq 0
$fields = [ordered]@{
    work_package = "$RunnerWorkPackage-IMAGE-LOAD-PHASE-TIMING-RPCS3"
    image_load_phase_markers = $matches.Count
    image_requests = $totals.requests
    image_hits = $totals.hits
    image_misses = $totals.misses
    texture_path_us = $totals.path_us
    image_manager_us = $totals.manager_us
    image_cache_lookup_us = $totals.cache_lookup_us
    image_vfs_open_us = $totals.vfs_open_us
    image_reader_setup_us = $totals.reader_setup_us
    image_decode_us = $totals.decode_us
    image_post_process_us = $totals.post_us
    image_cache_insert_us = $totals.cache_insert_us
    image_residual_us = $totals.residual_us
    dominant_manager_phase = [string]$dominant.Key
    dominant_manager_phase_share_percent = [math]::Round($managerShare,2)
    image_accounting_passed = $accounting
    longboat_requests = if ($longboat.Count -eq 1) { $longboat[0].requests } else { $null }
    longboat_hits = if ($longboat.Count -eq 1) { $longboat[0].hits } else { $null }
    longboat_misses = if ($longboat.Count -eq 1) { $longboat[0].misses } else { $null }
    longboat_path_us = if ($longboat.Count -eq 1) { $longboat[0].path_us } else { $null }
    longboat_manager_us = if ($longboat.Count -eq 1) { $longboat[0].manager_us } else { $null }
    longboat_decode_us = if ($longboat.Count -eq 1) { $longboat[0].decode_us } else { $null }
    candidate_set_changed = $false
    visual_policy_changed = $false
    physical_ps3_evidence = $false
    inherited_resource_chain_runner_exit_code = $baseExitCode
    passed = $timingGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1228_IMAGE_LOAD_PHASE samples={0} requests={1} hits={2} misses={3} path_us={4} ' +
    'manager_us={5} dominant={6}:{7}us/{8}% longboat={9}us passed={10}') -f
    $matches.Count,$totals.requests,$totals.hits,$totals.misses,$totals.path_us,$totals.manager_us,
    $fields.dominant_manager_phase,[long]$dominant.Value,$fields.dominant_manager_phase_share_percent,
    $fields.longboat_manager_us,$timingGate)
if (-not $timingGate) { exit 1 }
