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
    'tools\verify_single_player_worldlit_hardcoded_green_fragment_frames_wp931.py'
$comparator = Join-Path $repository `
    'tools\compare_worldlit_magenta_hardcoded_green_frames_wp931.py'
$magentaReference = Join-Path $repository `
    'reports\runtime\wp928-owned-goty-single-player-worldlit-production-fragment-rpcs3-0001\guest-single-player-world-present.ppm'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$PythonExe = [IO.Path]::GetFullPath($PythonExe)
foreach ($required in @(
    $Rpcs3Exe, $Eboot, $PythonExe, $wp907Runner, $verifier,
    $comparator, $magentaReference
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
    $stageMetadataPassed = [string]$stageResult.work_package -eq 'WP-931' `
        -and [string]$stageResult.runtime_worldlit_vertex_program -eq `
            'world_lit_branch_free_primary' `
        -and [string]$stageResult.runtime_worldlit_fragment_program -eq `
            'diagnostic_constant_green' `
        -and [bool]$stageResult.wp931_hardcoded_green_fragment_sentinel `
        -and [string]$stageResult.expected_fragment_color -eq 'green' `
        -and [uint32]$stageResult.fragment_runtime_constants_required -eq 0 `
        -and -not [bool]$stageResult.production_worldlit_fragment_selected `
        -and -not [bool]$stageResult.ui_textured_fragment_required `
        -and -not [bool]$stageResult.physical_hardware_target
}
$expectedEbootSha256 = `
    '841ee559c48e4d8ba2f1de6fe2cefc7fee86979db840a5dba8094cb2ec3033ea'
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
$ttyLog = Join-Path $EvidenceDirectory 'TTY.log'
foreach ($required in @(
    $resultPath, $presentImage, $absentImage, $rpcLog, $ttyLog
)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-931 inherited WP-907 evidence is incomplete: $required"
    }
}

$verificationPath = Join-Path $EvidenceDirectory `
    'single-player-worldlit-hardcoded-green-fragment-verification.json'
& $PythonExe $verifier --present $presentImage --absent $absentImage `
    --output $verificationPath
$verifierExitCode = $LASTEXITCODE
$comparisonPath = Join-Path $EvidenceDirectory `
    'worldlit-magenta-hardcoded-green-comparison.json'
& $PythonExe $comparator --magenta-reference $magentaReference `
    --hardcoded-green $presentImage --output $comparisonPath
$comparatorExitCode = $LASTEXITCODE

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$verification = Get-Content -LiteralPath $verificationPath -Raw `
    | ConvertFrom-Json
$comparison = Get-Content -LiteralPath $comparisonPath -Raw `
    | ConvertFrom-Json
$classification = [string]$verification.classification
$visible = $classification -eq 'visible_with_hardcoded_green_fragment'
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
$ttyText = Get-Content -LiteralPath $ttyLog -Raw
$bindingTracePattern = (
    'OPENMW_PS3_WORLDLIT_FRAGMENT_BINDING schema=1 ' +
    'program=diagnostic_constant_green constants=0 expected_color=green'
)
$bindingTracePassed = [bool]($ttyText -match $bindingTracePattern)
# The inherited WP-907 classifier requires magenta. A successful green result
# therefore makes that older wrapper return one while its shared controls pass.
$inheritedExitExpected = $wp907ExitCode -eq 1
$gatePassed = $inheritedExitExpected -and $stageMetadataPassed `
    -and $exactEboot -and $infrastructurePassed -and $controlsPassed `
    -and $bindingTracePassed -and $visible -and $verifierExitCode -eq 0 `
    -and $comparatorExitCode -eq 0 -and [bool]$comparison.passed `
    -and -not $vertexBlockAbort -and -not $fragmentFailure `
    -and -not $fifoFailure

$result.work_package = 'WP-931'
$fields = [ordered]@{
    wp907_hardcoded_green_capture_runner_exit_code = $wp907ExitCode
    wp907_hardcoded_green_capture_runner_exit_expected = $inheritedExitExpected
    wp931_stage_metadata_passed = $stageMetadataPassed
    wp931_exact_eboot_passed = $exactEboot
    wp931_eboot_sha256 = $ebootSha256
    wp931_infrastructure_passed = $infrastructurePassed
    wp931_capture_classification = $classification
    runtime_worldlit_vertex_program = 'world_lit_branch_free_primary'
    runtime_worldlit_fragment_program = 'diagnostic_constant_green'
    vertex_lighting_color = 'magenta'
    expected_fragment_color = 'green'
    fragment_runtime_constants_required = 0
    production_worldlit_fragment_selected = $false
    hardcoded_green_fragment_binding_trace_passed = $bindingTracePassed
    hardcoded_green_fragment_controls_passed = $controlsPassed
    hardcoded_green_fragment_verifier_exit_code = $verifierExitCode
    hardcoded_green_fragment_comparator_exit_code = $comparatorExitCode
    hardcoded_green_fragment_vertex_block_abort_observed = $vertexBlockAbort
    hardcoded_green_fragment_program_failure_observed = $fragmentFailure
    hardcoded_green_fragment_fifo_failure_observed = $fifoFailure
    visible_with_hardcoded_green_fragment = $visible
    hardcoded_green_replaces_magenta_at_exact_triangle = [bool]$comparison.passed
    ordinary_single_player_owner_world_visible = $false
    physical_ps3_evidence = $false
    point_light_specular_gate_open = $true
    wp931_gate_passed = $gatePassed
    wp931_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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
Write-Output (('WP931_WORLDLIT_HARDCODED_GREEN_FRAGMENT ' +
    'stage={0} exact_eboot={1} infrastructure={2} controls={3} ' +
    'binding_trace={4} classification={5} comparison={6} ' +
    'vertex_abort={7} fragment_failure={8} fifo_failure={9} gate={10}') -f
    [int]$stageMetadataPassed, [int]$exactEboot,
    [int]$infrastructurePassed, [int]$controlsPassed,
    [int]$bindingTracePassed, $classification,
    [string]$comparison.classification, [int]$vertexBlockAbort,
    [int]$fragmentFailure, [int]$fifoFailure, [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
