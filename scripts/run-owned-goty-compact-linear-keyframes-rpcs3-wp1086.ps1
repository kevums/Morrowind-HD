[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string] $Rpcs3Exe,
    [Parameter(Mandatory = $true)][string] $StageRoot,
    [Parameter(Mandatory = $true)][string] $EvidenceDirectory,
    [ValidateRange(60, 900)][int] $TimeoutSeconds = 300,
    [ValidateRange(30, 1200)][int] $PostSessionGraceSeconds = 300,
    [switch] $UsePpuInterpreter,
    [switch] $ReuseEvidence
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$stageResultPath = Join-Path $StageRoot 'result.json'
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
foreach ($required in @($Rpcs3Exe, $stageResultPath, $eboot)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-1086 required file is missing: $required"
    }
}
$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$stageMatched = $stage.work_package -eq 'WP-1086' `
    -and $stage.source_work_package -eq 'WP-1068' `
    -and [bool]$stage.single_player_first_image `
    -and -not [bool]$stage.tes3mp_session_layer_compiled `
    -and [bool]$stage.compact_ps3_linear_keyframes_enabled `
    -and [int]$stage.compact_float_key_element_bytes -eq 8 `
    -and [int]$stage.compact_vector3_key_element_bytes -eq 16 `
    -and [int]$stage.compact_vector4_key_element_bytes -eq 20 `
    -and [int]$stage.compact_quaternion_key_element_bytes -eq 20 `
    -and [bool]$stage.quadratic_tcb_tangent_storage_split `
    -and [bool]$stage.quadratic_tcb_interpolation_preserved `
    -and [int]$stage.geometry_cache_capacity -eq 4096 `
    -and [int]$stage.texture_cache_capacity -eq 2048 `
    -and -not [bool]$stage.actor_appearance_or_equipment_suppressed `
    -and -not [bool]$stage.world_content_suppressed_for_optimization `
    -and -not [bool]$stage.physical_hardware_target `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq 'ee87646bf2b798c469bf99364c03cd255df9cca48f555b769342dfa4aaf34266'
if (-not $stageMatched) { throw 'WP-1086 stage identity drifted' }

$baseRunner = Join-Path $PSScriptRoot 'run-owned-goty-keyframe-cache-miss-rpcs3-wp1085.ps1'
$arguments = @('-NoProfile','-ExecutionPolicy','Bypass','-File',$baseRunner,
    '-Rpcs3Exe',$Rpcs3Exe,'-StageRoot',$StageRoot,'-EvidenceDirectory',$EvidenceDirectory,
    '-TimeoutSeconds',$TimeoutSeconds,'-PostSessionGraceSeconds',$PostSessionGraceSeconds)
if ($UsePpuInterpreter) { $arguments += '-UsePpuInterpreter' }
if ($ReuseEvidence) { $arguments += '-ReuseEvidence' }
$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-1086 evidence is incomplete: $resultPath"
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$baselineTotal = 3557488L
$baselineParse = 3499296L
$baselineRetained = 3557360L
$baselinePeak = 3631712L
$afterTotal = [int64]$result.wp1085_total_get_used_delta_bytes
$afterParse = [int64]$result.wp1085_raw_nif_parse_used_delta_bytes
$afterRetained = [int64]$result.wp1085_retained_holder_used_delta_bytes
$afterPeak = [int64]$result.wp1085_peak_used_growth_bytes
$totalSaved = $baselineTotal - $afterTotal
$parseSaved = $baselineParse - $afterParse
$retainedSaved = $baselineRetained - $afterRetained
$peakSaved = $baselinePeak - $afterPeak
$measurementGate = $stageMatched -and $baseExitCode -eq 0 `
    -and [bool]$result.wp1085_measurement_gate_passed `
    -and [bool]$result.wp1085_route_preserved `
    -and [bool]$result.wp1085_capacity_preserved `
    -and $totalSaved -ge 700000 `
    -and $parseSaved -ge 700000 `
    -and $retainedSaved -ge 700000 `
    -and $peakSaved -ge 700000

$result.work_package = 'WP-1086'
$fields = [ordered]@{
    wp1086_base_runner_exit_code = $baseExitCode
    wp1086_stage_matched = $stageMatched
    wp1086_baseline_total_get_used_delta_bytes = $baselineTotal
    wp1086_total_get_used_delta_bytes = $afterTotal
    wp1086_total_get_saved_bytes = $totalSaved
    wp1086_baseline_raw_nif_parse_used_delta_bytes = $baselineParse
    wp1086_raw_nif_parse_used_delta_bytes = $afterParse
    wp1086_raw_nif_parse_saved_bytes = $parseSaved
    wp1086_baseline_retained_holder_used_delta_bytes = $baselineRetained
    wp1086_retained_holder_used_delta_bytes = $afterRetained
    wp1086_retained_holder_saved_bytes = $retainedSaved
    wp1086_baseline_peak_used_growth_bytes = $baselinePeak
    wp1086_peak_used_growth_bytes = $afterPeak
    wp1086_peak_saved_bytes = $peakSaved
    wp1086_total_reduction_percent = $(if ($baselineTotal -eq 0) { 0.0 } else {
        100.0 * [double]$totalSaved / [double]$baselineTotal
    })
    wp1086_route_preserved = [bool]$result.wp1085_route_preserved
    wp1086_capacity_preserved = [bool]$result.wp1085_capacity_preserved
    wp1086_compact_linear_keyframes_enabled = $true
    wp1086_quadratic_tcb_interpolation_preserved = $true
    wp1086_single_player_product_gate_passed = $false
    wp1086_physical_ps3_claimed = $false
    physical_ps3_evidence = $false
    wp1086_measurement_gate_passed = $measurementGate
    wp1086_gate_exit_code = $(if ($measurementGate) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
$result.passed = $measurementGate
$result | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object { '{0}={1}' -f $_.Name, $_.Value } |
    Set-Content -LiteralPath $resultTextPath -Encoding utf8
Write-Output (('WP1086_COMPACT_LINEAR_KEYFRAMES stage={0} base={1} total={2}->{3} saved={4} ' +
    'parse={5}->{6} retained={7}->{8} peak={9}->{10} reduction={11:F2}% route={12} ' +
    'capacity={13} measurement={14}') -f
    [int]$stageMatched, $baseExitCode, $baselineTotal, $afterTotal, $totalSaved,
    $baselineParse, $afterParse, $baselineRetained, $afterRetained,
    $baselinePeak, $afterPeak, [double]$fields.wp1086_total_reduction_percent,
    [int]$result.wp1085_route_preserved, [int]$result.wp1085_capacity_preserved,
    [int]$measurementGate)
exit $(if ($measurementGate) { 0 } else { 1 })
