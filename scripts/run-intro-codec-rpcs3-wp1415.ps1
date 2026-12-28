[CmdletBinding()]
param([ValidateRange(60,1200)][int]$TimeoutSeconds=600)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$exe='F:\DEV\OpenMW PS3\.cache\rpcs3-0.0.42-19745-2dc6cf01\portable\rpcs3.exe'
$emulator=Split-Path -Parent $exe
$contract=Join-Path $root 'artifacts/diagnostics/wp1415-intro-media-contract-v2'
$eboot=Join-Path $contract 'stage/USRDIR/EBOOT.BIN'
$evidence=Join-Path $root 'reports/runtime/wp1415-intro-codec-0001'
function Hash-File([string]$p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant() }
function Write-Json([string]$p,$value) { [IO.File]::WriteAllText($p,($value|ConvertTo-Json -Depth 15)+"`n",[Text.UTF8Encoding]::new($false)) }
& (Join-Path $PSScriptRoot 'invoke-shared-rpcs3.ps1') -Project 'OpenMW PS3' -Purpose 'WP1415 native Bink RDFT media contract' -Action {
    if (@(Get-Process -Name rpcs3 -ErrorAction SilentlyContinue).Count) { throw 'An emulator is already running' }
    if (Test-Path -LiteralPath $evidence) { throw 'Evidence directory must be new' }
    $identity=Get-Content -LiteralPath (Join-Path $contract 'contract-build.json') -Raw|ConvertFrom-Json
    if ((Hash-File $eboot) -ne $identity.eboot_sha256) { throw 'Native probe changed' }
    $ownerBefore=[ordered]@{}
    foreach ($entry in $identity.fixtures.PSObject.Properties) {
        $path=[string]$entry.Value.path
        if (-not $path.StartsWith('/mnt/f/')) { throw 'Unexpected fixture volume' }
        $path='F:/'+$path.Substring(7)
        if ((Hash-File $path) -ne $entry.Value.sha256) { throw 'Owner fixture changed' }
        $ownerBefore[$path]=$entry.Value.sha256
    }
    $stageBefore=[ordered]@{}
    foreach ($p in Get-ChildItem -LiteralPath (Join-Path $contract 'stage/USRDIR') -File) { $stageBefore[$p.FullName]=Hash-File $p.FullName }
    if ($stageBefore.Count -ne 5) { throw 'Expected native probe plus four owned fixtures' }
    [void](New-Item -ItemType Directory -Path $evidence)
    $backup=Join-Path $evidence 'pretest-backup'
    [void](New-Item -ItemType Directory -Path $backup)
    $config=Join-Path $emulator 'config/config.yml'
    $originalConfig=[IO.File]::ReadAllBytes($config)
    $configHash=Hash-File $config
    [IO.File]::WriteAllBytes((Join-Path $backup 'config.yml'),$originalConfig)
    $logRoot=if(Test-Path -LiteralPath (Join-Path $emulator 'log') -PathType Container){Join-Path $emulator 'log'}else{$emulator}
    $logs=[ordered]@{'TTY.log'=(Join-Path $logRoot 'TTY.log');'RPCS3.log'=(Join-Path $logRoot 'RPCS3.log');
        'openmw_ps3_wp1415_media_probe.txt'=(Join-Path $emulator 'dev_hdd0/tmp/openmw_ps3_wp1415_media_probe.txt')}
    $previous=[ordered]@{}
    $process=$null;$timedOut=$false;$elapsed=0
    try {
        foreach ($name in $logs.Keys) {
            $p=$logs[$name];$exists=Test-Path -LiteralPath $p
            $previous[$name]=[ordered]@{exists=$exists;hash=if($exists){Hash-File $p}else{$null}}
            if ($exists) { Copy-Item -LiteralPath $p -Destination (Join-Path $backup $name); Remove-Item -LiteralPath $p }
        }
        $text=[Text.UTF8Encoding]::new($false).GetString($originalConfig)
        foreach ($setting in @(@('PPU Decoder','Interpreter (static)'),@('Exit RPCS3 when process finishes','true'))) {
            $pattern='(?m)^  '+[regex]::Escape($setting[0])+': [^\r\n]+(\r?)$'
            if ([regex]::Matches($text,$pattern).Count -ne 1) { throw 'Required RPCS3 setting is not unique' }
            $text=[regex]::Replace($text,$pattern,('  '+$setting[0]+': '+$setting[1]+'$1'))
        }
        [IO.File]::WriteAllText($config,$text,[Text.UTF8Encoding]::new($false))
        Copy-Item -LiteralPath $config -Destination (Join-Path $evidence 'effective-config.yml')
        Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $evidence 'executed-runner.ps1')
        Copy-Item -LiteralPath (Join-Path $contract 'contract-build.json') -Destination (Join-Path $evidence 'contract-build.json')
        $clock=[Diagnostics.Stopwatch]::StartNew()
        $process=Start-Process -FilePath $exe -WorkingDirectory $emulator -ArgumentList @('--headless',('"'+$eboot+'"')) -WindowStyle Hidden -PassThru
        Write-Json (Join-Path $evidence 'host-runtime-pid.json') ([ordered]@{pid=$process.Id;rpcs3=$exe;eboot=$eboot;eboot_sha256=$identity.eboot_sha256;started_utc=[DateTime]::UtcNow.ToString('o');runner_pid=$PID})
        $nextProgress=30
        # Only host process state and elapsed time are inspected during execution.
        while (-not $process.HasExited -and $clock.Elapsed.TotalSeconds -lt $TimeoutSeconds) {
            Start-Sleep -Milliseconds 250
            if ($clock.Elapsed.TotalSeconds -ge $nextProgress) {
                Write-Output "WP1415_MEDIA_PROGRESS elapsed=$nextProgress pid=$($process.Id)"
                $nextProgress+=30
            }
        }
        $elapsed=$clock.Elapsed.TotalSeconds
        $timedOut=-not $process.HasExited
        if ($timedOut) { Stop-Process -Id $process.Id -Force; $process.WaitForExit() }
    }
    finally {
        if ($process -and -not $process.HasExited) { Stop-Process -Id $process.Id -Force; $process.WaitForExit() }
        if (@(Get-Process -Name rpcs3 -ErrorAction SilentlyContinue).Count) { throw 'Cannot inspect guest outputs while an emulator is running' }
        foreach ($name in $logs.Keys) {
            $p=$logs[$name]
            if (Test-Path -LiteralPath $p) { Copy-Item -LiteralPath $p -Destination (Join-Path $evidence $name) }
            if ($previous.Contains($name) -and $previous[$name].exists) { Copy-Item -LiteralPath (Join-Path $backup $name) -Destination $p -Force }
            elseif (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p }
        }
        [IO.File]::WriteAllBytes($config,$originalConfig)
    }
    foreach ($p in $ownerBefore.Keys) { if ((Hash-File $p) -ne $ownerBefore[$p]) { throw 'Owner fixture changed during probe' } }
    foreach ($p in $stageBefore.Keys) { if ((Hash-File $p) -ne $stageBefore[$p]) { throw 'Native stage changed during probe' } }
    foreach ($name in $previous.Keys) {
        $state=$previous[$name];$p=$logs[$name]
        if ($state.exists) { if ((Hash-File $p) -ne $state.hash) { throw 'Prior log restoration failed' } }
        elseif (Test-Path -LiteralPath $p) { throw 'Unexpected remaining probe log' }
    }
    if ((Hash-File $config) -ne $configHash) { throw 'Emulator config restoration failed' }
    $result=[ordered]@{work_package='WP-1415';eboot_sha256=$identity.eboot_sha256;elapsed_seconds=$elapsed;timed_out=$timedOut;
        process_stopped=$true;process_exit_code=$process.ExitCode;live_guest_reads=$false;config_restored=$true;prior_logs_restored=$true;
        owner_files_preserved=$true;stage_preserved=$true;owner_files_sha256=$ownerBefore;stage_files_sha256=$stageBefore}
    Write-Json (Join-Path $evidence 'host-result.json') $result
    Write-Output ('WP1415_MEDIA_CLOSED '+($result|ConvertTo-Json -Depth 4 -Compress))
    if ($timedOut) { throw 'Native media probe exceeded its fixed deadline' }
}
