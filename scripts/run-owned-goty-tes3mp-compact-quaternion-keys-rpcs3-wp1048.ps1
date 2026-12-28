[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $StageRoot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [Parameter(Mandatory = $true)]
    [string] $AnchorExe,

    [ValidateRange(60, 900)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 300)]
    [int] $PostSessionGraceSeconds = 300,

    [switch] $UsePpuInterpreter,
    [switch] $ReuseEvidence
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$baseRunner = Join-Path $PSScriptRoot `
    'run-owned-goty-remote-lifecycle-rpcs3-wp897.ps1'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$AnchorExe = [IO.Path]::GetFullPath($AnchorExe)
$stageResultPath = Join-Path $StageRoot 'result.json'
$stageManifestPath = Join-Path $StageRoot 'PAYLOAD-SHA256SUMS'
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'

$expected = [ordered]@{
    StageResult = '72f4895a028d8e7b3153f3fbe0def808587eee9b174f438e8a3be89aadec9bd8'
    StageManifest = '4800c2a07afabf7374ee33f5ec2577f222e22fe534a813e5d55c18e33efe0e07'
    Eboot = '82c54d3bf56b7a6afc4ca94c07d65e71b062dbf8d4f666de2c968493ec878af4'
}
foreach ($required in @(
        $Rpcs3Exe, $stageResultPath, $stageManifestPath, $eboot, $AnchorExe)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-1048 required file is missing: $required"
    }
}
$stage = Get-Content -LiteralPath $stageResultPath -Raw | ConvertFrom-Json
$stageMatched = $stage.work_package -eq 'WP-1048' `
    -and $stage.source_work_package -eq 'WP-1047' `
    -and $stage.source_result_sha256 -eq `
        'a8db8928542071e504c6e0d5b43b25b55946be1404d8f331f84cb5efd807f4ef' `
    -and $stage.only_payload_change_from_wp1047 -eq `
        'replace USRDIR/EBOOT.BIN' `
    -and [int]$stage.quaternion_key_element_bytes_before -eq 40 `
    -and [int]$stage.quaternion_key_element_bytes_after -eq 20 `
    -and -not [bool]$stage.source_precision_discarded `
    -and [bool]$stage.production_behavior_changed `
    -and (Get-FileHash -LiteralPath $stageResultPath -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq $expected.StageResult `
    -and (Get-FileHash -LiteralPath $stageManifestPath -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq $expected.StageManifest `
    -and (Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq $expected.Eboot
if (-not $stageMatched) {
    throw 'WP-1048 compact-key stage identity or contract drifted'
}

$baseExitCode = 0
if (-not $ReuseEvidence) {
    $arguments = @(
        '-NoProfile',
        '-ExecutionPolicy', 'Bypass',
        '-File', $baseRunner,
        '-Rpcs3Exe', $Rpcs3Exe,
        '-Eboot', $eboot,
        '-EvidenceDirectory', $EvidenceDirectory,
        '-AnchorExe', $AnchorExe,
        '-AnchorMode', '--stock-world-lifecycle-exterior-confirmed',
        '-TimeoutSeconds', $TimeoutSeconds,
        '-PostSessionGraceSeconds', $PostSessionGraceSeconds
    )
    if ($UsePpuInterpreter) {
        $arguments += '-UsePpuInterpreter'
    }
    $hostExe = (Get-Process -Id $PID).Path
    & $hostExe @arguments
    $baseExitCode = $LASTEXITCODE
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
foreach ($required in @($resultPath, $ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP-1048 evidence is incomplete: $required"
    }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = Get-Content -LiteralPath $ttyPath -Raw

$wp1045Matches = [regex]::Matches(
    $tty,
    'OPENMW_PS3_WP1045_NIF_READER_PARSE_SUBSTAGE[^\r\n]*' +
        'memory_result=0 total=(?<total>[0-9]+) available=(?<available>[0-9]+) ' +
        'exception=none')
$wp1045Available = @($wp1045Matches | ForEach-Object {
    [uint64]$_.Groups['available'].Value
})
$wp1045ParseComplete104 = [regex]::Matches(
    $tty,
    'OPENMW_PS3_WP1045_NIF_READER_PARSE_SUBSTAGE[^\r\n]*' +
        'substage=parse_complete index=0 count=104[^\r\n]*exception=none').Count
$wp1047LowMemoryRecords = [regex]::Matches(
    $tty, 'OPENMW_PS3_WP1047_KEY_MAP_READ_SUBSTAGE').Count
$badAllocCount = [regex]::Matches($tty, 'std::bad_alloc').Count
$failedRenderCount = [regex]::Matches(
    $tty, 'failed to render ''"player"''').Count
$minimumAvailable = if ($wp1045Available.Count -gt 0) {
    [uint64]($wp1045Available | Measure-Object -Minimum).Minimum
} else { 0 }

$gatePassed = $baseExitCode -eq 0 `
    -and [bool]$result.passed `
    -and $result.stock_world_anchor_mode -eq `
        '--stock-world-lifecycle-exterior-confirmed' `
    -and $result.stock_world_anchor_cell -eq '16,4' `
    -and [bool]$result.remote_actor_scene_marker_passed `
    -and [uint64]$result.remote_actor_draws_submitted -gt 0 `
    -and [uint64]$result.remote_actor_updated_draws_submitted -gt 0 `
    -and [uint64]$result.remote_actor_interpolated_frames -gt 0 `
    -and [uint64]$result.remote_actor_stats_updates -gt 0 `
    -and [uint64]$result.remote_actor_disconnects -eq 1 `
    -and [uint64]$result.remote_actor_deletes -eq 1 `
    -and [uint64]$result.remote_actor_tracked_after_disconnect -eq 0 `
    -and [bool]$result.stock_server_preserved `
    -and $wp1045Matches.Count -eq 6375 `
    -and $wp1045ParseComplete104 -ge 3 `
    -and $minimumAvailable -eq 4694016 `
    -and $wp1047LowMemoryRecords -eq 0 `
    -and $badAllocCount -eq 0 `
    -and $failedRenderCount -eq 0

$result.work_package = 'WP-1048'
$fields = [ordered]@{
    wp897_runner_exit_code = $baseExitCode
    exact_wp1048_stage_reused = $stageMatched
    stage_payload_changes_from_wp1047 = @('replace USRDIR/EBOOT.BIN')
    compact_quaternion_source_component_bytes = 4
    compact_quaternion_component_count = 4
    quaternion_key_element_bytes_before = 40
    quaternion_key_element_bytes_after = 20
    quaternion_key_element_reduction_bytes = 20
    quaternion_key_element_reduction_percent = 50
    failing_record_key_count = 4994
    failing_record_payload_bytes_before = 199760
    failing_record_payload_bytes_after = 99880
    failing_record_payload_reduction_bytes = 99880
    nif_source_precision_preserved = $true
    key_count_or_interpolation_changed = $false
    wp1045_parse_trace_record_count = $wp1045Matches.Count
    wp1045_parse_complete_count_104 = $wp1045ParseComplete104
    wp1045_minimum_available_bytes = $minimumAvailable
    wp1047_low_memory_trace_record_count = $wp1047LowMemoryRecords
    std_bad_alloc_count = $badAllocCount
    remote_actor_failed_render_count = $failedRenderCount
    exterior_actor_native_submission_repaired = `
        [uint64]$result.remote_actor_draws_submitted -gt 0
    actor_pixel_visibility_claimed = $false
    physical_ps3_evidence = $false
    wp1048_gate_passed = $gatePassed
    wp1048_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $gatePassed
$result | ConvertTo-Json -Depth 6 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP1048_TES3MP_COMPACT_QUATERNION_KEYS base={0} stage={1} ' +
    'element_before={2} element_after={3} min_available={4} actor_draws={5} ' +
    'updated_draws={6} bad_alloc={7} server={8} gate={9}') -f
    [int]($baseExitCode -eq 0),
    [int]$stageMatched,
    40,
    20,
    $minimumAvailable,
    [uint64]$result.remote_actor_draws_submitted,
    [uint64]$result.remote_actor_updated_draws_submitted,
    $badAllocCount,
    [int][bool]$result.stock_server_preserved,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
