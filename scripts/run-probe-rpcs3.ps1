[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [string] $Eboot,

    [ValidateRange(5, 300)]
    [int] $TimeoutSeconds = 60,

    [string] $EvidenceDirectory,

    [switch] $Headless,

    [switch] $AllowRsxElf,

    [ValidateSet('cxx20', 'rsx', 'framepacked', 'cadence', 'combined', 'move', 'pregame', 'tes3mppregame', 'recast', 'lz4', 'spulz4', 'pthread', 'gthread', 'icu', 'ffmpeg', 'bullet', 'osg', 'osgcomponents', 'osgplugins', 'boost', 'mygui', 'openal', 'lua', 'sqlite', 'tes3mp', 'tes3mpstock', 'tes3mpinterop')]
    [string] $ProbeKind = 'cxx20'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
if (-not $Eboot) {
    $Eboot = Join-Path $root 'artifacts\baseline\wp010-v0.1\stage\USRDIR\EBOOT.BIN'
}
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)

foreach ($required in @($Rpcs3Exe, $Eboot)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required file is missing: $required"
    }
}

if ($ProbeKind -in @('rsx', 'framepacked', 'cadence', 'combined', 'spulz4') -and
    [IO.Path]::GetExtension($Eboot).Equals('.elf', [StringComparison]::OrdinalIgnoreCase) -and
    -not $AllowRsxElf) {
    throw 'Native Cell probes must use a sprxlinker-processed EBOOT.BIN. Pass -AllowRsxElf only when the ELF copy has already been processed by sprxlinker.'
}

$conflicts = @(Get-Process -Name 'rpcs3' -ErrorAction SilentlyContinue)
if ($conflicts.Count -ne 0) {
    throw 'RPCS3 is already running; close it before collecting isolated probe evidence.'
}

