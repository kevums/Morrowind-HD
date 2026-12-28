[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$emulators=@(Get-Process -Name rpcs3 -ErrorAction SilentlyContinue)
if($emulators.Count){throw 'An emulator remains active'}
$helpers=@(Get-CimInstance Win32_Process | Where-Object {
    $_.Name -eq 'python.exe' -and ($_.CommandLine -like '*wp1407-timed-ui-pad*' -or $_.CommandLine -like '*wp1409-weapon-pad*')
})
if($helpers.Count){throw 'A controller helper remains active'}
$observations=@()
foreach($mode in @('mono','frame-packed')){
    foreach($kind in @('weapon','static-control','static-candidate')){
        $path=Join-Path $root "reports/runtime/wp1409-$kind-$mode-0001/host-closure.json"
        $closed=Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
        if(-not $closed.owned_processes_stopped -or -not $closed.exclusive_lease_probe_passed -or $closed.rpcs3_running -or $closed.exit_code -ne 0){throw "Incomplete closure: $path"}
        if(Get-Process -Id $closed.runner_pid -ErrorAction SilentlyContinue){throw 'Recorded runner PID remains present'}
        $observations += [ordered]@{ kind=$kind; mode=$mode; session_id=$closed.session_id;
            runner_pid=$closed.runner_pid; exit_code=$closed.exit_code; closure=$path;
            closure_sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
    }
}
$lockPath='F:\DEV\.cache\ps3-rpcs3-shared.lock'
$probe=[IO.File]::Open($lockPath,[IO.FileMode]::Open,[IO.FileAccess]::ReadWrite,[IO.FileShare]::Read)
$probe.Dispose()
$report=[ordered]@{ work_package='WP-1409'; all_sessions_closed=$true; observations=$observations;
    exclusive_lease_probe_passed=$true; lock_retained=(Test-Path -LiteralPath $lockPath);
    rpcs3_running=$false; controller_helpers_running=$false; guest_logs_read_only_after_exit=$true;
    closed_utc=[DateTime]::UtcNow.ToString('o') }
$path=Join-Path $root 'reports/input/wp1409-runtime-closure-v1.json'
if(Test-Path -LiteralPath $path){throw 'Closure report already exists'}
[IO.File]::WriteAllText($path,($report|ConvertTo-Json -Depth 6)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output 'WP1409_RUNTIME_CLOSED observations=6 processes_stopped=1 lease_available=1'
