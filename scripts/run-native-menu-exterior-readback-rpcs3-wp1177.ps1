[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [Parameter(Mandatory = $true)] [string] $StageRoot,
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 1200,
    [ValidateRange(30, 1200)] [int] $PostSessionGraceSeconds = 1000,
    [string] $ExpectedWorkPackage = 'WP-1177-NATIVE-MENU-EXTERIOR-READBACK',
    [string] $ExpectedEbootSha256 = `
        '31f3c1af4c4a0e175aa819afd62088f8c803229758961758455d87da7e36fc22',
    [ValidatePattern('^WP-[0-9]+$')]
    [string] $RunnerWorkPackage = 'WP-1177',
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 0,
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$identityPath = Join-Path $StageRoot 'result.json'
$eboot = Join-Path $StageRoot 'stage\USRDIR\EBOOT.BIN'
$expectedEboot = $ExpectedEbootSha256.ToLowerInvariant()
foreach ($required in @($Rpcs3Exe, $identityPath, $eboot)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1177 input is missing: $required"
    }
}
$identity = Get-Content -LiteralPath $identityPath -Raw | ConvertFrom-Json
if ($identity.work_package -ne $ExpectedWorkPackage `
        -or -not [bool]$identity.initial_wp800_readback_retained `
        -or -not [bool]$identity.wp961_exterior_readback_required `
        -or [bool]$identity.physical_ps3_evidence `
        -or [bool]$identity.hardware_test_requested `
        -or (Get-FileHash -LiteralPath $eboot `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1177 stage identity drifted'
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$guestTmp = Join-Path $rpcs3Root 'dev_hdd0\tmp'
$wp1177Files = [ordered]@{
    'openmw_ps3_wp961_door_transition_ready.txt' = `
        'openmw_ps3_wp961_door_transition_ready.txt'
    'openmw_ps3_wp961_door_transition_readback.txt' = `
        'openmw_ps3_wp961_door_transition_readback.txt'
    'openmw_ps3_wp961_door_transition_frame.ppm' = `
        'openmw_ps3_wp961_door_transition_frame.ppm'
}
New-Item -ItemType Directory -Path $guestTmp -Force | Out-Null
foreach ($name in $wp1177Files.Keys) {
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
    '-ExpectedWorkPackage', $ExpectedWorkPackage,
    '-ExpectedEbootSha256', $expectedEboot,
    '-RunnerWorkPackage', $RunnerWorkPackage,
    '-PpuDecoder', $PpuDecoder,
    '-MaxLlvmCompileThreads', $MaxLlvmCompileThreads,
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds
)
if ($ShowWindow) {
    $arguments += '-ShowWindow'
}
$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

foreach ($entry in $wp1177Files.GetEnumerator()) {
    $source = Join-Path $guestTmp $entry.Key
    if (Test-Path -LiteralPath $source -PathType Leaf) {
        Copy-Item -LiteralPath $source `
            -Destination (Join-Path $EvidenceDirectory $entry.Value) -Force
    }
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
$readyPath = Join-Path $EvidenceDirectory `
    'openmw_ps3_wp961_door_transition_ready.txt'
$readbackPath = Join-Path $EvidenceDirectory `
    'openmw_ps3_wp961_door_transition_readback.txt'
$imagePath = Join-Path $EvidenceDirectory `
    'openmw_ps3_wp961_door_transition_frame.ppm'
foreach ($required in @($resultPath, $ttyPath, $readyPath, $readbackPath, $imagePath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1177 evidence is incomplete: $required"
    }
}

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = Get-Content -LiteralPath $ttyPath -Raw
$ready = Get-Content -LiteralPath $readyPath -Raw
$readback = Get-Content -LiteralPath $readbackPath -Raw
$capture = [regex]::Match($readback,
    'status=captured width=(?<width>[0-9]+) height=(?<height>[0-9]+) .*?' +
    'nonblack=(?<nonblack>[0-9]+).*?world_nonblack=(?<world>[0-9]+).*?' +
    'image_written=1 passed=1')
$orderedControllerRoute = $tty -match (
    '(?s)OPENMW_PS3_WP961_DOOR_ACTION schema=1 stage=press.*' +
    'OPENMW_PS3_WP961_DOOR_ACTION schema=1 stage=release.*' +
    'OPENMW_PS3_WP961_DOOR_ACTION schema=1 stage=complete')
$destinationReady = $ready -match (
    'destination_type=exterior grid_x=16 grid_y=4')
$exteriorLoaded = $tty -match 'Loading cell Azura''s Coast Region \(16, 4\)'
$captureReported = $tty -match (
    'OPENMW_PS3_WP961_DOOR_READBACK schema=1 buffer=[01] captured=1')
$retained = $tty -match (
    'OPENMW_PS3_NATIVE_WORLD_READBACK_RETAIN schema=1 .*reason=wp961_door_transition')
$fatalLines = @($tty -split "`r?`n" | Where-Object {
    $_ -match 'std::bad_alloc|Native UI packet rejected|Segmentation fault|Aborted'
})
$gatePassed = $orderedControllerRoute -and $destinationReady `
    -and $exteriorLoaded -and $captureReported -and $retained `
    -and $capture.Success -and $fatalLines.Count -eq 0

$fields = [ordered]@{
    work_package = $ExpectedWorkPackage
    wp1177_base_runner_exit_code = $baseExitCode
    wp1177_initial_readback_retained = $retained
    wp1177_ordered_controller_route = $orderedControllerRoute
    wp1177_destination_ready = $destinationReady
    wp1177_exterior_loaded = $exteriorLoaded
    wp1177_readback_reported = $captureReported
    wp1177_readback_width = $(if ($capture.Success) {
        [int]$capture.Groups['width'].Value } else { 0 })
    wp1177_readback_height = $(if ($capture.Success) {
        [int]$capture.Groups['height'].Value } else { 0 })
    wp1177_readback_nonblack_pixels = $(if ($capture.Success) {
        [uint64]$capture.Groups['nonblack'].Value } else { 0 })
    wp1177_readback_world_nonblack_pixels = $(if ($capture.Success) {
        [uint64]$capture.Groups['world'].Value } else { 0 })
    wp1177_fatal_lines = $fatalLines.Count
    wp1177_gate_passed = $gatePassed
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

Write-Output (('WP1177_EXTERIOR_READBACK retained={0} route={1} ' +
    'destination={2} loaded={3} capture={4} world_nonblack={5} ' +
    'fatal={6} gate={7}') -f
    [int]$retained, [int]$orderedControllerRoute, [int]$destinationReady,
    [int]$exteriorLoaded, [int]$capture.Success,
    $fields.wp1177_readback_world_nonblack_pixels, $fatalLines.Count,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
