[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [Parameter(Mandatory = $true)] [string] $StageRoot,
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 300,
    [ValidateRange(30, 300)] [int] $PostSessionGraceSeconds = 30
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

& (Join-Path $PSScriptRoot 'run-pregame-gate-rpcs3-wp1159.ps1') `
    -Rpcs3Exe $Rpcs3Exe `
    -StageRoot $StageRoot `
    -EvidenceDirectory $EvidenceDirectory `
    -TimeoutSeconds $TimeoutSeconds `
    -PostSessionGraceSeconds $PostSessionGraceSeconds `
    -ExpectedWorkPackage 'WP-1165-SINGLE-CONTENT-CONFIG' `
    -ParseOptionsVariant 1163 `
    -RunnerWorkPackage 'WP-1165' `
    -Build 1163 `
    -EntrySchema 10 `
    -GateSchema 3 `
    -EngineSchema 9 `
    -DurableSchema 8
$baseExitCode = $LASTEXITCODE

$evidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$ttyPath = Join-Path $evidenceDirectory 'TTY.log'
$resultPath = Join-Path $evidenceDirectory 'result.json'
foreach ($required in @($ttyPath, $resultPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1165 evidence is incomplete: $required"
    }
}
$tty = [IO.File]::ReadAllText($ttyPath)
$installationConfigLoaded = $tty.Contains(
    'Loading config file: /dev_hdd0/game/OMWP00010/USRDIR/openmw/openmw.cfg')
$managedUserConfigLoaded = $tty.Contains(
    ('Loading config file: /dev_hdd0/game/OMWP00010/USRDIR/' +
        'config/openmw/openmw.cfg'))
$duplicateContentAbsent = -not $tty.Contains(
    'Content file specified more than once')

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$passed = $baseExitCode -eq 0 `
    -and [bool]$result.passed `
    -and [bool]$result.required_content_loaded `
    -and [bool]$result.engine_loop_observed `
    -and [int]$result.fatal_lines -eq 0 `
    -and $installationConfigLoaded `
    -and $managedUserConfigLoaded `
    -and $duplicateContentAbsent
$fields = [ordered]@{
    wp1165_base_runner_exit_code = $baseExitCode
    wp1165_installation_config_loaded = $installationConfigLoaded
    wp1165_managed_user_config_loaded = $managedUserConfigLoaded
    wp1165_duplicate_content_absent = $duplicateContentAbsent
    wp1165_exact_two_config_layout_passed = (
        $installationConfigLoaded -and $managedUserConfigLoaded)
    wp1165_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    passed = $passed
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText(
    $resultPath,
    ($result | ConvertTo-Json -Depth 10) + "`n",
    [Text.UTF8Encoding]::new($false))
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath (Join-Path $evidenceDirectory 'result.txt') `
    -Encoding utf8

Write-Output (('WP1165_SINGLE_CONTENT configs={0}/{1} duplicate_absent={2} ' +
    'content={3} loop={4} fatal={5} pass={6}') -f
    [int]$installationConfigLoaded, [int]$managedUserConfigLoaded,
    [int]$duplicateContentAbsent, [int][bool]$result.required_content_loaded,
    [int][bool]$result.engine_loop_observed, [int]$result.fatal_lines,
    [int]$passed)
exit $(if ($passed) { 0 } else { 1 })