$rpcs3Root = Split-Path -Parent $Rpcs3Exe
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
$guestIcuPath = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp405_icu.txt'
$guestFfmpegPath = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp410_ffmpeg.txt'
$guestBulletPath = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp415_bullet.txt'
$guestOsgPath = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp420_osg.txt'
$guestOsgComponentsPath = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp425_osg_components.txt'
$guestOsgPluginsPath = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp430_osg_plugins.txt'
$guestBoostPath = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp435_boost.txt'
$guestMyGuiPath = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp440_mygui.txt'
$guestOpenAlPath = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp445_openal.txt'
$guestLuaPath = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp450_lua.txt'
$guestSqlitePath = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp455_sqlite.txt'
$guestPregamePath = Join-Path $rpcs3Root `
    'dev_hdd0\tmp\openmw_ps3_wp350_pregame.txt'
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
if (-not $EvidenceDirectory) {
    $workPackage = if ($ProbeKind -eq 'combined') {
        'wp665'
    } elseif ($ProbeKind -eq 'cadence') {
        'wp645'
    } elseif ($ProbeKind -eq 'framepacked') {
        'wp400'
    } elseif ($ProbeKind -eq 'rsx') {
        'wp100'
    } elseif ($ProbeKind -eq 'move') {
        'wp310'
    } elseif ($ProbeKind -eq 'pregame') {
        'wp350'
    } elseif ($ProbeKind -eq 'tes3mppregame') {
        'wp700'
    } elseif ($ProbeKind -eq 'recast') {
        'wp360'
    } elseif ($ProbeKind -eq 'lz4') {
        'wp370'
    } elseif ($ProbeKind -eq 'spulz4') {
        'wp675'
    } elseif ($ProbeKind -eq 'pthread') {
        'wp390'
    } elseif ($ProbeKind -eq 'gthread') {
        'wp395'
    } elseif ($ProbeKind -eq 'icu') {
        'wp405'
    } elseif ($ProbeKind -eq 'ffmpeg') {
        'wp410'
    } elseif ($ProbeKind -eq 'bullet') {
        'wp415'
    } elseif ($ProbeKind -eq 'osg') {
        'wp420'
    } elseif ($ProbeKind -eq 'osgcomponents') {
        'wp425'
    } elseif ($ProbeKind -eq 'osgplugins') {
        'wp430'
    } elseif ($ProbeKind -eq 'boost') {
        'wp435'
    } elseif ($ProbeKind -eq 'mygui') {
        'wp440'
    } elseif ($ProbeKind -eq 'openal') {
        'wp445'
    } elseif ($ProbeKind -eq 'lua') {
        'wp450'
    } elseif ($ProbeKind -eq 'sqlite') {
        'wp455'
    } elseif ($ProbeKind -eq 'tes3mpinterop') {
        'wp755'
    } elseif ($ProbeKind -eq 'tes3mpstock') {
        'wp745'
    } elseif ($ProbeKind -eq 'tes3mp') {
        'wp740'
    } else {
        'wp010'
    }
    $EvidenceDirectory = Join-Path $root "reports\runtime\$workPackage-rpcs3-$stamp"
}
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$allowedEvidenceRoot = [IO.Path]::GetFullPath((Join-Path $root 'reports\runtime'))
if (-not $EvidenceDirectory.StartsWith($allowedEvidenceRoot + [IO.Path]::DirectorySeparatorChar,
        [StringComparison]::OrdinalIgnoreCase)) {
    throw "EvidenceDirectory must stay below $allowedEvidenceRoot"
}
if (Test-Path -LiteralPath $EvidenceDirectory) {
    $existingEvidence = @(Get-ChildItem -LiteralPath $EvidenceDirectory -Force)
    if ($existingEvidence.Count -ne 0) {
        throw "EvidenceDirectory must be new or empty: $EvidenceDirectory"
    }
}

$backupRoot = Join-Path $EvidenceDirectory 'pretest-backup'
New-Item -ItemType Directory -Path $backupRoot -Force | Out-Null
$hadRpcs3Log = Test-Path -LiteralPath $rpcs3Log -PathType Leaf
$hadTtyLog = Test-Path -LiteralPath $ttyLog -PathType Leaf
$hadRpcs3Config = Test-Path -LiteralPath $rpcs3Config -PathType Leaf
if ($hadRpcs3Log) {
    Copy-Item -LiteralPath $rpcs3Log -Destination (Join-Path $backupRoot 'RPCS3.log') -Force
}
if ($hadTtyLog) {
    Copy-Item -LiteralPath $ttyLog -Destination (Join-Path $backupRoot 'TTY.log') -Force
}
if ($hadRpcs3Config) {
    Copy-Item -LiteralPath $rpcs3Config -Destination (Join-Path $backupRoot 'config.yml') -Force
}

$started = $null
$timedOut = $false
$probeCompleted = $false
$probeFinished = $false
$guestFailures = $null
$exitCode = $null
$guestOsgText = ''
$guestOsgComponentsText = ''
$guestOsgPluginsText = ''
$guestBoostText = ''
$guestMyGuiText = ''
$guestOpenAlText = ''
$guestLuaText = ''
$guestSqliteText = ''
try {
    Remove-Item -LiteralPath $rpcs3Log -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $ttyLog -Force -ErrorAction SilentlyContinue
    if ($ProbeKind -eq 'icu') {
        Remove-Item -LiteralPath $guestIcuPath -Force -ErrorAction SilentlyContinue
    }
    if ($ProbeKind -eq 'ffmpeg') {
        Remove-Item -LiteralPath $guestFfmpegPath -Force -ErrorAction SilentlyContinue
    }
    if ($ProbeKind -eq 'bullet') {
        Remove-Item -LiteralPath $guestBulletPath -Force -ErrorAction SilentlyContinue
    }
    if ($ProbeKind -eq 'osg') {
        Remove-Item -LiteralPath $guestOsgPath -Force -ErrorAction SilentlyContinue
    }
    if ($ProbeKind -eq 'osgcomponents') {
        Remove-Item -LiteralPath $guestOsgComponentsPath -Force `
            -ErrorAction SilentlyContinue
    }
    if ($ProbeKind -eq 'osgplugins') {
        Remove-Item -LiteralPath $guestOsgPluginsPath -Force `
            -ErrorAction SilentlyContinue
    }
    if ($ProbeKind -eq 'boost') {
        Remove-Item -LiteralPath $guestBoostPath -Force `
            -ErrorAction SilentlyContinue
    }
    if ($ProbeKind -eq 'mygui') {
        Remove-Item -LiteralPath $guestMyGuiPath -Force `
            -ErrorAction SilentlyContinue
    }
    if ($ProbeKind -eq 'openal') {
        Remove-Item -LiteralPath $guestOpenAlPath -Force `
            -ErrorAction SilentlyContinue
    }
    if ($ProbeKind -eq 'lua') {
        Remove-Item -LiteralPath $guestLuaPath -Force `
            -ErrorAction SilentlyContinue
    }
    if ($ProbeKind -eq 'sqlite') {
        Remove-Item -LiteralPath $guestSqlitePath -Force `
            -ErrorAction SilentlyContinue
    }

    # RPCS3 normally keeps render targets only on the host GPU. The RSX probe
    # intentionally copies its target back to guest memory, so request the
    # accurate writeback path for this isolated run and restore the file later.
    if ($ProbeKind -in @('rsx', 'framepacked', 'cadence', 'combined')) {
        if (-not $hadRpcs3Config) {
            throw "RPCS3 config is missing: $rpcs3Config"
        }
        $configText = [IO.File]::ReadAllText($rpcs3Config)
        $updatedConfigText = [regex]::Replace(
            $configText,
            '(?m)^(\s*Write Color Buffers:\s*)false\s*$',
            '${1}true')
        if ($updatedConfigText -eq $configText -and
            $configText -notmatch '(?m)^\s*Write Color Buffers:\s*true\s*$') {
            throw 'Could not enable RPCS3 Write Color Buffers for deterministic RSX readback.'
        }
        [IO.File]::WriteAllText($rpcs3Config, $updatedConfigText)
    }
    if ($ProbeKind -in @(
        'tes3mp', 'tes3mppregame', 'tes3mpstock', 'tes3mpinterop')) {
        if (-not $hadRpcs3Config) {
            throw "RPCS3 config is missing: $rpcs3Config"
        }
        $configText = [IO.File]::ReadAllText($rpcs3Config)
        $updatedConfigText = [regex]::Replace(
            $configText,
            '(?m)^(\s*Internet enabled:\s*)\S+\s*$',
            '${1}Connected')
        if ($updatedConfigText -eq $configText -and
            $configText -notmatch `
                '(?m)^\s*Internet enabled:\s*Connected\s*$') {
            throw 'Could not enable RPCS3 networking for the TES3MP probe.'
        }
        [IO.File]::WriteAllText($rpcs3Config, $updatedConfigText)
    }

    # Start-Process joins ArgumentList entries into one command line. RPCS3
    # 0.0.30 therefore needs explicit quotes around paths containing spaces.
    $quotedEboot = '"' + $Eboot.Replace('"', '\"') + '"'
    # RPCS3 --headless processes the flip queue but does not execute the host
    # color-render path needed by the RSX probe's guest-memory verification.
    $launchMode = if ($ProbeKind -in @('rsx', 'framepacked', 'cadence', 'combined')) {
        '--no-gui'
    } elseif ($Headless) {
        '--headless'
    } else {
        '--no-gui'
    }
    $started = Start-Process -FilePath $Rpcs3Exe -WorkingDirectory $rpcs3Root `
        -ArgumentList @($launchMode, $quotedEboot) -WindowStyle Hidden -PassThru
    $deadline = [DateTime]::UtcNow.AddSeconds($TimeoutSeconds)
    while (-not $started.HasExited -and [DateTime]::UtcNow -lt $deadline) {
        $probeText = ''
        $guestIcuText = ''
        $guestFfmpegText = ''
        $guestBulletText = ''
        $guestOsgComponentsText = ''
        $guestOsgPluginsText = ''
        $guestBoostText = ''
        $guestMyGuiText = ''
        $guestOpenAlText = ''
        $guestLuaText = ''
        $guestSqliteText = ''
        if (Test-Path -LiteralPath $ttyLog -PathType Leaf) {
            $probeText += [string](Get-Content -LiteralPath $ttyLog -Tail 80 `
                -ErrorAction SilentlyContinue)
        }
        if (Test-Path -LiteralPath $rpcs3Log -PathType Leaf) {
            $probeText += [string](Get-Content -LiteralPath $rpcs3Log -Tail 160 `
                -ErrorAction SilentlyContinue)
        }
        if ($ProbeKind -eq 'icu' -and
            (Test-Path -LiteralPath $guestIcuPath -PathType Leaf)) {
            $guestIcuText = [string](Get-Content -LiteralPath $guestIcuPath `
                -Raw -ErrorAction SilentlyContinue)
        }
        if ($ProbeKind -eq 'ffmpeg' -and
            (Test-Path -LiteralPath $guestFfmpegPath -PathType Leaf)) {
            $guestFfmpegText = [string](Get-Content `
                -LiteralPath $guestFfmpegPath -Raw `
                -ErrorAction SilentlyContinue)
        }
        if ($ProbeKind -eq 'bullet' -and
            (Test-Path -LiteralPath $guestBulletPath -PathType Leaf)) {
            $guestBulletText = [string](Get-Content `
                -LiteralPath $guestBulletPath -Raw `
                -ErrorAction SilentlyContinue)
        }
        if ($ProbeKind -eq 'osg' -and
            (Test-Path -LiteralPath $guestOsgPath -PathType Leaf)) {
            $guestOsgText = [string](Get-Content `
                -LiteralPath $guestOsgPath -Raw `
                -ErrorAction SilentlyContinue)
        }
        if ($ProbeKind -eq 'osgcomponents' -and
            (Test-Path -LiteralPath $guestOsgComponentsPath -PathType Leaf)) {
            $guestOsgComponentsText = [string](Get-Content `
                -LiteralPath $guestOsgComponentsPath -Raw `
                -ErrorAction SilentlyContinue)
        }
        if ($ProbeKind -eq 'osgplugins' -and
            (Test-Path -LiteralPath $guestOsgPluginsPath -PathType Leaf)) {
            $guestOsgPluginsText = [string](Get-Content `
                -LiteralPath $guestOsgPluginsPath -Raw `
                -ErrorAction SilentlyContinue)
        }
        if ($ProbeKind -eq 'boost' -and
            (Test-Path -LiteralPath $guestBoostPath -PathType Leaf)) {
            $guestBoostText = [string](Get-Content `
                -LiteralPath $guestBoostPath -Raw `
                -ErrorAction SilentlyContinue)
        }
        if ($ProbeKind -eq 'mygui' -and
            (Test-Path -LiteralPath $guestMyGuiPath -PathType Leaf)) {
            $guestMyGuiText = [string](Get-Content `
                -LiteralPath $guestMyGuiPath -Raw `
                -ErrorAction SilentlyContinue)
        }
        if ($ProbeKind -eq 'openal' -and
            (Test-Path -LiteralPath $guestOpenAlPath -PathType Leaf)) {
            $guestOpenAlText = [string](Get-Content `
                -LiteralPath $guestOpenAlPath -Raw `
                -ErrorAction SilentlyContinue)
        }
        if ($ProbeKind -eq 'lua' -and
            (Test-Path -LiteralPath $guestLuaPath -PathType Leaf)) {
            $guestLuaText = [string](Get-Content `
                -LiteralPath $guestLuaPath -Raw `
                -ErrorAction SilentlyContinue)
        }
        if ($ProbeKind -eq 'sqlite' -and
            (Test-Path -LiteralPath $guestSqlitePath -PathType Leaf)) {
            $guestSqliteText = [string](Get-Content `
                -LiteralPath $guestSqlitePath -Raw `
                -ErrorAction SilentlyContinue)
        }
        $probeCompleted = if ($ProbeKind -eq 'combined') {
            $probeText -like '*OPENMW_PS3_COMBINED_PROBE_END failures=0*' -and `
                $probeText -like '*OPENMW_PS3_COMBINED_PROBE_RESULT passed=1*'
        } elseif ($ProbeKind -eq 'cadence') {
            $probeText -like '*OPENMW_PS3_CADENCE_PROBE_END failures=0*' -and `
                $probeText -like '*OPENMW_PS3_CADENCE_PROBE_RESULT passed=1*'
        } elseif ($ProbeKind -eq 'framepacked') {
            $probeText -like '*OPENMW_PS3_RSX_PROBE_END failures=0*' -and `
                $probeText -like '*OPENMW_PS3_FRAME_PACKED_RESULT*'
        } elseif ($ProbeKind -eq 'rsx') {
            ($probeText -like '*OPENMW_PS3_RSX_PROBE_END failures=0*' -and `
                $probeText -like '*OPENMW_PS3_RSX_PROBE_RESULT passed=1*') -or `
                ($probeText -like '*OPENMW_PS3_RSX_COMPRESSED_PROBE_END failures=0*' -and `
                $probeText -like '*OPENMW_PS3_RSX_COMPRESSED_TEXTURE_RESULT passed=1*')
        } elseif ($ProbeKind -eq 'move') {
            $probeText -like '*OPENMW_PS3_WP310_MOVE_END failures=0*' -and `
                $probeText -like '*move_result=*'
        } elseif ($ProbeKind -eq 'tes3mppregame') {
            $probeText -like '*OPENMW_PS3_WP350_PREGAME_END*runtime_bound=1*binding_generation=1*result_written=1*tes3mp_ready=1*' -and `
                $probeText -like '*handoff profile=* session=1* saved=1*' -and `
                $probeText -like '*OPENMW_PS3_TES3MP_PREGAME_RESULT selected=1*passed=1*active=1*connected=1*preinit=1*request=1*response=1*ack=0*status=ready*'
        } elseif ($ProbeKind -eq 'pregame') {
            $probeText -like '*OPENMW_PS3_WP350_PREGAME_END*runtime_bound=1*binding_generation=1*result_written=1*' -and `
                $probeText -like '*handoff profile=* saved=1*'
        } elseif ($ProbeKind -eq 'recast') {
            $probeText -like '*OPENMW_PS3_WP360_RECAST_END failures=0*' -and `
                $probeText -like '*recast_result passed=1*'
        } elseif ($ProbeKind -eq 'lz4') {
            $probeText -like '*OPENMW_PS3_WP370_LZ4_END failures=0*' -and `
                $probeText -like '*lz4_result passed=1*'
        } elseif ($ProbeKind -eq 'spulz4') {
            $probeText -like '*OPENMW_PS3_SPU_LZ4_PROBE_END failures=0*' -and `
                $probeText -like '*OPENMW_PS3_SPU_LZ4_PROBE_RESULT passed=1*'
        } elseif ($ProbeKind -eq 'pthread') {
            $probeText -like '*OPENMW_PS3_WP390_PTHREAD_END failures=0*' -and `
                $probeText -like '*pthread_result passed=1*'
        } elseif ($ProbeKind -eq 'gthread') {
            $probeText -like '*OPENMW_PS3_WP395_GTHREAD_END failures=0*' -and `
                $probeText -like '*gthread_result passed=1*'
        } elseif ($ProbeKind -eq 'icu') {
            ($probeText -like '*OPENMW_PS3_WP405_ICU_END failures=0*' -and `
                $probeText -like '*icu_result passed=1*') -or `
                $guestIcuText -like '*icu_result passed=1*'
        } elseif ($ProbeKind -eq 'ffmpeg') {
            ($probeText -like '*OPENMW_PS3_WP410_FFMPEG_END failures=0*' -and `
                $probeText -like '*ffmpeg_result passed=1*bounded_tx=1*') -or `
                ($guestFfmpegText -like '*ffmpeg_result passed=1*bounded_tx=1*' -and `
                    $guestFfmpegText -like '*OPENMW_PS3_WP410_FFMPEG_END failures=0*')
        } elseif ($ProbeKind -eq 'bullet') {
            ($probeText -like '*OPENMW_PS3_WP415_BULLET_END failures=0*' -and `
                $probeText -like '*bullet_result passed=1*double=1*threadsafe=1*hash=e0243f1ad22b6c7e*') -or `
                ($guestBulletText -like '*bullet_result passed=1*double=1*threadsafe=1*hash=e0243f1ad22b6c7e*' -and `
                    $guestBulletText -like '*OPENMW_PS3_WP415_BULLET_END failures=0*')
        } elseif ($ProbeKind -eq 'osg') {
            ($probeText -like '*OPENMW_PS3_WP420_OSG_END failures=0*' -and `
                $probeText -like '*osg_result passed=1*frontend_only=1*thread_start=1*gl_calls=0*hash=2f95093b69e2ce68*') -or `
                ($guestOsgText -like '*osg_result passed=1*frontend_only=1*thread_start=1*gl_calls=0*hash=2f95093b69e2ce68*' -and `
                    $guestOsgText -like '*OPENMW_PS3_WP420_OSG_END failures=0*')
        } elseif ($ProbeKind -eq 'osgcomponents') {
            ($probeText -like '*OPENMW_PS3_WP425_OSG_COMPONENTS_END failures=0*' -and `
                $probeText -like '*osg_components passed=1*animation=1*database=1*event=1*effects=1*particle=1*text=1*shadow=1*simulation=1*viewer=1*static_loader=1*gl_calls=0*hash=8bb55f1a43c754ee*') -or `
                ($guestOsgComponentsText -like '*osg_components passed=1*animation=1*database=1*event=1*effects=1*particle=1*text=1*shadow=1*simulation=1*viewer=1*static_loader=1*gl_calls=0*hash=8bb55f1a43c754ee*' -and `
                    $guestOsgComponentsText -like '*OPENMW_PS3_WP425_OSG_COMPONENTS_END failures=0*')
        } elseif ($ProbeKind -eq 'osgplugins') {
            ($probeText -like '*OPENMW_PS3_WP430_OSG_PLUGINS_END failures=0*' -and `
                $probeText -like '*osg_plugins passed=1*bmp=1*dds=1*freetype=1*jpeg=1*osg=1*png=1*serializers_osg=1*tga=1*registered=8*roundtrips=5*gl_calls=0*api_errors=0*hash=ff072dbe3b808c99*') -or `
                ($guestOsgPluginsText -like '*osg_plugins passed=1*bmp=1*dds=1*freetype=1*jpeg=1*osg=1*png=1*serializers_osg=1*tga=1*registered=8*roundtrips=5*gl_calls=0*api_errors=0*hash=ff072dbe3b808c99*' -and `
                    $guestOsgPluginsText -like '*OPENMW_PS3_WP430_OSG_PLUGINS_END failures=0*')
        } elseif ($ProbeKind -eq 'boost') {
            ($probeText -like '*OPENMW_PS3_WP435_BOOST_END failures=0*' -and `
                $probeText -like '*boost_result passed=1*version=107500*platform=1*threads=1*pthreads=1*command_line=1*config_file=1*invalid_option=1*iostreams=1*payload_bytes=32*hash=c0ca5cb1a89e08b1*') -or `
                ($guestBoostText -like '*boost_result passed=1*version=107500*platform=1*threads=1*pthreads=1*command_line=1*config_file=1*invalid_option=1*iostreams=1*payload_bytes=32*hash=c0ca5cb1a89e08b1*' -and `
                    $guestBoostText -like '*OPENMW_PS3_WP435_BOOST_END failures=0*')
        } elseif ($ProbeKind -eq 'mygui') {
            ($probeText -like '*OPENMW_PS3_WP440_MYGUI_END failures=0*' -and `
                $probeText -like '*mygui_result passed=1*version=197635*static=1*plugins_disabled=1*unicode=1*xml=1*values=1*memory_stream=1*font_object=1*freetype=1*xml_bytes=85*hash=56b0ab04be70abf5*') -or `
                ($guestMyGuiText -like '*mygui_result passed=1*version=197635*static=1*plugins_disabled=1*unicode=1*xml=1*values=1*memory_stream=1*font_object=1*freetype=1*xml_bytes=85*hash=56b0ab04be70abf5*' -and `
                    $guestMyGuiText -like '*OPENMW_PS3_WP440_MYGUI_END failures=0*')
        } elseif ($ProbeKind -eq 'openal') {
            ($probeText -like '*OPENMW_PS3_WP445_OPENAL_END failures=0*' -and `
                $probeText -like '*openal_result passed=1*static=1*device=1*context=1*frequency=1*extensions=1*buffer=1*efx=1*queue=1*playback=1*hz=48000*hash=59262aa9933fbefc*') -or `
                ($guestOpenAlText -like '*openal_result passed=1*static=1*device=1*context=1*frequency=1*extensions=1*buffer=1*efx=1*queue=1*playback=1*hz=48000*hash=59262aa9933fbefc*' -and `
                    $guestOpenAlText -like '*OPENMW_PS3_WP445_OPENAL_END failures=0*')
        } elseif ($ProbeKind -eq 'lua') {
            ($probeText -like '*OPENMW_PS3_WP450_LUA_END failures=0*' -and `
                $probeText -like '*lua_result passed=1*static=1*version_ok=1*abi=1*allocator=1*libraries=1*language=1*coroutine=1*bytecode=1*errors=1*released=1*version=504*integer_bits=64*number_bits=64*hash=6402ff7415297f97*') -or `
                ($guestLuaText -like '*lua_result passed=1*static=1*version_ok=1*abi=1*allocator=1*libraries=1*language=1*coroutine=1*bytecode=1*errors=1*released=1*version=504*integer_bits=64*number_bits=64*hash=6402ff7415297f97*' -and `
                    $guestLuaText -like '*OPENMW_PS3_WP450_LUA_END failures=0*')
        } elseif ($ProbeKind -eq 'sqlite') {
            ($probeText -like '*OPENMW_PS3_WP455_SQLITE_END failures=0*' -and `
                $probeText -like '*sqlite_result passed=1*static=1*version_ok=1*thread=1*vfs=1*memory=1*file=1*transaction=1*locking=1*integrity=1*errors=1*cleanup=1*version=3041001*page_size=4096*rows=1*hash=dc49b6d33fa9ce49*') -or `
                ($guestSqliteText -like '*sqlite_result passed=1*static=1*version_ok=1*thread=1*vfs=1*memory=1*file=1*transaction=1*locking=1*integrity=1*errors=1*cleanup=1*version=3041001*page_size=4096*rows=1*hash=dc49b6d33fa9ce49*' -and `
                    $guestSqliteText -like '*OPENMW_PS3_WP455_SQLITE_END failures=0*')
        } elseif ($ProbeKind -eq 'tes3mpinterop') {
            $probeText -like '*OPENMW_PS3_TES3MP_INTEROP_RESULT passed=1 role=peer connected=1 preinit=1 request=1 response=1 preload_gated=1 local_baseinfo=1 loaded=1 stats=1 position=1 cell=1 cell_state=1 requests=4 responses=4 request_failures=0 remote_guid=1 remote_identity=1 remote_stats=1 remote_position=1 remote_cell=1 remote_disconnect=0 registry=1*stats_receives=*active=1 malformed=0 losses=0*' -and `
                $probeText -like '*OPENMW_PS3_TES3MP_INTEROP_END role=peer failures=0*'
        } elseif ($ProbeKind -eq 'tes3mpstock') {
            $probeText -like '*OPENMW_PS3_TES3MP_STOCK_RESULT passed=1*connected=1*preinit=1*request=1*response=1*ack=0*initial_baseinfo=0*preload_gated=1*local_baseinfo=1*loaded=1*stats=1*position=1*cell=1*cell_state=1*requests=4*responses=4*request_failures=0*active=1*malformed=0*losses=0*' -and `
                $probeText -like '*OPENMW_PS3_TES3MP_STOCK_END failures=0*'
        } elseif ($ProbeKind -eq 'tes3mp') {
            $probeText -like '*OPENMW_PS3_TES3MP_PROBE_RESULT passed=1*connected=1*preinit=1*request=1*response=1*ack=0*' -and `
                $probeText -like '*initial_baseinfo=0*startup_queue_empty=1*preload_gated=1*local_baseinfo=1*loaded=1*position_sent=1*remote=1*remote_guid=1*state=1*cell_sent=1*remote_cell=1*remote_cell_guid=1*cell_state=1*identity=1*disconnect=1*actor_motion=1*bridge=1*' -and `
                $probeText -like '*OPENMW_PS3_TES3MP_PROBE_END failures=0*'
        } else {
            $probeText -like '*OPENMW_PS3_PROBE_END failures=*' -and `
                $probeText -like '*"name":"static_destruction"*'
        }
        $probeFinished = $probeCompleted -or
            ($ProbeKind -in @('rsx', 'framepacked') -and `
                $probeText -like '*OPENMW_PS3_RSX_PROBE_FAIL*') -or
            ($ProbeKind -eq 'combined' -and `
                $probeText -like '*OPENMW_PS3_COMBINED_PROBE_FAIL*') -or
            ($ProbeKind -eq 'cadence' -and `
                $probeText -like '*OPENMW_PS3_CADENCE_PROBE_FAIL*') -or
            ($ProbeKind -eq 'spulz4' -and `
                $probeText -like '*OPENMW_PS3_SPU_LZ4_PROBE_END failures=*') -or
            ($ProbeKind -eq 'pthread' -and `
                $probeText -like '*OPENMW_PS3_WP390_PTHREAD_END failures=*') -or
            ($ProbeKind -eq 'gthread' -and `
                $probeText -like '*OPENMW_PS3_WP395_GTHREAD_END failures=*') -or
            ($ProbeKind -eq 'icu' -and `
                ($probeText -like '*OPENMW_PS3_WP405_ICU_END failures=*' -or `
                    $guestIcuText -like '*icu_result passed=*')) -or
            ($ProbeKind -eq 'ffmpeg' -and `
                ($probeText -like '*OPENMW_PS3_WP410_FFMPEG_END failures=*' -or `
                    $guestFfmpegText -like '*OPENMW_PS3_WP410_FFMPEG_END failures=*')) -or
            ($ProbeKind -eq 'bullet' -and `
                ($probeText -like '*OPENMW_PS3_WP415_BULLET_END failures=*' -or `
                    $guestBulletText -like '*OPENMW_PS3_WP415_BULLET_END failures=*')) -or
            ($ProbeKind -eq 'osg' -and `
                ($probeText -like '*OPENMW_PS3_WP420_OSG_END failures=*' -or `
                    $guestOsgText -like '*OPENMW_PS3_WP420_OSG_END failures=*')) -or
            ($ProbeKind -eq 'osgcomponents' -and `
                ($probeText -like '*OPENMW_PS3_WP425_OSG_COMPONENTS_END failures=*' -or `
                    $guestOsgComponentsText -like '*OPENMW_PS3_WP425_OSG_COMPONENTS_END failures=*')) -or
            ($ProbeKind -eq 'osgplugins' -and `
                ($probeText -like '*OPENMW_PS3_WP430_OSG_PLUGINS_END failures=*' -or `
                    $guestOsgPluginsText -like '*OPENMW_PS3_WP430_OSG_PLUGINS_END failures=*')) -or
            ($ProbeKind -eq 'boost' -and `
                ($probeText -like '*OPENMW_PS3_WP435_BOOST_END failures=*' -or `
                    $guestBoostText -like '*OPENMW_PS3_WP435_BOOST_END failures=*')) -or
            ($ProbeKind -eq 'mygui' -and `
                ($probeText -like '*OPENMW_PS3_WP440_MYGUI_END failures=*' -or `
                    $guestMyGuiText -like '*OPENMW_PS3_WP440_MYGUI_END failures=*')) -or
            ($ProbeKind -eq 'openal' -and `
                ($probeText -like '*OPENMW_PS3_WP445_OPENAL_END failures=*' -or `
                    $guestOpenAlText -like '*OPENMW_PS3_WP445_OPENAL_END failures=*')) -or
            ($ProbeKind -eq 'lua' -and `
                ($probeText -like '*OPENMW_PS3_WP450_LUA_END failures=*' -or `
                    $guestLuaText -like '*OPENMW_PS3_WP450_LUA_END failures=*')) -or
            ($ProbeKind -eq 'sqlite' -and `
                ($probeText -like '*OPENMW_PS3_WP455_SQLITE_END failures=*' -or `
                    $guestSqliteText -like '*OPENMW_PS3_WP455_SQLITE_END failures=*')) -or
            ($ProbeKind -eq 'tes3mppregame' -and `
                $probeText -like '*OPENMW_PS3_TES3MP_PREGAME_RESULT selected=1*') -or
            ($ProbeKind -eq 'tes3mp' -and `
                $probeText -like '*OPENMW_PS3_TES3MP_PROBE_END failures=*')
        $probeFinished = $probeFinished -or
            ($ProbeKind -eq 'tes3mpinterop' -and `
                $probeText -like '*OPENMW_PS3_TES3MP_INTEROP_END role=peer failures=*') -or
            ($ProbeKind -eq 'tes3mpstock' -and `
                $probeText -like '*OPENMW_PS3_TES3MP_STOCK_END failures=*')
        if ($probeFinished) {
            break
        }
        Start-Sleep -Milliseconds 100
        $started.Refresh()
    }

    if (-not $started.HasExited) {
        $timedOut = -not $probeFinished
        $actual = Get-Process -Id $started.Id -ErrorAction SilentlyContinue
        if ($actual -and [IO.Path]::GetFullPath($actual.Path) -eq $Rpcs3Exe) {
            Stop-Process -Id $started.Id -Force
            $actual.WaitForExit()
        }
    }
    else {
        $exitCode = $started.ExitCode
    }

    Start-Sleep -Milliseconds 500
    if (Test-Path -LiteralPath $ttyLog -PathType Leaf) {
        $finalTtyText = [string](Get-Content -LiteralPath $ttyLog -Raw -ErrorAction SilentlyContinue)
        $probeCompleted = if ($ProbeKind -eq 'combined') {
            $finalTtyText -like '*OPENMW_PS3_COMBINED_PROBE_END failures=0*' -and `
                $finalTtyText -like '*OPENMW_PS3_COMBINED_PROBE_RESULT passed=1*'
        } elseif ($ProbeKind -eq 'cadence') {
            $finalTtyText -like '*OPENMW_PS3_CADENCE_PROBE_END failures=0*' -and `
                $finalTtyText -like '*OPENMW_PS3_CADENCE_PROBE_RESULT passed=1*'
        } elseif ($ProbeKind -eq 'framepacked') {
            $finalTtyText -like '*OPENMW_PS3_RSX_PROBE_END failures=0*' -and `
                $finalTtyText -like '*OPENMW_PS3_FRAME_PACKED_RESULT*'
        } elseif ($ProbeKind -eq 'rsx') {
            ($finalTtyText -like '*OPENMW_PS3_RSX_PROBE_END failures=0*' -and `
                $finalTtyText -like '*OPENMW_PS3_RSX_PROBE_RESULT passed=1*') -or `
                ($finalTtyText -like '*OPENMW_PS3_RSX_COMPRESSED_PROBE_END failures=0*' -and `
                $finalTtyText -like '*OPENMW_PS3_RSX_COMPRESSED_TEXTURE_RESULT passed=1*')
        } elseif ($ProbeKind -eq 'move') {
            $finalTtyText -like '*OPENMW_PS3_WP310_MOVE_END failures=0*' -and `
                $finalTtyText -like '*move_result=*'
        } elseif ($ProbeKind -eq 'tes3mppregame') {
            $finalTtyText -like '*OPENMW_PS3_WP350_PREGAME_END*runtime_bound=1*binding_generation=1*result_written=1*tes3mp_ready=1*' -and `
                $finalTtyText -like '*handoff profile=* session=1* saved=1*' -and `
                $finalTtyText -like '*OPENMW_PS3_TES3MP_PREGAME_RESULT selected=1*passed=1*active=1*connected=1*preinit=1*request=1*response=1*ack=0*status=ready*'
        } elseif ($ProbeKind -eq 'pregame') {
            $finalTtyText -like '*OPENMW_PS3_WP350_PREGAME_END*runtime_bound=1*binding_generation=1*result_written=1*' -and `
                $finalTtyText -like '*handoff profile=* saved=1*'
        } elseif ($ProbeKind -eq 'recast') {
            $finalTtyText -like '*OPENMW_PS3_WP360_RECAST_END failures=0*' -and `
                $finalTtyText -like '*recast_result passed=1*'
        } elseif ($ProbeKind -eq 'lz4') {
            $finalTtyText -like '*OPENMW_PS3_WP370_LZ4_END failures=0*' -and `
                $finalTtyText -like '*lz4_result passed=1*'
        } elseif ($ProbeKind -eq 'spulz4') {
            $finalTtyText -like '*OPENMW_PS3_SPU_LZ4_PROBE_END failures=0*' -and `
                $finalTtyText -like '*OPENMW_PS3_SPU_LZ4_PROBE_RESULT passed=1*'
        } elseif ($ProbeKind -eq 'pthread') {
            $finalTtyText -like '*OPENMW_PS3_WP390_PTHREAD_END failures=0*' -and `
                $finalTtyText -like '*pthread_result passed=1*'
        } elseif ($ProbeKind -eq 'gthread') {
            $finalTtyText -like '*OPENMW_PS3_WP395_GTHREAD_END failures=0*' -and `
                $finalTtyText -like '*gthread_result passed=1*'
        } elseif ($ProbeKind -eq 'icu') {
            $finalTtyText -like '*OPENMW_PS3_WP405_ICU_END failures=0*' -and `
                $finalTtyText -like '*icu_result passed=1*'
        } elseif ($ProbeKind -eq 'ffmpeg') {
            $finalTtyText -like '*OPENMW_PS3_WP410_FFMPEG_END failures=0*' -and `
                $finalTtyText -like '*ffmpeg_result passed=1*bounded_tx=1*'
        } elseif ($ProbeKind -eq 'bullet') {
            $finalTtyText -like '*OPENMW_PS3_WP415_BULLET_END failures=0*' -and `
                $finalTtyText -like '*bullet_result passed=1*double=1*threadsafe=1*hash=e0243f1ad22b6c7e*'
        } elseif ($ProbeKind -eq 'osg') {
            $finalTtyText -like '*OPENMW_PS3_WP420_OSG_END failures=0*' -and `
                $finalTtyText -like '*osg_result passed=1*frontend_only=1*thread_start=1*gl_calls=0*hash=2f95093b69e2ce68*'
        } elseif ($ProbeKind -eq 'osgcomponents') {
            $finalTtyText -like '*OPENMW_PS3_WP425_OSG_COMPONENTS_END failures=0*' -and `
                $finalTtyText -like '*osg_components passed=1*animation=1*database=1*event=1*effects=1*particle=1*text=1*shadow=1*simulation=1*viewer=1*static_loader=1*gl_calls=0*hash=8bb55f1a43c754ee*'
        } elseif ($ProbeKind -eq 'osgplugins') {
            $finalTtyText -like '*OPENMW_PS3_WP430_OSG_PLUGINS_END failures=0*' -and `
                $finalTtyText -like '*osg_plugins passed=1*bmp=1*dds=1*freetype=1*jpeg=1*osg=1*png=1*serializers_osg=1*tga=1*registered=8*roundtrips=5*gl_calls=0*api_errors=0*hash=ff072dbe3b808c99*'
        } elseif ($ProbeKind -eq 'boost') {
            $finalTtyText -like '*OPENMW_PS3_WP435_BOOST_END failures=0*' -and `
                $finalTtyText -like '*boost_result passed=1*version=107500*platform=1*threads=1*pthreads=1*command_line=1*config_file=1*invalid_option=1*iostreams=1*payload_bytes=32*hash=c0ca5cb1a89e08b1*'
        } elseif ($ProbeKind -eq 'mygui') {
            $finalTtyText -like '*OPENMW_PS3_WP440_MYGUI_END failures=0*' -and `
                $finalTtyText -like '*mygui_result passed=1*version=197635*static=1*plugins_disabled=1*unicode=1*xml=1*values=1*memory_stream=1*font_object=1*freetype=1*xml_bytes=85*hash=56b0ab04be70abf5*'
        } elseif ($ProbeKind -eq 'openal') {
            $finalTtyText -like '*OPENMW_PS3_WP445_OPENAL_END failures=0*' -and `
                $finalTtyText -like '*openal_result passed=1*static=1*device=1*context=1*frequency=1*extensions=1*buffer=1*efx=1*queue=1*playback=1*hz=48000*hash=59262aa9933fbefc*'
        } elseif ($ProbeKind -eq 'lua') {
            $finalTtyText -like '*OPENMW_PS3_WP450_LUA_END failures=0*' -and `
                $finalTtyText -like '*lua_result passed=1*static=1*version_ok=1*abi=1*allocator=1*libraries=1*language=1*coroutine=1*bytecode=1*errors=1*released=1*version=504*integer_bits=64*number_bits=64*hash=6402ff7415297f97*'
        } elseif ($ProbeKind -eq 'sqlite') {
            $finalTtyText -like '*OPENMW_PS3_WP455_SQLITE_END failures=0*' -and `
                $finalTtyText -like '*sqlite_result passed=1*static=1*version_ok=1*thread=1*vfs=1*memory=1*file=1*transaction=1*locking=1*integrity=1*errors=1*cleanup=1*version=3041001*page_size=4096*rows=1*hash=dc49b6d33fa9ce49*'
        } elseif ($ProbeKind -eq 'tes3mpinterop') {
            $finalTtyText -like '*OPENMW_PS3_TES3MP_INTEROP_RESULT passed=1 role=peer connected=1 preinit=1 request=1 response=1 preload_gated=1 local_baseinfo=1 loaded=1 stats=1 position=1 cell=1 cell_state=1 requests=4 responses=4 request_failures=0 remote_guid=1 remote_identity=1 remote_stats=1 remote_position=1 remote_cell=1 remote_disconnect=0 registry=1*stats_receives=*active=1 malformed=0 losses=0*' -and `
                $finalTtyText -like '*OPENMW_PS3_TES3MP_INTEROP_END role=peer failures=0*'
        } elseif ($ProbeKind -eq 'tes3mpstock') {
            $finalTtyText -like '*OPENMW_PS3_TES3MP_STOCK_RESULT passed=1*connected=1*preinit=1*request=1*response=1*ack=0*initial_baseinfo=0*preload_gated=1*local_baseinfo=1*loaded=1*stats=1*position=1*cell=1*cell_state=1*requests=4*responses=4*request_failures=0*active=1*malformed=0*losses=0*' -and `
                $finalTtyText -like '*OPENMW_PS3_TES3MP_STOCK_END failures=0*'
        } elseif ($ProbeKind -eq 'tes3mp') {
            $finalTtyText -like '*OPENMW_PS3_TES3MP_PROBE_RESULT passed=1*connected=1*preinit=1*request=1*response=1*ack=0*' -and `
                $finalTtyText -like '*initial_baseinfo=0*startup_queue_empty=1*preload_gated=1*local_baseinfo=1*loaded=1*position_sent=1*remote=1*remote_guid=1*state=1*cell_sent=1*remote_cell=1*remote_cell_guid=1*cell_state=1*identity=1*disconnect=1*actor_motion=1*bridge=1*' -and `
                $finalTtyText -like '*OPENMW_PS3_TES3MP_PROBE_END failures=0*'
        } else {
            $finalTtyText -like '*OPENMW_PS3_PROBE_END failures=*' -and `
                $finalTtyText -like '*"name":"static_destruction"*'
        }
        $probeFinished = $probeCompleted -or
            ($ProbeKind -in @('rsx', 'framepacked') -and `
                $finalTtyText -like '*OPENMW_PS3_RSX_PROBE_FAIL*') -or
            ($ProbeKind -eq 'combined' -and `
                $finalTtyText -like '*OPENMW_PS3_COMBINED_PROBE_FAIL*') -or
            ($ProbeKind -eq 'cadence' -and `
                $finalTtyText -like '*OPENMW_PS3_CADENCE_PROBE_FAIL*') -or
            ($ProbeKind -eq 'spulz4' -and `
                $finalTtyText -like '*OPENMW_PS3_SPU_LZ4_PROBE_END failures=*') -or
            ($ProbeKind -eq 'pthread' -and `
                $finalTtyText -like '*OPENMW_PS3_WP390_PTHREAD_END failures=*') -or
            ($ProbeKind -eq 'gthread' -and `
                $finalTtyText -like '*OPENMW_PS3_WP395_GTHREAD_END failures=*') -or
            ($ProbeKind -eq 'icu' -and `
                $finalTtyText -like '*OPENMW_PS3_WP405_ICU_END failures=*') -or
            ($ProbeKind -eq 'ffmpeg' -and `
                $finalTtyText -like '*OPENMW_PS3_WP410_FFMPEG_END failures=*') -or
            ($ProbeKind -eq 'bullet' -and `
                $finalTtyText -like '*OPENMW_PS3_WP415_BULLET_END failures=*') -or
            ($ProbeKind -eq 'osg' -and `
                $finalTtyText -like '*OPENMW_PS3_WP420_OSG_END failures=*') -or
            ($ProbeKind -eq 'osgcomponents' -and `
                $finalTtyText -like '*OPENMW_PS3_WP425_OSG_COMPONENTS_END failures=*') -or
            ($ProbeKind -eq 'osgplugins' -and `
                $finalTtyText -like '*OPENMW_PS3_WP430_OSG_PLUGINS_END failures=*') -or
            ($ProbeKind -eq 'boost' -and `
                $finalTtyText -like '*OPENMW_PS3_WP435_BOOST_END failures=*') -or
            ($ProbeKind -eq 'mygui' -and `
                $finalTtyText -like '*OPENMW_PS3_WP440_MYGUI_END failures=*') -or
            ($ProbeKind -eq 'openal' -and `
                $finalTtyText -like '*OPENMW_PS3_WP445_OPENAL_END failures=*') -or
            ($ProbeKind -eq 'lua' -and `
                $finalTtyText -like '*OPENMW_PS3_WP450_LUA_END failures=*') -or
            ($ProbeKind -eq 'sqlite' -and `
                $finalTtyText -like '*OPENMW_PS3_WP455_SQLITE_END failures=*') -or
            ($ProbeKind -eq 'tes3mppregame' -and `
                $finalTtyText -like '*OPENMW_PS3_TES3MP_PREGAME_RESULT selected=1*') -or
            ($ProbeKind -eq 'tes3mp' -and `
                $finalTtyText -like '*OPENMW_PS3_TES3MP_PROBE_END failures=*')
        $probeFinished = $probeFinished -or
            ($ProbeKind -eq 'tes3mpinterop' -and `
                $finalTtyText -like '*OPENMW_PS3_TES3MP_INTEROP_END role=peer failures=*') -or
            ($ProbeKind -eq 'tes3mpstock' -and `
                $finalTtyText -like '*OPENMW_PS3_TES3MP_STOCK_END failures=*')
        $endPattern = if ($ProbeKind -eq 'combined') {
            'OPENMW_PS3_COMBINED_PROBE_END failures=(\d+)'
        } elseif ($ProbeKind -eq 'cadence') {
            'OPENMW_PS3_CADENCE_PROBE_END failures=(\d+)'
        } elseif ($ProbeKind -eq 'rsx') {
            'OPENMW_PS3_(?:RSX_PROBE|RSX_COMPRESSED_PROBE)_END failures=(\d+)'
        } elseif ($ProbeKind -eq 'framepacked') {
            'OPENMW_PS3_RSX_PROBE_END failures=(\d+)'
        } elseif ($ProbeKind -eq 'move') {
            'OPENMW_PS3_WP310_MOVE_END failures=(\d+)'
        } elseif ($ProbeKind -in @('pregame', 'tes3mppregame')) {
            $null
        } elseif ($ProbeKind -eq 'recast') {
            'OPENMW_PS3_WP360_RECAST_END failures=(\d+)'
        } elseif ($ProbeKind -eq 'lz4') {
            'OPENMW_PS3_WP370_LZ4_END failures=(\d+)'
        } elseif ($ProbeKind -eq 'spulz4') {
            'OPENMW_PS3_SPU_LZ4_PROBE_END failures=(\d+)'
        } elseif ($ProbeKind -eq 'pthread') {
            'OPENMW_PS3_WP390_PTHREAD_END failures=(\d+)'
        } elseif ($ProbeKind -eq 'gthread') {
            'OPENMW_PS3_WP395_GTHREAD_END failures=(\d+)'
        } elseif ($ProbeKind -eq 'icu') {
            'OPENMW_PS3_WP405_ICU_END failures=(\d+)'
        } elseif ($ProbeKind -eq 'ffmpeg') {
            'OPENMW_PS3_WP410_FFMPEG_END failures=(\d+)'
        } elseif ($ProbeKind -eq 'bullet') {
            'OPENMW_PS3_WP415_BULLET_END failures=(\d+)'
        } elseif ($ProbeKind -eq 'osg') {
            'OPENMW_PS3_WP420_OSG_END failures=(\d+)'
        } elseif ($ProbeKind -eq 'osgcomponents') {
            'OPENMW_PS3_WP425_OSG_COMPONENTS_END failures=(\d+)'
        } elseif ($ProbeKind -eq 'osgplugins') {
            'OPENMW_PS3_WP430_OSG_PLUGINS_END failures=(\d+)'
        } elseif ($ProbeKind -eq 'boost') {
            'OPENMW_PS3_WP435_BOOST_END failures=(\d+)'
        } elseif ($ProbeKind -eq 'mygui') {
            'OPENMW_PS3_WP440_MYGUI_END failures=(\d+)'
        } elseif ($ProbeKind -eq 'openal') {
            'OPENMW_PS3_WP445_OPENAL_END failures=(\d+)'
        } elseif ($ProbeKind -eq 'lua') {
            'OPENMW_PS3_WP450_LUA_END failures=(\d+)'
        } elseif ($ProbeKind -eq 'sqlite') {
            'OPENMW_PS3_WP455_SQLITE_END failures=(\d+)'
        } elseif ($ProbeKind -eq 'tes3mpinterop') {
            'OPENMW_PS3_TES3MP_INTEROP_END role=peer failures=(\d+)'
        } elseif ($ProbeKind -eq 'tes3mpstock') {
            'OPENMW_PS3_TES3MP_STOCK_END failures=(\d+)'
        } elseif ($ProbeKind -eq 'tes3mp') {
            'OPENMW_PS3_TES3MP_PROBE_END failures=(\d+)'
        } else {
            'OPENMW_PS3_PROBE_END failures=(\d+)'
        }
        if ($ProbeKind -in @('pregame', 'tes3mppregame') -and $probeCompleted) {
            $guestFailures = 0
        } elseif ($null -ne $endPattern) {
            $endMatch = [regex]::Match($finalTtyText, $endPattern)
            if ($endMatch.Success) {
                $guestFailures = [int]$endMatch.Groups[1].Value
            }
        }
    }
    if ($ProbeKind -in @('pregame', 'tes3mppregame') -and $probeCompleted) {
        if (-not (Test-Path -LiteralPath $guestPregamePath -PathType Leaf)) {
            $probeCompleted = $false
            $probeFinished = $true
        }
        else {
            $finalGuestPregameText = [string](Get-Content `
                -LiteralPath $guestPregamePath -Raw `
                -ErrorAction SilentlyContinue)
            $probeCompleted = $finalGuestPregameText -like '*schema=2*' -and `
                $finalGuestPregameText -like '*save_bytes=16*' -and `
                $finalGuestPregameText -like '*handoff_ready=1*' -and `
                $finalGuestPregameText -like '*handoff_configuration_valid=1*' -and `
                $finalGuestPregameText -like '*display_presented=1*' -and `
                $finalGuestPregameText -like '*openmw_runtime_bound=1*' -and `
                $finalGuestPregameText -like '*session_mode=1*'
            $probeFinished = $true
            if ($probeCompleted) {
                $guestFailures = 0
            }
        }
    }
    if ($ProbeKind -eq 'ffmpeg' -and
        (Test-Path -LiteralPath $guestFfmpegPath -PathType Leaf)) {
        $finalGuestFfmpegText = [string](Get-Content `
            -LiteralPath $guestFfmpegPath -Raw -ErrorAction SilentlyContinue)
        $guestEndMatch = [regex]::Match($finalGuestFfmpegText,
            'OPENMW_PS3_WP410_FFMPEG_END failures=(\d+)')
        if ($guestEndMatch.Success) {
            $guestFailures = [int]$guestEndMatch.Groups[1].Value
            $probeFinished = $true
            $probeCompleted = $guestFailures -eq 0 -and
                $finalGuestFfmpegText -like `
                    '*ffmpeg_result passed=1*bounded_tx=1*'
        }
    }
    if ($ProbeKind -eq 'bullet' -and
        (Test-Path -LiteralPath $guestBulletPath -PathType Leaf)) {
        $finalGuestBulletText = [string](Get-Content `
            -LiteralPath $guestBulletPath -Raw -ErrorAction SilentlyContinue)
        $guestEndMatch = [regex]::Match($finalGuestBulletText,
            'OPENMW_PS3_WP415_BULLET_END failures=(\d+)')
        if ($guestEndMatch.Success) {
            $guestFailures = [int]$guestEndMatch.Groups[1].Value
            $probeFinished = $true
            $probeCompleted = $guestFailures -eq 0 -and
                $finalGuestBulletText -like `
                    '*bullet_result passed=1*double=1*threadsafe=1*hash=e0243f1ad22b6c7e*'
        }
    }
    if ($ProbeKind -eq 'osg' -and
        (Test-Path -LiteralPath $guestOsgPath -PathType Leaf)) {
        $finalGuestOsgText = [string](Get-Content `
            -LiteralPath $guestOsgPath -Raw -ErrorAction SilentlyContinue)
        $guestEndMatch = [regex]::Match($finalGuestOsgText,
            'OPENMW_PS3_WP420_OSG_END failures=(\d+)')
        if ($guestEndMatch.Success) {
            $guestFailures = [int]$guestEndMatch.Groups[1].Value
            $probeFinished = $true
            $probeCompleted = $guestFailures -eq 0 -and
                $finalGuestOsgText -like `
                    '*osg_result passed=1*frontend_only=1*thread_start=1*gl_calls=0*hash=2f95093b69e2ce68*'
        }
    }
    if ($ProbeKind -eq 'osgcomponents' -and
        (Test-Path -LiteralPath $guestOsgComponentsPath -PathType Leaf)) {
        $finalGuestOsgComponentsText = [string](Get-Content `
            -LiteralPath $guestOsgComponentsPath -Raw `
            -ErrorAction SilentlyContinue)
        $guestEndMatch = [regex]::Match($finalGuestOsgComponentsText,
            'OPENMW_PS3_WP425_OSG_COMPONENTS_END failures=(\d+)')
        if ($guestEndMatch.Success) {
            $guestFailures = [int]$guestEndMatch.Groups[1].Value
            $probeFinished = $true
            $probeCompleted = $guestFailures -eq 0 -and
                $finalGuestOsgComponentsText -like `
                    '*osg_components passed=1*animation=1*database=1*event=1*effects=1*particle=1*text=1*shadow=1*simulation=1*viewer=1*static_loader=1*gl_calls=0*hash=8bb55f1a43c754ee*'
        }
    }
    if ($ProbeKind -eq 'osgplugins' -and
        (Test-Path -LiteralPath $guestOsgPluginsPath -PathType Leaf)) {
        $finalGuestOsgPluginsText = [string](Get-Content `
            -LiteralPath $guestOsgPluginsPath -Raw `
            -ErrorAction SilentlyContinue)
        $guestEndMatch = [regex]::Match($finalGuestOsgPluginsText,
            'OPENMW_PS3_WP430_OSG_PLUGINS_END failures=(\d+)')
        if ($guestEndMatch.Success) {
            $guestFailures = [int]$guestEndMatch.Groups[1].Value
            $probeFinished = $true
            $probeCompleted = $guestFailures -eq 0 -and
                $finalGuestOsgPluginsText -like `
                    '*osg_plugins passed=1*bmp=1*dds=1*freetype=1*jpeg=1*osg=1*png=1*serializers_osg=1*tga=1*registered=8*roundtrips=5*gl_calls=0*api_errors=0*hash=ff072dbe3b808c99*'
        }
    }
    if ($ProbeKind -eq 'boost' -and
        (Test-Path -LiteralPath $guestBoostPath -PathType Leaf)) {
        $finalGuestBoostText = [string](Get-Content `
            -LiteralPath $guestBoostPath -Raw `
            -ErrorAction SilentlyContinue)
        $guestEndMatch = [regex]::Match($finalGuestBoostText,
            'OPENMW_PS3_WP435_BOOST_END failures=(\d+)')
        if ($guestEndMatch.Success) {
            $guestFailures = [int]$guestEndMatch.Groups[1].Value
            $probeFinished = $true
            $probeCompleted = $guestFailures -eq 0 -and
                $finalGuestBoostText -like `
                    '*boost_result passed=1*version=107500*platform=1*threads=1*pthreads=1*command_line=1*config_file=1*invalid_option=1*iostreams=1*payload_bytes=32*hash=c0ca5cb1a89e08b1*'
        }
    }
    if ($ProbeKind -eq 'mygui' -and
        (Test-Path -LiteralPath $guestMyGuiPath -PathType Leaf)) {
        $finalGuestMyGuiText = [string](Get-Content `
            -LiteralPath $guestMyGuiPath -Raw `
            -ErrorAction SilentlyContinue)
        $guestEndMatch = [regex]::Match($finalGuestMyGuiText,
            'OPENMW_PS3_WP440_MYGUI_END failures=(\d+)')
        if ($guestEndMatch.Success) {
            $guestFailures = [int]$guestEndMatch.Groups[1].Value
            $probeFinished = $true
            $probeCompleted = $guestFailures -eq 0 -and
                $finalGuestMyGuiText -like `
                    '*mygui_result passed=1*version=197635*static=1*plugins_disabled=1*unicode=1*xml=1*values=1*memory_stream=1*font_object=1*freetype=1*xml_bytes=85*hash=56b0ab04be70abf5*'
        }
    }
    if ($ProbeKind -eq 'openal' -and
        (Test-Path -LiteralPath $guestOpenAlPath -PathType Leaf)) {
        $finalGuestOpenAlText = [string](Get-Content `
            -LiteralPath $guestOpenAlPath -Raw `
            -ErrorAction SilentlyContinue)
        $guestEndMatch = [regex]::Match($finalGuestOpenAlText,
            'OPENMW_PS3_WP445_OPENAL_END failures=(\d+)')
        if ($guestEndMatch.Success) {
            $guestFailures = [int]$guestEndMatch.Groups[1].Value
            $probeFinished = $true
            $probeCompleted = $guestFailures -eq 0 -and
                $finalGuestOpenAlText -like `
                    '*openal_result passed=1*static=1*device=1*context=1*frequency=1*extensions=1*buffer=1*efx=1*queue=1*playback=1*hz=48000*hash=59262aa9933fbefc*'
        }
    }
    if ($ProbeKind -eq 'lua' -and
        (Test-Path -LiteralPath $guestLuaPath -PathType Leaf)) {
        $finalGuestLuaText = [string](Get-Content `
            -LiteralPath $guestLuaPath -Raw `
            -ErrorAction SilentlyContinue)
        $guestEndMatch = [regex]::Match($finalGuestLuaText,
            'OPENMW_PS3_WP450_LUA_END failures=(\d+)')
        if ($guestEndMatch.Success) {
            $guestFailures = [int]$guestEndMatch.Groups[1].Value
            $probeFinished = $true
            $probeCompleted = $guestFailures -eq 0 -and
                $finalGuestLuaText -like `
                    '*lua_result passed=1*static=1*version_ok=1*abi=1*allocator=1*libraries=1*language=1*coroutine=1*bytecode=1*errors=1*released=1*version=504*integer_bits=64*number_bits=64*hash=6402ff7415297f97*'
        }
    }
    if ($ProbeKind -eq 'sqlite' -and
        (Test-Path -LiteralPath $guestSqlitePath -PathType Leaf)) {
        $finalGuestSqliteText = [string](Get-Content `
            -LiteralPath $guestSqlitePath -Raw `
            -ErrorAction SilentlyContinue)
        $guestEndMatch = [regex]::Match($finalGuestSqliteText,
            'OPENMW_PS3_WP455_SQLITE_END failures=(\d+)')
        if ($guestEndMatch.Success) {
            $guestFailures = [int]$guestEndMatch.Groups[1].Value
            $probeFinished = $true
            $probeCompleted = $guestFailures -eq 0 -and
                $finalGuestSqliteText -like `
                    '*sqlite_result passed=1*static=1*version_ok=1*thread=1*vfs=1*memory=1*file=1*transaction=1*locking=1*integrity=1*errors=1*cleanup=1*version=3041001*page_size=4096*rows=1*hash=dc49b6d33fa9ce49*'
        }
    }
    if ($probeFinished) {
        $timedOut = $false
    }
    if (Test-Path -LiteralPath $rpcs3Log -PathType Leaf) {
        Copy-Item -LiteralPath $rpcs3Log -Destination (Join-Path $EvidenceDirectory 'RPCS3.log') -Force
    }
    if (Test-Path -LiteralPath $ttyLog -PathType Leaf) {
        Copy-Item -LiteralPath $ttyLog -Destination (Join-Path $EvidenceDirectory 'TTY.log') -Force
    }
    if ($ProbeKind -eq 'lz4' -and $probeCompleted) {
        $guestLz4Root = Join-Path $rpcs3Root 'dev_hdd0\tmp'
        foreach ($guestLz4Name in @(
                'openmw_ps3_wp370_lz4.txt',
                'openmw_ps3_wp370_lz4_block.bin',
                'openmw_ps3_wp370_lz4_frame.bin')) {
            $guestLz4Path = Join-Path $guestLz4Root $guestLz4Name
            if (-not (Test-Path -LiteralPath $guestLz4Path -PathType Leaf)) {
                throw "Completed LZ4 probe did not export $guestLz4Path"
            }
            Copy-Item -LiteralPath $guestLz4Path `
                -Destination (Join-Path $EvidenceDirectory $guestLz4Name) -Force
        }
    }
    if ($ProbeKind -in @('pregame', 'tes3mppregame') -and $probeCompleted) {
        Copy-Item -LiteralPath $guestPregamePath `
            -Destination (Join-Path $EvidenceDirectory `
                'openmw_ps3_wp350_pregame.txt') -Force
    }
    if ($ProbeKind -eq 'pthread' -and $probeFinished) {
        $guestPthreadPath = Join-Path $rpcs3Root `
            'dev_hdd0\tmp\openmw_ps3_wp390_pthread.txt'
        if (-not (Test-Path -LiteralPath $guestPthreadPath -PathType Leaf)) {
            throw "Completed pthread probe did not export $guestPthreadPath"
        }
        Copy-Item -LiteralPath $guestPthreadPath `
            -Destination (Join-Path $EvidenceDirectory `
                'openmw_ps3_wp390_pthread.txt') -Force
    }
    if ($ProbeKind -eq 'gthread' -and $probeFinished) {
        $guestGthreadPath = Join-Path $rpcs3Root `
            'dev_hdd0\tmp\openmw_ps3_wp395_gthread.txt'
        if (-not (Test-Path -LiteralPath $guestGthreadPath -PathType Leaf)) {
            throw "Completed gthread probe did not export $guestGthreadPath"
        }
        Copy-Item -LiteralPath $guestGthreadPath `
            -Destination (Join-Path $EvidenceDirectory `
                'openmw_ps3_wp395_gthread.txt') -Force
    }
    if ($ProbeKind -eq 'icu' -and $probeFinished) {
        if (-not (Test-Path -LiteralPath $guestIcuPath -PathType Leaf)) {
            throw "Completed ICU probe did not export $guestIcuPath"
        }
        Copy-Item -LiteralPath $guestIcuPath `
            -Destination (Join-Path $EvidenceDirectory `
                'openmw_ps3_wp405_icu.txt') -Force
    }
    if ($ProbeKind -eq 'ffmpeg' -and $probeFinished) {
        if (-not (Test-Path -LiteralPath $guestFfmpegPath -PathType Leaf)) {
            throw "Completed FFmpeg probe did not export $guestFfmpegPath"
        }
        Copy-Item -LiteralPath $guestFfmpegPath `
            -Destination (Join-Path $EvidenceDirectory `
                'openmw_ps3_wp410_ffmpeg.txt') -Force
    }
    if ($ProbeKind -eq 'bullet' -and $probeFinished) {
        if (-not (Test-Path -LiteralPath $guestBulletPath -PathType Leaf)) {
            throw "Completed Bullet probe did not export $guestBulletPath"
        }
        Copy-Item -LiteralPath $guestBulletPath `
            -Destination (Join-Path $EvidenceDirectory `
                'openmw_ps3_wp415_bullet.txt') -Force
    }
    if ($ProbeKind -eq 'osg' -and $probeFinished) {
        if (-not (Test-Path -LiteralPath $guestOsgPath -PathType Leaf)) {
            throw "Completed OSG probe did not export $guestOsgPath"
        }
        Copy-Item -LiteralPath $guestOsgPath `
            -Destination (Join-Path $EvidenceDirectory `
                'openmw_ps3_wp420_osg.txt') -Force
    }
    if ($ProbeKind -eq 'osgcomponents' -and $probeFinished) {
        if (-not (Test-Path -LiteralPath $guestOsgComponentsPath -PathType Leaf)) {
            throw "Completed OSG components probe did not export $guestOsgComponentsPath"
        }
        Copy-Item -LiteralPath $guestOsgComponentsPath `
            -Destination (Join-Path $EvidenceDirectory `
                'openmw_ps3_wp425_osg_components.txt') -Force
    }
    if ($ProbeKind -eq 'osgplugins' -and $probeFinished) {
        if (-not (Test-Path -LiteralPath $guestOsgPluginsPath -PathType Leaf)) {
            throw "Completed OSG plugins probe did not export $guestOsgPluginsPath"
        }
        Copy-Item -LiteralPath $guestOsgPluginsPath `
            -Destination (Join-Path $EvidenceDirectory `
                'openmw_ps3_wp430_osg_plugins.txt') -Force
    }
    if ($ProbeKind -eq 'boost' -and $probeFinished) {
        if (-not (Test-Path -LiteralPath $guestBoostPath -PathType Leaf)) {
            throw "Completed Boost probe did not export $guestBoostPath"
        }
        Copy-Item -LiteralPath $guestBoostPath `
            -Destination (Join-Path $EvidenceDirectory `
                'openmw_ps3_wp435_boost.txt') -Force
    }
    if ($ProbeKind -eq 'mygui' -and $probeFinished) {
        if (-not (Test-Path -LiteralPath $guestMyGuiPath -PathType Leaf)) {
            throw "Completed MyGUI probe did not export $guestMyGuiPath"
        }
        Copy-Item -LiteralPath $guestMyGuiPath `
            -Destination (Join-Path $EvidenceDirectory `
                'openmw_ps3_wp440_mygui.txt') -Force
    }
    if ($ProbeKind -eq 'openal' -and $probeFinished) {
        if (-not (Test-Path -LiteralPath $guestOpenAlPath -PathType Leaf)) {
            throw "Completed OpenAL probe did not export $guestOpenAlPath"
        }
        Copy-Item -LiteralPath $guestOpenAlPath `
            -Destination (Join-Path $EvidenceDirectory `
                'openmw_ps3_wp445_openal.txt') -Force
    }
    if ($ProbeKind -eq 'lua' -and $probeFinished) {
        if (-not (Test-Path -LiteralPath $guestLuaPath -PathType Leaf)) {
            throw "Completed Lua probe did not export $guestLuaPath"
        }
        Copy-Item -LiteralPath $guestLuaPath `
            -Destination (Join-Path $EvidenceDirectory `
                'openmw_ps3_wp450_lua.txt') -Force
    }
    if ($ProbeKind -eq 'sqlite' -and $probeFinished) {
        if (-not (Test-Path -LiteralPath $guestSqlitePath -PathType Leaf)) {
            throw "Completed SQLite3 probe did not export $guestSqlitePath"
        }
        Copy-Item -LiteralPath $guestSqlitePath `
            -Destination (Join-Path $EvidenceDirectory `
                'openmw_ps3_wp455_sqlite.txt') -Force
    }
    @(
        "rpcs3=$Rpcs3Exe"
        "eboot=$Eboot"
        "timeout_seconds=$TimeoutSeconds"
        "launch_mode=$launchMode"
        "headless_requested=$($Headless.IsPresent.ToString().ToLowerInvariant())"
        "probe_kind=$ProbeKind"
        "internet_enabled=$($ProbeKind -in @('tes3mp', 'tes3mppregame', 'tes3mpstock', 'tes3mpinterop'))"
        "write_color_buffers=$($ProbeKind -in @('rsx', 'framepacked', 'cadence', 'combined'))"
        "timed_out=$($timedOut.ToString().ToLowerInvariant())"
        "probe_completed=$($probeCompleted.ToString().ToLowerInvariant())"
        "guest_failures=$guestFailures"
        "exit_code=$exitCode"
    ) | Set-Content -LiteralPath (Join-Path $EvidenceDirectory 'result.txt') -Encoding utf8
}
finally {
    if ($null -ne $started -and -not $started.HasExited) {
        $actual = Get-Process -Id $started.Id -ErrorAction SilentlyContinue
        if ($actual -and $actual.Path -and
            [IO.Path]::GetFullPath($actual.Path) -eq $Rpcs3Exe) {
            Stop-Process -Id $started.Id -Force
            $actual.WaitForExit()
        }
    }
    Remove-Item -LiteralPath $rpcs3Log -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $ttyLog -Force -ErrorAction SilentlyContinue
    if ($hadRpcs3Log) {
        Copy-Item -LiteralPath (Join-Path $backupRoot 'RPCS3.log') -Destination $rpcs3Log -Force
    }
    if ($hadTtyLog) {
        Copy-Item -LiteralPath (Join-Path $backupRoot 'TTY.log') -Destination $ttyLog -Force
    }
    if ($hadRpcs3Config) {
        Copy-Item -LiteralPath (Join-Path $backupRoot 'config.yml') -Destination $rpcs3Config -Force
    }
}

Write-Output $EvidenceDirectory
if ($timedOut) {
    exit 124
}
if ($probeCompleted) {
    if ($guestFailures -eq 0) {
        exit 0
    }
    exit 1
}
if ($probeFinished) {
    exit 1
}
if ($null -ne $exitCode -and $exitCode -ne 0) {
    exit $exitCode
}
exit 1
