[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)] [string] $OutputRoot,
    [ValidateRange(8,30)] [int] $DurationSeconds = 18
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$repo = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$workspace = Split-Path -Parent $repo
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$allowed = [IO.Path]::GetFullPath((Join-Path $repo 'artifacts/diagnostics')) + [IO.Path]::DirectorySeparatorChar
if (-not $OutputRoot.StartsWith($allowed, [StringComparison]::OrdinalIgnoreCase) -or (Test-Path -LiteralPath $OutputRoot)) {
    throw 'Reference output must be a new diagnostic directory'
}
$runtime = Join-Path $workspace '.cache/wp110/runtime-win/OpenMW-0.51.0-Windows-x64'
$openmw = Join-Path $runtime 'openmw.exe'
$apitrace = Join-Path $workspace '.cache/wp110/runtime-win/apitrace-14.0-win64/bin/apitrace.exe'
$lockPath = Join-Path $repo 'config/desktop-trace-lock.json'
$lock = Get-Content -LiteralPath $lockPath -Raw | ConvertFrom-Json
$version = (& $openmw --version 2>&1 | Out-String).Trim()
$traceVersion = (& $apitrace version 2>&1 | Out-String).Trim()
if ($version -notmatch [regex]::Escape("OpenMW version $($lock.openmw.version)") `
    -or $version -notmatch [regex]::Escape("Revision: $($lock.openmw.revision)") `
    -or $traceVersion -ne "apitrace $($lock.apitrace.version)") { throw 'Pinned desktop versions differ' }
