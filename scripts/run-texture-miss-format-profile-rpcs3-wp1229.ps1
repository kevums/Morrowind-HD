[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [string] $StageRoot = (Join-Path $PSScriptRoot '..\artifacts\diagnostics\wp1229-texture-miss-format-profile-rpcs3-v1'),
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateRange(120, 1200)] [int] $TimeoutSeconds = 360,
    [ValidateRange(60, 1200)] [int] $PostSessionGraceSeconds = 240,
    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)')]
    [string] $PpuDecoder = 'Interpreter (static)',
    [ValidateRange(0, 64)] [int] $MaxLlvmCompileThreads = 2,
    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = 'Default',
    [switch] $ShowWindow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$baseRunner = Join-Path $PSScriptRoot 'run-image-load-phase-timing-rpcs3-wp1228.ps1'
$expectedEboot = 'dd3652d26ce6f6fad8fd8c4a9f91ff615456097dae59a37dcedcd3a8d07a981b'

$hostExe = (Get-Process -Id $PID).Path
$startInfo = [Diagnostics.ProcessStartInfo]::new()
$startInfo.FileName = $hostExe
$startInfo.UseShellExecute = $false
$startInfo.RedirectStandardOutput = $true
$startInfo.RedirectStandardError = $true
foreach ($argument in @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $baseRunner,
        '-Rpcs3Exe', $Rpcs3Exe,
        '-StageRoot', $StageRoot,
        '-EvidenceDirectory', $EvidenceDirectory,
        '-TimeoutSeconds', [string]$TimeoutSeconds,
        '-PostSessionGraceSeconds', [string]$PostSessionGraceSeconds,
        '-PpuDecoder', $PpuDecoder,
        '-MaxLlvmCompileThreads', [string]$MaxLlvmCompileThreads,
        '-PadProfile', $PadProfile,
        '-ExpectedEbootSha256', $expectedEboot,
        '-ExpectedStageWorkPackage', 'WP-1229-TEXTURE-MISS-FORMAT-PROFILE-DIAGNOSTIC',
        '-RunnerWorkPackage', 'WP-1229',
        '-ResultWorkPackagePrefix', 'WP-1229')) {
    [void]$startInfo.ArgumentList.Add([string]$argument)
}
if ($ShowWindow) { [void]$startInfo.ArgumentList.Add('-ShowWindow') }
$baseProcess = [Diagnostics.Process]::Start($startInfo)
$stdoutTask = $baseProcess.StandardOutput.ReadToEndAsync()
$stderrTask = $baseProcess.StandardError.ReadToEndAsync()
$baseProcess.WaitForExit()
$baseExitCode = $baseProcess.ExitCode
$stdout = $stdoutTask.GetAwaiter().GetResult()
$stderr = $stderrTask.GetAwaiter().GetResult()
if ($stdout) { Write-Output $stdout }
if ($stderr) { Write-Error $stderr -ErrorAction Continue }

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$ttyPath = Join-Path $EvidenceDirectory 'TTY.log'
foreach ($required in @($resultPath,$ttyPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "WP1229 evidence missing: $required" }
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$tty = [string](Get-Content -LiteralPath $ttyPath -Raw)
$pattern = 'OPENMW_PS3_WP1229_TEXTURE_MISS_PROFILE schema=1 sample=(?<sample>\d+) request=(?<request>\d+) ' +
    'path_fnv1a64=(?<path>[0-9a-f]{16}) ext=(?<ext>\d+) decode_us=(?<decode>\d+) vfs_us=(?<vfs>\d+) ' +
    'bytes=(?<bytes>\d+) width=(?<width>\d+) height=(?<height>\d+) depth=(?<depth>\d+) ' +
    'pixel=(?<pixel>\d+) internal=(?<internal>\d+) type=(?<type>\d+) compressed=(?<compressed>[01]) mips=(?<mips>\d+)'
$matches = [regex]::Matches($tty,$pattern)
$rows = @($matches | ForEach-Object {
    [pscustomobject]@{
        sample = [int]$_.Groups['sample'].Value
        request = [int]$_.Groups['request'].Value
        path_fnv1a64 = [string]$_.Groups['path'].Value
        extension_code = [int]$_.Groups['ext'].Value
        decode_us = [long]$_.Groups['decode'].Value
        vfs_us = [long]$_.Groups['vfs'].Value
        bytes = [long]$_.Groups['bytes'].Value
        width = [int]$_.Groups['width'].Value
        height = [int]$_.Groups['height'].Value
        depth = [int]$_.Groups['depth'].Value
        pixel_format = [long]$_.Groups['pixel'].Value
        internal_format = [long]$_.Groups['internal'].Value
        data_type = [long]$_.Groups['type'].Value
        compressed = [int]$_.Groups['compressed'].Value
        mip_levels = [int]$_.Groups['mips'].Value
    }
})
$extensionNames = @{ 0 = 'other'; 1 = 'dds'; 2 = 'tga'; 3 = 'bmp'; 4 = 'jpg'; 5 = 'jpeg'; 6 = 'png' }
$formatGroups = @($rows | Group-Object extension_code | ForEach-Object {
    [long]$decode = 0; [long]$vfs = 0; [long]$bytes = 0; [long]$compressed = 0
    foreach ($row in $_.Group) {
        $decode += $row.decode_us; $vfs += $row.vfs_us; $bytes += $row.bytes; $compressed += $row.compressed
    }
    [pscustomobject]@{
        extension_code = [int]$_.Name
        extension = [string]$extensionNames[[int]$_.Name]
        misses = $_.Count
        decode_us = $decode
        vfs_us = $vfs
        decoded_bytes = $bytes
        compressed_images = $compressed
    }
} | Sort-Object decode_us -Descending)
$decodeUs = [long](($rows | Measure-Object decode_us -Sum).Sum)
$vfsUs = [long](($rows | Measure-Object vfs_us -Sum).Sum)
$decodedBytes = [long](($rows | Measure-Object bytes -Sum).Sum)
$uniquePaths = @($rows | ForEach-Object path_fnv1a64 | Sort-Object -Unique)
$longboat = @($rows | Where-Object sample -eq 16)
$dominantFormat = @($formatGroups | Select-Object -First 1)[0]
$dominantMiss = @($rows | Sort-Object decode_us -Descending | Select-Object -First 1)[0]
$formatGate = $baseExitCode -eq 0 -and [bool]$result.passed -and $matches.Count -eq 42 `
    -and $uniquePaths.Count -eq 42 -and $longboat.Count -eq 10 `
    -and $decodeUs -eq [long]$result.image_decode_us -and $vfsUs -eq [long]$result.image_vfs_open_us `
    -and @($rows | Where-Object { $_.extension_code -lt 0 -or $_.extension_code -gt 6 `
        -or $_.bytes -le 0 -or $_.width -le 0 -or $_.height -le 0 -or $_.depth -le 0 }).Count -eq 0 `
    -and [int]$result.fatal_lines -eq 0
$fields = [ordered]@{
    work_package = 'WP-1229-TEXTURE-MISS-FORMAT-PROFILE-RPCS3'
    texture_miss_profile_markers = $matches.Count
    distinct_texture_miss_paths = $uniquePaths.Count
    texture_miss_decode_us = $decodeUs
    texture_miss_vfs_us = $vfsUs
    texture_miss_decoded_bytes = $decodedBytes
    texture_miss_format_groups = $formatGroups
    dominant_texture_extension = $dominantFormat.extension
    dominant_texture_extension_code = $dominantFormat.extension_code
    dominant_texture_extension_misses = $dominantFormat.misses
    dominant_texture_extension_decode_us = $dominantFormat.decode_us
    dominant_texture_miss_path_fnv1a64 = $dominantMiss.path_fnv1a64
    dominant_texture_miss_decode_us = $dominantMiss.decode_us
    dominant_texture_miss_bytes = $dominantMiss.bytes
    dominant_texture_miss_dimensions = @($dominantMiss.width,$dominantMiss.height,$dominantMiss.depth)
    dominant_texture_miss_compressed = [bool]$dominantMiss.compressed
    longboat_texture_misses = $longboat.Count
    longboat_texture_decode_us = [long](($longboat | Measure-Object decode_us -Sum).Sum)
    format_profile_accounting_passed = $formatGate
    candidate_set_changed = $false
    visual_policy_changed = $false
    physical_ps3_evidence = $false
    inherited_image_phase_runner_exit_code = $baseExitCode
    passed = $formatGate
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key -NotePropertyValue $field.Value -Force
}
[IO.File]::WriteAllText($resultPath,($result|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output (('WP1229_TEXTURE_MISS_PROFILE misses={0} paths={1} decode_us={2} vfs_us={3} ' +
    'dominant={4}:{5}us/{6} misses dominant_path={7}:{8}us passed={9}') -f
    $matches.Count,$uniquePaths.Count,$decodeUs,$vfsUs,$dominantFormat.extension,$dominantFormat.decode_us,
    $dominantFormat.misses,$dominantMiss.path_fnv1a64,$dominantMiss.decode_us,$formatGate)
if (-not $formatGate) { exit 1 }
