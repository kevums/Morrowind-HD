[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1253-shared-constrained-bsa-dds-rpcs3-v1'),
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
$expectedEboot = 'a8f986eda040dc7e9f06cf7e10f308d19f6b451a61c65056c10e682a2a0fe719'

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
        '-ExpectedStageWorkPackage', 'WP-1253-SHARED-CONSTRAINED-BSA-DDS-CANDIDATE',
        '-RunnerWorkPackage', 'WP-1253',
        '-ResultWorkPackagePrefix', 'WP-1253')) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1253 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$vfsPattern = 'OPENMW_PS3_WP1250_VFS_OPEN_BREAKDOWN schema=1 ' +
    'vfs_us=(?<vfs_us>\d+) file_open_us=(?<open_us>\d+) file_seek_us=(?<seek_us>\d+) ' +
    'counts=(?<open_count>\d+)/(?<seek_count>\d+)'
$vfsMatches = [regex]::Matches($tty,$vfsPattern)
$rows = @($vfsMatches | ForEach-Object {
    [pscustomobject]@{
        vfs_us = [long]$_.Groups['vfs_us'].Value
        open_us = [long]$_.Groups['open_us'].Value
        seek_us = [long]$_.Groups['seek_us'].Value
        open_count = [long]$_.Groups['open_count'].Value
        seek_count = [long]$_.Groups['seek_count'].Value
    }
})
$sums = [ordered]@{}
foreach ($name in @('vfs_us','open_us','seek_us','open_count','seek_count')) {
    [long]$sum = 0
    foreach ($row in $rows) { $sum += [long]$row.$name }
    $sums["${name}_sum"] = $sum
}
$vfsResidualUs = $sums.vfs_us_sum - $sums.open_us_sum - $sums.seek_us_sum
$vfsAccountingGate = $rows.Count -eq 42 -and $vfsResidualUs -ge 0 -and @($rows | Where-Object {
    $_.open_us + $_.seek_us -gt $_.vfs_us -or $_.open_count -ne 0 -or $_.seek_count -ne 0
}).Count -eq 0

$routePattern = 'OPENMW_PS3_WP1253_SHARED_BSA_ROUTE schema=1 ' +
    'hits=(?<hits>\d+) bytes=(?<bytes>\d+) limit=(?<limit>\d+)'
$routeMatches = [regex]::Matches($tty,$routePattern)
$route = if ($routeMatches.Count -eq 1) { $routeMatches[0] } else { $null }
$routeHits = if ($null -ne $route) { [long]$route.Groups['hits'].Value } else { 0 }
$routeBytes = if ($null -ne $route) { [long]$route.Groups['bytes'].Value } else { 0 }
$routeLimit = if ($null -ne $route) { [long]$route.Groups['limit'].Value } else { 0 }

$readerPattern = 'OPENMW_PS3_WP1253_SHARED_READER schema=1 ' +
    'calls=(?<calls>\d+) bytes=(?<bytes>\d+) opens=(?<opens>\d+)'
$readerMatches = [regex]::Matches($tty,$readerPattern)
$reader = if ($readerMatches.Count -eq 1) { $readerMatches[0] } else { $null }
$readerCalls = if ($null -ne $reader) { [long]$reader.Groups['calls'].Value } else { 0 }
$readerBytes = if ($null -ne $reader) { [long]$reader.Groups['bytes'].Value } else { 0 }
$readerOpens = if ($null -ne $reader) { [long]$reader.Groups['opens'].Value } else { 0 }

$routeGate = $routeMatches.Count -eq 1 -and $routeHits -eq 42 `
    -and $routeBytes -gt 0 -and $routeBytes -le ($routeHits * $routeLimit) `
    -and $routeLimit -eq 524288 -and $readerMatches.Count -eq 1 `
    -and $readerCalls -eq 42 -and $readerBytes -gt 0 `
    -and $readerOpens -ge 1 -and $readerOpens -le 3 `
    -and $sums.open_count_sum -eq 0 -and $sums.seek_count_sum -eq 0
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed -and [int]$result.fatal_lines -eq 0 `
    -and [bool]$result.direct_save_read_observed -and [bool]$result.compact_water_grid_observed `
    -and [bool]$result.stereo_fixed_ui_gate_passed -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [bool]$result.memory_floor_passed
$candidateGate = $correctnessGate -and $vfsAccountingGate -and $routeGate
$fields = [ordered]@{
    work_package = 'WP-1253-SHARED-CONSTRAINED-BSA-DDS-RPCS3'
    vfs_open_breakdown_markers = $vfsMatches.Count
    vfs_open_residual_us_sum = $vfsResidualUs
    vfs_open_accounting_passed = $vfsAccountingGate
    shared_bsa_route_markers = $routeMatches.Count
    shared_bsa_route_hits = $routeHits
    shared_bsa_route_bytes = $routeBytes
    shared_bsa_route_limit_bytes = $routeLimit
    shared_reader_markers = $readerMatches.Count
    shared_reader_calls = $readerCalls
    shared_reader_bytes = $readerBytes
    shared_reader_opens = $readerOpens
    lazy_shared_stream_route_passed = $routeGate
    correctness_gate_passed = $correctnessGate
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_image_phase_runner_exit_code = $baseExitCode
    passed = $candidateGate
}
foreach ($field in $sums.GetEnumerator()) { $fields[$field.Key] = $field.Value }
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1253_SHARED_STREAM samples={0}/42 vfs_calls={1}/{2} route={3} ' +
    'reader={4}/{5}/{6} vfs_us={7} correctness={8} passed={9}') -f
    $vfsMatches.Count,$sums.open_count_sum,$sums.seek_count_sum,$routeGate,
    $readerCalls,$readerBytes,$readerOpens,$sums.vfs_us_sum,$correctnessGate,$candidateGate)
if (-not $candidateGate) { exit 1 }
