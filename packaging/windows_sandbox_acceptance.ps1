# Validate exact local release candidates in a new network-disabled Windows Sandbox.
# Run from packaging source. Only the newly-created evidence directory is writable
# from the guest. The host never runs the installer and never changes host state.
param(
    [Parameter(Mandatory)] [string] $PortableArchive,
    [Parameter(Mandatory)] [ValidatePattern('^[a-fA-F0-9]{64}$')] [string] $PortableSha256,
    [Parameter(Mandatory)] [string] $Installer,
    [Parameter(Mandatory)] [ValidatePattern('^[a-fA-F0-9]{64}$')] [string] $InstallerSha256,
    [Parameter(Mandatory)] [string] $UpgradeFixture,
    [Parameter(Mandatory)] [ValidatePattern('^[a-fA-F0-9]{64}$')] [string] $UpgradeFixtureSha256,
    [Parameter(Mandatory)] [string] $UpgradeFixtureVersion,
    [Parameter(Mandatory)] [string] $AppVersion,
    [Parameter(Mandatory)] [string] $Output,
    [switch] $FreshInstallOnly,
    [ValidateRange(120, 5400)] [int] $TimeoutSeconds = 1800
)
$ErrorActionPreference = 'Stop'
$releaseSandbox = Join-Path $env:SystemRoot 'System32\WindowsSandbox.exe'
if (!(Test-Path -LiteralPath $releaseSandbox -PathType Leaf)) { throw 'Windows Sandbox launcher missing.' }
if (Get-Process WindowsSandbox,WindowsSandboxClient,WindowsSandboxRemoteSession -ErrorAction SilentlyContinue) {
    throw 'An existing Windows Sandbox session is active.'
}
$releaseArchive = Get-Item -LiteralPath $PortableArchive
$releaseInstaller = Get-Item -LiteralPath $Installer
$releaseFixture = Get-Item -LiteralPath $UpgradeFixture
if ($releaseArchive.PSIsContainer -or $releaseInstaller.PSIsContainer -or $releaseFixture.PSIsContainer) {
    throw 'Supply files, not directories.'
}
$releaseInputs = $releaseArchive.Directory.FullName
if ($releaseInstaller.Directory.FullName -ne $releaseInputs -or $releaseFixture.Directory.FullName -ne $releaseInputs) {
    throw 'Store the three selected artifacts in the same candidate directory.'
}
if ((Get-FileHash -LiteralPath $releaseArchive.FullName).Hash -ne $PortableSha256 -or
    (Get-FileHash -LiteralPath $releaseInstaller.FullName).Hash -ne $InstallerSha256 -or
    (Get-FileHash -LiteralPath $releaseFixture.FullName).Hash -ne $UpgradeFixtureSha256) {
    throw 'Candidate file identity does not match the recorded SHA-256.'
}
if ([version]$UpgradeFixtureVersion -ge [version]$AppVersion) { throw 'The fixture must have a lower version.' }
$releaseOutput = [IO.Path]::GetFullPath($Output)
if ($releaseOutput -eq $releaseInputs -or $releaseOutput.StartsWith($releaseInputs + '\',
        [StringComparison]::OrdinalIgnoreCase) -or (Test-Path -LiteralPath $releaseOutput)) {
    throw 'Choose a new evidence directory outside the candidate directory.'
}
$releaseEvidence = (New-Item -ItemType Directory -Path $releaseOutput).FullName
$releaseHarnesses = @(
    'installed_llm_acceptance.py', 'clean_host_acceptance.py', 'verify_payload_equivalence.py',
    'd2_installer_checks.py', 'windows_sandbox_acceptance_guest.ps1'
)
foreach ($releaseHarness in $releaseHarnesses) {
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot $releaseHarness) -Destination $releaseEvidence
}
Copy-Item -LiteralPath (Join-Path $PSScriptRoot '../tests/fixtures/research_manual.pdf') -Destination $releaseEvidence
$releaseHarnesses += 'research_manual.pdf'
$releaseHarnesses | ForEach-Object {
    $releaseSupport = Join-Path $releaseEvidence $_
    "$((Get-FileHash -LiteralPath $releaseSupport).Hash.ToLowerInvariant())  $_"
} | Set-Content -LiteralPath (Join-Path $releaseEvidence 'qualification-tool-hashes.txt') -Encoding ascii
@{
    archive = $releaseArchive.Name
    archive_sha256 = $PortableSha256
    installer = $releaseInstaller.Name
    installer_sha256 = $InstallerSha256
    fixture = $releaseFixture.Name
    fixture_sha256 = $UpgradeFixtureSha256
    fixture_version = $UpgradeFixtureVersion
    version = $AppVersion
    fresh_install_only = $FreshInstallOnly.IsPresent
} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $releaseEvidence 'inputs.json') -Encoding UTF8
$releaseInputsXml = [Security.SecurityElement]::Escape($releaseInputs)
$releaseEvidenceXml = [Security.SecurityElement]::Escape($releaseEvidence)
$releaseConfig = @"
<Configuration>
  <Networking>Disable</Networking>
  <VGpu>Disable</VGpu>
  <ClipboardRedirection>Disable</ClipboardRedirection>
  <AudioInput>Disable</AudioInput>
  <VideoInput>Disable</VideoInput>
  <PrinterRedirection>Disable</PrinterRedirection>
  <MappedFolders>
    <MappedFolder><HostFolder>$releaseInputsXml</HostFolder><SandboxFolder>C:\Users\WDAGUtilityAccount\Desktop\Inputs</SandboxFolder><ReadOnly>true</ReadOnly></MappedFolder>
    <MappedFolder><HostFolder>$releaseEvidenceXml</HostFolder><SandboxFolder>C:\Users\WDAGUtilityAccount\Desktop\Evidence</SandboxFolder><ReadOnly>false</ReadOnly></MappedFolder>
  </MappedFolders>
  <LogonCommand><Command>powershell.exe -NoProfile -ExecutionPolicy Bypass -File C:\Users\WDAGUtilityAccount\Desktop\Evidence\windows_sandbox_acceptance_guest.ps1</Command></LogonCommand>
