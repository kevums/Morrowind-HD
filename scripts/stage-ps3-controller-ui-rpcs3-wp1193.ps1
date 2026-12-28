[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1193-ps3-controller-ui-rpcs3-v2'),
    [string] $BaseRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1193-ps3-controller-ui-hardware-save-safe-v2'),
    [string] $OwnerContentRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1192-shared-water-frames-direct-save-rpcs3\stage\USRDIR\userdata\openmw\owned-goty-v1\content')
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$BaseRoot = [IO.Path]::GetFullPath($BaseRoot)
$OwnerContentRoot = [IO.Path]::GetFullPath($OwnerContentRoot)
$expectedManifest = `
    '5ac98d059ae63a4a4098ae68a1e65d513f42881a21a973afe9b9b74377efcad5'
$expectedEboot = `
    '5a127413ad140dbceec5bf2f11a6a1b90fcc4ef21fce85f08af6777a1dd67b82'

foreach ($required in @(
        (Join-Path $BaseRoot 'result.json'),
        (Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS'),
        (Join-Path $BaseRoot 'stage\USRDIR\EBOOT.BIN'),
        (Join-Path $OwnerContentRoot 'Morrowind.esm'),
        (Join-Path $OwnerContentRoot 'Morrowind.bsa'))) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1193 RPCS3 staging input is missing: $required"
    }
}
if ((Get-FileHash -LiteralPath (Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS') `
        -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedManifest `
        -or (Get-FileHash -LiteralPath `
            (Join-Path $BaseRoot 'stage\USRDIR\EBOOT.BIN') `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot) {
    throw 'WP1193 RPCS3 staging inputs drifted'
}
if (Test-Path -LiteralPath $OutputRoot) {
    throw "WP1193 RPCS3 output must not already exist: $OutputRoot"
}

New-Item -ItemType Directory -Path $OutputRoot | Out-Null
Copy-Item -Path (Join-Path $BaseRoot '*') -Destination $OutputRoot `
    -Recurse -Force
$contentLink = Join-Path $OutputRoot `
    'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
New-Item -ItemType Directory -Path (Split-Path -Parent $contentLink) `
    -Force | Out-Null
$link = New-Item -ItemType Junction -Path $contentLink `
    -Target $OwnerContentRoot
$resolvedTarget = [IO.Path]::GetFullPath([string]@($link.Target)[0])
if ($link.LinkType -ne 'Junction' -or -not $resolvedTarget.Equals(
        $OwnerContentRoot, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'WP1193 owner-content junction drifted'
}

$resultPath = Join-Path $OutputRoot 'result.json'
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1193-PS3-CONTROLLER-UI-RPCS3'
    source_work_package = 'WP-1193-PS3-CONTROLLER-UI-HARDWARE'
    native_menu_action_trace = $true
    ps3_controller_presentation_required = $true
    parked_wp1183_included = $false
    physical_ps3_evidence = $false
    hardware_test_requested = $false
    owner_content_linked_for_local_rpcs3 = $true
    owner_content_included_in_hardware_update = $false
}
foreach ($update in $updates.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $update.Key `
        -NotePropertyValue $update.Value -Force
}
[IO.File]::WriteAllText(
    $resultPath,
    ($result | ConvertTo-Json -Depth 10) + "`n",
    [Text.UTF8Encoding]::new($false))

Write-Output (('WP1193_RPCS3_STAGE_COMPLETE output={0} owner_content={1} ' +
    'eboot={2}') -f $OutputRoot, $OwnerContentRoot, $expectedEboot)
