[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [Parameter(Mandatory = $true)] [string] $StageRoot,
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 1200,
    [ValidateRange(30, 1200)] [int] $PostSessionGraceSeconds = 1000,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$identityPath = Join-Path $StageRoot 'result.json'
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
$expectedEboot = `
    '31f3c1af4c4a0e175aa819afd62088f8c803229758961758455d87da7e36fc22'
foreach ($required in @($Rpcs3Exe, $identityPath, $eboot)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1178 input is missing: $required"
    }
}
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne 'WP-1178-NATIVE-MENU-MULTI-CELL-ROAMING' `
        -or [bool]$identity.cell_image_changed `
        -or [bool]$identity.direct_player_position_write `
        -or [bool]$identity.direct_teleport `
        -or [bool]$identity.engine_console_used `
        -or [bool]$identity.physical_ps3_evidence `
        -or [bool]$identity.hardware_test_requested `
        -or (Get-FileHash -LiteralPath $eboot `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1178 stage identity drifted'
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestTmp = Join-Path $rpcs3Root 'dev_hdd0\tmp'
$captures = [ordered]@{
    'openmw_ps3_wp965_roaming_outbound_ready.txt' = 'roaming-outbound-ready.txt'
    'openmw_ps3_wp965_roaming_outbound_readback.txt' = 'roaming-outbound-readback.txt'
    'openmw_ps3_wp965_roaming_outbound_frame.ppm' = 'roaming-outbound-frame.ppm'
    'openmw_ps3_wp965_roaming_return_ready.txt' = 'roaming-return-ready.txt'
    'openmw_ps3_wp965_roaming_return_readback.txt' = 'roaming-return-readback.txt'
    'openmw_ps3_wp965_roaming_return_frame.ppm' = 'roaming-return-frame.ppm'
}
New-Item -ItemType Directory -Path $guestTmp -Force | Out-Null
foreach ($name in $captures.Keys) {
    Remove-Item -LiteralPath (Join-Path $guestTmp $name) `
        -Force -ErrorAction SilentlyContinue
}

$baseRunner = Join-Path $PSScriptRoot `
    'run-native-menu-action-trace-rpcs3-wp1171.ps1'
$arguments = @(
    '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-StageRoot', $StageRoot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-ExpectedWorkPackage', 'WP-1178-NATIVE-MENU-MULTI-CELL-ROAMING',
    '-ExpectedEbootSha256', $expectedEboot,
    '-RunnerWorkPackage', 'WP-1178',
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
if ($ShowWindow) {
    $arguments += '-ShowWindow'
}
$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

foreach ($entry in $captures.GetEnumerator()) {
    $source = Join-Path $guestTmp $entry.Key
    if (Test-Path -LiteralPath $source -PathType Leaf) {
        Copy-Item -LiteralPath $source `
            -Destination (Join-Path $EvidenceDirectory $entry.Value) -Force
    }
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
$outReadyPath = Join-Path $EvidenceDirectory 'roaming-outbound-ready.txt'
$outReadbackPath = Join-Path $EvidenceDirectory 'roaming-outbound-readback.txt'
$outImagePath = Join-Path $EvidenceDirectory 'roaming-outbound-frame.ppm'
$returnReadyPath = Join-Path $EvidenceDirectory 'roaming-return-ready.txt'
$returnReadbackPath = Join-Path $EvidenceDirectory 'roaming-return-readback.txt'
$returnImagePath = Join-Path $EvidenceDirectory 'roaming-return-frame.ppm'
foreach ($required in @($resultPath, $ttyPath, $outReadyPath,
        $outReadbackPath, $outImagePath, $returnReadyPath,
        $returnReadbackPath, $returnImagePath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1178 evidence is incomplete: $required"
    }
}

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = Get-Content -LiteralPath $ttyPath -Raw
$outReady = Get-Content -LiteralPath $outReadyPath -Raw
$returnReady = Get-Content -LiteralPath $returnReadyPath -Raw
$outReadback = Get-Content -LiteralPath $outReadbackPath -Raw
$returnReadback = Get-Content -LiteralPath $returnReadbackPath -Raw
$capturePattern = (
    'status=captured width=(?<width>[0-9]+) height=(?<height>[0-9]+) .*?' +
    'nonblack=(?<nonblack>[0-9]+).*?world_nonblack=(?<world>[0-9]+).*?' +
    'image_written=1 passed=1')
