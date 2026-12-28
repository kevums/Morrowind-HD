[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(60, 1200)]
    [int] $TimeoutSeconds = 180,

    [ValidateRange(30, 1200)]
    [int] $PostSessionGraceSeconds = 30,

    [ValidatePattern('^[^*?]+$')]
    [string] $RequiredContentFile = 'OpenMWPS3Smoke.omwgame',

    [ValidateSet('Tes3mp', 'SinglePlayer')]
    [string] $ExpectedSessionMode = 'Tes3mp',

    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)',
        'Interpreter (dynamic)')]
    [string] $PpuDecoder = '',

    [switch] $UsePpuInterpreter,

    [switch] $UseVideoRenderer
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$baseRunner = Join-Path $PSScriptRoot 'run-game-shell-rpcs3-wp705.ps1'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestPresentationTrace = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp795_native_world_present_trace.txt'
Remove-Item -LiteralPath $guestPresentationTrace -Force `
    -ErrorAction SilentlyContinue

$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds,
    '-RequiredContentFile', $RequiredContentFile,
    '-ExpectedSessionMode', $ExpectedSessionMode,
    '-WorkPackage', 'WP-795',
    '-RequireRendererHandoff',
    '-RequireEngineLoop',
    '-RequireCellActivation',
    '-RequireNativeWorldActive',
    '-RequireNativeWorldMarkerFile'
)
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}
if ($PpuDecoder) {
    $arguments += @('-PpuDecoder', $PpuDecoder)
}
if ($UseVideoRenderer) {
    $arguments += '-UseVideoRenderer'
}

$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-795 base evidence is incomplete: $resultPath"
}

$capturedPresentationTrace = Join-Path $EvidenceDirectory `
    'guest-native-world-present-trace.txt'
$traceCopied = $false
if (Test-Path -LiteralPath $guestPresentationTrace -PathType Leaf) {
    Copy-Item -LiteralPath $guestPresentationTrace `
        -Destination $capturedPresentationTrace -Force
    $traceCopied = $true
}

$traceText = if ($traceCopied) {
    [string](Get-Content -LiteralPath $capturedPresentationTrace -Raw)
} else { '' }
$tracePattern = [regex]::new(
    'OPENMW_PS3_NATIVE_WORLD_PRESENT_TRACE schema=1 ' +
    'stage=(\d+) status=([a-z_]+) frames=(\d+) presents=(\d+) ' +
    'buffer=(\d+) world_draws=(\d+) draws=(\d+) geometry_uploads=(\d+)')
$traceMatches = @($tracePattern.Matches($traceText))
$stages = @($traceMatches | ForEach-Object {
    [int]$_.Groups[1].Value
})
$statuses = @($traceMatches | ForEach-Object {
    $_.Groups[2].Value
})
$expectedStages = @(1, 2, 3, 4)
$expectedStatuses = @(
    'requested',
    'world_frame_ended',
    'filter_ready',
    'presented'
)
$stageSequenceValid = $stages.Count -eq $expectedStages.Count `
    -and @(Compare-Object $stages $expectedStages -SyncWindow 0).Count -eq 0
$statusSequenceValid = $statuses.Count -eq $expectedStatuses.Count `
    -and @(Compare-Object $statuses $expectedStatuses -SyncWindow 0).Count -eq 0
$finalMatch = if ($traceMatches.Count -eq 4) {
    $traceMatches[3]
} else { $null }
$worldDraws = if ($null -ne $finalMatch) {
    [int]$finalMatch.Groups[6].Value
} else { 0 }
$draws = if ($null -ne $finalMatch) {
    [int]$finalMatch.Groups[7].Value
} else { 0 }
$geometryUploads = if ($null -ne $finalMatch) {
    [int]$finalMatch.Groups[8].Value
} else { 0 }
$presentationObserved = $traceCopied -and $stageSequenceValid `
    -and $statusSequenceValid -and $worldDraws -ge 1 `
    -and $geometryUploads -ge 1

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$basePassed = $baseExitCode -eq 0 -and [bool]$result.passed
$gatePassed = $basePassed -and $presentationObserved
$result.work_package = 'WP-795'
$fields = [ordered]@{
    base_runner_exit_code = $baseExitCode
    base_gate_passed = $basePassed
    native_world_present_trace_required = $true
    native_world_present_trace_observed = $traceCopied
    native_world_present_stage_count = $traceMatches.Count
    native_world_present_stage_sequence = ($stages -join ',')
    native_world_present_status_sequence = ($statuses -join ',')
    native_world_presented = $presentationObserved
    native_world_present_world_draws = $worldDraws
    native_world_present_draws = $draws
    native_world_present_geometry_uploads = $geometryUploads
    wp795_gate_passed = $gatePassed
    wp795_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

$summary = 'WP795_NATIVE_WORLD_PRESENT base={0} trace={1} stages={2} ' +
    'statuses={3} world_draws={4} geometry_uploads={5} gate={6}'
Write-Output ($summary -f
        [int]$basePassed,
        [int]$traceCopied,
        ($stages -join ','),
        ($statuses -join ','),
        $worldDraws,
        $geometryUploads,
        [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
