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
    'tools\verify_single_player_worldlit_cpu_patched_ambient_floor_frames_wp932.py'
$comparator = Join-Path $repository `
    'tools\compare_worldlit_magenta_cpu_patched_ambient_floor_frames_wp932.py'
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
    $stageMetadataPassed = [string]$stageResult.work_package -eq 'WP-932' `
        -and [string]$stageResult.runtime_worldlit_vertex_program -eq `
            'world_lit_branch_free_primary' `
        -and [string]$stageResult.runtime_worldlit_fragment_program -eq `
            'world_lit' `
        -and [bool]$stageResult.wp932_cpu_patched_ambient_floor_sentinel `
        -and [string]$stageResult.fragment_constant_path -eq 'epoch_cpu_patch' `
        -and [bool]$stageResult.powerpc_sync_before_bind `
        -and [bool]$stageResult.local_constant_readback_required `
        -and [string]$stageResult.expected_production_fragment_color -eq 'white' `
        -and -not [bool]$stageResult.texcoord1_dependency `
        -and [bool]$stageResult.production_worldlit_fragment_selected `
        -and -not [bool]$stageResult.ui_textured_fragment_required `
        -and -not [bool]$stageResult.physical_hardware_target
}
$expectedEbootSha256 = `
    'ffc41c03ec41c5db14e518c37a2ed081cb5a02a5a4f98f37849196c0b6e9febf'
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
        throw "WP-932 inherited WP-907 evidence is incomplete: $required"
    }
}

$verificationPath = Join-Path $EvidenceDirectory `
    'single-player-worldlit-cpu-patched-ambient-floor-verification.json'
& $PythonExe $verifier --present $presentImage --absent $absentImage `
    --output $verificationPath
$verifierExitCode = $LASTEXITCODE
$comparisonPath = Join-Path $EvidenceDirectory `
    'worldlit-magenta-cpu-patched-ambient-floor-comparison.json'
& $PythonExe $comparator --magenta-reference $magentaReference `
    --cpu-patched $presentImage --output $comparisonPath
$comparatorExitCode = $LASTEXITCODE

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$verification = Get-Content -LiteralPath $verificationPath -Raw `
    | ConvertFrom-Json
$comparison = Get-Content -LiteralPath $comparisonPath -Raw `
    | ConvertFrom-Json
$classification = [string]$verification.classification
$visible = $classification -eq `
    'visible_with_cpu_patched_ambient_floor_fragment'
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
$patchTracePattern = (
    'OPENMW_PS3_WORLDLIT_FRAGMENT_CONSTANT_PATH schema=1 ' +
    'path=epoch_cpu_patch sync=1 occurrences=[1-9][0-9]* ' +
    'local_readback=1 ambient_floor=0x00000000,0x3f800000,' +
    '0x00000000,0x3f800000 expected_color=white'
)
$patchTracePassed = [bool]($ttyText -match $patchTracePattern)
# The inherited WP-907 classifier requires magenta. A successful white result
# therefore makes that older wrapper return one while its shared controls pass.
$inheritedExitExpected = $wp907ExitCode -eq 1
$gatePassed = $inheritedExitExpected -and $stageMetadataPassed `
    -and $exactEboot -and $infrastructurePassed -and $controlsPassed `
    -and $patchTracePassed -and $visible -and $verifierExitCode -eq 0 `
    -and $comparatorExitCode -eq 0 -and [bool]$comparison.passed `
    -and -not $vertexBlockAbort -and -not $fragmentFailure `
    -and -not $fifoFailure

$result.work_package = 'WP-932'
$fields = [ordered]@{
    wp907_cpu_patch_capture_runner_exit_code = $wp907ExitCode
    wp907_cpu_patch_capture_runner_exit_expected = $inheritedExitExpected
    wp932_stage_metadata_passed = $stageMetadataPassed
    wp932_exact_eboot_passed = $exactEboot
    wp932_eboot_sha256 = $ebootSha256
    wp932_infrastructure_passed = $infrastructurePassed
    wp932_capture_classification = $classification
    runtime_worldlit_vertex_program = 'world_lit_branch_free_primary'
    runtime_worldlit_fragment_program = 'world_lit'
    fragment_constant_path = 'epoch_cpu_patch'
    powerpc_sync_before_bind = $true
    local_constant_readback_required = $true
    vertex_lighting_color = 'magenta'
    forced_fragment_ambient_floor = @(0.0, 1.0, 0.0, 1.0)
    expected_production_fragment_color = 'white'
    texcoord1_dependency = $false
    cpu_patched_constant_trace_passed = $patchTracePassed
    cpu_patched_ambient_floor_controls_passed = $controlsPassed
    cpu_patched_ambient_floor_verifier_exit_code = $verifierExitCode
    cpu_patched_ambient_floor_comparator_exit_code = $comparatorExitCode
    cpu_patched_ambient_floor_vertex_block_abort_observed = $vertexBlockAbort
    cpu_patched_ambient_floor_program_failure_observed = $fragmentFailure
    cpu_patched_ambient_floor_fifo_failure_observed = $fifoFailure
    visible_with_cpu_patched_ambient_floor_fragment = $visible
    cpu_patched_ambient_floor_white_replaces_magenta_at_exact_triangle = `
        [bool]$comparison.passed
    ordinary_single_player_owner_world_visible = $false
    physical_ps3_evidence = $false
    point_light_specular_gate_open = $true
    wp932_gate_passed = $gatePassed
    wp932_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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
Write-Output (('WP932_WORLDLIT_CPU_PATCHED_AMBIENT_FLOOR ' +
    'stage={0} exact_eboot={1} infrastructure={2} controls={3} ' +
    'patch_trace={4} classification={5} comparison={6} ' +
    'vertex_abort={7} fragment_failure={8} fifo_failure={9} gate={10}') -f
    [int]$stageMetadataPassed, [int]$exactEboot,
    [int]$infrastructurePassed, [int]$controlsPassed,
    [int]$patchTracePassed, $classification,
    [string]$comparison.classification, [int]$vertexBlockAbort,
    [int]$fragmentFailure, [int]$fifoFailure, [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
