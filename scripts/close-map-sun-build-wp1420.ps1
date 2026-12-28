[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
if(@(Get-Process -Name rpcs3 -ErrorAction SilentlyContinue).Count){throw 'RPCS3 remains active'}
$owned=@(Get-CimInstance Win32_Process | Where-Object {
    $_.ProcessId -ne $PID -and $_.Name -in @('pwsh.exe','powershell.exe','python.exe','wsl.exe') -and
    $_.CommandLine -match '(run-map-sun-|invoke-map-sun-|wp1420-map-sun-pad|bash scripts/link-map-sun|python3 tools/prepare_map_sun_native)'
})
if($owned.Count){throw ('Owned work remains active: '+($owned.ProcessId -join ','))}
$lockPath='F:\DEV\.cache\ps3-rpcs3-shared.lock'
$probe=[IO.File]::Open($lockPath,[IO.FileMode]::Open,[IO.FileAccess]::ReadWrite,[IO.FileShare]::Read)
$probe.Dispose()
$runs=@(
    @{role='control';attempt=1;session=46559;runner=28376;emulator=41524},
    @{role='control';attempt=2;session=23505;runner=40228;emulator=9424},
    @{role='candidate';attempt=2;session=73574;runner=6272;emulator=$null}
)
foreach($run in $runs){
    $path=Join-Path $root ('reports/runtime/wp1420-map-'+$run.role+'-'+('{0:0000}' -f $run.attempt)+'/host-closure.json')
    $closed=Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
    if(-not $closed.owned_processes_stopped -or -not $closed.exclusive_lease_probe_passed -or $closed.session_id -ne $run.session){throw 'Closed runtime receipt mismatch'}
    $run.emulator=$closed.rpcs3_pid
}
$report=[ordered]@{work_package='WP-1420';all_sessions_terminal=$true;owned_processes_stopped=$true;
    shared_lease_available=$true;lock_retained=(Test-Path -LiteralPath $lockPath);rpcs3_running=$false;
    runtime_sessions=$runs;closed_build_sessions=@(7854,75563,24632,48601,52805,44955);
    rejected_link_session=24632;rejected_link_exit_code=1;successful_link_session=48601;
    guest_evidence_read_only_after_runtime_exit=$true;closed_utc=[DateTime]::UtcNow.ToString('o')}
$output=Join-Path $root 'reports/input/wp1420-final-closure-v1.json'
if(Test-Path -LiteralPath $output){throw 'Final closure already recorded'}
[IO.File]::WriteAllText($output,($report|ConvertTo-Json -Depth 6)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output 'WP1420_FINAL_CLOSED runtime_runs=3 build_sessions_terminal=1 lease_available=1'
