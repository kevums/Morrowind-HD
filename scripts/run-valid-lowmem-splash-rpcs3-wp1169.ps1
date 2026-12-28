[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [Parameter(Mandatory = $true)] [string] $StageRoot,
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 900,
    [ValidateRange(60, 300)] [int] $PostSessionGraceSeconds = 120,
    [switch] $ReuseEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$identityPath = Join-Path $StageRoot 'result.json'
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne 'WP-1169-VALID-LOWMEM-SPLASH' `
        -or [int]$identity.low_memory_splash_count -ne 11 `
        -or [int]$identity.low_memory_splash_bytes_each -ne 47 `
        -or -not [bool]$identity.low_memory_splash_tga2_footer `
        -or -not [bool]$identity.openmw_new_game_automatic `
        -or [bool]$identity.forced_start_cell_present `
        -or [bool]$identity.physical_ps3_evidence) {
    throw 'WP1169 stage identity drifted'
}

$baseExitCode = 0
if (-not $ReuseEvidence) {
    $baseRunner = Join-Path $PSScriptRoot 'run-pregame-gate-rpcs3-wp1159.ps1'
    $arguments = @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $baseRunner,
        '-Rpcs3Exe', $Rpcs3Exe,
        '-StageRoot', $StageRoot,
        '-EvidenceDirectory', $EvidenceDirectory,
        '-TimeoutSeconds', $TimeoutSeconds,
        '-PostSessionGraceSeconds', $PostSessionGraceSeconds,
        '-ExpectedWorkPackage', 'WP-1169-VALID-LOWMEM-SPLASH',
        '-ParseOptionsVariant', 1163,
        '-RunnerWorkPackage', 'WP-1169',
        '-Build', 1163,
        '-EntrySchema', 10,
        '-GateSchema', 3,
        '-EngineSchema', 9,
        '-DurableSchema', 8
    )
    $hostExe = (Get-Process -Id $PID).Path
    & $hostExe @arguments
    $baseExitCode = $LASTEXITCODE
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1169 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = Get-Content -LiteralPath $ttyPath -Raw
$newGame = $tty -like '*Starting a new game*'
$canonicalCell = $tty -like '*Loading cell Imperial Prison Ship*'
$worldActive = $tty -like '*OPENMW_PS3_NATIVE_WORLD_ACTIVE schema=1*'
$splashErrors = @($tty -split "`r?`n" | Where-Object {
    $_ -match 'Error loading splash/'
})
$magentaClearProbe = $tty -like '*OPENMW_PS3_WP1123_CLEAR_BACKGROUND_PROBE*'
$passed = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and $newGame -and $canonicalCell -and $worldActive `
    -and $splashErrors.Count -eq 0 -and -not $magentaClearProbe `
    -and [int]$result.fatal_lines -eq 0 `
    -and [bool]$result.process_alive_after_grace

$fields = [ordered]@{
    work_package = 'WP-1169-VALID-LOWMEM-SPLASH'
    wp1169_base_runner_exit_code = $baseExitCode
    wp1169_new_game_observed = $newGame
    wp1169_canonical_cell_observed = $canonicalCell
    wp1169_native_world_active_observed = $worldActive
    wp1169_splash_decode_error_lines = $splashErrors.Count
    wp1169_magenta_clear_probe_present = $magentaClearProbe
    wp1169_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    passed = $passed
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result | ConvertTo-Json -Depth 10 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP1169_VALID_LOWMEM_SPLASH new_game={0} cell={1} ' +
    'world={2} splash_errors={3} clear_probe={4} alive={5} fatal={6} gate={7}') -f
    [int]$newGame, [int]$canonicalCell, [int]$worldActive,
    $splashErrors.Count, [int]$magentaClearProbe,
    [int][bool]$result.process_alive_after_grace,
    [int]$result.fatal_lines, [int]$passed)
exit $(if ($passed) { 0 } else { 1 })
