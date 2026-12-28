[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [Parameter(Mandatory = $true)]
    [ValidateSet('Tes3mp', 'SinglePlayer')]
    [string] $ExpectedSessionMode,

    [ValidateRange(60, 1200)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 1200)]
    [int] $PostSessionGraceSeconds = 120,

    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)',
        'Interpreter (dynamic)')]
    [string] $PpuDecoder = '',

    [switch] $UsePpuInterpreter
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-native-world-rpcs3-wp805.ps1'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)

$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds,
    '-ExpectedSessionMode', $ExpectedSessionMode
)
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}
if ($PpuDecoder) {
    $arguments += @('-PpuDecoder', $PpuDecoder)
}

$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-895 base evidence is incomplete: $resultPath"
}

$capturedText = @(
    Get-Content -LiteralPath (Join-Path $EvidenceDirectory 'TTY.log') -Raw
    Get-Content -LiteralPath (Join-Path $EvidenceDirectory 'RPCS3.log') -Raw
) -join "`n"
$expectedValue = if ($ExpectedSessionMode -eq 'SinglePlayer') { 0 } else { 1 }
$expectedTarget = if ($ExpectedSessionMode -eq 'SinglePlayer') {
    'single_player'
} else { 'tes3mp' }
$expectedSentinel = if ($ExpectedSessionMode -eq 'SinglePlayer') { 1 } else { 0 }

$legacyAutomationTargetObserved = $capturedText -like (
    '*OPENMW_PS3_PREGAME_AUTOMATION schema=2 target_session={0} sentinel={1}*' `
        -f $expectedTarget, $expectedSentinel)
$explicitAutomationTargetObserved = $capturedText -like (
    ('*OPENMW_PS3_PREGAME_AUTOMATION schema=3 target_session={0} ' +
        'explicit_selector=1 legacy_single_player_sentinel={1}*') `
        -f $expectedTarget, $expectedSentinel)
$automationTargetObserved = $legacyAutomationTargetObserved `
    -or $explicitAutomationTargetObserved
$handoffObserved = $capturedText -like (
    '*OPENMW_PS3_PREGAME handoff profile=0 session={0} saved=1 reference=1*' `
        -f $expectedValue)
$shellObserved = $capturedText -like (
    '*OPENMW_PS3_GAME_SHELL_BEGIN schema=5*session_mode={0} tes3mp_ready=1*' `
        -f $expectedValue)

$tes3mpSelected = $capturedText -like `
    '*OPENMW_PS3_TES3MP_GAME_SHELL_RESULT selected=1*ready=1*active=1*config=ready*connected=1*preinit=1*request=1*response=1*marker=1*status=ready*'
$singlePlayerSkippedNetwork = $capturedText -like `
    '*OPENMW_PS3_TES3MP_GAME_SHELL_RESULT selected=0*ready=1*active=0*config=skipped*connected=0*preinit=0*request=0*response=0*marker=0*status=skipped*' `
    -and $capturedText -notlike `
        '*OPENMW_PS3_TES3MP_GAME_SHELL_CONFIG selected=1*' `
    -and $capturedText -notlike '*OPENMW_PS3_TES3MP_GAME_SHELL_PACKET*'
$sessionLayerObserved = if ($ExpectedSessionMode -eq 'SinglePlayer') {
    $singlePlayerSkippedNetwork -and -not $tes3mpSelected
} else { $tes3mpSelected }

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$basePassed = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and [bool]$result.wp805_gate_passed
$worldGatePassed = [bool]$result.owned_goty_all_masters_loaded `
    -and [bool]$result.synthetic_smoke_content_absent `
    -and [bool]$result.native_world_readback_passed `
    -and [bool]$result.native_world_presented `
    -and [bool]$result.cell_activation_observed
$gatePassed = $basePassed -and $worldGatePassed `
    -and $automationTargetObserved -and $handoffObserved `
    -and $shellObserved -and $sessionLayerObserved

$result.work_package = 'WP-895'
$fields = [ordered]@{
    base_runner_exit_code = $baseExitCode
    wp805_base_gate_passed = $basePassed
    expected_session_mode = $ExpectedSessionMode
    expected_session_value = $expectedValue
    automation_target_observed = $automationTargetObserved
    legacy_automation_target_observed = $legacyAutomationTargetObserved
    explicit_automation_target_observed = $explicitAutomationTargetObserved
    session_handoff_observed = $handoffObserved
    session_shell_observed = $shellObserved
    tes3mp_selected = $tes3mpSelected
    single_player_skipped_network = $singlePlayerSkippedNetwork
    session_layer_observed = $sessionLayerObserved
    owned_goty_visible_world_gate_passed = $worldGatePassed
    wp895_gate_passed = $gatePassed
    wp895_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP895_OWNED_GOTY_SESSION_VISIBLE_WORLD mode={0} base={1} ' +
    'target={2} handoff={3} shell={4} session_layer={5} goty={6} ' +
    'readback={7} presentation={8} gate={9}') -f
    $ExpectedSessionMode,
    [int]$basePassed,
    [int]$automationTargetObserved,
    [int]$handoffObserved,
    [int]$shellObserved,
    [int]$sessionLayerObserved,
    [int][bool]$result.owned_goty_all_masters_loaded,
    [int][bool]$result.native_world_readback_passed,
    [int][bool]$result.native_world_presented,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
