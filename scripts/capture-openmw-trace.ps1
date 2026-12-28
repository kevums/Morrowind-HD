[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('menu', 'interior', 'exterior', 'exterior-stereo', 'marsh-reference', 'marsh-extended-reference')]
    [string]$Scene,

    [Parameter(Mandatory = $true)]
    [string]$OpenMWRoot,

    [Parameter(Mandatory = $true)]
    [string]$ApitraceRoot,

    [Parameter(Mandatory = $true)]
    [string]$DataFiles,

    [Parameter(Mandatory = $true)]
    [string]$OutputDirectory,

    [ValidateRange(5, 60)]
    [int]$DurationSeconds = 8
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$repository = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$lockPath = Join-Path $repository 'config\desktop-trace-lock.json'
$lock = Get-Content -LiteralPath $lockPath -Raw | ConvertFrom-Json
$openmwExe = [System.IO.Path]::GetFullPath((Join-Path $OpenMWRoot 'openmw.exe'))
$apitraceExe = [System.IO.Path]::GetFullPath((Join-Path $ApitraceRoot 'bin\apitrace.exe'))
$glretraceExe = [System.IO.Path]::GetFullPath((Join-Path $ApitraceRoot 'bin\glretrace.exe'))
$resources = [System.IO.Path]::GetFullPath((Join-Path $OpenMWRoot 'resources'))
$dataRoot = [System.IO.Path]::GetFullPath($DataFiles)
$outputRoot = [System.IO.Path]::GetFullPath($OutputDirectory)

foreach ($requiredFile in @($openmwExe, $apitraceExe, $glretraceExe)) {
    if (-not (Test-Path -LiteralPath $requiredFile -PathType Leaf)) {
        throw "Missing required executable: $requiredFile"
    }
}
if (-not (Test-Path -LiteralPath $resources -PathType Container)) {
    throw "Missing OpenMW resources directory: $resources"
}
foreach ($requiredData in @('Morrowind.esm', 'Tribunal.esm', 'Bloodmoon.esm', 'Morrowind.bsa', 'Tribunal.bsa', 'Bloodmoon.bsa')) {
    $candidate = Join-Path $dataRoot $requiredData
    if (-not (Test-Path -LiteralPath $candidate -PathType Leaf)) {
        throw "Missing required legal game-data input: $candidate"
    }
}

$openmwVersion = (& $openmwExe --version 2>&1 | Out-String).Trim()
if ($openmwVersion -notmatch [regex]::Escape("OpenMW version $($lock.openmw.version)")) {
    throw "Unexpected OpenMW version: $openmwVersion"
}
if ($openmwVersion -notmatch [regex]::Escape("Revision: $($lock.openmw.revision)")) {
    throw "Unexpected OpenMW revision: $openmwVersion"
}
$apitraceVersion = (& $apitraceExe version 2>&1 | Out-String).Trim()
if ($apitraceVersion -ne "apitrace $($lock.apitrace.version)") {
    throw "Unexpected apitrace version: $apitraceVersion"
}

New-Item -ItemType Directory -Path $outputRoot -Force | Out-Null
$sceneStem = $Scene.Replace('-', '_')
$tracePath = Join-Path $outputRoot "$sceneStem.trace"
$stdoutPath = Join-Path $outputRoot "$sceneStem-apitrace.out"
$stderrPath = Join-Path $outputRoot "$sceneStem-apitrace.err"
$replayPath = Join-Path $outputRoot "$sceneStem-replay.txt"
$sessionData = Join-Path $outputRoot "$sceneStem-user-data"
if (Test-Path -LiteralPath $tracePath) {
    throw "Refusing to overwrite existing trace: $tracePath"
}
New-Item -ItemType Directory -Path $sessionData -Force | Out-Null

$fixtureRoot = Join-Path $repository 'tests\renderer\fixtures'
$fixtureConfig = if ($Scene -eq 'exterior-stereo') {
    Join-Path $fixtureRoot 'wp110-stereo'
} elseif ($Scene -eq 'marsh-extended-reference') {
    Join-Path $fixtureRoot 'wp1129-marsh-extended-reference'
} elseif ($Scene -eq 'marsh-reference') {
    Join-Path $fixtureRoot 'wp1124-marsh-reference'
} else {
    Join-Path $fixtureRoot 'wp110-mono'
}
$config = Join-Path $sessionData 'config'
New-Item -ItemType Directory -Path $config -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $fixtureConfig 'settings.cfg') -Destination (Join-Path $config 'settings.cfg')

