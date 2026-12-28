[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1254-shared-constrained-bsa-nif-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string] $ExpectedEbootSha256 = 'e61f3e53c9de1e2517e88ab55ae6b53d35eafa0dc27361036a79686197f0e8bd',
    [string] $ExpectedStageWorkPackage = 'WP-1254-SHARED-CONSTRAINED-BSA-NIF-CANDIDATE',
    [string] $RunnerWorkPackage = 'WP-1254',
    [string] $ResultWorkPackagePrefix = 'WP-1254',
    [string] $OutputWorkPackage = 'WP-1254-SHARED-CONSTRAINED-BSA-NIF-RPCS3',
    [switch] $AnalyzeExisting,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-image-load-phase-timing-rpcs3-wp1228.ps1'

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
if ($AnalyzeExisting) {
    foreach ($required in @($resultPath,$ttyPath)) {
        if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1254 evidence missing: $required" }
    }
    $existingResult = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
    $baseExitCode = if ($null -ne $existingResult.inherited_image_phase_runner_exit_code) {
        [int]$existingResult.inherited_image_phase_runner_exit_code
    } else { 0 }
} else {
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
}

foreach ($required in @($resultPath,$ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1254 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)

$vfsPattern = 'OPENMW_PS3_WP1250_VFS_OPEN_BREAKDOWN schema=1 ' +
    'vfs_us=(?<vfs_us>\d+) file_open_us=(?<open_us>\d+) file_seek_us=(?<seek_us>\d+) ' +
    'counts=(?<open_count>\d+)/(?<seek_count>\d+)'
$vfsMatches = [regex]::Matches($tty,$vfsPattern)
$vfsRows = @($vfsMatches | ForEach-Object {
    [pscustomobject]@{
        vfs_us = [long]$_.Groups['vfs_us'].Value
        open_us = [long]$_.Groups['open_us'].Value
        seek_us = [long]$_.Groups['seek_us'].Value
        open_count = [long]$_.Groups['open_count'].Value
        seek_count = [long]$_.Groups['seek_count'].Value
    }
})
$vfsSums = [ordered]@{}
foreach ($name in @('vfs_us','open_us','seek_us','open_count','seek_count')) {
    [long]$sum = 0
    foreach ($row in $vfsRows) { $sum += [long]$row.$name }
    $vfsSums["${name}_sum"] = $sum
}
$vfsResidualUs = $vfsSums.vfs_us_sum - $vfsSums.open_us_sum - $vfsSums.seek_us_sum
$imageVfsGate = $vfsRows.Count -eq 42 -and $vfsResidualUs -ge 0 -and @($vfsRows | Where-Object {
    $_.open_us + $_.seek_us -gt $_.vfs_us -or $_.open_count -ne 0 -or $_.seek_count -ne 0
}).Count -eq 0

$ddsPattern = 'OPENMW_PS3_WP1254_SHARED_BSA_DDS_ROUTE schema=1 ' +
    'hits=(?<hits>\d+) bytes=(?<bytes>\d+) limit=(?<limit>\d+)'
$nifPattern = 'OPENMW_PS3_WP1254_SHARED_BSA_NIF_ROUTE schema=1 ' +
    'hits=(?<hits>\d+) bytes=(?<bytes>\d+) limit=(?<limit>\d+)'
$readerPattern = 'OPENMW_PS3_WP1254_SHARED_READER schema=1 ' +
    'calls=(?<calls>\d+) bytes=(?<bytes>\d+) opens=(?<opens>\d+) seeks=(?<seeks>\d+)'
$ddsMatches = [regex]::Matches($tty,$ddsPattern)
$nifMatches = [regex]::Matches($tty,$nifPattern)
$readerMatches = [regex]::Matches($tty,$readerPattern)
$dds = if ($ddsMatches.Count -eq 1) { $ddsMatches[0] } else { $null }
$nif = if ($nifMatches.Count -eq 1) { $nifMatches[0] } else { $null }
$reader = if ($readerMatches.Count -eq 1) { $readerMatches[0] } else { $null }
$ddsHits = if ($null -ne $dds) { [long]$dds.Groups['hits'].Value } else { 0 }
$ddsBytes = if ($null -ne $dds) { [long]$dds.Groups['bytes'].Value } else { 0 }
$ddsLimit = if ($null -ne $dds) { [long]$dds.Groups['limit'].Value } else { 0 }
$nifHits = if ($null -ne $nif) { [long]$nif.Groups['hits'].Value } else { 0 }
$nifBytes = if ($null -ne $nif) { [long]$nif.Groups['bytes'].Value } else { 0 }
$nifLimit = if ($null -ne $nif) { [long]$nif.Groups['limit'].Value } else { 0 }
$readerCalls = if ($null -ne $reader) { [long]$reader.Groups['calls'].Value } else { 0 }
$readerBytes = if ($null -ne $reader) { [long]$reader.Groups['bytes'].Value } else { 0 }
$readerOpens = if ($null -ne $reader) { [long]$reader.Groups['opens'].Value } else { 0 }
$readerSeeks = if ($null -ne $reader) { [long]$reader.Groups['seeks'].Value } else { 0 }

$prebufferPattern = 'OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN schema=1 sample=\d+ .*?prebuffer_bytes=(?<bytes>\d+)'
$prebufferMatches = [regex]::Matches($tty,$prebufferPattern)
[long]$prebufferBytes = 0
foreach ($match in $prebufferMatches) { $prebufferBytes += [long]$match.Groups['bytes'].Value }
$routeGate = $ddsMatches.Count -eq 1 -and $ddsHits -eq 42 -and $ddsBytes -gt 0 `
    -and $ddsBytes -le ($ddsHits * $ddsLimit) `
    -and $ddsLimit -eq 524288 -and $nifMatches.Count -eq 1 -and $nifHits -eq 42 `
    -and $nifBytes -gt 0 -and $nifBytes -le ($nifHits * $nifLimit) `
    -and $nifLimit -eq 262144 -and $readerMatches.Count -eq 1 `
    -and $readerCalls -eq 84 -and $readerBytes -gt 0 -and $readerBytes -le (84 * 524288) `
    -and $readerOpens -ge 1 -and $readerOpens -le 3 -and $readerSeeks -ge 1 -and $readerSeeks -le 84
$prebufferGate = $prebufferMatches.Count -eq 42 -and $prebufferBytes -eq 736620
$nifVfsGate = [long]$result.vfsOpen_sum -lt 24376
$correctnessGate = $baseExitCode -eq 0 -and [int]$result.fatal_lines -eq 0 `
    -and [bool]$result.direct_save_read_observed -and [bool]$result.compact_water_grid_observed `
    -and [bool]$result.stereo_fixed_ui_gate_passed -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [bool]$result.memory_floor_passed
$candidateGate = $correctnessGate -and $imageVfsGate -and $routeGate -and $prebufferGate -and $nifVfsGate
$fields = [ordered]@{
    work_package = $OutputWorkPackage
    image_vfs_open_breakdown_markers = $vfsMatches.Count
    image_vfs_open_residual_us_sum = $vfsResidualUs
    image_vfs_open_accounting_passed = $imageVfsGate
    shared_dds_route_markers = $ddsMatches.Count
    shared_dds_route_hits = $ddsHits
    shared_dds_route_bytes = $ddsBytes
    shared_dds_route_limit_bytes = $ddsLimit
    shared_nif_route_markers = $nifMatches.Count
    shared_nif_route_hits = $nifHits
    shared_nif_route_bytes = $nifBytes
    shared_nif_route_limit_bytes = $nifLimit
    shared_reader_markers = $readerMatches.Count
    shared_reader_calls = $readerCalls
    shared_reader_bytes = $readerBytes
    shared_reader_opens = $readerOpens
    shared_reader_seeks = $readerSeeks
    nif_prebuffer_markers = $prebufferMatches.Count
    nif_prebuffer_bytes = $prebufferBytes
    lazy_shared_stream_route_passed = $routeGate
    nif_prebuffer_coverage_passed = $prebufferGate
    nif_vfs_improvement_passed = $nifVfsGate
    correctness_gate_passed = $correctnessGate
    nif_parser_changed = $false
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_image_phase_runner_exit_code = $baseExitCode
    passed = $candidateGate
}
foreach ($field in $vfsSums.GetEnumerator()) { $fields["image_$($field.Key)"] = $field.Value }
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1254_SHARED_NIF dds={0}/{1} nif={2}/{3} reader={4}/{5}/{6}/{7} ' +
    'nif_vfs_us={8} prebuffer={9}/{10} correctness={11} passed={12}') -f
    $ddsHits,$ddsBytes,$nifHits,$nifBytes,$readerCalls,$readerBytes,$readerOpens,$readerSeeks,
    $result.vfsOpen_sum,$prebufferMatches.Count,$prebufferBytes,$correctnessGate,$candidateGate)
if (-not $candidateGate) { exit 1 }