function Selected-Processes {
    @(Get-CimInstance Win32_Process -Filter "Name='openmw.exe'" | Where-Object {
        $_.ExecutablePath -and [IO.Path]::GetFullPath($_.ExecutablePath) -eq $openmw
    })
}
if (@(Selected-Processes).Count -ne 0) { throw 'Selected desktop OpenMW must be stopped' }
function Hash-File([string]$path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
$stage = Join-Path $repo 'artifacts/diagnostics/wp1331-late-hands-candidate-rpcs3-v1'
$stageIdentity = Get-Content -LiteralPath (Join-Path $stage 'result.json') -Raw | ConvertFrom-Json
$data = Join-Path $stage 'stage/USRDIR/userdata/openmw/owned-goty-v1/content'
$save = Join-Path $stage 'stage/USRDIR/userdata/openmw/saves/player/Autosave.omwsave'
$sourceHashes = [ordered]@{}
foreach ($owner in $stageIdentity.owned_content_file_identities) {
    $path = Join-Path $data $owner.name
    $hash = Hash-File $path
    if ($hash -ne $owner.sha256) { throw 'Owner content changed' }
    $sourceHashes[$path] = $hash
}
$startup = Join-Path $repo 'tests/fixtures/wp1330-seyda-neen-street-hands.txt'
$lua = Join-Path $repo 'tests/renderer/fixtures/wp1332-hand-reference.lua'
$luaList = Join-Path $repo 'tests/renderer/fixtures/wp1332-hand-reference.omwscripts'
$settings = Join-Path $stage 'stage/USRDIR/config/openmw/settings.cfg'
foreach ($path in @($save,$startup,$lua,$luaList,$settings,$lockPath,$openmw,$apitrace,$PSCommandPath)) {
    $sourceHashes[$path] = Hash-File $path
}
[void](New-Item -ItemType Directory -Path $OutputRoot)
$config = Join-Path $OutputRoot 'config'
$localData = Join-Path $OutputRoot 'data'
[void](New-Item -ItemType Directory -Path $config)
[void](New-Item -ItemType Directory -Path (Join-Path $localData 'scripts'))
Copy-Item -LiteralPath $save -Destination (Join-Path $OutputRoot 'input.omwsave')
Copy-Item -LiteralPath $lua -Destination (Join-Path $localData 'scripts/wp1332-hand-reference.lua')
Copy-Item -LiteralPath $luaList -Destination (Join-Path $localData 'wp1332-hand-reference.omwscripts')
$configText = [IO.File]::ReadAllText($settings) + @'

[Video]
window mode = 2
resolution x = 1280
resolution y = 720
window border = false
minimize on focus loss = false
vsync mode = 0
framerate limit = 30

[Water]
shader = false
reflection detail = 0

'@
[IO.File]::WriteAllText((Join-Path $config 'settings.cfg'), $configText, [Text.UTF8Encoding]::new($false))
[IO.File]::WriteAllText((Join-Path $OutputRoot 'input-settings.cfg'), $configText, [Text.UTF8Encoding]::new($false))
$trace = Join-Path $OutputRoot 'hands.trace'
$arguments = @('trace','--api','gl','--output',$trace,'--',$openmw,
    '--config',$config,'--user-data',(Join-Path $OutputRoot 'user-data'),'--resources',(Join-Path $runtime 'resources'),
    '--data',$data,'--data',$localData,
    '--fallback-archive','Morrowind.bsa','--fallback-archive','Tribunal.bsa','--fallback-archive','Bloodmoon.bsa',
    '--content','Morrowind.esm','--content','Tribunal.esm','--content','Bloodmoon.esm',
    '--content','wp1332-hand-reference.omwscripts','--load-savegame',(Join-Path $OutputRoot 'input.omwsave'),
    '--script-run',$startup,'--no-sound')
$start = [Diagnostics.ProcessStartInfo]::new()
$start.FileName = $apitrace
$start.UseShellExecute = $false
$start.CreateNoWindow = $true
$start.WindowStyle = [Diagnostics.ProcessWindowStyle]::Hidden
$start.RedirectStandardOutput = $true
$start.RedirectStandardError = $true
$start.WorkingDirectory = $runtime
foreach ($argument in $arguments) { [void]$start.ArgumentList.Add($argument) }
$capture = [Diagnostics.Process]::new()
$capture.StartInfo = $start
$stopped = @()
$failure = $null
$started = $false
$stdout = $null
$stderr = $null
try {
    [void]$capture.Start()
    $started = $true
    $stdout = $capture.StandardOutput.ReadToEndAsync()
    $stderr = $capture.StandardError.ReadToEndAsync()
    Start-Sleep -Seconds $DurationSeconds
} catch { $failure = $_.Exception.Message }
finally {
    foreach ($process in @(Selected-Processes | Where-Object { $_.CommandLine -and $_.CommandLine.Contains($OutputRoot) })) {
        Stop-Process -Id $process.ProcessId -Force
        $stopped += [int]$process.ProcessId
    }
    if ($started -and -not $capture.WaitForExit(30000)) { $capture.Kill(); $capture.WaitForExit(); $failure = 'Capture did not stop after its game process' }
}
[IO.File]::WriteAllText((Join-Path $OutputRoot 'capture.out'), $(if ($stdout) { $stdout.Result } else { '' }))
[IO.File]::WriteAllText((Join-Path $OutputRoot 'capture.err'), $(if ($stderr) { $stderr.Result } else { '' }))
$changed = @($sourceHashes.Keys | Where-Object { (Hash-File $_) -ne $sourceHashes[$_] })
$report = [ordered]@{ work_package='WP-1332'; purpose='Desktop reference for the exact saved character and equipped Iron Dagger';
    openmw_version=$version; apitrace_version=$traceVersion; arguments=$arguments; duration_seconds=$DurationSeconds;
    stopped_process_ids=$stopped; selected_desktop_stopped=(@(Selected-Processes).Count -eq 0);
    capture_exit=if($started){$capture.ExitCode}else{$null}; failure=$failure; input_sha256=$sourceHashes; changed_inputs=$changed;
    trace_sha256=if(Test-Path -LiteralPath $trace){Hash-File $trace}else{$null};
    trace_bytes=if(Test-Path -LiteralPath $trace){(Get-Item -LiteralPath $trace).Length}else{0};
    hand_pose_accepted=$false; physical_ps3_evidence=$false }
[IO.File]::WriteAllText((Join-Path $OutputRoot 'capture-result.json'), ($report | ConvertTo-Json -Depth 8) + "`n", [Text.UTF8Encoding]::new($false))
if ($failure -or -not $report.selected_desktop_stopped -or $changed.Count -ne 0 -or $report.trace_bytes -eq 0) {
    throw 'Desktop reference collection failed; inspect the closed result'
}
Write-Output "WP1332_DESKTOP_REFERENCE_COLLECTED bytes=$($report.trace_bytes) sha256=$($report.trace_sha256)"
