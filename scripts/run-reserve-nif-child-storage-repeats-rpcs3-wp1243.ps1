[CmdletBinding()]
param(
    [string] $Rpcs3Exe = 'C:\Users\Kevums\AppData\Local\Packages\OpenAI.Codex_2p2nqsd0c76g0\LocalCache\Local\RPCS3-WP1187B\rpcs3.exe',
    [string] $ConfigPath = 'C:\Users\Kevums\AppData\Local\Packages\OpenAI.Codex_2p2nqsd0c76g0\LocalCache\Local\RPCS3-WP1187B\config\config.yml',
    [string] $EvidenceRoot = (Join-Path $PSScriptRoot '..\reports\runtime'),
    [ValidateRange(1, 3)] [int] $RepeatCount = 3
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$ConfigPath = [IO.Path]::GetFullPath($ConfigPath)
$EvidenceRoot = [IO.Path]::GetFullPath($EvidenceRoot)
$runner = Join-Path $PSScriptRoot 'run-reserve-nif-child-storage-rpcs3-wp1243.ps1'
$expectedOriginalHash = '2d42cb4e5cb5b44f4daf2c2efb61c0615fde4e6999528ec940c875e7fc732347'
$expectedNullHash = 'd53ba1fe2af95f06c29e298e08305378c8fc43dccb55a1299d27f34d4fd25d8a'
$originalBytes = [IO.File]::ReadAllBytes($ConfigPath)
$originalHash = (Get-FileHash -LiteralPath $ConfigPath -Algorithm SHA256).Hash.ToLowerInvariant()
if ($originalHash -ne $expectedOriginalHash) { throw "WP1243 original RPCS3 config drifted: $originalHash" }

function Find-ByteSequence([byte[]] $Haystack, [byte[]] $Needle) {
    $matches = [Collections.Generic.List[int]]::new()
    for ($i = 0; $i -le $Haystack.Length - $Needle.Length; ++$i) {
        $equal = $true
        for ($j = 0; $j -lt $Needle.Length; ++$j) {
            if ($Haystack[$i + $j] -ne $Needle[$j]) { $equal = $false; break }
        }
        if ($equal) { $matches.Add($i) }
    }
    return $matches.ToArray()
}

$cubeb = [Text.Encoding]::UTF8.GetBytes('  Renderer: Cubeb')
$nullAudio = [Text.Encoding]::UTF8.GetBytes('  Renderer: Null')
$positions = @(Find-ByteSequence $originalBytes $cubeb)
if ($positions.Count -ne 1) { throw "WP1243 expected exactly one Cubeb renderer entry; found $($positions.Count)" }
$position = $positions[0]
$nullBytes = [byte[]]::new($originalBytes.Length - ($cubeb.Length - $nullAudio.Length))
[Buffer]::BlockCopy($originalBytes,0,$nullBytes,0,$position)
[Buffer]::BlockCopy($nullAudio,0,$nullBytes,$position,$nullAudio.Length)
$sourceTail = $position + $cubeb.Length
$targetTail = $position + $nullAudio.Length
[Buffer]::BlockCopy($originalBytes,$sourceTail,$nullBytes,$targetTail,$originalBytes.Length - $sourceTail)

try {
    [IO.File]::WriteAllBytes($ConfigPath,$nullBytes)
    $nullHash = (Get-FileHash -LiteralPath $ConfigPath -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($nullHash -ne $expectedNullHash) { throw "WP1243 effective RPCS3 config drifted: $nullHash" }
    & wsl.exe --shutdown
    for ($run = 1; $run -le $RepeatCount; ++$run) {
        $evidence = Join-Path $EvidenceRoot ("wp1243-reserve-nif-child-storage-rpcs3-{0:D4}" -f $run)
        if (Test-Path -LiteralPath $evidence) { throw "WP1243 evidence already exists: $evidence" }
        & $runner -Rpcs3Exe $Rpcs3Exe -EvidenceDirectory $evidence
        if ($LASTEXITCODE -ne 0) { throw "WP1243 repeat $run failed with exit code $LASTEXITCODE" }
        Write-Output "WP1243_REPEAT_COMPLETE run=$run"
    }
}
finally {
    [IO.File]::WriteAllBytes($ConfigPath,$originalBytes)
    $restoredHash = (Get-FileHash -LiteralPath $ConfigPath -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($restoredHash -ne $expectedOriginalHash) { throw "WP1243 RPCS3 config restoration failed: $restoredHash" }
    Write-Output "RPCS3_CONFIG_RESTORED hash=$restoredHash"
}
