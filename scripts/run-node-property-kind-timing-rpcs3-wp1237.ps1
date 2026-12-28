[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1237-node-property-kind-timing-rpcs3-v2'),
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
$expectedEboot = '74e486dc4e8471a19d809fe9eaeea70ca6ffadf95abca8ff647b6d7c3bec0e74'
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
        '-ExpectedStageWorkPackage', 'WP-1237-NODE-PROPERTY-KIND-TIMING-DIAGNOSTIC',
        '-RunnerWorkPackage', 'WP-1237',
        '-ResultWorkPackagePrefix', 'WP-1237')) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1237 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN schema=1 sample=(?<sample>\d+) ' +
    'path_fnv1a64=(?<path>[0-9a-f]{16}) .*? properties=(?<properties>\d+) ' +
    'property_kind_us=(?<texturing_us>\d+)/(?<noop_us>\d+)/(?<depth_us>\d+)/(?<stencil_us>\d+)/' +
    '(?<wireframe_us>\d+)/(?<fog_us>\d+)/(?<bethesda_us>\d+)/(?<other_us>\d+) ' +
    'property_kind_counts=(?<texturing_count>\d+)/(?<noop_count>\d+)/(?<depth_count>\d+)/' +
    '(?<stencil_count>\d+)/(?<wireframe_count>\d+)/(?<fog_count>\d+)/(?<bethesda_count>\d+)/(?<other_count>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$rows = @($matches | ForEach-Object {
    [pscustomobject]@{
        sample = [int]$_.Groups['sample'].Value
        path = $_.Groups['path'].Value
        properties = [long]$_.Groups['properties'].Value
        texturing_us = [long]$_.Groups['texturing_us'].Value
        noop_us = [long]$_.Groups['noop_us'].Value
        depth_us = [long]$_.Groups['depth_us'].Value
        stencil_us = [long]$_.Groups['stencil_us'].Value
        wireframe_us = [long]$_.Groups['wireframe_us'].Value
        fog_us = [long]$_.Groups['fog_us'].Value
        bethesda_us = [long]$_.Groups['bethesda_us'].Value
        other_us = [long]$_.Groups['other_us'].Value
        texturing_count = [long]$_.Groups['texturing_count'].Value
        noop_count = [long]$_.Groups['noop_count'].Value
        depth_count = [long]$_.Groups['depth_count'].Value
        stencil_count = [long]$_.Groups['stencil_count'].Value
        wireframe_count = [long]$_.Groups['wireframe_count'].Value
        fog_count = [long]$_.Groups['fog_count'].Value
        bethesda_count = [long]$_.Groups['bethesda_count'].Value
        other_count = [long]$_.Groups['other_count'].Value
    }
})
$samples = @($rows | ForEach-Object sample | Sort-Object -Unique)
$longboat = @($rows | Where-Object path -eq $expectedLongboatHash)
$timeNames = @('texturing_us','noop_us','depth_us','stencil_us','wireframe_us','fog_us','bethesda_us','other_us')
$countNames = @('texturing_count','noop_count','depth_count','stencil_count','wireframe_count','fog_count','bethesda_count','other_count')
$sums = [ordered]@{}
foreach ($name in @('properties') + $timeNames + $countNames) {
    [long]$sum = 0
    foreach ($row in $rows) { $sum += [long]$row.$name }
    $sums["${name}_sum"] = $sum
}
$accountingGate = $rows.Count -gt 0 -and @($rows | Where-Object {
    [long]$categoryCount = $_.texturing_count + $_.noop_count + $_.depth_count + $_.stencil_count `
        + $_.wireframe_count + $_.fog_count + $_.bethesda_count + $_.other_count
    $categoryCount -ne $_.properties
}).Count -eq 0
$coverageGate = $matches.Count -eq 42 -and $samples.Count -eq 42 -and $longboat.Count -eq 1 `
    -and $accountingGate -and $sums.properties_sum -eq 438
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed -and [int]$result.fatal_lines -eq 0 `
    -and [bool]$result.direct_save_read_observed -and [bool]$result.compact_water_grid_observed `
    -and [bool]$result.stereo_fixed_ui_gate_passed -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [bool]$result.memory_floor_passed
$diagnosticGate = $correctnessGate -and $coverageGate
$fields = [ordered]@{
    work_package = 'WP-1237-NODE-PROPERTY-KIND-TIMING-RPCS3'
    property_kind_markers = $matches.Count
    distinct_property_kind_samples = $samples.Count
    expected_longboat_path_fnv1a64 = $expectedLongboatHash
    longboat_observed = $longboat.Count -eq 1
    property_kind_accounting_passed = $accountingGate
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
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1237_PROPERTY_KIND samples={0}/42 properties={1} counts={2}/{3}/{4}/{5}/{6}/{7}/{8}/{9} ' +
    'us={10}/{11}/{12}/{13}/{14}/{15}/{16}/{17} accounting={18} correctness={19} passed={20}') -f
    $matches.Count,$sums.properties_sum,$sums.texturing_count_sum,$sums.noop_count_sum,$sums.depth_count_sum,
    $sums.stencil_count_sum,$sums.wireframe_count_sum,$sums.fog_count_sum,$sums.bethesda_count_sum,$sums.other_count_sum,
    $sums.texturing_us_sum,$sums.noop_us_sum,$sums.depth_us_sum,$sums.stencil_us_sum,$sums.wireframe_us_sum,
    $sums.fog_us_sum,$sums.bethesda_us_sum,$sums.other_us_sum,$accountingGate,$correctnessGate,$diagnosticGate)
if (-not $diagnosticGate) { exit 1 }
