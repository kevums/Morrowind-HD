[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1249-texture-pipeline-timing-rpcs3-v1'),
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
$expectedEboot = 'd5bf5cbab362c86d2a812fc4f03b73b5d9d7915594c756b8b207a131f997d837'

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
        '-ExpectedStageWorkPackage', 'WP-1249-TEXTURE-PIPELINE-TIMING-DIAGNOSTIC',
        '-RunnerWorkPackage', 'WP-1249',
        '-ResultWorkPackagePrefix', 'WP-1249')) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1249 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1249_TEXTURE_PIPELINE schema=1 ' +
    'phase_us=(?<property_us>\d+)/(?<loop_us>\d+)/(?<attach_us>\d+)/(?<object_us>\d+)/' +
    '(?<bind_us>\d+)/(?<lookup_us>\d+)/(?<semantic_bind_us>\d+)/(?<bookkeeping_us>\d+)/' +
    '(?<clear_us>\d+)/(?<controllers_us>\d+) ' +
    'counts=(?<property_count>\d+)/(?<iteration_count>\d+)/(?<active_count>\d+)/' +
    '(?<attach_count>\d+)/(?<lookup_count>\d+)/(?<empty_count>\d+)/(?<unhandled_count>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$rows = @($matches | ForEach-Object {
    [pscustomobject]@{
        property_us = [long]$_.Groups['property_us'].Value
        loop_us = [long]$_.Groups['loop_us'].Value
        attach_us = [long]$_.Groups['attach_us'].Value
        object_us = [long]$_.Groups['object_us'].Value
        bind_us = [long]$_.Groups['bind_us'].Value
        lookup_us = [long]$_.Groups['lookup_us'].Value
        semantic_bind_us = [long]$_.Groups['semantic_bind_us'].Value
        bookkeeping_us = [long]$_.Groups['bookkeeping_us'].Value
        clear_us = [long]$_.Groups['clear_us'].Value
        controllers_us = [long]$_.Groups['controllers_us'].Value
        property_count = [long]$_.Groups['property_count'].Value
        iteration_count = [long]$_.Groups['iteration_count'].Value
        active_count = [long]$_.Groups['active_count'].Value
        attach_count = [long]$_.Groups['attach_count'].Value
        lookup_count = [long]$_.Groups['lookup_count'].Value
        empty_count = [long]$_.Groups['empty_count'].Value
        unhandled_count = [long]$_.Groups['unhandled_count'].Value
    }
})
$names = @('property_us','loop_us','attach_us','object_us','bind_us','lookup_us','semantic_bind_us',
    'bookkeeping_us','clear_us','controllers_us','property_count','iteration_count','active_count',
    'attach_count','lookup_count','empty_count','unhandled_count')
$sums = [ordered]@{}
foreach ($name in $names) {
    [long]$sum = 0
    foreach ($row in $rows) { $sum += [long]$row.$name }
    $sums["${name}_sum"] = $sum
}
$accountingGate = $rows.Count -gt 0 -and @($rows | Where-Object {
    $_.clear_us + $_.loop_us + $_.controllers_us -gt $_.property_us -or
    $_.object_us + $_.bind_us + $_.lookup_us + $_.semantic_bind_us + $_.bookkeeping_us -gt $_.attach_us -or
    $_.lookup_count -ne $_.attach_count -or $_.active_count -ne $_.attach_count -or
    $_.empty_count -ne 0 -or $_.unhandled_count -ne 0
}).Count -eq 0
$coverageGate = $matches.Count -eq 42 -and $accountingGate `
    -and $sums.property_count_sum -eq 184 -and $sums.attach_count_sum -eq 184 `
    -and $sums.lookup_count_sum -eq 184 -and $sums.active_count_sum -eq 184
$correctnessGate = $baseExitCode -eq 0 -and [bool]$result.passed -and [int]$result.fatal_lines -eq 0 `
    -and [bool]$result.direct_save_read_observed -and [bool]$result.compact_water_grid_observed `
    -and [bool]$result.stereo_fixed_ui_gate_passed -and [int]$result.total_object_instances_accepted -eq 108 `
    -and [bool]$result.memory_floor_passed
$diagnosticGate = $correctnessGate -and $coverageGate
$fields = [ordered]@{
    work_package = 'WP-1249-TEXTURE-PIPELINE-TIMING-RPCS3'
    texture_pipeline_markers = $matches.Count
    texture_pipeline_accounting_passed = $accountingGate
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
Write-Output (('WP1249_TEXTURE_PIPELINE samples={0}/42 properties={1} iterations={2} active={3} ' +
    'attaches={4}/{5} phase_us={6}/{7}/{8}/{9}/{10}/{11}/{12}/{13}/{14}/{15} ' +
    'accounting={16} correctness={17} passed={18}') -f
    $matches.Count,$sums.property_count_sum,$sums.iteration_count_sum,$sums.active_count_sum,
    $sums.attach_count_sum,$sums.lookup_count_sum,$sums.property_us_sum,$sums.loop_us_sum,
    $sums.attach_us_sum,$sums.object_us_sum,$sums.bind_us_sum,$sums.lookup_us_sum,
    $sums.semantic_bind_us_sum,$sums.bookkeeping_us_sum,$sums.clear_us_sum,
    $sums.controllers_us_sum,$accountingGate,$correctnessGate,$diagnosticGate)
if (-not $diagnosticGate) { exit 1 }
