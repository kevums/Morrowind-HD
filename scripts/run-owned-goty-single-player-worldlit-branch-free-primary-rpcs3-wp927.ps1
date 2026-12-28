[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [Parameter(Mandatory = $true)] [string] $Eboot,
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [Parameter(Mandatory = $true)] [string] $PythonExe,
    [ValidateRange(60, 900)] [int] $TimeoutSeconds = 900,
    [ValidateRange(30, 300)] [int] $PostSessionGraceSeconds = 300,
    [switch] $UsePpuInterpreter,
    [switch] $ReuseEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$repository = Split-Path -Parent $PSScriptRoot
$wp910Runner = Join-Path $PSScriptRoot `
    'run-owned-goty-single-player-world-diagnostic-lighting-rpcs3-wp910.ps1'
$verifier = Join-Path $repository `
    'tools\verify_single_player_worldlit_branch_free_primary_frames_wp927.py'
$comparator = Join-Path $repository `
    'tools\compare_worldlit_dynamic_branch_free_primary_frames_wp927.py'
$expectedMagenta = Join-Path $repository `
    'reports\runtime\wp924-owned-goty-single-player-world-diagnostic-ambient-emission-rpcs3-0001\guest-single-player-world-present.ppm'
$dynamicLoop = Join-Path $repository `
    'reports\runtime\wp910-owned-goty-single-player-world-diagnostic-lighting-rpcs3-0001\guest-single-player-world-present.ppm'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$PythonExe = [IO.Path]::GetFullPath($PythonExe)
foreach ($required in @(
    $Rpcs3Exe, $Eboot, $PythonExe, $wp910Runner, $verifier,
    $comparator, $expectedMagenta, $dynamicLoop
)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required file is missing: $required"
    }
}

$arguments = @(
    '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $wp910Runner,
    '-Rpcs3Exe', $Rpcs3Exe, '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory, '-PythonExe', $PythonExe,
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
if ($UsePpuInterpreter) { $arguments += '-UsePpuInterpreter' }
$wp910ExitCode = 1
if (-not $ReuseEvidence) {
    $hostExe = (Get-Process -Id $PID).Path
    & $hostExe @arguments
    $wp910ExitCode = $LASTEXITCODE
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$presentImage = Join-Path $EvidenceDirectory 'guest-single-player-world-present.ppm'
$absentImage = Join-Path $EvidenceDirectory 'guest-single-player-world-absent.ppm'
$rpcLog = Join-Path $EvidenceDirectory 'RPCS3.log'
foreach ($required in @($resultPath, $presentImage, $absentImage, $rpcLog)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-927 inherited WP-910 evidence is incomplete: $required"
    }
}

$verificationPath = Join-Path $EvidenceDirectory `
    'single-player-worldlit-branch-free-primary-verification.json'
& $PythonExe $verifier --present $presentImage --absent $absentImage `
    --output $verificationPath
$verifierExitCode = $LASTEXITCODE
$comparisonPath = Join-Path $EvidenceDirectory `
    'worldlit-dynamic-branch-free-primary-comparison.json'
& $PythonExe $comparator --expected-magenta $expectedMagenta `
    --dynamic-loop $dynamicLoop --branch-free $presentImage `
    --output $comparisonPath
$comparatorExitCode = $LASTEXITCODE

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$verification = Get-Content -LiteralPath $verificationPath -Raw | ConvertFrom-Json
$comparison = Get-Content -LiteralPath $comparisonPath -Raw | ConvertFrom-Json
$classification = [string]$verification.classification
$visible = $classification -eq 'visible_with_worldlit_branch_free_primary'
$vertexBlockAbort = [bool](Select-String -LiteralPath $rpcLog -Quiet `
    -Pattern 'Vertex program block aborted prematurely')
$fifoFailure = [bool](Select-String -LiteralPath $rpcLog -Quiet `
    -Pattern 'FIFO error|Dead FIFO|FIFO is dead')
$controlsPassed = [bool]$result.single_player_world_diagnostic_lighting_controls_passed
$infrastructurePassed = [bool]$result.wp910_infrastructure_passed `
    -and [bool]$result.process_alive_after_grace `
    -and [uint32]$result.fatal_lines -eq 0
$gatePassed = $infrastructurePassed -and $controlsPassed -and $visible `
    -and $verifierExitCode -eq 0 -and $comparatorExitCode -eq 0 `
    -and [bool]$comparison.passed -and -not $vertexBlockAbort `
    -and -not $fifoFailure

$result.work_package = 'WP-927'
$fields = [ordered]@{
    wp910_branch_free_capture_runner_exit_code = $wp910ExitCode
    wp927_infrastructure_passed = $infrastructurePassed
    wp927_capture_classification = $classification
    runtime_worldlit_vertex_program = 'world_lit_branch_free_primary'
    worldlit_branch_free_primary_controls_passed = $controlsPassed
    worldlit_branch_free_primary_verifier_exit_code = $verifierExitCode
    worldlit_branch_free_primary_comparator_exit_code = $comparatorExitCode
    worldlit_branch_free_primary_vertex_block_abort_observed = $vertexBlockAbort
    worldlit_branch_free_primary_fifo_failure_observed = $fifoFailure
    visible_with_worldlit_branch_free_primary = $visible
    branch_free_primary_reproduces_expected_magenta = `
        [bool]$comparison.branch_free_reproduces_expected_magenta
    branch_free_primary_replaces_dynamic_black = `
        [bool]$comparison.branch_free_replaces_dynamic_black
    ordinary_single_player_owner_world_visible = $false
    physical_ps3_evidence = $false
    point_light_specular_gate_open = $true
    wp927_gate_passed = $gatePassed
    wp927_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $gatePassed
$result | ConvertTo-Json -Depth 5 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8
Write-Output (('WP927_WORLDLIT_BRANCH_FREE_PRIMARY ' +
    'infrastructure={0} controls={1} classification={2} comparison={3} ' +
    'vertex_abort={4} fifo_failure={5} gate={6}') -f
    [int]$infrastructurePassed, [int]$controlsPassed, $classification,
    [string]$comparison.classification, [int]$vertexBlockAbort,
    [int]$fifoFailure, [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
