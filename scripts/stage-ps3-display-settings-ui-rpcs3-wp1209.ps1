[CmdletBinding()]
param(
    [string] $OutputRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1209-ps3-display-settings-ui-rpcs3-v1'),
    [string] $BaseRoot = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1208-resolved-distant-model-cache-rpcs3-v1'),
    [string] $EbootPath = (Join-Path $PSScriptRoot `
        '..\artifacts\diagnostics\wp1209-ps3-display-settings-ui-nativepack-v1\EBOOT.BIN'),
    [string] $SourceLayout = `
        '\\wsl.localhost\Ubuntu-24.04\home\kevums\.cache\openmw-ps3\wp410-configure-through-icu-v2\source\files\data\mygui\openmw_settings_window.layout'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$BaseRoot = [IO.Path]::GetFullPath($BaseRoot)
$EbootPath = [IO.Path]::GetFullPath($EbootPath)
$expectedBaseManifest = `
    '7f654d602073a8eba002c166a384800bb570177d47251bf60a2627db90d651ce'
$expectedBaseEboot = `
    '7f0f1469ee2f436c29da473d4cfd39f7f8cb68b6228f485f8186ac80122f37fb'
$expectedEboot = `
    'ab9c18435a0c6888831a422c94a852d2fd26999c82486602df7780d4a89363d0'
$expectedLayout = `
    '8a10317543259992d399a02ef01677f1c35a1c92d9f4f396ee83f99041fa3c17'
$baseManifestPath = Join-Path $BaseRoot 'PAYLOAD-SHA256SUMS'
$baseEbootPath = Join-Path $BaseRoot 'stage\USRDIR\EBOOT.BIN'
$baseResultPath = Join-Path $BaseRoot 'result.json'
foreach ($required in @(
        $baseManifestPath, $baseEbootPath, $baseResultPath,
        $EbootPath, $SourceLayout)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "WP1209 staged input is missing: $required"
    }
}
if ((Get-FileHash -LiteralPath $baseManifestPath `
        -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseManifest `
        -or (Get-FileHash -LiteralPath $baseEbootPath `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaseEboot `
        -or (Get-FileHash -LiteralPath $EbootPath `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedEboot `
        -or (Get-FileHash -LiteralPath $SourceLayout `
            -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedLayout) {
    throw 'WP1209 staged input identity drifted'
}
$baseResult = Get-Content -LiteralPath $baseResultPath -Raw | ConvertFrom-Json
if ($baseResult.work_package `
        -ne 'WP-1208-RESOLVED-DISTANT-MODEL-CACHE-CANDIDATE' `
        -or -not [bool]$baseResult.resolved_distant_model_cache `
        -or [bool]$baseResult.physical_ps3_evidence) {
    throw 'WP1209 base-stage result identity drifted'
}
if (Test-Path -LiteralPath $OutputRoot) {
    throw "WP1209 output root already exists: $OutputRoot"
}

& robocopy $BaseRoot $OutputRoot /E /XJ /COPY:DAT /DCOPY:DAT `
    /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
$copyExitCode = $LASTEXITCODE
if ($copyExitCode -gt 7) {
    throw "WP1209 link-preserving stage copy failed: robocopy $copyExitCode"
}
$baseContentLink = Join-Path $BaseRoot `
    'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$stagedContentLink = Join-Path $OutputRoot `
    'stage\USRDIR\userdata\openmw\owned-goty-v1\content'
$baseLink = Get-Item -LiteralPath $baseContentLink -Force
if (-not ($baseLink.Attributes -band [IO.FileAttributes]::ReparsePoint) `
        -or @($baseLink.Target).Count -ne 1) {
    throw 'WP1209 base owner-content junction drifted'
}
if (Test-Path -LiteralPath $stagedContentLink) {
    throw 'WP1209 stage copy unexpectedly included the owner-content junction'
}
[void](New-Item -ItemType Junction -Path $stagedContentLink `
    -Target ([string]$baseLink.Target))
$stagedLink = Get-Item -LiteralPath $stagedContentLink -Force
if (-not ($stagedLink.Attributes -band [IO.FileAttributes]::ReparsePoint) `
        -or [string]$stagedLink.Target -ne [string]$baseLink.Target) {
    throw 'WP1209 stage did not preserve the owner-content junction'
}

$stage = Join-Path $OutputRoot 'stage'
$settingsPath = Join-Path $stage 'USRDIR\config\openmw\settings.cfg'
$layoutPath = Join-Path $stage `
    'USRDIR\openmw\resources\vfs\mygui\openmw_settings_window.layout'
$manifestPath = Join-Path $OutputRoot 'PAYLOAD-SHA256SUMS'
$resultPath = Join-Path $OutputRoot 'result.json'
$stagedEboot = Join-Path $stage 'USRDIR\EBOOT.BIN'
Copy-Item -LiteralPath $EbootPath -Destination $stagedEboot -Force
Copy-Item -LiteralPath $SourceLayout -Destination $layoutPath -Force
$ebootHash = (Get-FileHash -LiteralPath $stagedEboot `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$layoutHash = (Get-FileHash -LiteralPath $layoutPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()
$settingsHash = (Get-FileHash -LiteralPath $settingsPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()
if ($ebootHash -ne $expectedEboot -or $layoutHash -ne $expectedLayout) {
    throw 'WP1209 copied payload identity drifted'
}
$manifestLines = [Collections.Generic.List[string]]::new()
$manifestLines.AddRange([string[]]([IO.File]::ReadAllLines($manifestPath) |
    Where-Object {
        $_ -notmatch '  \./USRDIR/EBOOT\.BIN$' `
            -and $_ -notmatch '  \./USRDIR/openmw/resources/vfs/mygui/openmw_settings_window\.layout$'
    }))
$manifestLines.Add("$layoutHash  ./USRDIR/openmw/resources/vfs/mygui/openmw_settings_window.layout")
$manifestLines.Add("$ebootHash  ./USRDIR/EBOOT.BIN")
[IO.File]::WriteAllLines(
    $manifestPath, $manifestLines, [Text.UTF8Encoding]::new($false))
$manifestHash = (Get-FileHash -LiteralPath $manifestPath `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$updates = [ordered]@{
    work_package = 'WP-1209-PS3-DISPLAY-SETTINGS-UI-CANDIDATE'
    purpose = 'expose persistent PS3 display profile and stereo depth controls in the authoritative OpenMW Options window'
    source_work_package = 'WP-1208-RESOLVED-DISTANT-MODEL-CACHE-CANDIDATE'
    eboot_sha256 = $ebootHash
    eboot_bytes = (Get-Item -LiteralPath $stagedEboot).Length
    nativepack_source = 'wp1209-ps3-display-settings-ui-nativepack-v1'
    ps3_display_settings_ui = $true
    display_profile_choice_count = 5
    stereo_depth_minimum_step = 0
    stereo_depth_default_step = 10
    stereo_depth_maximum_step = 20
    stereo_depth_step_scale = 0.1
    settings_apply_after_restart = $true
    saved_selection_precedes_legacy_request_sentinels = $true
    layout_sha256 = $layoutHash
    settings_sha256 = $settingsHash
    payload_manifest_sha256 = $manifestHash
    production_policy_promoted = $false
    hardware_package_created = $false
    physical_ps3_evidence = $false
}
foreach ($update in $updates.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $update.Key `
        -NotePropertyValue $update.Value -Force
}
[IO.File]::WriteAllText(
    $resultPath,
    ($result | ConvertTo-Json -Depth 10) + "`n",
    [Text.UTF8Encoding]::new($false))

Write-Output (('WP1209_STAGE_COMPLETE output={0} layout={1} ' +
    'manifest={2} eboot={3} choices=5 depth_steps=21') -f
    $OutputRoot, $layoutHash, $manifestHash, $ebootHash)