</Configuration>
"@
$releaseWsb = Join-Path $releaseEvidence 'l7-acceptance.wsb'
Set-Content -LiteralPath $releaseWsb -Value $releaseConfig -Encoding UTF8
$releaseProcess = Start-Process -FilePath $releaseSandbox -ArgumentList ('"' + $releaseWsb + '"') -WindowStyle Hidden -PassThru
Write-Output "SANDBOX_PID=$($releaseProcess.Id)"
Write-Output "EVIDENCE=$releaseEvidence"
$releaseDeadline = [DateTime]::UtcNow.AddSeconds($TimeoutSeconds)
$releaseExit = Join-Path $releaseEvidence 'exit.txt'
$releaseProgress = Join-Path $releaseEvidence 'guest.log'
$releaseLast = ''
while (!(Test-Path -LiteralPath $releaseExit) -and [DateTime]::UtcNow -lt $releaseDeadline) {
    Start-Sleep -Seconds 2
    if (Test-Path -LiteralPath $releaseProgress) {
        $releaseCurrent = Get-Content -LiteralPath $releaseProgress -Tail 1
        if ($releaseCurrent -ne $releaseLast) {
            Write-Output $releaseCurrent
            $releaseLast = $releaseCurrent
        }
    }
}
if (!(Test-Path -LiteralPath $releaseExit)) {
    Write-Output 'Windows Sandbox did not return a qualification receipt within the time limit.'
    exit 124
}
$releaseCode = [int](Get-Content -LiteralPath $releaseExit -TotalCount 1)
Write-Output "WINDOWS_SANDBOX_EXIT=$releaseCode"
exit $releaseCode
