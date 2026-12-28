[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(60, 1200)]
    [int] $TimeoutSeconds = 180,

    [ValidateRange(30, 1200)]
    [int] $PostSessionGraceSeconds = 30,

    [ValidatePattern('^[^*?]+$')]
    [string] $RequiredContentFile = 'OpenMWPS3Smoke.omwgame',

    [ValidateSet('Tes3mp', 'SinglePlayer')]
    [string] $ExpectedSessionMode = 'Tes3mp',

    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)',
        'Interpreter (dynamic)')]
    [string] $PpuDecoder = '',

    [switch] $UsePpuInterpreter
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$baseRunner = Join-Path $PSScriptRoot `
    'run-native-world-presentation-rpcs3-wp795.ps1'
$repositoryRoot = Split-Path -Parent $PSScriptRoot
$frameVerifier = Join-Path $repositoryRoot `
    'tools\verify_native_world_frame_readback.py'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$rpcs3Config = Join-Path $rpcs3Root 'config\config.yml'
$guestReadbackMarker = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp800_native_world_readback.txt'
$guestReadbackImage = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp800_native_world_frame.ppm'
$guestWorldDrawTrace = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp800_native_world_draw.txt'
Remove-Item -LiteralPath $guestReadbackMarker -Force `
    -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $guestReadbackImage -Force `
    -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $guestWorldDrawTrace -Force `
    -ErrorAction SilentlyContinue

$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds,
    '-RequiredContentFile', $RequiredContentFile,
    '-ExpectedSessionMode', $ExpectedSessionMode
)
$arguments += '-UseVideoRenderer'
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}
if ($PpuDecoder) {
    $arguments += @('-PpuDecoder', $PpuDecoder)
}

$hostExe = (Get-Process -Id $PID).Path
$baseExitCode = 1
if (-not (Test-Path -LiteralPath $rpcs3Config -PathType Leaf)) {
    throw "RPCS3 config is missing: $rpcs3Config"
}
$originalConfig = [IO.File]::ReadAllBytes($rpcs3Config)
try {
    $configText = [Text.Encoding]::UTF8.GetString($originalConfig)
    $rendererPattern = [regex]::new(
        '(?m)^([ \t]{2}Renderer:[ \t]*).+$')
    $configText = $rendererPattern.Replace(
        $configText, '${1}"Vulkan"', 1)
    $configText = [regex]::Replace($configText,
        '(?m)^(\s*Write Color Buffers:\s*)\S+\s*$', '${1}true')
    # RPCS3 0.0.42 can preload the embedded-constant world program before
    # its per-draw inline transfers, producing a depth-only frame. Compile it
    # from the live RSX command stream for this framebuffer evidence run.
    $configText = [regex]::Replace($configText,
        '(?m)^(\s*Disable On-Disk Shader Cache:\s*)\S+\s*$', '${1}true')
    if ($configText -notmatch '(?m)^\s*Renderer:\s*"?Vulkan"?\s*$' `
        -or $configText -notmatch `
            '(?m)^\s*Write Color Buffers:\s*true\s*$' `
        -or $configText -notmatch `
            '(?m)^\s*Disable On-Disk Shader Cache:\s*true\s*$') {
        throw 'Could not enable RPCS3 Vulkan color-buffer writeback for WP-800.'
    }
    [IO.File]::WriteAllText($rpcs3Config, $configText,
        [Text.UTF8Encoding]::new($false))
    & $hostExe @arguments
    $baseExitCode = $LASTEXITCODE
}
finally {
    [IO.File]::WriteAllBytes($rpcs3Config, $originalConfig)
}

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-800 base evidence is incomplete: $resultPath"
}

$capturedMarker = Join-Path $EvidenceDirectory `
    'guest-native-world-readback.txt'
$capturedImage = Join-Path $EvidenceDirectory `
    'guest-native-world-frame.ppm'
$capturedWorldDrawTrace = Join-Path $EvidenceDirectory `
    'guest-native-world-draw.txt'
