[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1240-node-setup-phase-timing-rpcs3-v1'),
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
$expectedEboot = 'da35a68fd90709b7a1cc501d93813b2a48110652de50842c9f3e9016e270a441'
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
        '-ExpectedStageWorkPackage', 'WP-1240-NODE-SETUP-PHASE-TIMING-DIAGNOSTIC',
        '-RunnerWorkPackage', 'WP-1240',
        '-ResultWorkPackagePrefix', 'WP-1240')) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1240 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN schema=1 sample=(?<sample>\d+) ' +
    'path_fnv1a64=(?<path>[0-9a-f]{16}) .*? nodes=(?<nodes>\d+) geometries=(?<geometries>\d+) ' +
    'properties=(?<properties>\d+) node_setup_us=(?<create_us>\d+)/(?<metadata_us>\d+)/' +
    '(?<extra_scan_us>\d+)/(?<policy_us>\d+)/(?<updater_us>\d+)/(?<special_us>\d+)/' +
    '(?<child_dispatch_us>\d+)/(?<root_dispatch_us>\d+)/(?<tail_us>\d+) ' +
    'node_setup_counts=(?<plain_groups>\d+)/(?<transforms>\d+)/(?<extra_records>\d+)/' +
    '(?<updaters>\d+)/(?<special_nodes>\d+)/(?<child_dispatches>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$rows = @($matches | ForEach-Object {
    [pscustomobject]@{
        sample = [int]$_.Groups['sample'].Value
        path = $_.Groups['path'].Value
        nodes = [long]$_.Groups['nodes'].Value
        geometries = [long]$_.Groups['geometries'].Value
        properties = [long]$_.Groups['properties'].Value
        create_us = [long]$_.Groups['create_us'].Value
        metadata_us = [long]$_.Groups['metadata_us'].Value
        extra_scan_us = [long]$_.Groups['extra_scan_us'].Value
        policy_us = [long]$_.Groups['policy_us'].Value
        updater_us = [long]$_.Groups['updater_us'].Value
        special_us = [long]$_.Groups['special_us'].Value
        child_dispatch_us = [long]$_.Groups['child_dispatch_us'].Value
        root_dispatch_us = [long]$_.Groups['root_dispatch_us'].Value
        tail_us = [long]$_.Groups['tail_us'].Value
        plain_groups = [long]$_.Groups['plain_groups'].Value
        transforms = [long]$_.Groups['transforms'].Value
        extra_records = [long]$_.Groups['extra_records'].Value
        updaters = [long]$_.Groups['updaters'].Value
        special_nodes = [long]$_.Groups['special_nodes'].Value
        child_dispatches = [long]$_.Groups['child_dispatches'].Value
    }
})
$samples = @($rows | ForEach-Object sample | Sort-Object -Unique)
$longboat = @($rows | Where-Object path -eq $expectedLongboatHash)
$timeNames = @('create_us','metadata_us','extra_scan_us','policy_us','updater_us','special_us','child_dispatch_us','root_dispatch_us','tail_us')
$countNames = @('nodes','geometries','properties','plain_groups','transforms','extra_records','updaters','special_nodes','child_dispatches')
$sums = [ordered]@{}
foreach ($name in $timeNames + $countNames) {
    [long]$sum = 0
    foreach ($row in $rows) { $sum += [long]$row.$name }
    $sums["${name}_sum"] = $sum
}
$accountingGate = $rows.Count -gt 0 -and @($rows | Where-Object {
    $_.plain_groups + $_.transforms -ne $_.nodes -or $_.updaters -ne $_.nodes -or $_.special_nodes -gt $_.nodes -or $_.child_dispatches -ge $_.nodes
}).Count -eq 0
$coverageGate = $matches.Count -eq 42 -and $samples.Count -eq 42 -and $longboat.Count -eq 1 -and $accountingGate
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed -and [int]$result.fatal_lines -eq 0 -and [bool]$result.direct_save_read_observed -and [bool]$result.compact_water_grid_observed -and [bool]$result.stereo_fixed_ui_gate_passed -and [int]$result.total_object_instances_accepted -eq 108 -and [bool]$result.memory_floor_passed
$diagnosticGate = $correctnessGate -and $coverageGate
$fields = [ordered]@{
    work_package = 'WP-1240-NODE-SETUP-PHASE-TIMING-RPCS3'
    node_setup_markers = $matches.Count
    distinct_node_setup_samples = $samples.Count
    expected_longboat_path_fnv1a64 = $expectedLongboatHash
    longboat_observed = $longboat.Count -eq 1
    node_setup_accounting_passed = $accountingGate
    coverage_gate_passed = $coverageGate
    correctness_gate_passed = $correctnessGate
    candidate_set_changed = $false
    visual_policy_changed = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
    inherited_image_phase_runner_exit_code = $baseExitCode
    passed = $diagnosticGate
}
foreach ($field in $sums.GetEnumerator()) { $fields[$field.Key] = $field.Value }
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
Write-Output (('WP1240_NODE_SETUP samples={0}/42 nodes={1} shapes={2}/{3} extras={4} updaters={5} ' +
    'specials={6} children={7} us={8}/{9}/{10}/{11}/{12}/{13}/{14}/{15}/{16} ' +
    'accounting={17} correctness={18} passed={19}') -f
    $matches.Count,$sums.nodes_sum,$sums.plain_groups_sum,$sums.transforms_sum,$sums.extra_records_sum,
    $sums.updaters_sum,$sums.special_nodes_sum,$sums.child_dispatches_sum,$sums.create_us_sum,
    $sums.metadata_us_sum,$sums.extra_scan_us_sum,$sums.policy_us_sum,$sums.updater_us_sum,
    $sums.special_us_sum,$sums.child_dispatch_us_sum,$sums.root_dispatch_us_sum,$sums.tail_us_sum,
    $accountingGate,$correctnessGate,$diagnosticGate)
if (-not $diagnosticGate) { exit 1 }
