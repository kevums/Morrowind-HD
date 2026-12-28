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
$wp907Runner = Join-Path $PSScriptRoot `
    'run-owned-goty-single-player-world-diagnostic-triangle-rpcs3-wp907.ps1'
$verifier = Join-Path $repository `
    'tools\verify_single_player_worldlit_production_fragment_frames_wp928.py'
$comparator = Join-Path $repository `
    'tools\compare_worldlit_ui_production_fragment_frames_wp928.py'
$uiReference = Join-Path $repository `
    'reports\runtime\wp927-owned-goty-single-player-worldlit-branch-free-primary-rpcs3-0001\guest-single-player-world-present.ppm'
$dynamicProduction = Join-Path $repository `
    'reports\runtime\wp907-owned-goty-single-player-world-diagnostic-triangle-rpcs3-0001\guest-single-player-world-present.ppm'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$PythonExe = [IO.Path]::GetFullPath($PythonExe)
foreach ($required in @(
    $Rpcs3Exe, $Eboot, $PythonExe, $wp907Runner, $verifier,
    $comparator, $uiReference, $dynamicProduction
)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required file is missing: $required"
    }
}

$stageRoot = Split-Path -Parent (Split-Path -Parent `
    (Split-Path -Parent $Eboot))
$stageResultPath = Join-Path $stageRoot 'result.json'
$stageMetadataPassed = $false
if (Test-Path -LiteralPath $stageResultPath -PathType Leaf) {
    $stageResult = Get-Content -LiteralPath $stageResultPath -Raw `
        | ConvertFrom-Json
    $stageMetadataPassed = [string]$stageResult.work_package -eq 'WP-928' `
        -and [string]$stageResult.runtime_worldlit_vertex_program -eq `
            'world_lit_branch_free_primary' `
        -and [string]$stageResult.runtime_worldlit_fragment_program -eq `
            'world_lit' `
        -and [bool]$stageResult.world_lit_fragment_shader_required `
        -and -not [bool]$stageResult.ui_textured_fragment_required `
        -and -not [bool]$stageResult.physical_hardware_target
}
$expectedEbootSha256 = `
    '4eee10459e0e2dc5cf00d4df95731da18e6f2f5f504a0ccbd163d22c94cdb423'
$ebootSha256 = (Get-FileHash -LiteralPath $Eboot -Algorithm SHA256).Hash.ToLowerInvariant()
$exactEboot = $ebootSha256 -eq $expectedEbootSha256

$arguments = @(
    '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $wp907Runner,
    '-Rpcs3Exe', $Rpcs3Exe, '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory, '-PythonExe', $PythonExe,
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
if ($UsePpuInterpreter) { $arguments += '-UsePpuInterpreter' }
$wp907ExitCode = 1
if (-not $ReuseEvidence) {
    $hostExe = (Get-Process -Id $PID).Path
    & $hostExe @arguments
    $wp907ExitCode = $LASTEXITCODE
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$presentImage = Join-Path $EvidenceDirectory `
    'guest-single-player-world-present.ppm'
$absentImage = Join-Path $EvidenceDirectory `
    'guest-single-player-world-absent.ppm'
$rpcLog = Join-Path $EvidenceDirectory 'RPCS3.log'
foreach ($required in @($resultPath, $presentImage, $absentImage, $rpcLog)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-928 inherited WP-907 evidence is incomplete: $required"
    }
}

$verificationPath = Join-Path $EvidenceDirectory `
    'single-player-worldlit-production-fragment-verification.json'
& $PythonExe $verifier --present $presentImage --absent $absentImage `
    --output $verificationPath
$verifierExitCode = $LASTEXITCODE
$comparisonPath = Join-Path $EvidenceDirectory `
    'worldlit-ui-production-fragment-comparison.json'
& $PythonExe $comparator --ui-reference $uiReference `
    --dynamic-production $dynamicProduction `
    --branch-free-production $presentImage --output $comparisonPath
$comparatorExitCode = $LASTEXITCODE

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$verification = Get-Content -LiteralPath $verificationPath -Raw `
    | ConvertFrom-Json
$comparison = Get-Content -LiteralPath $comparisonPath -Raw `
    | ConvertFrom-Json
$classification = [string]$verification.classification
$visible = $classification -eq 'visible_with_worldlit_production_fragment'
$vertexBlockAbort = [bool](Select-String -LiteralPath $rpcLog -Quiet `
    -Pattern 'Vertex program block aborted prematurely')
$fragmentFailure = [bool](Select-String -LiteralPath $rpcLog -Quiet `
    -Pattern 'Fragment program block aborted prematurely|Fragment shader.*failed')
$fifoFailure = [bool](Select-String -LiteralPath $rpcLog -Quiet `
    -Pattern 'FIFO error|Dead FIFO|FIFO is dead')
$controlsPassed = [bool]$result.single_player_world_diagnostic_triangle_controls_passed
$infrastructurePassed = [bool]$result.wp907_infrastructure_passed `
    -and [bool]$result.process_alive_after_grace `
    -and [uint32]$result.fatal_lines -eq 0
$gatePassed = $wp907ExitCode -eq 0 -and $stageMetadataPassed `
    -and $exactEboot -and $infrastructurePassed -and $controlsPassed `
    -and $visible -and $verifierExitCode -eq 0 `
    -and $comparatorExitCode -eq 0 -and [bool]$comparison.passed `
    -and -not $vertexBlockAbort -and -not $fragmentFailure `
    -and -not $fifoFailure

$result.work_package = 'WP-928'
$fields = [ordered]@{
    wp907_production_fragment_capture_runner_exit_code = $wp907ExitCode
    wp928_stage_metadata_passed = $stageMetadataPassed
    wp928_exact_eboot_passed = $exactEboot
    wp928_eboot_sha256 = $ebootSha256
    wp928_infrastructure_passed = $infrastructurePassed
    wp928_capture_classification = $classification
    runtime_worldlit_vertex_program = 'world_lit_branch_free_primary'
    runtime_worldlit_fragment_program = 'world_lit'
    worldlit_production_fragment_controls_passed = $controlsPassed
    worldlit_production_fragment_verifier_exit_code = $verifierExitCode
    worldlit_production_fragment_comparator_exit_code = $comparatorExitCode
    worldlit_production_fragment_vertex_block_abort_observed = $vertexBlockAbort
    worldlit_production_fragment_program_failure_observed = $fragmentFailure
    worldlit_production_fragment_fifo_failure_observed = $fifoFailure
    visible_with_worldlit_production_fragment = $visible
    production_fragment_matches_ui_reference = `
        [bool]$comparison.production_fragment_matches_ui_reference
    branch_free_production_replaces_dynamic_black = `
        [bool]$comparison.branch_free_production_replaces_dynamic_black
    ordinary_single_player_owner_world_visible = $false
    physical_ps3_evidence = $false
    point_light_specular_gate_open = $true
    wp928_gate_passed = $gatePassed
    wp928_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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
Write-Output (('WP928_WORLDLIT_PRODUCTION_FRAGMENT ' +
    'stage={0} exact_eboot={1} infrastructure={2} controls={3} ' +
    'classification={4} comparison={5} vertex_abort={6} ' +
    'fragment_failure={7} fifo_failure={8} gate={9}') -f
    [int]$stageMetadataPassed, [int]$exactEboot,
    [int]$infrastructurePassed, [int]$controlsPassed, $classification,
    [string]$comparison.classification, [int]$vertexBlockAbort,
    [int]$fragmentFailure, [int]$fifoFailure, [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