$markerCopied = $false
$imageCopied = $false
$worldDrawTraceCopied = $false
if (Test-Path -LiteralPath $guestReadbackMarker -PathType Leaf) {
    Copy-Item -LiteralPath $guestReadbackMarker `
        -Destination $capturedMarker -Force
    $markerCopied = $true
}
if (Test-Path -LiteralPath $guestReadbackImage -PathType Leaf) {
    Copy-Item -LiteralPath $guestReadbackImage `
        -Destination $capturedImage -Force
    $imageCopied = $true
}
if (Test-Path -LiteralPath $guestWorldDrawTrace -PathType Leaf) {
    Copy-Item -LiteralPath $guestWorldDrawTrace `
        -Destination $capturedWorldDrawTrace -Force
    $worldDrawTraceCopied = $true
}

$markerText = if ($markerCopied) {
    [string](Get-Content -LiteralPath $capturedMarker -Raw)
} else { '' }
$markerPattern = [regex]::new(
    'OPENMW_PS3_NATIVE_WORLD_READBACK schema=2 status=([a-z_]+) ' +
    'width=(\d+) height=(\d+) buffer=(\d+) pixels=(\d+) ' +
    'first=0x([0-9a-fA-F]{8}) different=(\d+) nonblack=(\d+) ' +
    'bright=(\d+) min_luma=(\d+) max_luma=(\d+) ' +
    'world_height=(\d+) world_nonblack=(\d+) world_bright=(\d+) ' +
    'world_min_luma=(\d+) world_max_luma=(\d+) ' +
    'image_hash=([0-9a-fA-F]{16}) image_bytes=(\d+) ' +
    'image_written=(\d+) passed=(\d+) ' +
    'alternate_buffer=(\d+) alternate_first=0x([0-9a-fA-F]{8}) ' +
    'alternate_different=(\d+) shadow_first=0x([0-9a-fA-F]{8}) ' +
    'shadow_different=(\d+) depth_first=0x([0-9a-fA-F]{8}) ' +
    'depth_different=(\d+)')
$markerMatch = $markerPattern.Match($markerText)
$status = if ($markerMatch.Success) { $markerMatch.Groups[1].Value } else { '' }
$width = if ($markerMatch.Success) { [int]$markerMatch.Groups[2].Value } else { 0 }
$height = if ($markerMatch.Success) { [int]$markerMatch.Groups[3].Value } else { 0 }
$buffer = if ($markerMatch.Success) { [int]$markerMatch.Groups[4].Value } else { -1 }
$pixels = if ($markerMatch.Success) { [long]$markerMatch.Groups[5].Value } else { 0 }
$firstPixel = if ($markerMatch.Success) { $markerMatch.Groups[6].Value.ToLowerInvariant() } else { '' }
$different = if ($markerMatch.Success) { [long]$markerMatch.Groups[7].Value } else { 0 }
$nonBlack = if ($markerMatch.Success) { [long]$markerMatch.Groups[8].Value } else { 0 }
$bright = if ($markerMatch.Success) { [long]$markerMatch.Groups[9].Value } else { 0 }
$minimumLuma = if ($markerMatch.Success) { [int]$markerMatch.Groups[10].Value } else { 0 }
$maximumLuma = if ($markerMatch.Success) { [int]$markerMatch.Groups[11].Value } else { 0 }
$worldRegionHeight = if ($markerMatch.Success) { [int]$markerMatch.Groups[12].Value } else { 0 }
$worldRegionNonBlack = if ($markerMatch.Success) { [long]$markerMatch.Groups[13].Value } else { 0 }
$worldRegionBright = if ($markerMatch.Success) { [long]$markerMatch.Groups[14].Value } else { 0 }
$worldRegionMinimumLuma = if ($markerMatch.Success) { [int]$markerMatch.Groups[15].Value } else { 0 }
$worldRegionMaximumLuma = if ($markerMatch.Success) { [int]$markerMatch.Groups[16].Value } else { 0 }
$imageHash = if ($markerMatch.Success) { $markerMatch.Groups[17].Value.ToLowerInvariant() } else { '' }
$reportedImageBytes = if ($markerMatch.Success) { [long]$markerMatch.Groups[18].Value } else { 0 }
$imageWritten = $markerMatch.Success -and $markerMatch.Groups[19].Value -eq '1'
$markerPassed = $markerMatch.Success -and $markerMatch.Groups[20].Value -eq '1'
$alternateBuffer = if ($markerMatch.Success) { [int]$markerMatch.Groups[21].Value } else { -1 }
$alternateFirstPixel = if ($markerMatch.Success) {
    $markerMatch.Groups[22].Value.ToLowerInvariant()
} else { '' }
$alternateDifferent = if ($markerMatch.Success) { [long]$markerMatch.Groups[23].Value } else { 0 }
$shadowFirstPixel = if ($markerMatch.Success) {
    $markerMatch.Groups[24].Value.ToLowerInvariant()
} else { '' }
$shadowDifferent = if ($markerMatch.Success) { [long]$markerMatch.Groups[25].Value } else { 0 }
$depthFirstPixel = if ($markerMatch.Success) {
    $markerMatch.Groups[26].Value.ToLowerInvariant()
} else { '' }
$depthDifferent = if ($markerMatch.Success) { [long]$markerMatch.Groups[27].Value } else { 0 }

$ppmValid = $false
$ppmHeaderBytes = 0
$actualImageBytes = 0
$imageSha256 = ''
$verificationPath = Join-Path $EvidenceDirectory `
    'native-world-frame-verification.json'
$verifierExitCode = -1
$independentValid = $false
$independentPassed = $false
$independentMatchesMarker = $false
$independentRgbDifferentBoundedByRgba = $false
$independentDifferent = 0L
$independentNonBlack = 0L
$independentBright = 0L
$independentMinimumLuma = 0
$independentMaximumLuma = 0
$independentWorldRegionHeight = 0
$independentWorldRegionNonBlack = 0L
$independentWorldRegionBright = 0L
$independentWorldRegionMinimumLuma = 0
$independentWorldRegionMaximumLuma = 0
$independentImageHash = ''
if ($imageCopied) {
    $image = [IO.File]::ReadAllBytes($capturedImage)
    $actualImageBytes = $image.LongLength
    $prefixLength = [Math]::Min(64, $image.Length)
    $prefix = [Text.Encoding]::ASCII.GetString($image, 0, $prefixLength)
    $ppmMatch = [regex]::Match($prefix, '^P6\n(\d+) (\d+)\n255\n')
    if ($ppmMatch.Success) {
        $ppmHeaderBytes = $ppmMatch.Length
        $ppmWidth = [int]$ppmMatch.Groups[1].Value
        $ppmHeight = [int]$ppmMatch.Groups[2].Value
        $ppmValid = $ppmWidth -eq $width -and $ppmHeight -eq $height `
            -and $actualImageBytes -eq $ppmHeaderBytes + $pixels * 3
    }
    $imageSha256 = (Get-FileHash -LiteralPath $capturedImage `
        -Algorithm SHA256).Hash.ToLowerInvariant()

    if (-not (Test-Path -LiteralPath $frameVerifier -PathType Leaf)) {
        throw "WP-800 frame verifier is missing: $frameVerifier"
    }
    $python = (Get-Command python -ErrorAction Stop).Source
    $verificationJson = (& $python $frameVerifier `
        '--image' $capturedImage `
        '--expected-width' '1280' `
        '--expected-height' '720' | Out-String).Trim()
    $verifierExitCode = $LASTEXITCODE
    [IO.File]::WriteAllText($verificationPath, $verificationJson + "`n",
        [Text.UTF8Encoding]::new($false))
    $verification = $verificationJson | ConvertFrom-Json
    $independentValid = [bool]$verification.valid
    $independentPassed = [bool]$verification.passed
    if ($independentValid) {
        $independentDifferent = [long]$verification.different_pixels
        $independentNonBlack = [long]$verification.nonblack_pixels
        $independentBright = [long]$verification.bright_pixels
        $independentMinimumLuma = [int]$verification.min_luma
        $independentMaximumLuma = [int]$verification.max_luma
        $independentWorldRegionHeight = [int]$verification.world_region_height
        $independentWorldRegionNonBlack = `
            [long]$verification.world_region_nonblack_pixels
        $independentWorldRegionBright = `
            [long]$verification.world_region_bright_pixels
        $independentWorldRegionMinimumLuma = `
            [int]$verification.world_region_min_luma
        $independentWorldRegionMaximumLuma = `
            [int]$verification.world_region_max_luma
        $independentImageHash = `
            ([string]$verification.fnv1a64).ToLowerInvariant()
        # The guest marker compares complete 32-bit pixels, whereas P6 stores
        # RGB only. Every RGB difference must therefore be represented by a
        # guest RGBA difference, but alpha-only differences are intentionally
        # absent from the independent PPM count.
        $independentRgbDifferentBoundedByRgba = `
            $independentDifferent -le $different
        $independentMatchesMarker = `
            [int]$verification.width -eq $width `
            -and [int]$verification.height -eq $height `
            -and [long]$verification.pixel_count -eq $pixels `
            -and $independentRgbDifferentBoundedByRgba `
            -and $independentNonBlack -eq $nonBlack `
            -and $independentBright -eq $bright `
            -and $independentMinimumLuma -eq $minimumLuma `
            -and $independentMaximumLuma -eq $maximumLuma `
            -and $independentWorldRegionHeight -eq $worldRegionHeight `
            -and $independentWorldRegionNonBlack -eq $worldRegionNonBlack `
            -and $independentWorldRegionBright -eq $worldRegionBright `
            -and $independentWorldRegionMinimumLuma `
                -eq $worldRegionMinimumLuma `
            -and $independentWorldRegionMaximumLuma `
                -eq $worldRegionMaximumLuma `
            -and $independentImageHash -eq $imageHash `
            -and ([string]$verification.sha256).ToLowerInvariant() `
                -eq $imageSha256 `
            -and [long]$verification.image_bytes -eq $actualImageBytes `
            -and [int]$verification.header_bytes -eq $ppmHeaderBytes
    }
}

$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$basePassed = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and [bool]$result.wp795_gate_passed
$readbackObserved = $markerCopied -and $imageCopied -and $worldDrawTraceCopied `
    -and $markerMatch.Success -and $status -eq 'captured' `
    -and $width -eq 1280 -and $height -eq 720 `
    -and $pixels -eq [long]$width * $height `
    -and $different -gt 0 -and $nonBlack -gt 0 `
    -and $maximumLuma -gt $minimumLuma `
    -and $worldRegionHeight -eq 540 `
    -and $worldRegionNonBlack -gt 0 `
    -and $worldRegionMaximumLuma -gt $worldRegionMinimumLuma `
    -and $alternateBuffer -ge 0 -and $alternateDifferent -gt 0 `
    -and $depthDifferent -gt 0 `
    -and $imageWritten -and $markerPassed -and $ppmValid `
    -and $reportedImageBytes -eq $actualImageBytes `
    -and $verifierExitCode -eq 0 -and $independentPassed `
    -and $independentMatchesMarker
$gatePassed = $basePassed -and $readbackObserved
$result.work_package = 'WP-800'
$fields = [ordered]@{
    base_runner_exit_code = $baseExitCode
    wp795_base_gate_passed = $basePassed
    rpcs3_disk_shader_cache_disabled = $true
    native_world_readback_required = $true
    native_world_readback_marker_observed = $markerCopied
    native_world_readback_image_observed = $imageCopied
    native_world_draw_trace_required = $true
    native_world_draw_trace_observed = $worldDrawTraceCopied
    native_world_readback_status = $status
    native_world_readback_width = $width
    native_world_readback_height = $height
    native_world_readback_buffer = $buffer
    native_world_readback_pixels = $pixels
    native_world_readback_first_pixel = $firstPixel
    native_world_readback_different_pixels = $different
    native_world_readback_nonblack_pixels = $nonBlack
    native_world_readback_bright_pixels = $bright
    native_world_readback_min_luma = $minimumLuma
    native_world_readback_max_luma = $maximumLuma
    native_world_readback_world_region_height = $worldRegionHeight
    native_world_readback_world_region_nonblack_pixels = $worldRegionNonBlack
    native_world_readback_world_region_bright_pixels = $worldRegionBright
    native_world_readback_world_region_min_luma = $worldRegionMinimumLuma
    native_world_readback_world_region_max_luma = $worldRegionMaximumLuma
    native_world_readback_image_hash = $imageHash
    native_world_readback_image_bytes = $actualImageBytes
    native_world_readback_image_sha256 = $imageSha256
    native_world_readback_alternate_buffer = $alternateBuffer
    native_world_readback_alternate_first_pixel = $alternateFirstPixel
    native_world_readback_alternate_different_pixels = $alternateDifferent
    native_world_readback_shadow_first_pixel = $shadowFirstPixel
    native_world_readback_shadow_different_pixels = $shadowDifferent
    native_world_readback_depth_first_pixel = $depthFirstPixel
    native_world_readback_depth_different_pixels = $depthDifferent
    native_world_readback_ppm_header_bytes = $ppmHeaderBytes
    native_world_readback_ppm_valid = $ppmValid
    native_world_readback_verifier_exit_code = $verifierExitCode
    native_world_readback_independent_valid = $independentValid
    native_world_readback_independent_passed = $independentPassed
    native_world_readback_independent_rgb_different_pixels = `
        $independentDifferent
    native_world_readback_independent_rgb_different_bounded_by_rgba = `
        $independentRgbDifferentBoundedByRgba
    native_world_readback_independent_matches_marker = $independentMatchesMarker
    native_world_readback_passed = $readbackObserved
    wp800_gate_passed = $gatePassed
    wp800_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
}
foreach ($field in $fields.GetEnumerator()) {
    $result | Add-Member -NotePropertyName $field.Key `
        -NotePropertyValue $field.Value -Force
}
$result.passed = $gatePassed
$result | ConvertTo-Json -Depth 4 | Set-Content `
    -LiteralPath $resultPath -Encoding utf8
$result.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
} | Set-Content -LiteralPath $resultTextPath -Encoding utf8

$summary = 'WP800_NATIVE_WORLD_READBACK base={0} marker={1} image={2} ' +
    'draw_trace={3} size={4}x{5} different={6} nonblack={7} ' +
    'world_nonblack={8} depth_different={9} image_hash={10} ppm={11} ' +
    'independent={12} gate={13}'
Write-Output ($summary -f
        [int]$basePassed,
        [int]$markerCopied,
        [int]$imageCopied,
        [int]$worldDrawTraceCopied,
        $width,
        $height,
        $different,
        $nonBlack,
        $worldRegionNonBlack,
        $depthDifferent,
        $imageHash,
        [int]$ppmValid,
        [int]$independentPassed,
        [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
