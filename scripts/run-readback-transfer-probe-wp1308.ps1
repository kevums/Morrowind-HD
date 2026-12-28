[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [string] $ProbeRoot = (Join-Path $PSScriptRoot '../artifacts/diagnostics/wp1308-readback-transfer-probe-v8'),
    [ValidatePattern('^[0-9a-f]{64}$')] [string] $ExpectedEbootSha256 = 'b829c88631e049a900353bcaaeffda6c794b52f8f2be2ebe4743f92626b9ff63',
    [ValidatePattern('^[0-9a-f]{64}$')] [string] $ExpectedSfoSha256 = 'af82786fe9fe96033c8d32e277ca381f84d4c9102245643fe222aa35af00da78',
    [ValidateSet(1308,1309)] [int] $WorkPackage = 1308,
    [ValidateRange(30,600)] [int] $TimeoutSeconds = 180
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if (Get-Process -Name rpcs3 -ErrorAction SilentlyContinue) { throw 'RPCS3 must be stopped' }
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$ProbeRoot = [IO.Path]::GetFullPath($ProbeRoot)
$eboot = Join-Path $ProbeRoot 'stage/USRDIR/EBOOT.BIN'
$expected = $ExpectedEbootSha256
if ((Get-FileHash -LiteralPath $eboot -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected) { throw 'Probe image changed' }
if ((Get-FileHash -LiteralPath (Join-Path $ProbeRoot 'stage/PARAM.SFO') -Algorithm SHA256).Hash.ToLowerInvariant() -ne $ExpectedSfoSha256) { throw 'Probe metadata changed' }
if (Test-Path -LiteralPath $EvidenceDirectory) { throw 'Evidence directory must be new' }
$rpcRoot = Split-Path -Parent $Rpcs3Exe
$configPath = Join-Path $rpcRoot 'config/config.yml'
if (-not (Test-Path -LiteralPath $configPath)) { $configPath = Join-Path $rpcRoot 'config.yml' }
$paths = [ordered]@{
    'config.yml' = $configPath
    'RPCS3.log' = Join-Path $rpcRoot 'log/RPCS3.log'
    'TTY.log' = Join-Path $rpcRoot 'log/TTY.log'
    'transfer-probe.txt' = Join-Path $rpcRoot "dev_hdd0/tmp/openmw_ps3_wp${WorkPackage}_transfer_probe.txt"
}
$backup = Join-Path $EvidenceDirectory 'pretest-backup'
[void](New-Item -ItemType Directory -Path $backup)
$saved = @{}
foreach ($entry in $paths.GetEnumerator()) {
    if (Test-Path -LiteralPath $entry.Value) {
        Copy-Item -LiteralPath $entry.Value -Destination (Join-Path $backup $entry.Key)
        $saved[$entry.Key] = (Get-FileHash -LiteralPath $entry.Value -Algorithm SHA256).Hash
    }
}
$process = $null
$timedOut = $false
$started = [DateTime]::UtcNow
try {
    $config = [IO.File]::ReadAllText($paths['config.yml'])
    if ([regex]::Matches($config, '(?m)^  PPU Decoder: [^\r\n]+\r?$').Count -ne 1) { throw 'Unexpected decoder configuration' }
    $config = [regex]::Replace($config, '(?m)^  PPU Decoder: [^\r\n]+(\r?)$', '  PPU Decoder: Interpreter (static)$1')
    [IO.File]::WriteAllText($paths['config.yml'], $config, [Text.UTF8Encoding]::new($false))
    Copy-Item -LiteralPath $paths['config.yml'] -Destination (Join-Path $EvidenceDirectory 'effective-config.yml')
    foreach ($key in @('RPCS3.log','TTY.log','transfer-probe.txt')) {
        if (Test-Path -LiteralPath $paths[$key]) { Remove-Item -LiteralPath $paths[$key] -Force }
    }
    $process = Start-Process -FilePath $Rpcs3Exe -WorkingDirectory $rpcRoot `
        -ArgumentList @('--no-gui', ('"' + $eboot + '"')) -PassThru -WindowStyle Hidden
    $timedOut = -not $process.WaitForExit($TimeoutSeconds * 1000)
    if ($timedOut) { Stop-Process -Id $process.Id -Force; $process.WaitForExit() }
}
finally {
    if ($null -ne $process -and -not $process.HasExited) { Stop-Process -Id $process.Id -Force; $process.WaitForExit() }
    foreach ($entry in $paths.GetEnumerator()) {
        if ($entry.Key -ne 'config.yml' -and (Test-Path -LiteralPath $entry.Value)) {
            Copy-Item -LiteralPath $entry.Value -Destination (Join-Path $EvidenceDirectory $entry.Key)
        }
        if ($saved.ContainsKey($entry.Key)) {
            Copy-Item -LiteralPath (Join-Path $backup $entry.Key) -Destination $entry.Value -Force
        } elseif (Test-Path -LiteralPath $entry.Value) {
            Remove-Item -LiteralPath $entry.Value -Force
        }
    }
}
$restored = @($paths.Keys | Where-Object {
    if ($saved.ContainsKey($_)) {
        -not (Test-Path -LiteralPath $paths[$_]) -or (Get-FileHash -LiteralPath $paths[$_] -Algorithm SHA256).Hash -ne $saved[$_]
    } else { Test-Path -LiteralPath $paths[$_] }
}).Count -eq 0
$reportPath = Join-Path $EvidenceDirectory 'transfer-probe.txt'
$report = if (Test-Path -LiteralPath $reportPath) { Get-Content -LiteralPath $reportPath -Raw } else { '' }
$modeRows = @([regex]::Matches($report, "(?m)^OPENMW_PS3_WP${WorkPackage}_TRANSFER_MODE [^\r\n]+") | ForEach-Object {
    $row = [ordered]@{}
    foreach ($field in [regex]::Matches($_.Value, '(\w+)=([^ ]+)')) { $row[$field.Groups[1].Value] = $field.Groups[2].Value }
    [pscustomobject]$row
})
$expectedModes = @('image_backend','image_finish','raw_backend','raw_finish','image_backend_preflush')
if ($WorkPackage -eq 1309) { $expectedModes = @('gpu_image_backend','gpu_image_finish','gpu_image_prefinish','gpu_raw_backend','gpu_raw_finish','gpu_image_preflush','gpu_image_raw_pair') }
$observedModes = @($modeRows | ForEach-Object { $_.mode })
$modeNamesMatch = ($observedModes -join ',') -ceq ($expectedModes -join ',')
$failedModes = @($modeRows | Where-Object { $_.passed -ne '1' }).Count
$complete = $report -match "OPENMW_PS3_WP${WorkPackage}_TRANSFER_DONE schema=1 modes=$($expectedModes.Count) failed_modes=$failedModes complete=1" `
    -and $modeNamesMatch -and @($modeRows | Where-Object { $_.checked -ne '7372800' }).Count -eq 0
$rpcText = Get-Content -LiteralPath (Join-Path $EvidenceDirectory 'RPCS3.log') -Raw
$staticDecoder = $rpcText -match 'PPU Decoder: Interpreter \(static\)'
$guestExitedZero = $rpcText -match '_sys_process_exit\(status=0,'
$faults = @($rpcText -split "`r?`n" | Where-Object { $_ -match 'CELL_ENOMEM|PPU Trap!|Emulation has been frozen|Access violation|Fatal error:' })
$result = [ordered]@{
    work_package = "WP-$WorkPackage"; eboot_sha256 = $expected; timed_out = $timedOut
    elapsed_seconds = [Math]::Round(([DateTime]::UtcNow - $started).TotalSeconds,3)
    original_files_restored = $restored; complete = $complete; modes = $modeRows
    all_modes_pixels_match = ($complete -and $failedModes -eq 0)
    static_decoder_observed = $staticDecoder; guest_exited_zero = $guestExitedZero; faults = $faults
    physical_ps3_evidence = $false; game_renderer_changed = $false
}
[IO.File]::WriteAllText((Join-Path $EvidenceDirectory 'result.json'), ($result | ConvertTo-Json -Depth 7) + "`n", [Text.UTF8Encoding]::new($false))
$result | ConvertTo-Json -Depth 7
# A completed differential comparison may legitimately find pixel mismatches;
# consumers must inspect all_modes_pixels_match separately from execution.
if (-not $complete -or -not $restored -or $timedOut -or -not $staticDecoder -or -not $guestExitedZero -or $faults.Count -ne 0) { exit 1 }
