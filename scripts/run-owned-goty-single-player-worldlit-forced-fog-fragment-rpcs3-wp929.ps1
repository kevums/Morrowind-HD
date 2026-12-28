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
    'tools\verify_single_player_worldlit_forced_fog_fragment_frames_wp929.py'
$comparator = Join-Path $repository `
    'tools\compare_worldlit_magenta_forced_fog_frames_wp929.py'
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
    $stageMetadataPassed = [string]$stageResult.work_package -eq 'WP-929' `
        -and [string]$stageResult.runtime_worldlit_vertex_program -eq `
            'world_lit_branch_free_primary' `
        -and [string]$stageResult.runtime_worldlit_fragment_program -eq `
            'world_lit' `
        -and [bool]$stageResult.wp929_forced_fog_fragment_sentinel `
        -and [string]$stageResult.expected_production_fragment_color -eq 'green' `
        -and [double]$stageResult.forced_fog_start -eq -1.0 `
        -and [double]$stageResult.forced_fog_scale -eq 1.0 `
        -and -not [bool]$stageResult.ui_textured_fragment_required `
        -and -not [bool]$stageResult.physical_hardware_target
}
$expectedEbootSha256 = `
    '405b25d3b86f00dc70ccbfa80de9d698da54f2e9b47e259e9541f12f6337cdb1'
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
        throw "WP-929 inherited WP-907 evidence is incomplete: $required"
    }
}

$verificationPath = Join-Path $EvidenceDirectory `
    'single-player-worldlit-forced-fog-fragment-verification.json'
& $PythonExe $verifier --present $presentImage --absent $absentImage `
    --output $verificationPath
$verifierExitCode = $LASTEXITCODE
$comparisonPath = Join-Path $EvidenceDirectory `
    'worldlit-magenta-forced-fog-comparison.json'
& $PythonExe $comparator --magenta-reference $magentaReference `
    --forced-fog $presentImage --output $comparisonPath
$comparatorExitCode = $LASTEXITCODE

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$verification = Get-Content -LiteralPath $verificationPath -Raw `
    | ConvertFrom-Json
$comparison = Get-Content -LiteralPath $comparisonPath -Raw `
    | ConvertFrom-Json
$classification = [string]$verification.classification
$visible = $classification -eq 'visible_with_worldlit_forced_fog_fragment'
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
$fogTracePattern = (
    'OPENMW_PS3_NATIVE_WORLD_DRAW .*' +
    'fog_color=0x00000000,0x3f800000,0x00000000,0x3f800000 ' +
    'fog_start=0xbf800000 fog_scale=0x3f800000'
)
$fogTracePassed = [bool]($ttyText -match $fogTracePattern)
# The inherited WP-907 color classifier requires magenta. Green is therefore
# expected to make that older wrapper return one while its infrastructure and
# known-triangle controls remain valid.
$inheritedExitExpected = $wp907ExitCode -eq 1
$gatePassed = $inheritedExitExpected -and $stageMetadataPassed `
    -and $exactEboot -and $infrastructurePassed -and $controlsPassed `
    -and $fogTracePassed -and $visible -and $verifierExitCode -eq 0 `
    -and $comparatorExitCode -eq 0 -and [bool]$comparison.passed `
    -and -not $vertexBlockAbort -and -not $fragmentFailure `
    -and -not $fifoFailure

$result.work_package = 'WP-929'
$fields = [ordered]@{
    wp907_forced_fog_capture_runner_exit_code = $wp907ExitCode
    wp907_forced_fog_capture_runner_exit_expected = $inheritedExitExpected
    wp929_stage_metadata_passed = $stageMetadataPassed
    wp929_exact_eboot_passed = $exactEboot
    wp929_eboot_sha256 = $ebootSha256
    wp929_infrastructure_passed = $infrastructurePassed
    wp929_capture_classification = $classification
    runtime_worldlit_vertex_program = 'world_lit_branch_free_primary'
    runtime_worldlit_fragment_program = 'world_lit'
    forced_fog_color = @(0.0, 1.0, 0.0, 1.0)
    forced_fog_start = -1.0
    forced_fog_scale = 1.0
    forced_fog_native_draw_trace_passed = $fogTracePassed
    worldlit_forced_fog_fragment_controls_passed = $controlsPassed
    worldlit_forced_fog_fragment_verifier_exit_code = $verifierExitCode
    worldlit_forced_fog_fragment_comparator_exit_code = $comparatorExitCode
    worldlit_forced_fog_fragment_vertex_block_abort_observed = $vertexBlockAbort
    worldlit_forced_fog_fragment_program_failure_observed = $fragmentFailure
    worldlit_forced_fog_fragment_fifo_failure_observed = $fifoFailure
    visible_with_worldlit_forced_fog_fragment = $visible
    forced_fog_green_replaces_magenta_at_exact_triangle = [bool]$comparison.passed
    ordinary_single_player_owner_world_visible = $false
    physical_ps3_evidence = $false
    point_light_specular_gate_open = $true
    wp929_gate_passed = $gatePassed
    wp929_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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
Write-Output (('WP929_WORLDLIT_FORCED_FOG_FRAGMENT ' +
    'stage={0} exact_eboot={1} infrastructure={2} controls={3} ' +
    'fog_trace={4} classification={5} comparison={6} vertex_abort={7} ' +
    'fragment_failure={8} fifo_failure={9} gate={10}') -f
    [int]$stageMetadataPassed, [int]$exactEboot,
    [int]$infrastructurePassed, [int]$controlsPassed,
    [int]$fogTracePassed, $classification,
    [string]$comparison.classification, [int]$vertexBlockAbort,
    [int]$fragmentFailure, [int]$fifoFailure, [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
