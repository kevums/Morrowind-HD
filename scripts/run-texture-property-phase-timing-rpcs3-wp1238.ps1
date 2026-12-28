[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1238-texture-property-phase-timing-rpcs3-v1'),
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
$expectedEboot = '67cfb7ea6bc9e1cbc1f2d45d81844940db19c8d13ae0d340fba4367feb11ba72'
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
        '-ExpectedStageWorkPackage', 'WP-1238-TEXTURE-PROPERTY-PHASE-TIMING-DIAGNOSTIC',
        '-RunnerWorkPackage', 'WP-1238',
        '-ResultWorkPackagePrefix', 'WP-1238')) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1238 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$kindPattern = 'OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN schema=1 sample=(?<sample>\d+) ' +
    'path_fnv1a64=(?<path>[0-9a-f]{16}) .*? properties=(?<properties>\d+) ' +
    'property_kind_us=(?<texturing_us>\d+)/(?<noop_us>\d+)/(?<depth_us>\d+)/\d+/\d+/\d+/\d+/\d+ ' +
    'property_kind_counts=(?<texturing_count>\d+)/(?<noop_count>\d+)/(?<depth_count>\d+)/\d+/\d+/\d+/\d+/\d+'
$phasePattern = 'OPENMW_PS3_WP1238_TEXTURE_PROPERTY_PHASE schema=1 sample=(?<sample>\d+) ' +
    'setup_us=(?<object_us>\d+)/(?<bind_us>\d+)/(?<type_us>\d+)/(?<type_bind_us>\d+)/' +
    '(?<bookkeeping_us>\d+)/(?<clear_us>\d+)/(?<controllers_us>\d+) ' +
    'counts=(?<attach_count>\d+)/(?<type_count>\d+)/(?<property_count>\d+)'
$kindMatches = [regex]::Matches($tty,$kindPattern)
$phaseMatches = [regex]::Matches($tty,$phasePattern)
$kindRows = @($kindMatches | ForEach-Object {
    [pscustomobject]@{
        sample = [int]$_.Groups['sample'].Value
        path = $_.Groups['path'].Value
        properties = [long]$_.Groups['properties'].Value
        texturing_us = [long]$_.Groups['texturing_us'].Value
        noop_us = [long]$_.Groups['noop_us'].Value
        depth_us = [long]$_.Groups['depth_us'].Value
        texturing_count = [long]$_.Groups['texturing_count'].Value
        noop_count = [long]$_.Groups['noop_count'].Value
        depth_count = [long]$_.Groups['depth_count'].Value
    }
})
$phaseRows = @($phaseMatches | ForEach-Object {
    [pscustomobject]@{
        sample = [int]$_.Groups['sample'].Value
        object_us = [long]$_.Groups['object_us'].Value
        bind_us = [long]$_.Groups['bind_us'].Value
        type_us = [long]$_.Groups['type_us'].Value
        type_bind_us = [long]$_.Groups['type_bind_us'].Value
        bookkeeping_us = [long]$_.Groups['bookkeeping_us'].Value
        clear_us = [long]$_.Groups['clear_us'].Value
        controllers_us = [long]$_.Groups['controllers_us'].Value
        attach_count = [long]$_.Groups['attach_count'].Value
        type_count = [long]$_.Groups['type_count'].Value
        property_count = [long]$_.Groups['property_count'].Value
    }
})
$kindSamples = @($kindRows | ForEach-Object sample | Sort-Object -Unique)
$phaseSamples = @($phaseRows | ForEach-Object sample | Sort-Object -Unique)
$longboat = @($kindRows | Where-Object path -eq $expectedLongboatHash)
$sums = [ordered]@{}
foreach ($name in @('properties','texturing_us','noop_us','depth_us','texturing_count','noop_count','depth_count')) {
    [long]$sum = 0
    foreach ($row in $kindRows) { $sum += [long]$row.$name }
    $sums["${name}_sum"] = $sum
}
foreach ($name in @('object_us','bind_us','type_us','type_bind_us','bookkeeping_us','clear_us','controllers_us',
        'attach_count','type_count','property_count')) {
    [long]$sum = 0
    foreach ($row in $phaseRows) { $sum += [long]$row.$name }
    $sums["${name}_sum"] = $sum
}
$accountingGate = $kindRows.Count -gt 0 -and @($kindRows | Where-Object {
    $_.texturing_count + $_.noop_count + $_.depth_count -ne $_.properties
}).Count -eq 0 -and @($phaseRows | Where-Object { $_.type_count -gt $_.attach_count }).Count -eq 0
$coverageGate = $kindMatches.Count -eq 42 -and $phaseMatches.Count -eq 42 `
    -and $kindSamples.Count -eq 42 -and $phaseSamples.Count -eq 42 -and $longboat.Count -eq 1 `
    -and $accountingGate -and $sums.properties_sum -eq 438 -and $sums.texturing_count_sum -eq 184 `
    -and $sums.property_count_sum -eq 184 -and $sums.attach_count_sum -eq 184 -and $sums.type_count_sum -eq 184
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed -and [int]$result.fatal_lines -eq 0 `
    -and [bool]$result.direct_save_read_observed -and [bool]$result.compact_water_grid_observed `
    -and [bool]$result.stereo_fixed_ui_gate_passed -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [bool]$result.memory_floor_passed
$diagnosticGate = $correctnessGate -and $coverageGate
$fields = [ordered]@{
    work_package = 'WP-1238-TEXTURE-PROPERTY-PHASE-TIMING-RPCS3'
    property_kind_markers = $kindMatches.Count
    texture_phase_markers = $phaseMatches.Count
    expected_longboat_path_fnv1a64 = $expectedLongboatHash
    longboat_observed = $longboat.Count -eq 1
    texture_phase_accounting_passed = $accountingGate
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
Write-Output (('WP1238_TEXTURE_PHASE samples={0}/42 properties={1} attaches={2}/{3} ' +
    'us={4}/{5}/{6}/{7}/{8}/{9}/{10} accounting={11} correctness={12} passed={13}') -f
    $phaseMatches.Count,$sums.property_count_sum,$sums.attach_count_sum,$sums.type_count_sum,
    $sums.object_us_sum,$sums.bind_us_sum,$sums.type_us_sum,$sums.type_bind_us_sum,
    $sums.bookkeeping_us_sum,$sums.clear_us_sum,$sums.controllers_us_sum,
    $accountingGate,$correctnessGate,$diagnosticGate)
if (-not $diagnosticGate) { exit 1 }
