[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1241-node-metadata-phase-timing-rpcs3-v1'),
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
$expectedEboot = 'bc4d85007a01e979c728f247c58b2c3233e92274d0f855b3ab0c8d542e29f202'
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
        '-ExpectedStageWorkPackage', 'WP-1241-NODE-METADATA-PHASE-TIMING-DIAGNOSTIC',
        '-RunnerWorkPackage', 'WP-1241',
        '-ResultWorkPackagePrefix', 'WP-1241')) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1241 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN schema=1 sample=(?<sample>\d+) ' +
    'path_fnv1a64=(?<path>[0-9a-f]{16}) .*? nodes=(?<nodes>\d+) geometries=(?<geometries>\d+) ' +
    'properties=(?<properties>\d+) node_setup_us=(?<create_us>\d+)/(?<metadata_us>\d+)/' +
    '(?<extra_scan_us>\d+)/(?<policy_us>\d+)/(?<updater_us>\d+)/(?<special_us>\d+)/' +
    '(?<child_dispatch_us>\d+)/(?<root_dispatch_us>\d+)/(?<tail_us>\d+) ' +
    'node_setup_counts=(?<plain_groups>\d+)/(?<transforms>\d+)/(?<extra_records>\d+)/' +
    '(?<updaters>\d+)/(?<special_nodes>\d+)/(?<child_dispatches>\d+) ' +
    'node_metadata_us=(?<billboard_us>\d+)/(?<name_us>\d+)/(?<parent_link_us>\d+)/' +
    '(?<root_assign_us>\d+)/(?<record_index_us>\d+) ' +
    'node_metadata_counts=(?<billboards>\d+)/(?<named_nodes>\d+)/(?<parent_links>\d+)/' +
    '(?<root_assigns>\d+)/(?<record_indexes>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$rows = @($matches | ForEach-Object {
    [pscustomobject]@{
        sample = [int]$_.Groups['sample'].Value
        path = $_.Groups['path'].Value
        nodes = [long]$_.Groups['nodes'].Value
        metadata_us = [long]$_.Groups['metadata_us'].Value
        billboard_us = [long]$_.Groups['billboard_us'].Value
        name_us = [long]$_.Groups['name_us'].Value
        parent_link_us = [long]$_.Groups['parent_link_us'].Value
        root_assign_us = [long]$_.Groups['root_assign_us'].Value
        record_index_us = [long]$_.Groups['record_index_us'].Value
        billboards = [long]$_.Groups['billboards'].Value
        named_nodes = [long]$_.Groups['named_nodes'].Value
        parent_links = [long]$_.Groups['parent_links'].Value
        root_assigns = [long]$_.Groups['root_assigns'].Value
        record_indexes = [long]$_.Groups['record_indexes'].Value
    }
})
$samples = @($rows | ForEach-Object sample | Sort-Object -Unique)
$longboat = @($rows | Where-Object path -eq $expectedLongboatHash)
$timeNames = @('metadata_us','billboard_us','name_us','parent_link_us','root_assign_us','record_index_us')
$countNames = @('nodes','billboards','named_nodes','parent_links','root_assigns','record_indexes')
$sums = [ordered]@{}
foreach ($name in $timeNames + $countNames) {
    [long]$sum = 0
    foreach ($row in $rows) { $sum += [long]$row.$name }
    $sums["${name}_sum"] = $sum
}
$accountingGate = $rows.Count -gt 0 -and @($rows | Where-Object {
    $_.named_nodes -ne $_.nodes -or $_.record_indexes -ne $_.nodes -or $_.parent_links + $_.root_assigns -ne $_.nodes -or $_.billboards -gt $_.nodes
}).Count -eq 0
$coverageGate = $matches.Count -eq 42 -and $samples.Count -eq 42 -and $longboat.Count -eq 1 -and $accountingGate
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed -and [int]$result.fatal_lines -eq 0 -and [bool]$result.direct_save_read_observed -and [bool]$result.compact_water_grid_observed -and [bool]$result.stereo_fixed_ui_gate_passed -and [int]$result.total_object_instances_accepted -eq 108 -and [bool]$result.memory_floor_passed
$diagnosticGate = $correctnessGate -and $coverageGate
$fields = [ordered]@{
    work_package = 'WP-1241-NODE-METADATA-PHASE-TIMING-RPCS3'
    node_metadata_markers = $matches.Count
    distinct_node_metadata_samples = $samples.Count
    expected_longboat_path_fnv1a64 = $expectedLongboatHash
    longboat_observed = $longboat.Count -eq 1
    node_metadata_accounting_passed = $accountingGate
    coverage_gate_passed = $coverageGate
    correctness_gate_passed = $correctnessGate
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_node_setup_runner_exit_code = $baseExitCode
    passed = $diagnosticGate
}
foreach ($field in $sums.GetEnumerator()) { $fields[$field.Key] = $field.Value }
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
Write-Output (('WP1241_NODE_METADATA samples={0}/42 nodes={1} counts={2}/{3}/{4}/{5}/{6} ' +
    'metadata_us={7} detail_us={8}/{9}/{10}/{11}/{12} accounting={13} correctness={14} passed={15}') -f
    $matches.Count,$sums.nodes_sum,$sums.billboards_sum,$sums.named_nodes_sum,$sums.parent_links_sum,
    $sums.root_assigns_sum,$sums.record_indexes_sum,$sums.metadata_us_sum,$sums.billboard_us_sum,
    $sums.name_us_sum,$sums.parent_link_us_sum,$sums.root_assign_us_sum,$sums.record_index_us_sum,
    $accountingGate,$correctnessGate,$diagnosticGate)
if (-not $diagnosticGate) { exit 1 }
