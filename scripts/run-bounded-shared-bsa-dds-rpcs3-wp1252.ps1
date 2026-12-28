[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1252-bounded-shared-bsa-dds-rpcs3-v1'),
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
$expectedEboot = '9ec5cb90191a0958a49db118982acbbd6bbd12a55af9da2070f34dbd82cc44f7'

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
        '-ExpectedStageWorkPackage', 'WP-1252-BOUNDED-SHARED-BSA-DDS-CANDIDATE',
        '-RunnerWorkPackage', 'WP-1252',
        '-ResultWorkPackagePrefix', 'WP-1252')) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1252 evidence missing: $required" }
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
$residualUs = $sums.vfs_us_sum - $sums.open_us_sum - $sums.seek_us_sum
$vfsAccountingGate = $rows.Count -eq 42 -and $residualUs -ge 0 -and @($rows | Where-Object {
    $_.open_us + $_.seek_us -gt $_.vfs_us -or $_.open_count -gt 1 -or $_.seek_count -ne 1
}).Count -eq 0

$candidatePattern = 'OPENMW_PS3_WP1252_SHARED_BSA_DDS schema=1 ' +
    'hits=(?<hits>\d+) bytes=(?<bytes>\d+) archive_opens=(?<archive_opens>\d+) ' +
    'read_calls=(?<read_calls>\d+) limit=(?<limit>\d+)'
$candidateMatches = [regex]::Matches($tty,$candidatePattern)
$candidate = if ($candidateMatches.Count -eq 1) { $candidateMatches[0] } else { $null }
$candidateHits = if ($null -ne $candidate) { [long]$candidate.Groups['hits'].Value } else { 0 }
$candidateBytes = if ($null -ne $candidate) { [long]$candidate.Groups['bytes'].Value } else { 0 }
$candidateOpens = if ($null -ne $candidate) { [long]$candidate.Groups['archive_opens'].Value } else { 0 }
$candidateReads = if ($null -ne $candidate) { [long]$candidate.Groups['read_calls'].Value } else { 0 }
$candidateLimit = if ($null -ne $candidate) { [long]$candidate.Groups['limit'].Value } else { 0 }
$routeGate = $candidateMatches.Count -eq 1 -and $candidateHits -eq 42 `
    -and $candidateBytes -gt 0 -and $candidateBytes -le ($candidateHits * $candidateLimit) `
    -and $candidateOpens -eq 1 `
    -and $candidateReads -eq 42 -and $candidateLimit -eq 524288 `
    -and $sums.open_count_sum -eq 0 -and $sums.seek_count_sum -eq 42
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed -and [int]$result.fatal_lines -eq 0 `
    -and [bool]$result.direct_save_read_observed -and [bool]$result.compact_water_grid_observed `
    -and [bool]$result.stereo_fixed_ui_gate_passed -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [bool]$result.memory_floor_passed
$candidateGate = $correctnessGate -and $vfsAccountingGate -and $routeGate
$fields = [ordered]@{
    work_package = 'WP-1252-BOUNDED-SHARED-BSA-DDS-RPCS3'
    vfs_open_breakdown_markers = $vfsMatches.Count
    vfs_open_residual_us_sum = $residualUs
    vfs_open_accounting_passed = $vfsAccountingGate
    shared_bsa_dds_markers = $candidateMatches.Count
    shared_bsa_dds_hits = $candidateHits
    shared_bsa_dds_bytes = $candidateBytes
    shared_bsa_dds_archive_opens = $candidateOpens
    shared_bsa_dds_read_calls = $candidateReads
    shared_bsa_dds_limit_bytes = $candidateLimit
    repeated_archive_open_elimination_passed = $routeGate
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
Write-Output (('WP1252_SHARED_BSA_DDS samples={0}/42 calls={1}/{2} route={3} ' +
    'bytes={4} vfs_us={5} open_us={6} seek_us={7} residual_us={8} correctness={9} passed={10}') -f
    $vfsMatches.Count,$sums.open_count_sum,$sums.seek_count_sum,$routeGate,
    $candidateBytes,$sums.vfs_us_sum,$sums.open_us_sum,$sums.seek_us_sum,
    $residualUs,$correctnessGate,$candidateGate)
if (-not $candidateGate) { exit 1 }
