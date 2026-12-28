[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1297-nearby-fog-baseline-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')] [string] $PadProfile = 'Default',
    [ValidateRange(120,1200)] [int] $TimeoutSeconds = 480,
    [ValidateRange(60,1200)] [int] $PostSessionGraceSeconds = 300,
    [ValidatePattern('^[0-9a-f]{64}$')] [string] $ExpectedEbootSha256 = '8b5292296f4b84402fae3d20289d4cc6700602e789072c207de410a186b3ea26',
    [ValidatePattern('^WP-[0-9]+(-[A-Z0-9]+)*$')] [string] $ExpectedWorkPackage = 'WP-1297-NEARBY-FOG-BASELINE',
    [ValidatePattern('^WP-[0-9]+$')] [string] $RunnerWorkPackage = 'WP-1297',
    [ValidatePattern('^wp[0-9]+-[a-z0-9-]+\.json$')] [string] $AnalysisOutputName = 'wp1297-nearby-result.json',
    [switch] $DiagnosticCensus
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
. (Join-Path $PSScriptRoot 'rpcs3-process-guard.ps1')
Assert-Rpcs3ExecutableStopped -Rpcs3Exe $Rpcs3Exe
if (Test-Path -LiteralPath $EvidenceDirectory) { throw 'Evidence directory must be new' }
$stage = Get-Content (Join-Path $StageRoot 'result.json') -Raw | ConvertFrom-Json
$settingsPath = Join-Path $StageRoot 'stage/USRDIR/config/openmw/settings.cfg'
if ($stage.work_package -ne $ExpectedWorkPackage -or -not $stage.nearby_baseline_fixture `
        -or -not $stage.full_goty_fixture -or $stage.distant_terrain_enabled -or $stage.object_paging_enabled `
        -or (Get-FileHash $settingsPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $stage.settings_sha256) {
    throw 'WP1297 nearby fixture identity drifted'
}
$helper = Join-Path $PSScriptRoot 'wp1194-vgamepad-exterior-entry.py'
if ((Get-FileHash $helper -Algorithm SHA256).Hash.ToLowerInvariant() -ne 'e0bac36a960d61bc2c0c2f931f279ae73677e309a804a659dc5a9bdd628ba58c') {
    throw 'WP1297 readiness helper changed'
}
$recordPath = Join-Path (Split-Path -Parent $Rpcs3Exe) 'dev_hdd0/home/00000001/savedata/OPENMWPS3-INPUT/INPUTCFG'
$original = [IO.File]::ReadAllBytes($recordPath)
$originalHash = (Get-FileHash $recordPath -Algorithm SHA256).Hash.ToLowerInvariant()
$baseExit = 1
$display = $null
$quality = $null
$guestTmp = Join-Path (Split-Path -Parent $Rpcs3Exe) 'dev_hdd0/tmp'
$extraTraceNames = if ($DiagnosticCensus) {
    @('openmw_ps3_wp1298_nearby_readback.txt','openmw_ps3_wp1298_nearby_frame.ppm')
} else { @() }
$extraTraceBackup = @{}
try {
    foreach ($name in $extraTraceNames) {
        $path = Join-Path $guestTmp $name
        if (Test-Path -LiteralPath $path) {
            $extraTraceBackup[$name] = [IO.File]::ReadAllBytes($path)
            Remove-Item -LiteralPath $path -Force
        }
    }
    $qualityText = & python (Join-Path $PSScriptRoot '../tools/write_ps3_pregame_quality_record_wp1197.py') `
        --input $recordPath --output $recordPath --preset balanced
    if ($LASTEXITCODE -ne 0) { throw 'Could not set Balanced quality' }
    $quality = $qualityText | ConvertFrom-Json
    $displayText = & python (Join-Path $PSScriptRoot '../tools/write_ps3_pregame_display_record_wp1209.py') `
        --input $recordPath --output $recordPath --profile 720p60 --depth-step 10
    if ($LASTEXITCODE -ne 0) { throw 'Could not set mono 720p' }
    $display = $displayText | ConvertFrom-Json
    if ($quality.quality_code -ne 1 -or $display.profile_code -ne 0) { throw 'Saved profile audit failed' }
    $start = [Diagnostics.ProcessStartInfo]::new()
    $start.FileName = (Get-Process -Id $PID).Path
    $start.UseShellExecute = $false
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    $start.Environment['OPENMW_PS3_EXTERIOR_WAIT_FOR_WORLD'] = '1'
    foreach ($argument in @('-NoProfile','-ExecutionPolicy','Bypass','-File',
            (Join-Path $PSScriptRoot 'run-current-land-water-rpcs3-wp1194.ps1'),
            '-Rpcs3Exe',$Rpcs3Exe,'-StageRoot',$StageRoot,'-EvidenceDirectory',$EvidenceDirectory,
            '-PadProfile',$PadProfile,
            '-TimeoutSeconds',[string]$TimeoutSeconds,'-PostSessionGraceSeconds',[string]$PostSessionGraceSeconds,
            '-ExpectedWorkPackage',$ExpectedWorkPackage,'-RunnerWorkPackage',$RunnerWorkPackage,
            '-ExpectedEbootSha256',$ExpectedEbootSha256,
            '-ExpectedDistantTerrain','false')) {
        [void]$start.ArgumentList.Add([string]$argument)
    }
    $process = [Diagnostics.Process]::Start($start)
    $stdout = $process.StandardOutput.ReadToEndAsync()
    $stderr = $process.StandardError.ReadToEndAsync()
    $process.WaitForExit()
    $baseExit = $process.ExitCode
    Write-Output $stdout.GetAwaiter().GetResult()
    $errorText = $stderr.GetAwaiter().GetResult()
    if ($errorText) { Write-Error $errorText -ErrorAction Continue }
}
finally {
    [IO.File]::WriteAllBytes($recordPath,$original)
    foreach ($name in $extraTraceNames) {
        $path = Join-Path $guestTmp $name
        if ((Test-Path -LiteralPath $path) -and (Test-Path -LiteralPath $EvidenceDirectory)) {
            Copy-Item -LiteralPath $path -Destination (Join-Path $EvidenceDirectory $name)
        }
        if ($extraTraceBackup.ContainsKey($name)) { [IO.File]::WriteAllBytes($path,$extraTraceBackup[$name]) }
        elseif (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Force }
    }
}
$restoredHash = (Get-FileHash $recordPath -Algorithm SHA256).Hash.ToLowerInvariant()
$recordAudit = [ordered]@{
    original_sha256 = $originalHash
    restored_sha256 = $restoredHash
    restored = $restoredHash -eq $originalHash
    display = $display
    quality = $quality
}
[IO.File]::WriteAllText((Join-Path $EvidenceDirectory 'wp1297-record-audit.json'),
    ($recordAudit|ConvertTo-Json -Depth 5)+"`n",[Text.UTF8Encoding]::new($false))
$analysisArgs = @('--stage',$StageRoot,'--evidence',$EvidenceDirectory,'--base-exit-code',[string]$baseExit,
    '--expected-eboot',$ExpectedEbootSha256,'--expected-work-package',$ExpectedWorkPackage,'--output-name',$AnalysisOutputName)
if ($DiagnosticCensus) { $analysisArgs += '--census' }
& python (Join-Path $PSScriptRoot '../tools/analyze_nearby_baseline_wp1297.py') @analysisArgs
exit $LASTEXITCODE
