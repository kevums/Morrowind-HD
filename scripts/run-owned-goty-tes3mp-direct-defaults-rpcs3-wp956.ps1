[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(60, 900)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 300)]
    [int] $PostSessionGraceSeconds = 120,

    [switch] $UsePpuInterpreter
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-native-world-rpcs3-wp805.ps1'
$expectedEbootSha256 = `
    'a7fde53baa96a1df9520578d95184270039ce3264930b7618b1af8eaf0a890f2'
$traceNames = @(
    'openmw_ps3_wp954_defaults_settings_trace.txt',
    'openmw_ps3_wp954_parse_options_trace.txt',
    'openmw_ps3_wp954_exception.txt',
    'openmw-wp954.log'
)

$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$rpcs3Root = Split-Path -Parent $Rpcs3Exe
if ((Get-FileHash -LiteralPath $Eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -ne $expectedEbootSha256) {
    throw 'WP-956 requires the exact WP-954 EBOOT'
}
foreach ($name in $traceNames) {
    Remove-Item -LiteralPath (Join-Path $rpcs3Root "dev_hdd0\tmp\$name") `
        -Force -ErrorAction SilentlyContinue
}

$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-ExpectedSessionMode', 'Tes3mp',
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}

$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-956 base evidence is incomplete: $resultPath"
}
foreach ($name in $traceNames) {
    $source = Join-Path $rpcs3Root "dev_hdd0\tmp\$name"
    if (Test-Path -LiteralPath $source -PathType Leaf) {
        Copy-Item -LiteralPath $source `
            -Destination (Join-Path $EvidenceDirectory $name) -Force
    }
}

$capturedText = @(
    Get-Content -LiteralPath (Join-Path $EvidenceDirectory 'TTY.log') -Raw
    Get-Content -LiteralPath (Join-Path $EvidenceDirectory 'RPCS3.log') -Raw
) -join "`n"
$automationTargetObserved = $capturedText -like `
    '*OPENMW_PS3_PREGAME_AUTOMATION schema=3 target_session=tes3mp explicit_selector=1 legacy_single_player_sentinel=0*'
$handoffObserved = $capturedText -like `
    '*OPENMW_PS3_PREGAME handoff profile=0 session=1 saved=1 reference=1*'
$shellObserved = $capturedText -like `
    '*OPENMW_PS3_GAME_SHELL_BEGIN schema=5*session_mode=1 tes3mp_ready=1*'
$tes3mpConfigObserved = $capturedText -like `
    '*OPENMW_PS3_TES3MP_GAME_SHELL_CONFIG selected=1*status=ready*'
$tes3mpResultObserved = $capturedText -like `
    '*OPENMW_PS3_TES3MP_GAME_SHELL_RESULT selected=1*ready=1*active=1*config=ready*connected=1*preinit=1*request=1*response=1*marker=1*status=ready*'

$defaultsPath = Join-Path $EvidenceDirectory `
    'openmw_ps3_wp954_defaults_settings_trace.txt'
$defaultsText = if (Test-Path -LiteralPath $defaultsPath -PathType Leaf) {
    Get-Content -LiteralPath $defaultsPath -Raw
} else { '' }
$defaultsStages = @([regex]::Matches($defaultsText,
    '(?m)^OPENMW_PS3_DEFAULTS_SETTINGS schema=1 variant=(\d+) sequence=(\d+) value=(\d+)\r?$'))
$defaultsVariants = @($defaultsStages | ForEach-Object { [int]$_.Groups[1].Value })
$defaultsSequences = @($defaultsStages | ForEach-Object { [int]$_.Groups[2].Value })
$defaultsValues = @($defaultsStages | ForEach-Object { [int64]$_.Groups[3].Value })
$defaultsComplete = $defaultsStages.Count -eq 11 -and `
    ($defaultsSequences -join ',') -eq ((1..11) -join ',') -and `
    @($defaultsVariants | Where-Object { $_ -ne 954 }).Count -eq 0 -and `
    $defaultsValues[3] -eq 1 -and $defaultsValues[4] -eq 61004 -and `
    $defaultsValues[10] -eq 483

$parsePath = Join-Path $EvidenceDirectory `
    'openmw_ps3_wp954_parse_options_trace.txt'
$parseText = if (Test-Path -LiteralPath $parsePath -PathType Leaf) {
    Get-Content -LiteralPath $parsePath -Raw
} else { '' }
$parseStages = @([regex]::Matches($parseText,
    '(?m)^OPENMW_PS3_PARSE_OPTIONS schema=1 variant=(\d+) sequence=(\d+) value=(\d+)\r?$'))
$parseVariants = @($parseStages | ForEach-Object { [int]$_.Groups[1].Value })
$parseSequences = @($parseStages | ForEach-Object { [int]$_.Groups[2].Value })
$parseComplete = $parseStages.Count -eq 30 -and `
    ($parseSequences -join ',') -eq ((1..30) -join ',') -and `
    @($parseVariants | Where-Object { $_ -ne 954 }).Count -eq 0
$exceptionObserved = Test-Path -LiteralPath (
    Join-Path $EvidenceDirectory 'openmw_ps3_wp954_exception.txt') -PathType Leaf
$runtimeLogCaptured = Test-Path -LiteralPath (
    Join-Path $EvidenceDirectory 'openmw-wp954.log') -PathType Leaf

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$basePassed = $baseExitCode -eq 0 -and [bool]$result.wp805_gate_passed
$worldGatePassed = [bool]$result.owned_goty_all_masters_loaded -and `
    [bool]$result.native_world_readback_passed -and `
    [bool]$result.native_world_presented -and `
    [bool]$result.cell_activation_observed
$sessionGatePassed = [bool]$result.session_ready -and `
    $automationTargetObserved -and $handoffObserved -and $shellObserved -and `
    $tes3mpConfigObserved -and $tes3mpResultObserved
$gatePassed = $basePassed -and $worldGatePassed -and $sessionGatePassed -and `
    $defaultsComplete -and $parseComplete -and -not $exceptionObserved -and `
    $runtimeLogCaptured

$result.work_package = 'WP-956'
$fields = [ordered]@{
    wp805_runner_exit_code = $baseExitCode
    wp805_base_gate_passed = $basePassed
    exact_wp954_eboot_matched = $true
    explicit_tes3mp_selector_observed = $automationTargetObserved
    tes3mp_handoff_observed = $handoffObserved
    tes3mp_shell_observed = $shellObserved
    tes3mp_config_observed = $tes3mpConfigObserved
    tes3mp_result_observed = $tes3mpResultObserved
    tes3mp_session_gate_passed = $sessionGatePassed
    defaults_settings_trace_records = $defaultsStages.Count
    defaults_settings_completed = $defaultsComplete
    parse_options_trace_records = $parseStages.Count
    parse_options_completed = $parseComplete
    fatal_exception_trace_observed = $exceptionObserved
    runtime_log_captured = $runtimeLogCaptured
    owned_goty_visible_world_gate_passed = $worldGatePassed
    rpcs3_is_physical_ps3_evidence = $false
    wp956_gate_passed = $gatePassed
    wp956_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $gatePassed
$result | ConvertTo-Json -Depth 4 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP956_TES3MP_DIRECT_DEFAULTS base={0} selector={1} ' +
    'session={2} defaults={3} parse={4} world={5} readback={6} gate={7}') -f
    [int]$basePassed,
    [int]$automationTargetObserved,
    [int]$sessionGatePassed,
    [int]$defaultsComplete,
    [int]$parseComplete,
    [int]$worldGatePassed,
    [int][bool]$result.native_world_readback_passed,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