$outCapture = [regex]::Match($outReadback, $capturePattern)
$returnCapture = [regex]::Match($returnReadback, $capturePattern)
$routeOrdered = $tty -match (
    '(?s)OPENMW_PS3_WP965_MULTI_CELL_ROAMING_MOVE schema=1 ' +
    'stage=outbound_begin.*' +
    'OPENMW_PS3_WP965_MULTI_CELL_ROAMING_BOUNDARY schema=1 stage=outbound.*' +
    'OPENMW_PS3_WP965_MULTI_CELL_ROAMING_OUTBOUND_COMPLETE schema=1.*' +
    'OPENMW_PS3_WP965_MULTI_CELL_ROAMING_MOVE schema=1 stage=return_begin.*' +
    'OPENMW_PS3_WP965_MULTI_CELL_ROAMING_BOUNDARY schema=1 stage=return.*' +
    'OPENMW_PS3_WP965_MULTI_CELL_ROAMING_COMPLETE schema=1')
$noShortcut = $tty -match (
    'OPENMW_PS3_WP965_MULTI_CELL_ROAMING_COMPLETE schema=1 .*' +
    'direct_position_write=0 direct_teleport=0 console=0')
$outReadyMatch = [regex]::Match($outReady,
    'stage=outbound cell_x=15 cell_y=4 .*displacement=(?<distance>[0-9.]+)')
$returnReadyMatch = [regex]::Match($returnReady,
    'stage=return cell_x=16 cell_y=4 .*displacement=(?<distance>[0-9.]+)')
$outReadyValid = $outReadyMatch.Success
$returnReadyValid = $returnReadyMatch.Success
$outReported = $tty -match (
    'OPENMW_PS3_WP965_MULTI_CELL_ROAMING_READBACK schema=1 ' +
    'stage=outbound .*captured=1')
$returnReported = $tty -match (
    'OPENMW_PS3_WP965_MULTI_CELL_ROAMING_READBACK schema=1 ' +
    'stage=return .*captured=1')
$outHash = (Get-FileHash -LiteralPath $outImagePath `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$returnHash = (Get-FileHash -LiteralPath $returnImagePath `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$imagesVaried = $outHash -ne $returnHash
$fatalLines = @($tty -split "`r?`n" | Where-Object {
    $_ -match 'std::bad_alloc|Native UI packet rejected|Segmentation fault|Aborted|WP965_MULTI_CELL_ROAMING_FAIL'
})
$gatePassed = $routeOrdered -and $noShortcut `
    -and $outReadyValid -and $returnReadyValid `
    -and $outCapture.Success -and $returnCapture.Success `
    -and $outReported -and $returnReported -and $imagesVaried `
    -and $fatalLines.Count -eq 0

$fields = [ordered]@{
    work_package = 'WP-1178-NATIVE-MENU-MULTI-CELL-ROAMING'
    wp1178_base_runner_exit_code = $baseExitCode
    wp1178_route_ordered = $routeOrdered
    wp1178_no_position_write_teleport_or_console = $noShortcut
    wp1178_outbound_cell = '15,4'
    wp1178_return_cell = '16,4'
    wp1178_outbound_displacement = $(if ($outReadyValid) {
        [double]$outReadyMatch.Groups['distance'].Value } else { 0.0 })
    wp1178_return_displacement = $(if ($returnReadyValid) {
        [double]$returnReadyMatch.Groups['distance'].Value } else { 0.0 })
    wp1178_outbound_world_nonblack_pixels = $(if ($outCapture.Success) {
        [uint64]$outCapture.Groups['world'].Value } else { 0 })
    wp1178_return_world_nonblack_pixels = $(if ($returnCapture.Success) {
        [uint64]$returnCapture.Groups['world'].Value } else { 0 })
    wp1178_outbound_frame_sha256 = $outHash
    wp1178_return_frame_sha256 = $returnHash
    wp1178_readbacks_varied = $imagesVaried
    wp1178_fatal_lines = $fatalLines.Count
    wp1178_gate_passed = $gatePassed
    physical_ps3_evidence = $false
    hardware_test_requested = $false
    passed = $gatePassed
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText(
    $resultPath,
    ($result | ConvertTo-Json -Depth 10) + "`n",
    [Text.UTF8Encoding]::new($false))
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

Write-Output (('WP1178_MULTI_CELL route={0} shortcuts={1} outbound={2} ' +
    'return={3} varied={4} world_out={5} world_return={6} fatal={7} gate={8}') -f
    [int]$routeOrdered, [int]$noShortcut, [int]$outCapture.Success,
    [int]$returnCapture.Success, [int]$imagesVaried,
    $fields.wp1178_outbound_world_nonblack_pixels,
    $fields.wp1178_return_world_nonblack_pixels,
    $fatalLines.Count, [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
