[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string] $Rpcs3Exe,

    [Parameter(Mandatory = $true)]
    [string] $Eboot,

    [Parameter(Mandatory = $true)]
    [string] $EvidenceDirectory,

    [ValidateRange(60, 1200)]
    [int] $TimeoutSeconds = 900,

    [ValidateRange(30, 1200)]
    [int] $PostSessionGraceSeconds = 300,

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
    'run-native-world-frame-readback-rpcs3-wp800.ps1'
$Rpcs3Exe = [IO.Path]::GetFullPath($Rpcs3Exe)
$Eboot = [IO.Path]::GetFullPath($Eboot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$arguments = @(
    '-NoProfile',
    '-ExecutionPolicy', 'Bypass',
    '-File', $baseRunner,
    '-Rpcs3Exe', $Rpcs3Exe,
    '-Eboot', $Eboot,
    '-EvidenceDirectory', $EvidenceDirectory,
    '-TimeoutSeconds', $TimeoutSeconds,
    '-PostSessionGraceSeconds', $PostSessionGraceSeconds,
    '-RequiredContentFile', 'Morrowind.esm',
    '-ExpectedSessionMode', $ExpectedSessionMode
)
if ($UsePpuInterpreter) {
    $arguments += '-UsePpuInterpreter'
}
if ($PpuDecoder) {
    $arguments += @('-PpuDecoder', $PpuDecoder)
}

$hostExe = (Get-Process -Id $PID).Path
& $hostExe @arguments
$baseExitCode = $LASTEXITCODE

$resultPath = Join-Path $EvidenceDirectory 'result.json'
$resultTextPath = Join-Path $EvidenceDirectory 'result.txt'
if (-not (Test-Path -LiteralPath $resultPath -PathType Leaf)) {
    throw "WP-805 base evidence is incomplete: $resultPath"
}
$result = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$capturedText = @(
    Get-Content -LiteralPath (Join-Path $EvidenceDirectory 'TTY.log') -Raw
    Get-Content -LiteralPath (Join-Path $EvidenceDirectory 'RPCS3.log') -Raw
) -join "`n"
$morrowindLoaded = $capturedText -like '*Loading content file Morrowind.esm*'
$tribunalLoaded = $capturedText -like '*Loading content file Tribunal.esm*'
$bloodmoonLoaded = $capturedText -like '*Loading content file Bloodmoon.esm*'
$syntheticAbsent = $capturedText -notlike '*OpenMWPS3Smoke.omwgame*'
$basePassed = $baseExitCode -eq 0 -and [bool]$result.passed `
    -and [bool]$result.wp800_gate_passed
$gatePassed = $basePassed -and $morrowindLoaded -and $tribunalLoaded `
    -and $bloodmoonLoaded -and $syntheticAbsent

$result.work_package = 'WP-805'
$fields = [ordered]@{
    base_runner_exit_code = $baseExitCode
    wp800_base_gate_passed = $basePassed
    owned_goty_required = $true
    owned_goty_morrowind_loaded = $morrowindLoaded
    owned_goty_tribunal_loaded = $tribunalLoaded
    owned_goty_bloodmoon_loaded = $bloodmoonLoaded
    owned_goty_all_masters_loaded = $(
        $morrowindLoaded -and $tribunalLoaded -and $bloodmoonLoaded)
    synthetic_smoke_content_absent = $syntheticAbsent
    wp805_gate_passed = $gatePassed
    wp805_gate_exit_code = $(if ($gatePassed) { 0 } else { 1 })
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

Write-Output (('WP805_OWNED_GOTY_NATIVE_WORLD base={0} morrowind={1} ' +
    'tribunal={2} bloodmoon={3} synthetic_absent={4} readback={5} gate={6}') -f
    [int]$basePassed,
    [int]$morrowindLoaded,
    [int]$tribunalLoaded,
    [int]$bloodmoonLoaded,
    [int]$syntheticAbsent,
    [int][bool]$result.native_world_readback_passed,
    [int]$gatePassed)
exit $(if ($gatePassed) { 0 } else { 1 })
