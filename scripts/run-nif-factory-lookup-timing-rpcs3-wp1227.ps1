[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1227-nif-factory-lookup-timing-rpcs3-v1'),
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
$baseRunner = Join-Path $PSScriptRoot 'run-distant-resource-chain-rpcs3-wp1225.ps1'
$expectedEboot = 'd9b518fd96c64e483b1a2524bb429950cef74f657e79cea5f43540095df7a0fe'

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
        '-ExpectedStageWorkPackage', 'WP-1227-NIF-FACTORY-LOOKUP-TIMING-DIAGNOSTIC',
        '-RunnerWorkPackage', 'WP-1227',
        '-ResultWorkPackagePrefix', 'WP-1227')) {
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
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1227 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1227_NIF_FACTORY_LOOKUP schema=1 sample=(?<sample>\d+) ' +
    'lookups=(?<lookups>\d+) lookup_us=(?<lookup>\d+) parse_body_us=(?<body>\d+) non_factory_us=(?<nonFactory>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$rows = @($matches | ForEach-Object {
    [pscustomobject]@{
        sample = [int]$_.Groups['sample'].Value
        lookups = [int]$_.Groups['lookups'].Value
        lookup_us = [long]$_.Groups['lookup'].Value
        parse_body_us = [long]$_.Groups['body'].Value
        non_factory_us = [long]$_.Groups['nonFactory'].Value
    }
})
[long]$lookups = 0
[long]$lookupUs = 0
[long]$bodyUs = 0
[long]$nonFactoryUs = 0
foreach ($row in $rows) {
    $lookups += $row.lookups
    $lookupUs += $row.lookup_us
    $bodyUs += $row.parse_body_us
    $nonFactoryUs += $row.non_factory_us
}
$samples = @($rows | ForEach-Object sample | Sort-Object -Unique)
$accounting = $rows.Count -gt 0 -and @($rows | Where-Object {
    $_.parse_body_us -ne ($_.lookup_us + $_.non_factory_us) -or $_.lookups -le 0
}).Count -eq 0
$longboat = @($rows | Where-Object sample -eq 16)
$share = if ($bodyUs -gt 0) { 100.0 * $lookupUs / $bodyUs } else { 0.0 }
$timingGate = $baseExitCode -eq 0 -and [bool]$result.passed -and $matches.Count -eq 42 `
    -and $samples.Count -eq 42 -and $accounting -and $longboat.Count -eq 1 `
    -and $longboat[0].lookups -eq 236 -and [int]$result.fatal_lines -eq 0
$fields = [ordered]@{
    work_package = 'WP-1227-NIF-FACTORY-LOOKUP-TIMING-RPCS3'
    nif_factory_lookup_markers = $matches.Count
    nif_factory_lookups = $lookups
    nif_factory_lookup_us = $lookupUs
    nif_parse_body_us = $bodyUs
    nif_non_factory_us = $nonFactoryUs
    nif_factory_lookup_share_percent = [math]::Round($share,2)
    factory_accounting_passed = $accounting
    longboat_factory_lookups = if ($longboat.Count -eq 1) { $longboat[0].lookups } else { $null }
    longboat_factory_lookup_us = if ($longboat.Count -eq 1) { $longboat[0].lookup_us } else { $null }
    longboat_parse_body_us = if ($longboat.Count -eq 1) { $longboat[0].parse_body_us } else { $null }
    candidate_set_changed = $false
    physical_ps3_evidence = $false
    inherited_resource_chain_runner_exit_code = $baseExitCode
    passed = $timingGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1227_NIF_FACTORY_LOOKUP samples={0} lookups={1} lookup_us={2} ' +
    'parse_body_us={3} share={4}% longboat={5}us/{6} passed={7}') -f
    $matches.Count,$lookups,$lookupUs,$bodyUs,$fields.nif_factory_lookup_share_percent,
    $fields.longboat_factory_lookup_us,$fields.longboat_parse_body_us,$timingGate)
if (-not $timingGate) { exit 1 }
