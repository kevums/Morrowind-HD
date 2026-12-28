[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(60, 1200)]
    [int] $TimeoutSeconds = 600,

    [ValidateRange(5, 1200)]
    [int] $PostSessionGraceSeconds = 5,

    [ValidatePattern('^WP-[0-9]+$')]
    [string] $WorkPackage,

    [ValidatePattern('^[^*?]+$')]
    [string] $RequiredContentFile = 'OpenMWPS3Smoke.omwgame',

    [ValidateSet('Tes3mp', 'SinglePlayer')]
    [string] $ExpectedSessionMode = 'Tes3mp',

    [ValidateSet('Recompiler (LLVM)', 'Interpreter (static)',
        'Interpreter (dynamic)')]
    [string] $PpuDecoder = '',

    [ValidateRange(0, 64)]
    [int] $MaxLlvmCompileThreads = 0,

    [ValidatePattern('^[A-Za-z0-9._ -]+$')]
    [string] $PadProfile = '',

    [ValidatePattern('^[A-Za-z0-9_.-]+\.txt$')]
    [string] $PreGameMarkerName = 'openmw_ps3_wp495_pregame_handoff.txt',

    [ValidatePattern('^[A-Za-z0-9_.-]+\.txt$')]
    [string] $HandoffTraceName = 'openmw_ps3_wp625_handoff_trace.txt',

    [switch] $UsePpuInterpreter,

    [switch] $UseVideoRenderer,

    [switch] $ShowWindow,

    [switch] $RequireRendererHandoff,

    [switch] $RequireEngineLoop,

    [switch] $RequireNewGameStart,

    [switch] $RequireCellActivation,

    [switch] $RequireNativeWorldActive,

    [switch] $RequireNativeWorldMarkerFile
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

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
    if (@(Get-ChildItem -LiteralPath $EvidenceDirectory -Force).Count -ne 0) {
        throw "EvidenceDirectory must be new or empty: $EvidenceDirectory"
    }
}
. (Join-Path $PSScriptRoot 'rpcs3-process-guard.ps1')
Assert-Rpcs3ExecutableStopped -Rpcs3Exe $Rpcs3Exe
if ($RequireEngineLoop -and $PostSessionGraceSeconds -lt 30) {
    throw 'RequireEngineLoop needs at least 30 seconds of post-session observation.'
}
if ($RequireNewGameStart -and $PostSessionGraceSeconds -lt 30) {
    throw 'RequireNewGameStart needs at least 30 seconds of post-session observation.'
}
if ($RequireCellActivation -and $PostSessionGraceSeconds -lt 30) {
    throw 'RequireCellActivation needs at least 30 seconds of post-session observation.'
}
if ($RequireNativeWorldActive -and $PostSessionGraceSeconds -lt 30) {
    throw 'RequireNativeWorldActive needs at least 30 seconds of post-session observation.'
}
if ($RequireNativeWorldMarkerFile -and -not $RequireNativeWorldActive) {
    throw 'RequireNativeWorldMarkerFile also requires RequireNativeWorldActive.'
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
if ($PadProfile) {
    $activeInputConfig = Join-Path $rpcs3Root `
        'config\input_configs\active_input_configurations.yml'
    $padProfileConfig = Join-Path $rpcs3Root `
        ("config\input_configs\global\{0}.yml" -f $PadProfile)
    foreach ($requiredPadConfig in @($activeInputConfig, $padProfileConfig)) {
        if (-not (Test-Path -LiteralPath $requiredPadConfig -PathType Leaf)) {
            throw "Required RPCS3 pad configuration is missing: $requiredPadConfig"
        }
    }
    $activeInputText = Get-Content -LiteralPath $activeInputConfig -Raw
    $activeProfilePattern = '(?m)^\s*global:\s*' + `
        [regex]::Escape($PadProfile) + '\s*$'
    if ($activeInputText -notmatch $activeProfilePattern) {
        throw "RPCS3 global pad profile is not active: $PadProfile"
    }
}
$modernLogRoot = Join-Path $rpcs3Root 'log'
$rpcs3Log = if (Test-Path -LiteralPath $modernLogRoot -PathType Container) {
    Join-Path $modernLogRoot 'RPCS3.log'
} else {
    Join-Path $rpcs3Root 'RPCS3.log'
}
$ttyLog = if (Test-Path -LiteralPath $modernLogRoot -PathType Container) {
    Join-Path $modernLogRoot 'TTY.log'
} else {
    Join-Path $rpcs3Root 'TTY.log'
}
$rpcs3Config = Join-Path $rpcs3Root 'config\config.yml'
$selectedPpuDecoder = if ($PpuDecoder) {
    $PpuDecoder
} elseif ($UsePpuInterpreter) {
    'Interpreter (static)'
} else {
    'Recompiler (LLVM)'
}
if ($PpuDecoder -and $UsePpuInterpreter) {
    throw 'PpuDecoder and UsePpuInterpreter are mutually exclusive.'
}
$guestMarker = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp705_tes3mp_session.txt'
$guestPreGameMarker = Join-Path $rpcs3Root `
    ('dev_hdd0\tmp\' + $PreGameMarkerName)
$guestHandoffTrace = Join-Path $rpcs3Root `
    ('dev_hdd0\tmp\' + $HandoffTraceName)
$guestNativeWorldMarker = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp790_native_world_active.txt'
$effectiveWorkPackage = if ([string]::IsNullOrWhiteSpace($WorkPackage)) {
    if ($RequireRendererHandoff) { 'WP-760' } else { 'WP-705' }
} else {
    $WorkPackage
}
$profileLabel = $effectiveWorkPackage.Replace('-', '')

function Test-SessionMarker([string] $Text) {
    return $Text -like `
        '*OPENMW_PS3_TES3MP_GAME_SHELL_READY schema=1*active=1*connected=1*preinit=1*request=1*response=1*status=ready*'
}

function Test-SinglePlayerMarker([string] $Text) {
    return $Text -like `
        '*OPENMW_PS3_NATIVE_PREGAME_HANDOFF_READY schema=1*session_mode=0*'
}

function Test-RendererHandoff([string] $Text) {
    return $Text -like `
        '*OPENMW_PS3_HANDOFF_STAGE schema=1 sequence=32 value=1*'
}

function Test-NativeWorldMarker([string] $Text) {
    $match = [regex]::Match($Text,
        'OPENMW_PS3_NATIVE_WORLD_ACTIVE schema=1[^\r\n]*' +
        'submitted=(?<submitted>[0-9]+)[^\r\n]*' +
        'geometry_uploads=(?<uploads>[0-9]+)')
    return $match.Success `
        -and [int64]$match.Groups['submitted'].Value -gt 0 `
        -and [int64]$match.Groups['uploads'].Value -gt 0
}

New-Item -ItemType Directory -Path $EvidenceDirectory -Force | Out-Null
$backupRoot = Join-Path $EvidenceDirectory 'pretest-backup'
New-Item -ItemType Directory -Path $backupRoot -Force | Out-Null
$originals = @(
    @{ Path = $rpcs3Log; Name = 'RPCS3.log' },
    @{ Path = $ttyLog; Name = 'TTY.log' },
    @{ Path = $rpcs3Config; Name = 'config.yml' }
)
foreach ($entry in $originals) {
    if (Test-Path -LiteralPath $entry.Path -PathType Leaf) {
        Copy-Item -LiteralPath $entry.Path `
            -Destination (Join-Path $backupRoot $entry.Name) -Force
    }
}
if (-not (Test-Path -LiteralPath $rpcs3Config -PathType Leaf)) {
    throw "RPCS3 config is missing: $rpcs3Config"
}
$rpcs3ConfigSha256Before = (Get-FileHash -LiteralPath $rpcs3Config `
    -Algorithm SHA256).Hash.ToLowerInvariant()

$process = $null
$sessionReady = $false
$sessionFinished = $false
$rendererHandoffReady = $false
$handoffGraceDeadline = $null
$processAliveAtObservation = $false
$timedOut = $false
$exitCode = $null
$fatalLines = @()
$loaderBoundaryObserved = $false
$llvmCompilationObserved = $false
$startedAt = [DateTime]::UtcNow
try {
    $configText = [IO.File]::ReadAllText($rpcs3Config)
    $configText = [regex]::Replace($configText,
        '(?m)^(\s*Internet enabled:\s*)\S+\s*$', '${1}Connected')
    if ($configText -notmatch `
            '(?m)^\s*Internet enabled:\s*Connected\s*$') {
        throw 'Could not enable RPCS3 networking for WP-705.'
    }
    $ppuDecoderConfigPattern = `
        '(?m)^(?<prefix>\s*PPU Decoder:\s*)[^\r\n]*$'
    $ppuDecoderConfigMatches = [regex]::Matches(
        $configText, $ppuDecoderConfigPattern)
    if ($ppuDecoderConfigMatches.Count -ne 1) {
        throw ('Expected exactly one PPU Decoder setting in RPCS3 config; ' +
            "found $($ppuDecoderConfigMatches.Count).")
    }
    $configText = [regex]::Replace($configText,
        $ppuDecoderConfigPattern, ('${prefix}' + $selectedPpuDecoder))
    if ($configText -notmatch ('(?m)^\s*PPU Decoder:\s*' +
            [regex]::Escape($selectedPpuDecoder) + '\s*$')) {
        throw "Could not select RPCS3 PPU decoder $selectedPpuDecoder."
    }
    $llvmThreadPattern = `
        '(?m)^(?<prefix>\s*Max LLVM Compile Threads:\s*)[^\r\n]*$'
    if ([regex]::Matches($configText, $llvmThreadPattern).Count -ne 1) {
        throw 'Expected exactly one Max LLVM Compile Threads setting.'
    }
    $configText = [regex]::Replace($configText, $llvmThreadPattern,
        ('${prefix}' + $MaxLlvmCompileThreads))
    [IO.File]::WriteAllText($rpcs3Config, $configText,
        [Text.UTF8Encoding]::new($false))
    $rpcs3ConfigSha256Effective = (Get-FileHash `
        -LiteralPath $rpcs3Config -Algorithm SHA256).Hash.ToLowerInvariant()
    Copy-Item -LiteralPath $rpcs3Config `
        -Destination (Join-Path $EvidenceDirectory 'effective-config.yml') `
        -Force

    Remove-Item -LiteralPath $rpcs3Log -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $ttyLog -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $guestMarker -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $guestPreGameMarker -Force `
        -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $guestNativeWorldMarker -Force `
        -ErrorAction SilentlyContinue
    if ($RequireRendererHandoff) {
        Remove-Item -LiteralPath $guestHandoffTrace -Force `
            -ErrorAction SilentlyContinue
    }

    $quotedEboot = '"' + $Eboot.Replace('"', '\"') + '"'
    $launchMode = if ($UseVideoRenderer) { '--no-gui' } else { '--headless' }
    $startParameters = @{
        FilePath = $Rpcs3Exe
        WorkingDirectory = $rpcs3Root
        ArgumentList = @($launchMode, $quotedEboot)
        PassThru = $true
    }
    if (-not $ShowWindow) {
        $startParameters.WindowStyle = 'Hidden'
    }
    $process = Start-Process @startParameters
    $deadline = $startedAt.AddSeconds($TimeoutSeconds)
    $nextProgress = $startedAt.AddSeconds(30)
    while (-not $process.HasExited -and [DateTime]::UtcNow -lt $deadline) {
        $ttyText = if (Test-Path -LiteralPath $ttyLog -PathType Leaf) {
            [string](Get-Content -LiteralPath $ttyLog -Raw `
                -ErrorAction SilentlyContinue)
        } else { '' }
        $activeSessionMarker = if ($ExpectedSessionMode -eq 'SinglePlayer') {
            $guestPreGameMarker
        } else { $guestMarker }
        $markerText = if (Test-Path -LiteralPath $activeSessionMarker `
                -PathType Leaf) {
            [string](Get-Content -LiteralPath $activeSessionMarker -Raw `
                -ErrorAction SilentlyContinue)
        } else { '' }
        # Since WP-745 the stock handshake response is the startup-ready
        # boundary. The gameplay acknowledgement follows engine base-info.
        $sessionReady = if ($ExpectedSessionMode -eq 'SinglePlayer') {
            Test-SinglePlayerMarker $markerText
        } else {
            Test-SessionMarker $markerText
        }
        $liveNewGameStartObserved = $ttyText -like '*Starting a new game*'
        $liveCellActivationObserved = $liveNewGameStartObserved `
            -and $ttyText -like '*Changing to interior*' `
            -and $ttyText -notlike '*Failed to start new game:*'
        $requiredGameplayBoundaryObserved = `
            (-not $RequireNewGameStart -or $liveNewGameStartObserved) `
            -and (-not $RequireCellActivation -or $liveCellActivationObserved)
        $sessionFinished = if ($RequireRendererHandoff) {
            if ($sessionReady -and $null -eq $handoffGraceDeadline) {
                # Do not live-read the guest trace while fopen/fwrite updates
                # it. Concurrent host access can make RPCS3 freeze its guest
                # sys_fs call. Inspect the closed trace after this grace and
                # after the emulator has stopped instead.
                $handoffGraceDeadline = [DateTime]::UtcNow.AddSeconds(
                    $PostSessionGraceSeconds)
            }
            $sessionReady -and $null -ne $handoffGraceDeadline -and
                [DateTime]::UtcNow -ge $handoffGraceDeadline -and
                $requiredGameplayBoundaryObserved
        } else {
            $requiredGameplayBoundaryObserved -and ($sessionReady -or
                ($ExpectedSessionMode -eq 'Tes3mp' -and $ttyText -like `
                    '*OPENMW_PS3_TES3MP_GAME_SHELL_RESULT selected=1*') -or
                ($ExpectedSessionMode -eq 'SinglePlayer' -and $ttyText -like `
                    '*OPENMW_PS3_TES3MP_GAME_SHELL_RESULT selected=0*'))
        }
        if ($sessionFinished) {
            $process.Refresh()
            $processAliveAtObservation = -not $process.HasExited
            break
        }
        if ([DateTime]::UtcNow -ge $nextProgress) {
            $elapsed = [int]([DateTime]::UtcNow - $startedAt).TotalSeconds
            Write-Output `
                "${profileLabel}_RPCS3_PROGRESS elapsed=$elapsed session=$([int]$sessionReady) handoff=0"
            $nextProgress = $nextProgress.AddSeconds(30)
        }
        Start-Sleep -Milliseconds 100
        $process.Refresh()
    }
    $timedOut = -not $sessionFinished `
        -and [DateTime]::UtcNow -ge $deadline
    if (-not $process.HasExited) {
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
            -Destination (Join-Path $EvidenceDirectory `
                'guest-tes3mp-session-marker.txt') -Force
    }
    if (Test-Path -LiteralPath $guestPreGameMarker -PathType Leaf) {
        Copy-Item -LiteralPath $guestPreGameMarker `
            -Destination (Join-Path $EvidenceDirectory `
                'guest-pregame-session-marker.txt') -Force
    }
    if ($RequireRendererHandoff `
            -and (Test-Path -LiteralPath $guestHandoffTrace -PathType Leaf)) {
        Copy-Item -LiteralPath $guestHandoffTrace `
            -Destination (Join-Path $EvidenceDirectory `
                'guest-renderer-handoff-trace.txt') -Force
    }
    if (Test-Path -LiteralPath $guestNativeWorldMarker -PathType Leaf) {
        Copy-Item -LiteralPath $guestNativeWorldMarker `
            -Destination (Join-Path $EvidenceDirectory `
                'guest-native-world-active.txt') -Force
    }
    $capturedRpcs3Path = Join-Path $EvidenceDirectory 'RPCS3.log'
    $capturedRpcs3Text = if (Test-Path -LiteralPath $capturedRpcs3Path `
            -PathType Leaf) {
        [string](Get-Content -LiteralPath $capturedRpcs3Path -Raw)
    } else { '' }
    $capturedText = $capturedRpcs3Text
    foreach ($name in @('TTY.log')) {
        $path = Join-Path $EvidenceDirectory $name
        if (Test-Path -LiteralPath $path -PathType Leaf) {
            $capturedText += [string](Get-Content -LiteralPath $path -Raw)
        }
    }
    $capturedLines = @($capturedText -split "`r?`n")
    $ppuDecoderLogPattern = `
        '(?m)^\s*PPU Decoder:\s*(?<decoder>[^\r\n]+?)\s*$'
    $ppuDecoderLogMatches = @([regex]::Matches(
            $capturedRpcs3Text, $ppuDecoderLogPattern))
    $ppuDecoderObserved = if ($ppuDecoderLogMatches.Count -eq 1) {
        $ppuDecoderLogMatches[0].Groups['decoder'].Value.Trim()
    } else { '' }
    $ppuDecoderRequestHonored = $ppuDecoderLogMatches.Count -eq 1 `
        -and $ppuDecoderObserved -ceq $selectedPpuDecoder
    $cellEnomemLines = @($capturedLines | Where-Object {
        $_ -match 'CELL_ENOMEM'
    })
    $nativeWorldActiveObserved = Test-NativeWorldMarker $capturedText
    # A CELL_ENOMEM allocation attempt is recoverable when the same run later
    # reaches the native-world marker.  Do not require the emulator to remain
    # alive after capture: an operator may close it normally once the requested
    # framebuffer boundary is visible.
    $cellEnomemRecovered = $cellEnomemLines.Count -gt 0 `
        -and $nativeWorldActiveObserved
    $fatalLines = @($capturedLines | Where-Object {
        $_ -match 'Fatal error:|Failed to start new game:|Unknown function|Access violation|JIT: Out of memory|PPU Trap!|Emulation has been frozen' `
            -or (-not $cellEnomemRecovered -and $_ -match 'CELL_ENOMEM')
    })
    $loaderBoundaryObserved = $capturedText -like `
        '*_sys_prx_register_module(name=“_sysProcessElf”*'
    $llvmCompilationObserved = $capturedText -like `
        '*PPU: LLVM: Compiling module*'
    $capturedMarker = Join-Path $EvidenceDirectory `
        'guest-tes3mp-session-marker.txt'
    $capturedMarkerText = if (Test-Path -LiteralPath $capturedMarker `
            -PathType Leaf) {
        [string](Get-Content -LiteralPath $capturedMarker -Raw)
    } else { '' }
    $capturedPreGameMarker = Join-Path $EvidenceDirectory `
        'guest-pregame-session-marker.txt'
    $capturedPreGameMarkerText = if (Test-Path `
            -LiteralPath $capturedPreGameMarker -PathType Leaf) {
        [string](Get-Content -LiteralPath $capturedPreGameMarker -Raw)
    } else { '' }
    $capturedHandoff = Join-Path $EvidenceDirectory `
        'guest-renderer-handoff-trace.txt'
    $capturedHandoffText = if (Test-Path -LiteralPath $capturedHandoff `
            -PathType Leaf) {
        [string](Get-Content -LiteralPath $capturedHandoff -Raw)
    } else { '' }
    $sessionReady = if ($ExpectedSessionMode -eq 'SinglePlayer') {
        (Test-SinglePlayerMarker $capturedPreGameMarkerText) -and
            $capturedText -like `
                '*OPENMW_PS3_TES3MP_GAME_SHELL_RESULT selected=0*ready=1*active=0*config=skipped*connected=0*preinit=0*request=0*response=0*marker=0*status=skipped*' -and
            $capturedText -notlike `
                '*OPENMW_PS3_TES3MP_GAME_SHELL_CONFIG selected=1*' -and
            $capturedText -notlike `
                '*OPENMW_PS3_TES3MP_GAME_SHELL_PACKET*'
    } else {
        (Test-SessionMarker $capturedMarkerText) -and
            $capturedText -like `
                '*OPENMW_PS3_TES3MP_GAME_SHELL_CONFIG selected=1*status=ready*' -and
            $capturedText -like `
                '*OPENMW_PS3_TES3MP_GAME_SHELL_RESULT selected=1*ready=1*active=1*config=ready*connected=1*preinit=1*request=1*response=1*marker=1*status=ready*'
    }
    $rendererHandoffReady = (Test-RendererHandoff $capturedHandoffText) -and
        (Test-RendererHandoff $capturedText)
    $sessionFinished = $sessionReady -and
        (-not $RequireRendererHandoff -or $rendererHandoffReady)
    $timedOut = $timedOut -and -not $sessionFinished
    $engineEntryObserved = $capturedText -like '*OpenMW version 0.51.0*'
    $peacefulShutdownObserved = $capturedText -like '*Quitting peacefully.*'
    $requiredContentLoaded = $capturedText -like `
        ('*Loading content file {0}*' -f $RequiredContentFile)
    # Preserve the established result field for older work packages while
    # allowing later gates to require user-owned content instead of the legal
    # synthetic fixture.
    $diagnosticContentLoaded = $requiredContentLoaded
    $newGameStartObserved = $capturedText -like '*Starting a new game*'
    $interiorChangeObserved = $capturedText -like '*Changing to interior*'
    $newGameStartFailed = $capturedText -like '*Failed to start new game:*'
    # A native-world marker is stronger evidence that the engine loop reached
    # and rendered the active cell than survival at an arbitrary grace
    # boundary. Accept either so a clean RPCS3 exit after framebuffer capture
    # does not erase the already observed engine-loop evidence.
    $engineLoopEvidenceObserved = $processAliveAtObservation `
        -or $nativeWorldActiveObserved
    $engineLoopObserved = $engineLoopEvidenceObserved `
        -and $diagnosticContentLoaded -and $engineEntryObserved `
        -and $fatalLines.Count -eq 0
    $cellActivationObserved = $engineLoopObserved -and $newGameStartObserved `
        -and $interiorChangeObserved -and -not $newGameStartFailed
    $capturedNativeWorldMarker = Join-Path $EvidenceDirectory `
        'guest-native-world-active.txt'
    $capturedNativeWorldMarkerText = if (Test-Path `
            -LiteralPath $capturedNativeWorldMarker -PathType Leaf) {
        [string](Get-Content -LiteralPath $capturedNativeWorldMarker -Raw)
    } else { '' }
    $nativeWorldMarkerFileObserved = Test-NativeWorldMarker `
        $capturedNativeWorldMarkerText
    $passed = $sessionFinished -and -not $timedOut `
        -and $ppuDecoderRequestHonored `
        -and $fatalLines.Count -eq 0 `
        -and (-not $RequireEngineLoop -or $engineLoopObserved) `
        -and (-not $RequireNewGameStart -or $newGameStartObserved) `
        -and (-not $RequireCellActivation -or $cellActivationObserved) `
        -and (-not $RequireNativeWorldActive `
            -or $nativeWorldActiveObserved) `
        -and (-not $RequireNativeWorldMarkerFile `
            -or $nativeWorldMarkerFileObserved)
    $result = [ordered]@{
        schema_version = 1
        work_package = $effectiveWorkPackage
        rpcs3 = $Rpcs3Exe
        eboot = $Eboot
        eboot_sha256 = (Get-FileHash -LiteralPath $Eboot `
            -Algorithm SHA256).Hash.ToLowerInvariant()
        ppu_decoder_requested = $selectedPpuDecoder
        ppu_decoder = $ppuDecoderObserved
        ppu_decoder_request_honored = $ppuDecoderRequestHonored
        ppu_decoder_observation_count = $ppuDecoderLogMatches.Count
        max_llvm_compile_threads = $MaxLlvmCompileThreads
        rpcs3_config_sha256_before = $rpcs3ConfigSha256Before
        rpcs3_config_sha256_effective = $rpcs3ConfigSha256Effective
        effective_config_captured = (Test-Path -LiteralPath `
            (Join-Path $EvidenceDirectory 'effective-config.yml') -PathType Leaf)
        video_renderer_required = [bool]$UseVideoRenderer
        launch_mode = $launchMode
        pad_profile = $PadProfile
        internet_enabled = $true
        expected_session_mode = $ExpectedSessionMode
        session_mode = $(if ($ExpectedSessionMode -eq 'SinglePlayer') { 0 } else { 1 })
        session_finished = $sessionFinished
        session_ready = $sessionReady
        renderer_handoff_required = [bool]$RequireRendererHandoff
        post_session_grace_seconds = $PostSessionGraceSeconds
        renderer_handoff_ready = $rendererHandoffReady
        engine_entry_observed = $engineEntryObserved
        required_content_file = $RequiredContentFile
        required_content_loaded = $requiredContentLoaded
        diagnostic_content_loaded = $diagnosticContentLoaded
        engine_loop_required = [bool]$RequireEngineLoop
        process_alive_after_grace = $processAliveAtObservation
        engine_loop_observed = $engineLoopObserved
        new_game_start_required = [bool]$RequireNewGameStart
        cell_activation_required = [bool]$RequireCellActivation
        new_game_start_observed = $newGameStartObserved
        interior_change_observed = $interiorChangeObserved
        new_game_start_failed = $newGameStartFailed
        cell_activation_observed = $cellActivationObserved
        native_world_active_required = [bool]$RequireNativeWorldActive
        native_world_active_observed = $nativeWorldActiveObserved
        native_world_marker_file_required = [bool]$RequireNativeWorldMarkerFile
        native_world_marker_file_observed = $nativeWorldMarkerFileObserved
        peaceful_shutdown_observed = $peacefulShutdownObserved
        loader_boundary_observed = $loaderBoundaryObserved
        llvm_compilation_observed = $llvmCompilationObserved
        timed_out = $timedOut
        cell_enomem_lines = $cellEnomemLines.Count
        cell_enomem_recovered_after_native_world = $cellEnomemRecovered
        fatal_lines = $fatalLines.Count
        exit_code = $exitCode
        elapsed_seconds = [math]::Round(
            ([DateTime]::UtcNow - $startedAt).TotalSeconds, 3)
        passed = $passed
    }
    $result | ConvertTo-Json -Depth 4 | Set-Content `
        -LiteralPath (Join-Path $EvidenceDirectory 'result.json') `
        -Encoding utf8
    $result.GetEnumerator() | ForEach-Object {
        '{0}={1}' -f $_.Key, $_.Value
    } | Set-Content -LiteralPath (Join-Path $EvidenceDirectory 'result.txt') `
        -Encoding utf8
}
finally {
    if ($process -and -not $process.HasExited) {
        $actual = Get-Process -Id $process.Id -ErrorAction SilentlyContinue
        if ($actual -and $actual.Path `
            -and [IO.Path]::GetFullPath($actual.Path) -eq $Rpcs3Exe) {
            Stop-Process -Id $process.Id -Force
        }
    }
    foreach ($entry in $originals) {
        Remove-Item -LiteralPath $entry.Path -Force `
            -ErrorAction SilentlyContinue
        $backup = Join-Path $backupRoot $entry.Name
        if (Test-Path -LiteralPath $backup -PathType Leaf) {
            Copy-Item -LiteralPath $backup -Destination $entry.Path -Force
        }
    }
    Remove-Item -LiteralPath $guestMarker -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $guestPreGameMarker -Force `
        -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $guestNativeWorldMarker -Force `
        -ErrorAction SilentlyContinue
}

Get-Content -LiteralPath (Join-Path $EvidenceDirectory 'result.txt')
if (-not $passed) {
    exit 1
}
