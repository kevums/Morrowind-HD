[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [string] $StageRoot = (Join-Path $PSScriptRoot '../artifacts/diagnostics/wp1307-texture-pair-lifetime-rpcs3-v1'),
    [ValidateSet(1307,1309)] [int] $WorkPackage = 1307,
    [ValidatePattern('^[0-9a-f]{64}$')] [string] $ExpectedEbootSha256 = '3d49a6465efadbe14ad9755a859af315f732dcd0cd44dd6341d76abf88389bc7'
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
. (Join-Path $PSScriptRoot 'rpcs3-process-guard.ps1')
Assert-Rpcs3ExecutableStopped -Rpcs3Exe $Rpcs3Exe
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
if (Test-Path -LiteralPath $EvidenceDirectory) { throw 'Evidence must be new' }
$inputRoot = Join-Path (Split-Path -Parent $Rpcs3Exe) 'config/input_configs'
$activePath = Join-Path $inputRoot 'active_input_configurations.yml'
$template = Join-Path $inputRoot 'global/Default.yml'
$profileName = "WP$WorkPackage-" + [guid]::NewGuid().ToString('N')
$profilePath = Join-Path $inputRoot "global/$profileName.yml"
$activeBytes = [IO.File]::ReadAllBytes($activePath)
$activeBefore = (Get-FileHash -LiteralPath $activePath -Algorithm SHA256).Hash
$templateBefore = (Get-FileHash -LiteralPath $template -Algorithm SHA256).Hash
$activeText = [Text.UTF8Encoding]::new($false).GetString($activeBytes)
if ([regex]::Matches($activeText, '(?m)^  global: Default\r?$').Count -ne 1) {
    throw 'Expected the known Default global profile'
}
$envBeforeInput = $env:OPENMW_PS3_EXTERIOR_PAD_PROFILE_INPUT
$envBeforeOutput = $env:OPENMW_PS3_EXTERIOR_PAD_PROFILE_OUTPUT
$runnerExit = 1
try {
    $env:OPENMW_PS3_EXTERIOR_PAD_PROFILE_INPUT = $template
    $env:OPENMW_PS3_EXTERIOR_PAD_PROFILE_OUTPUT = $profilePath
    [IO.File]::WriteAllText($activePath,
        $activeText.Replace('global: Default', "global: $profileName"), [Text.UTF8Encoding]::new($false))
    & (Join-Path $PSScriptRoot 'run-nearby-fog-baseline-rpcs3-wp1297.ps1') `
        -Rpcs3Exe $Rpcs3Exe -StageRoot $StageRoot -EvidenceDirectory $EvidenceDirectory `
        -TimeoutSeconds 480 -PostSessionGraceSeconds 300 -PadProfile $profileName `
        -ExpectedEbootSha256 $ExpectedEbootSha256 `
        -ExpectedWorkPackage "WP-$WorkPackage-NEARBY-RENDER-CENSUS" -RunnerWorkPackage "WP-$WorkPackage" `
        -AnalysisOutputName "wp$WorkPackage-nearby-result.json" -DiagnosticCensus
    $runnerExit = $LASTEXITCODE
}
finally {
    [IO.File]::WriteAllBytes($activePath, $activeBytes)
    $env:OPENMW_PS3_EXTERIOR_PAD_PROFILE_INPUT = $envBeforeInput
    $env:OPENMW_PS3_EXTERIOR_PAD_PROFILE_OUTPUT = $envBeforeOutput
    if (Test-Path -LiteralPath $profilePath) {
        if (Test-Path -LiteralPath $EvidenceDirectory) {
            Copy-Item -LiteralPath $profilePath -Destination (Join-Path $EvidenceDirectory 'virtual-pad-profile.yml')
        }
        Remove-Item -LiteralPath $profilePath -Force
    }
}
$restored = (Get-FileHash -LiteralPath $activePath -Algorithm SHA256).Hash -eq $activeBefore `
    -and (Get-FileHash -LiteralPath $template -Algorithm SHA256).Hash -eq $templateBefore
$helperText = Get-Content -LiteralPath (Join-Path $EvidenceDirectory 'vgamepad-exterior.out') -Raw
$slot = [regex]::Match($helperText, 'WP1307_EXTERIOR_PAD_PROFILE user_index=([0-3]) rpc_pad=([1-4])')
$rpcLog = Get-Content -LiteralPath (Join-Path $EvidenceDirectory 'RPCS3.log') -Raw
$mappingObserved = $slot.Success -and [int]$slot.Groups[2].Value -eq 1 + [int]$slot.Groups[1].Value `
    -and $rpcLog.Contains('Device: "XInput Pad #' + $slot.Groups[2].Value + '"')
$audit = [ordered]@{
    restored = $restored
    active_config_sha256 = $activeBefore.ToLowerInvariant()
    default_profile_sha256 = $templateBefore.ToLowerInvariant()
    virtual_user_index = if ($slot.Success) { [int]$slot.Groups[1].Value } else { $null }
    virtual_pad_profile_loaded = $mappingObserved
    temporary_profile_removed = -not (Test-Path -LiteralPath $profilePath)
    base_exit_code = $runnerExit
    passed = $restored -and $mappingObserved -and $runnerExit -eq 0
}
[IO.File]::WriteAllText((Join-Path $EvidenceDirectory "wp$WorkPackage-pad-profile-audit.json"),
    ($audit | ConvertTo-Json) + "`n", [Text.UTF8Encoding]::new($false))
$audit | ConvertTo-Json
if (-not $audit.passed) { exit 1 }