$arguments = [System.Collections.Generic.List[string]]::new()
foreach ($argument in @(
    'trace', '--api', 'gl', '--output', $tracePath, '--', $openmwExe,
    '--config', $config, '--user-data', $sessionData, '--resources', $resources,
    '--data', $dataRoot,
    '--fallback-archive', 'Morrowind.bsa',
    '--content', 'Morrowind.esm',
    '--no-sound'
)) {
    $arguments.Add($argument)
}

if ($Scene -notin @('marsh-reference', 'marsh-extended-reference')) {
    foreach ($argument in @(
        '--fallback-archive', 'Tribunal.bsa',
        '--fallback-archive', 'Bloodmoon.bsa',
        '--content', 'Tribunal.esm',
        '--content', 'Bloodmoon.esm'
    )) {
        $arguments.Add($argument)
    }
}

if ($Scene -eq 'interior') {
    foreach ($argument in @('--start', 'Seyda Neen, Census and Excise Office', '--script-run', (Join-Path $fixtureRoot 'wp110-interior.omwscripts'), '--skip-menu')) {
        $arguments.Add($argument)
    }
} elseif ($Scene -in @('exterior', 'exterior-stereo', 'marsh-reference', 'marsh-extended-reference')) {
    $script = if ($Scene -in @('marsh-reference', 'marsh-extended-reference')) {
        Join-Path $fixtureRoot 'wp1124-marsh-reference.omwscripts'
    } else {
        Join-Path $fixtureRoot 'wp110-exterior.omwscripts'
    }
    foreach ($argument in @('--start', 'Seyda Neen', '--script-run', $script, '--skip-menu')) {
        $arguments.Add($argument)
    }
}

$existingIds = @{}
Get-CimInstance Win32_Process -Filter "Name = 'openmw.exe'" | Where-Object {
    $_.ExecutablePath -and ([System.IO.Path]::GetFullPath($_.ExecutablePath) -eq $openmwExe)
} | ForEach-Object { $existingIds[[int]$_.ProcessId] = $true }

$startInfo = [System.Diagnostics.ProcessStartInfo]::new()
$startInfo.FileName = $apitraceExe
$startInfo.UseShellExecute = $false
$startInfo.CreateNoWindow = $true
$startInfo.WindowStyle = [System.Diagnostics.ProcessWindowStyle]::Hidden
$startInfo.RedirectStandardOutput = $true
$startInfo.RedirectStandardError = $true
foreach ($argument in $arguments) {
    [void]$startInfo.ArgumentList.Add($argument)
}

$capture = [System.Diagnostics.Process]::new()
$capture.StartInfo = $startInfo
[void]$capture.Start()
$stdoutTask = $capture.StandardOutput.ReadToEndAsync()
$stderrTask = $capture.StandardError.ReadToEndAsync()
Start-Sleep -Seconds $DurationSeconds

$capturedProcesses = Get-CimInstance Win32_Process -Filter "Name = 'openmw.exe'" | Where-Object {
    $_.ExecutablePath -and
    ([System.IO.Path]::GetFullPath($_.ExecutablePath) -eq $openmwExe) -and
    (-not $existingIds.ContainsKey([int]$_.ProcessId))
}
if (-not $capturedProcesses) {
    throw 'The bounded capture did not find a newly created OpenMW process to stop.'
}
$capturedProcesses | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }

if (-not $capture.WaitForExit(30000)) {
    throw 'apitrace did not exit after the bounded OpenMW process stopped.'
}
[System.IO.File]::WriteAllText($stdoutPath, $stdoutTask.Result)
[System.IO.File]::WriteAllText($stderrPath, $stderrTask.Result)
if (-not (Test-Path -LiteralPath $tracePath -PathType Leaf) -or (Get-Item -LiteralPath $tracePath).Length -eq 0) {
    throw "Capture did not produce a non-empty trace: $tracePath"
}

$replayOutput = (& $glretraceExe --headless --benchmark $tracePath 2>&1 | Out-String).Trim()
[System.IO.File]::WriteAllText($replayPath, $replayOutput + [Environment]::NewLine)
if ($LASTEXITCODE -ne 0 -or $replayOutput -notmatch 'Rendered\s+\d+\s+frames') {
    throw "Headless replay failed: $replayOutput"
}

$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $tracePath).Hash.ToLowerInvariant()
[pscustomobject]@{
    scene = $Scene
    openmw = $openmwVersion
    apitrace = $apitraceVersion
    duration_seconds = $DurationSeconds
    trace = $tracePath
    trace_bytes = (Get-Item -LiteralPath $tracePath).Length
    trace_sha256 = $hash
    apitrace_exit = $capture.ExitCode
    replay = $replayOutput
} | ConvertTo-Json -Depth 4
