[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(60, 1800)]
    [int] $TimeoutSeconds = 1200,

    [ValidateRange(0, 300)]
    [int] $PostMarkerSeconds = 5,

    [ValidateRange(0, 16)]
    [int] $MaxPpuCompileThreads = 0,

    [switch] $DisablePpuLlvmPrecompilation,

    [switch] $UsePpuInterpreter,

    [switch] $UseBasicKeyboard,

    [switch] $ContinuePastLoaderBoundary,

    [string] $EvidenceWorkPackage = '',

    [switch] $NativeRsxSink,

    [switch] $NativeFrameLifecycle
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

if ($EvidenceWorkPackage -and $EvidenceWorkPackage -notmatch '^WP-[0-9]{3}$') {
    throw 'EvidenceWorkPackage must use the form WP-NNN.'
}
$selectedPpuDecoder = if ($UsePpuInterpreter) {
    'Interpreter (static)'
} else {
    'Recompiler (LLVM)'
}

$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$allowedEvidenceRoot = [IO.Path]::GetFullPath(
    (Join-Path $root 'reports\runtime'))

foreach ($required in @($Rpcs3Exe, $Eboot)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required file is missing: $required"
    }
}
if (-not $EvidenceDirectory.StartsWith(
        $allowedEvidenceRoot + [IO.Path]::DirectorySeparatorChar,
        [StringComparison]::OrdinalIgnoreCase)) {
    throw "EvidenceDirectory must stay below $allowedEvidenceRoot"
}
if (Test-Path -LiteralPath $EvidenceDirectory) {
    $existing = @(Get-ChildItem -LiteralPath $EvidenceDirectory -Force)
    if ($existing.Count -ne 0) {
        throw "EvidenceDirectory must be new or empty: $EvidenceDirectory"
    }
}
$conflicts = @(Get-Process -Name 'rpcs3' -ErrorAction SilentlyContinue)
if ($conflicts.Count -ne 0) {
    throw 'RPCS3 is already running; isolated game-shell evidence requires no existing instance.'
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
$logRoot = Join-Path $rpcs3Root 'log'
$rpcs3Log = if (Test-Path -LiteralPath $logRoot -PathType Container) {
    Join-Path $logRoot 'RPCS3.log'
} else {
    Join-Path $rpcs3Root 'RPCS3.log'
}
$ttyLog = if (Test-Path -LiteralPath $logRoot -PathType Container) {
    Join-Path $logRoot 'TTY.log'
} else {
    Join-Path $rpcs3Root 'TTY.log'
}
$config = Join-Path $rpcs3Root 'config.yml'
$workPackage = if ($EvidenceWorkPackage) {
    $EvidenceWorkPackage
} elseif ($NativeFrameLifecycle) {
    'WP-480'
} elseif ($NativeRsxSink) {
    'WP-475'
} else {
    'WP-470'
}
$progressPrefix = $workPackage.Replace('-', '')
$markerName = if ($NativeFrameLifecycle) {
    'openmw_ps3_wp480_frame_lifecycle.txt'
} elseif ($NativeRsxSink) {
    'openmw_ps3_wp475_rsx_sink.txt'
} else {
    'openmw_ps3_wp470_entry.txt'
}
$markerPattern = if ($NativeFrameLifecycle) {
    '*OPENMW_PS3_NATIVE_FRAME_LIFECYCLE_READY schema=1 installed=1 owner=game_shell presentation=sdl_swap*'
} elseif ($NativeRsxSink) {
    '*OPENMW_PS3_NATIVE_RSX_SINK_READY schema=1 installed=1 presentation=separate*'
} else {
    '*OPENMW_PS3_GAME_SHELL_BEGIN schema=1 boundary_reset=1*'
}
$capturedMarkerName = if ($NativeFrameLifecycle) {
    'guest-frame-lifecycle-marker.txt'
} elseif ($NativeRsxSink) {
    'guest-rsx-sink-marker.txt'
} else {
    'guest-entry-marker.txt'
}
$guestMarker = Join-Path $rpcs3Root ('dev_hdd0\tmp\' + $markerName)
$backupRoot = Join-Path $EvidenceDirectory 'pretest-backup'
New-Item -ItemType Directory -Path $backupRoot -Force | Out-Null

$originals = @(
    @{ Path = $rpcs3Log; Name = 'RPCS3.log' },
    @{ Path = $ttyLog; Name = 'TTY.log' },
    @{ Path = $config; Name = 'config.yml' }
)
foreach ($entry in $originals) {
    if (Test-Path -LiteralPath $entry.Path -PathType Leaf) {
        Copy-Item -LiteralPath $entry.Path `
            -Destination (Join-Path $backupRoot $entry.Name) -Force
    }
}
$configBefore = if (Test-Path -LiteralPath $config -PathType Leaf) {
    (Get-FileHash -LiteralPath $config -Algorithm SHA256).Hash.ToLowerInvariant()
} else {
    $null
}
$configOverride = $null
if ($MaxPpuCompileThreads -gt 0 -or $DisablePpuLlvmPrecompilation `
        -or $UsePpuInterpreter -or $UseBasicKeyboard) {
    if (-not (Test-Path -LiteralPath $config -PathType Leaf)) {
        throw 'A PPU override requires the global RPCS3 config.'
    }
    $configOverride = Join-Path $EvidenceDirectory 'config-override.yml'
    $configText = Get-Content -LiteralPath $config -Raw
    if ($MaxPpuCompileThreads -gt 0) {
        $compileThreadPattern = '(?m)^(\s*Max LLVM Compile Threads:\s*)\d+\s*$'
        $matches = [regex]::Matches($configText, $compileThreadPattern)
        if ($matches.Count -ne 1) {
            throw 'RPCS3 config must contain exactly one LLVM compile-thread setting.'
        }
        $configText = [regex]::Replace(
            $configText, $compileThreadPattern, {
                param($match)
                $match.Groups[1].Value + $MaxPpuCompileThreads
            })
    }
    if ($DisablePpuLlvmPrecompilation) {
        $precompilationPattern = '(?m)^(\s*LLVM Precompilation:\s*)(true|false)\s*$'
        $matches = [regex]::Matches($configText, $precompilationPattern)
        if ($matches.Count -ne 1) {
            throw 'RPCS3 config must contain exactly one LLVM precompilation setting.'
        }
        $configText = [regex]::Replace(
            $configText, $precompilationPattern, {
                param($match)
                $match.Groups[1].Value + 'false'
            })
    }
    if ($UsePpuInterpreter) {
        $ppuDecoderPattern = '(?m)^(\s*PPU Decoder:\s*).+\s*$'
        $matches = [regex]::Matches($configText, $ppuDecoderPattern)
        if ($matches.Count -ne 1) {
            throw 'RPCS3 config must contain exactly one PPU decoder setting.'
        }
        $configText = [regex]::Replace(
            $configText, $ppuDecoderPattern, {
                param($match)
                $match.Groups[1].Value + $selectedPpuDecoder
            })
    }
    if ($UseBasicKeyboard) {
        $keyboardPattern = '(?m)^(\s*Keyboard:\s*).+\s*$'
        $matches = [regex]::Matches($configText, $keyboardPattern)
        if ($matches.Count -ne 1) {
            throw 'RPCS3 config must contain exactly one keyboard-handler setting.'
        }
        $configText = [regex]::Replace(
            $configText, $keyboardPattern, {
                param($match)
                $match.Groups[1].Value + 'Basic'
            })
    }
    [IO.File]::WriteAllText($configOverride, $configText,
        [Text.UTF8Encoding]::new($false))
}

$process = $null
$markerObserved = $false
$loaderBoundaryObserved = $false
$timedOut = $false
$exitCode = $null
$markerTime = $null
$startedAt = [DateTime]::UtcNow
try {
    Remove-Item -LiteralPath $rpcs3Log -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $ttyLog -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $guestMarker -Force -ErrorAction SilentlyContinue

    $quotedEboot = '"' + $Eboot.Replace('"', '\"') + '"'
    $arguments = @('--no-gui')
    if ($configOverride) {
        $quotedConfig = '"' + $configOverride.Replace('"', '\"') + '"'
        $arguments += @('--config', $quotedConfig)
    }
    $arguments += $quotedEboot
    $process = Start-Process -FilePath $Rpcs3Exe `
        -WorkingDirectory $rpcs3Root `
        -ArgumentList $arguments `
        -WindowStyle Hidden -PassThru
    $deadline = $startedAt.AddSeconds($TimeoutSeconds)
    $nextProgress = $startedAt.AddSeconds(30)

    while (-not $process.HasExited -and [DateTime]::UtcNow -lt $deadline) {
        $text = ''
        if (Test-Path -LiteralPath $ttyLog -PathType Leaf) {
            $text += [string](Get-Content -LiteralPath $ttyLog -Tail 80 `
                -ErrorAction SilentlyContinue)
        }
        if (Test-Path -LiteralPath $rpcs3Log -PathType Leaf) {
            $text += [string](Get-Content -LiteralPath $rpcs3Log -Tail 240 `
                -ErrorAction SilentlyContinue)
        }
        if (Test-Path -LiteralPath $guestMarker -PathType Leaf) {
            $text += [string](Get-Content -LiteralPath $guestMarker -Raw `
                -ErrorAction SilentlyContinue)
        }
        if (-not $markerObserved -and
            $text -like $markerPattern) {
            $markerObserved = $true
            $markerTime = [DateTime]::UtcNow
            Write-Output "${progressPrefix}_RPCS3_MARKER observed=1"
        }
        if (-not $markerObserved -and -not $loaderBoundaryObserved -and
            $text -like '*_sysProcessElf*') {
            $loaderBoundaryObserved = $true
            Write-Output "${progressPrefix}_RPCS3_LOADER_BOUNDARY observed=1"
            if (-not $ContinuePastLoaderBoundary) {
                break
            }
        }
        if ($markerObserved -and
            [DateTime]::UtcNow -ge $markerTime.AddSeconds($PostMarkerSeconds)) {
            break
        }
        if ([DateTime]::UtcNow -ge $nextProgress) {
            $elapsed = [int]([DateTime]::UtcNow - $startedAt).TotalSeconds
            Write-Output "${progressPrefix}_RPCS3_PROGRESS elapsed=$elapsed marker=$([int]$markerObserved)"
            $nextProgress = $nextProgress.AddSeconds(30)
        }
        Start-Sleep -Milliseconds 250
        $process.Refresh()
    }

    if (-not $process.HasExited) {
        $timedOut = -not $markerObserved -and [DateTime]::UtcNow -ge $deadline
        $actual = Get-Process -Id $process.Id -ErrorAction SilentlyContinue
        if ($actual -and [IO.Path]::GetFullPath($actual.Path) -eq $Rpcs3Exe) {
            Stop-Process -Id $process.Id -Force
            $actual.WaitForExit()
        }
    } else {
        $exitCode = $process.ExitCode
    }
    Start-Sleep -Milliseconds 500

    if (Test-Path -LiteralPath $rpcs3Log -PathType Leaf) {
        Copy-Item -LiteralPath $rpcs3Log `
            -Destination (Join-Path $EvidenceDirectory 'RPCS3.log') -Force
    }
    if (Test-Path -LiteralPath $ttyLog -PathType Leaf) {
        Copy-Item -LiteralPath $ttyLog `
            -Destination (Join-Path $EvidenceDirectory 'TTY.log') -Force
    }
    if (Test-Path -LiteralPath $guestMarker -PathType Leaf) {
        Copy-Item -LiteralPath $guestMarker `
            -Destination (Join-Path $EvidenceDirectory $capturedMarkerName) `
            -Force
    }
    $capturedText = ''
    foreach ($captured in @(
            $capturedMarkerName, 'TTY.log', 'RPCS3.log')) {
        $path = Join-Path $EvidenceDirectory $captured
        if (Test-Path -LiteralPath $path -PathType Leaf) {
            $capturedText += [string](Get-Content -LiteralPath $path -Raw)
        }
    }
    $markerObserved = $markerObserved -or
        $capturedText -like $markerPattern
    $loaderBoundaryObserved = $loaderBoundaryObserved -or
        $capturedText -like '*_sysProcessElf*'
    if ($loaderBoundaryObserved -and -not $markerObserved `
            -and -not $ContinuePastLoaderBoundary) {
        # RPCS3 may hold RPCS3.log without read sharing while it runs. In that
        # case the known pre-main loader boundary becomes visible only after
        # shutdown and final evidence capture; it is not a timeout.
        $timedOut = $false
    }
    $fatalLines = @($capturedText -split "`r?`n" | Where-Object {
        $_ -match '(^|\s)(FATAL|Fatal):|Unknown function|Access violation|JIT: Out of memory|CELL_ENOMEM|Cannot allocate .* bytes|terminate called after throwing|Abort called|Thread terminated due to fatal error|PPU Trap!|Emulation has been frozen'
    })
    $effectivePpuDecoder = $null
    $decoderMatches = [regex]::Matches(
        $capturedText, '(?m)^\s*PPU Decoder:\s*(.+?)\s*$')
    if ($decoderMatches.Count -gt 0) {
        $effectivePpuDecoder = $decoderMatches[
            $decoderMatches.Count - 1].Groups[1].Value.Trim()
    }
    if (-not $effectivePpuDecoder) {
        $effectivePpuDecoder = $selectedPpuDecoder
    }
    $effectiveKeyboardHandler = $null
    $effectiveConfig = if ($configOverride) { $configOverride } else { $config }
    if (Test-Path -LiteralPath $effectiveConfig -PathType Leaf) {
        $effectiveConfigText = Get-Content -LiteralPath $effectiveConfig -Raw
        $keyboardMatches = [regex]::Matches(
            $effectiveConfigText, '(?m)^\s*Keyboard:\s*(.+?)\s*$')
        if ($keyboardMatches.Count -eq 1) {
            $effectiveKeyboardHandler = $keyboardMatches[0].Groups[1].Value.Trim('"')
        }
    }
    $configAfter = if (Test-Path -LiteralPath $config -PathType Leaf) {
        (Get-FileHash -LiteralPath $config -Algorithm SHA256).Hash.ToLowerInvariant()
    } else {
        $null
    }
    $result = [ordered]@{
        schema_version = 1
        work_package = $workPackage
        native_rsx_sink_expected = [bool]($NativeRsxSink -or $NativeFrameLifecycle)
        native_frame_lifecycle_expected = [bool]$NativeFrameLifecycle
        ppu_compile_threads = $MaxPpuCompileThreads
        ppu_decoder = $effectivePpuDecoder
        ppu_decoder_requested = $selectedPpuDecoder
        ppu_decoder_request_honored = `
            $effectivePpuDecoder -eq $selectedPpuDecoder
        keyboard_handler = $effectiveKeyboardHandler
        keyboard_handler_requested = if ($UseBasicKeyboard) { 'Basic' } else { $null }
        keyboard_handler_request_honored = if ($UseBasicKeyboard) {
            $effectiveKeyboardHandler -eq 'Basic'
        } else {
            $null
        }
        continue_past_loader_boundary = [bool]$ContinuePastLoaderBoundary
        loader_boundary_is_success = -not [bool]$ContinuePastLoaderBoundary
        ppu_llvm_precompilation = -not [bool]$DisablePpuLlvmPrecompilation
        config_override = $configOverride
        marker_observed = $markerObserved
        loader_boundary_observed = $loaderBoundaryObserved
        timed_out = $timedOut
        exit_code = $exitCode
        fatal_lines = $fatalLines.Count
        elapsed_seconds = [math]::Round(
            ([DateTime]::UtcNow - $startedAt).TotalSeconds, 3)
        eboot = $Eboot
        eboot_sha256 = (Get-FileHash -LiteralPath $Eboot `
            -Algorithm SHA256).Hash.ToLowerInvariant()
        config_sha256_before = $configBefore
        config_sha256_after = $configAfter
        config_unchanged = $configBefore -eq $configAfter
    }
    $result | ConvertTo-Json -Depth 4 | Set-Content `
        -LiteralPath (Join-Path $EvidenceDirectory 'result.json') `
        -Encoding utf8
    $result.GetEnumerator() | ForEach-Object {
        "{0}={1}" -f $_.Key, $_.Value
    } | Set-Content -LiteralPath (Join-Path $EvidenceDirectory 'result.txt') `
        -Encoding utf8
}
finally {
    if ($process -and -not $process.HasExited) {
        $actual = Get-Process -Id $process.Id -ErrorAction SilentlyContinue
        if ($actual -and [IO.Path]::GetFullPath($actual.Path) -eq $Rpcs3Exe) {
            Stop-Process -Id $process.Id -Force
        }
    }
    foreach ($entry in $originals | Where-Object { $_.Name -ne 'config.yml' }) {
        Remove-Item -LiteralPath $entry.Path -Force -ErrorAction SilentlyContinue
        $backup = Join-Path $backupRoot $entry.Name
        if (Test-Path -LiteralPath $backup -PathType Leaf) {
            Copy-Item -LiteralPath $backup -Destination $entry.Path -Force
        }
    }
    Remove-Item -LiteralPath $guestMarker -Force -ErrorAction SilentlyContinue
}

Get-Content -LiteralPath (Join-Path $EvidenceDirectory 'result.txt')
if ((-not $markerObserved -and
        (-not $loaderBoundaryObserved -or $ContinuePastLoaderBoundary)) `
        -or $timedOut) {
    exit 1
}
