[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Rpcs3Exe,
    [Parameter(Mandatory = $true)] [string] $StageRoot,
    [Parameter(Mandatory = $true)] [string] $EvidenceDirectory,
    [ValidateSet(410, 411)] [int] $ExpectedPayloadCount = 410
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'rpcs3-process-guard.ps1')
Assert-Rpcs3ExecutableStopped -Rpcs3Exe $Rpcs3Exe
$StageRoot = [IO.Path]::GetFullPath($StageRoot)
$EvidenceDirectory = [IO.Path]::GetFullPath($EvidenceDirectory)
$output = Join-Path $EvidenceDirectory 'post-run-payload-audit.json'
if (Test-Path -LiteralPath $output) { throw 'Audit output must be new' }
function Hash-File([string] $path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
$resultPath = Join-Path $StageRoot 'result.json'
$manifestPath = Join-Path $StageRoot 'PAYLOAD-SHA256SUMS'
$identity = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
$runner = Get-Content -LiteralPath (Join-Path $EvidenceDirectory 'wp1310-runner-result.json') -Raw | ConvertFrom-Json
if ($runner.work_package -ne $identity.work_package -or -not $runner.runtime_collected -or -not $runner.runtime_stopped -or -not $runner.input_state_restored `
    -or $runner.expected_eboot_sha256 -ne $identity.eboot_sha256) { throw 'Expected a closed matching run' }
if ((Hash-File $manifestPath) -ne $identity.payload_manifest_sha256) { throw 'Stage manifest changed' }
$payloadRoot = [IO.Path]::GetFullPath((Join-Path $StageRoot 'stage')) + [IO.Path]::DirectorySeparatorChar
$payloads = @([IO.File]::ReadAllLines($manifestPath) | ForEach-Object {
    if ($_ -notmatch '^([0-9a-f]{64})  \./(.+)$') { throw 'Invalid manifest row' }
    $expected = $Matches[1]
    $relative = $Matches[2]
    $path = [IO.Path]::GetFullPath((Join-Path $payloadRoot $relative))
    if (-not $path.StartsWith($payloadRoot, [StringComparison]::OrdinalIgnoreCase)) { throw 'Payload escaped stage' }
    $actual = Hash-File $path
    [ordered]@{ path=$relative; expected_sha256=$expected; actual_sha256=$actual; passed=($actual -eq $expected) }
})
$ownerRoot = Join-Path $payloadRoot 'USRDIR/userdata/openmw/owned-goty-v1/content'
$owners = @($identity.owned_content_file_identities | ForEach-Object {
    if ([IO.Path]::GetFileName($_.name) -ne $_.name) { throw 'Unexpected owner file path' }
    $actual = Hash-File (Join-Path $ownerRoot $_.name)
    [ordered]@{ path=$_.name; expected_sha256=$_.sha256; actual_sha256=$actual; passed=($actual -eq $_.sha256) }
})
$passed = $payloads.Count -eq $ExpectedPayloadCount -and $owners.Count -eq 6 -and @($payloads + $owners | Where-Object { -not $_.passed }).Count -eq 0
$report = [ordered]@{ work_package=($identity.work_package -replace '-NEARBY-TOWN$', ''); stage=$StageRoot; selected_rpcs3_stopped=$true;
    payload_count=$payloads.Count; expected_payload_count=$ExpectedPayloadCount; owner_count=$owners.Count; passed=$passed;
    payload_manifest_sha256=(Hash-File $manifestPath); stage_result_sha256=(Hash-File $resultPath);
    payloads=$payloads; owner_files=$owners }
[IO.File]::WriteAllText($output, ($report | ConvertTo-Json -Depth 8) + "`n", [Text.UTF8Encoding]::new($false))
if (-not $passed) { throw 'Post-run payload audit failed' }
"WP1330_PAYLOAD_AUDIT_PASS payloads=$ExpectedPayloadCount owner_files=6"
