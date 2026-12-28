[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [Parameter(Mandatory = $true)] [string] $ProbeRoot,
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [Parameter(Mandatory = $true)] [ValidatePattern('^[0-9a-f]{64}$')] [string] $ExpectedEbootSha256,
    [Parameter(Mandatory = $true)] [ValidatePattern('^[0-9a-f]{64}$')] [string] $ExpectedSfoSha256,
    [Parameter(Mandatory = $true)] [ValidateSet(0,2,4)] [int] $Profile,
    [switch] $ReadDepthBuffer,
    [switch] $WriteDepthBuffer,
    [switch] $ReadColorBuffers,
    [ValidateSet('DepthTargets', 'ColorVisibility')] [string] $ProbeKind = 'DepthTargets',
    [ValidateRange(1,64)] [int] $ColorCases = 12,
    [ValidateSet('Async Recompiler with Shader Interpreter', 'Legacy Recompiler (single-threaded)', 'Shader Interpreter only')]
    [string] $ShaderMode = 'Async Recompiler with Shader Interpreter',
    [ValidateRange(30,600)] [int] $TimeoutSeconds = 180
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'rpcs3-process-guard.ps1')
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
Assert-Rpcs3ExecutableStopped -Rpcs3Exe $Rpcs3Exe
$ProbeRoot = [IO.Path]::GetFullPath($ProbeRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
function Hash-File([string] $Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
$eboot = Join-Path $ProbeRoot 'stage/USRDIR/EBOOT.BIN'
$sfo = Join-Path $ProbeRoot 'stage/PARAM.SFO'
if ((Hash-File $eboot) -ne $ExpectedEbootSha256 -or (Hash-File $sfo) -ne $ExpectedSfoSha256) { throw 'Probe identity changed' }
if (Test-Path -LiteralPath $EvidenceDirectory) { throw 'Evidence directory must be new' }
$rpcRoot = Split-Path -Parent $Rpcs3Exe
$paths = [ordered]@{
    'config.yml' = Join-Path $rpcRoot 'config/config.yml'
    'RPCS3.log' = Join-Path $rpcRoot 'log/RPCS3.log'
    'TTY.log' = Join-Path $rpcRoot 'log/TTY.log'
}
$backup = Join-Path $EvidenceDirectory 'pretest-backup'
[void](New-Item -ItemType Directory -Path $backup)
$saved = @{}
foreach ($entry in $paths.GetEnumerator()) {
    if (Test-Path -LiteralPath $entry.Value) {
        Copy-Item -LiteralPath $entry.Value -Destination (Join-Path $backup $entry.Key)
        $saved[$entry.Key] = Hash-File $entry.Value
    }
}
$process = $null
$timedOut = $false
$started = [DateTime]::UtcNow
try {
    $config = [IO.File]::ReadAllText($paths['config.yml'])
    $values = [ordered]@{
        'PPU Decoder' = 'Interpreter (static)'
        'Resolution' = $(if ($Profile -eq 4) { '1920x1080' } else { '1280x720' })
        '3D Display Enabled' = $(if ($Profile -eq 2) { 'true' } else { 'false' })
        'Read Depth Buffer' = $(if ($ReadDepthBuffer) { 'true' } else { 'false' })
        'Write Depth Buffer' = $(if ($WriteDepthBuffer) { 'true' } else { 'false' })
        'Read Color Buffers' = $(if ($ReadColorBuffers) { 'true' } else { 'false' })
        'Shader Mode' = $ShaderMode
    }
    foreach ($entry in $values.GetEnumerator()) {
        $pattern = '(?m)^  ' + [regex]::Escape($entry.Key) + ': [^\r\n]+(\r?)$'
        if ([regex]::Matches($config, $pattern).Count -ne 1) { throw "Unexpected configuration field $($entry.Key)" }
        $config = [regex]::Replace($config, $pattern, ('  ' + $entry.Key + ': ' + $entry.Value + '$1'))
    }
    [IO.File]::WriteAllText($paths['config.yml'], $config, [Text.UTF8Encoding]::new($false))
    Copy-Item -LiteralPath $paths['config.yml'] -Destination (Join-Path $EvidenceDirectory 'effective-config.yml')
    foreach ($key in @('RPCS3.log','TTY.log')) {
        if (Test-Path -LiteralPath $paths[$key]) { Remove-Item -LiteralPath $paths[$key] }
    }
    $process = Start-Process -FilePath $Rpcs3Exe -WorkingDirectory $rpcRoot `
        -ArgumentList @('--no-gui', ('"' + $eboot + '"')) -PassThru -WindowStyle Hidden
    $nextProgress = 30
    while (-not $process.HasExited) {
        $elapsed = ([DateTime]::UtcNow - $started).TotalSeconds
        if ($elapsed -ge $TimeoutSeconds) { $timedOut = $true; break }
        if ($elapsed -ge $nextProgress) {
            Write-Host "WP1326_PROBE_PROGRESS profile=$Profile elapsed=$nextProgress pid=$($process.Id)"
            $nextProgress += 30
        }
        Start-Sleep -Milliseconds 250
        $process.Refresh()
    }
}
finally {
    if ($null -ne $process) {
        if (-not $process.HasExited) { Stop-Process -Id $process.Id -Force }
        $process.WaitForExit()
        # Release the process handle before enumerating: Windows can otherwise
        # expose the exited process with an unavailable executable path.
        $process.Dispose()
    }
    # A separate instance cannot authorize reading/restoring this instance's files.
    Assert-Rpcs3ExecutableStopped -Rpcs3Exe $Rpcs3Exe
    foreach ($entry in $paths.GetEnumerator()) {
        if ($entry.Key -ne 'config.yml' -and (Test-Path -LiteralPath $entry.Value)) {
            Copy-Item -LiteralPath $entry.Value -Destination (Join-Path $EvidenceDirectory $entry.Key)
        }
        if ($saved.ContainsKey($entry.Key)) {
            Copy-Item -LiteralPath (Join-Path $backup $entry.Key) -Destination $entry.Value -Force
        } elseif (Test-Path -LiteralPath $entry.Value) { Remove-Item -LiteralPath $entry.Value }
    }
}
$restored = @($paths.Keys | Where-Object {
    if ($saved.ContainsKey($_)) { -not (Test-Path -LiteralPath $paths[$_]) -or (Hash-File $paths[$_]) -ne $saved[$_] }
    else { Test-Path -LiteralPath $paths[$_] }
}).Count -eq 0
$tty = Get-Content -LiteralPath (Join-Path $EvidenceDirectory 'TTY.log') -Raw
$rpc = Get-Content -LiteralPath (Join-Path $EvidenceDirectory 'RPCS3.log') -Raw
$rowMarker = if ($ProbeKind -eq 'ColorVisibility') { 'OPENMW_PS3_WP1328_COLOR_RESULT' } else { 'OPENMW_PS3_WP1326_DEPTH_RESULT' }
$rows = @([regex]::Matches($tty, ('(?m)^' + $rowMarker + ' [^\r\n]+')) | ForEach-Object {
    $row = [ordered]@{}
    foreach ($field in [regex]::Matches($_.Value, '(\w+)=([^ \r\n]+)')) { $row[$field.Groups[1].Value] = $field.Groups[2].Value }
    [pscustomobject]$row
})
$views = if ($Profile -eq 0) { 1 } else { 2 }
$lastCase = if ($ProbeKind -eq 'ColorVisibility') { $ColorCases - 1 } else { 3 }
$expectedOrder = @(foreach ($scenario in 0..$lastCase) { foreach ($eye in 0..($views - 1)) { "$scenario/$eye" } })
$actualOrder = @($rows | ForEach-Object {
    if ($ProbeKind -eq 'ColorVisibility') { "$($_.case)/$($_.eye)" } else { "$($_.scenario)/$($_.eye)" }
})
$dimensions = if ($Profile -eq 4) { '960x1080' } else { '1280x720' }
$depthBytes = if ($Profile -eq 0) { '7372800' } elseif ($Profile -eq 2) { '11059200' } else { '12441600' }
$endStage = if ($ProbeKind -eq 'ColorVisibility') { 'color_visibility' } else { 'depth_targets' }
$complete = $tty -match "OPENMW_PS3_WP1326_PROBE_BEGIN profile=$Profile" `
    -and $tty -match ('OPENMW_PS3_WP1326_PROBE_END passed=1 stage=' + $endStage) `
    -and ($actualOrder -join ',') -ceq ($expectedOrder -join ',')
$pixels = $complete -and @($rows | Where-Object {
    if ($ProbeKind -eq 'ColorVisibility') {
        $_.raw_passed -ne '1' -or $_.gpu_passed -ne '1' -or $_.after_passed -ne '1' -or $_.size -ne $dimensions -or $_.witness_size -ne '64x64'
    } else {
        $_.color -ne '1' -or $_.depth -ne '1' -or $_.restored -ne '1' -or $_.size -ne $dimensions -or $_.bytes -ne $depthBytes
    }
}).Count -eq 0
$faults = @($rpc -split "`r?`n" | Where-Object { $_ -match 'CELL_ENOMEM|PPU Trap!|Emulation has been frozen|Access violation|Fatal error:' })
$guestExitedZero = $rpc -match '_sys_process_exit\(status=0,'
$decoder = $rpc -match 'PPU Decoder: Interpreter \(static\)'
$shaderModeObserved = $rpc -match ('Shader Mode: ' + [regex]::Escape($ShaderMode))
$unchanged = (Hash-File $eboot) -eq $ExpectedEbootSha256 -and (Hash-File $sfo) -eq $ExpectedSfoSha256
$passed = $pixels -and $restored -and $unchanged -and -not $timedOut -and $guestExitedZero -and $decoder -and $shaderModeObserved -and $faults.Count -eq 0
$result = [ordered]@{
    work_package = 'WP-1326'; profile = $Profile; eboot_sha256 = $ExpectedEbootSha256; sfo_sha256 = $ExpectedSfoSha256
    probe_kind = $ProbeKind
    color_cases = if ($ProbeKind -eq 'ColorVisibility') { $ColorCases } else { 0 }
    read_depth_buffer = [bool]$ReadDepthBuffer
    write_depth_buffer = [bool]$WriteDepthBuffer
    read_color_buffers = [bool]$ReadColorBuffers
    shader_mode = $ShaderMode; shader_mode_observed = $shaderModeObserved
    elapsed_seconds = [Math]::Round(([DateTime]::UtcNow - $started).TotalSeconds,3)
    timed_out = $timedOut; runtime_stopped = $true; original_files_restored = $restored; probe_files_unchanged = $unchanged
    complete = $complete; pixels_passed = $pixels; rows = $rows; faults = $faults; passed = $passed
    static_decoder_observed = $decoder; guest_exited_zero = $guestExitedZero
    tty_sha256 = Hash-File (Join-Path $EvidenceDirectory 'TTY.log')
    rpc_sha256 = Hash-File (Join-Path $EvidenceDirectory 'RPCS3.log')
    config_sha256_before = $saved['config.yml']; config_sha256_after = Hash-File $paths['config.yml']
    physical_ps3_evidence = $false; openmw_first_person_callback_enabled = $false
}
[IO.File]::WriteAllText((Join-Path $EvidenceDirectory 'result.json'), ($result | ConvertTo-Json -Depth 8) + "`n", [Text.UTF8Encoding]::new($false))
$result | ConvertTo-Json -Depth 8
if (-not $passed) { exit 1 }
