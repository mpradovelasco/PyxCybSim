param (
    [Parameter(Mandatory)] [string] $Payload,
    [Parameter(Mandatory)] [string] $Output
)
$ErrorActionPreference = 'Stop'
$sandbox = Join-Path $env:SystemRoot 'System32\WindowsSandbox.exe'
$active = Get-Process WindowsSandbox,WindowsSandboxClient,WindowsSandboxRemoteSession -ErrorAction SilentlyContinue
if ($active) { throw 'An existing Windows Sandbox session is active.' }
$payloadPath = (Resolve-Path -LiteralPath $Payload).Path
$evidence = (New-Item -ItemType Directory -Path $Output).FullName
Copy-Item -LiteralPath tools/agent/ux2_m_r/offline_guest.py,tests/fixtures/assistant_laplace_replay.json -Destination $evidence
@'
@echo off
cd /d "%USERPROFILE%\Desktop\Evidence"
"%USERPROFILE%\Desktop\Payload\python\python.exe" -I -B offline_guest.py assistant_laplace_replay.json > receipt.txt 2>&1
> exit.txt echo %ERRORLEVEL%
if /i "%USERNAME%"=="WDAGUtilityAccount" shutdown.exe /s /t 2
'@ | Set-Content -LiteralPath (Join-Path $evidence 'run.cmd') -Encoding ascii

$config = @"
<Configuration>
  <Networking>Disable</Networking>
  <VGpu>Disable</VGpu>
  <ClipboardRedirection>Disable</ClipboardRedirection>
  <AudioInput>Disable</AudioInput>
  <MappedFolders>
    <MappedFolder><HostFolder>$([Security.SecurityElement]::Escape($payloadPath))</HostFolder><SandboxFolder>C:\Users\WDAGUtilityAccount\Desktop\Payload</SandboxFolder><ReadOnly>true</ReadOnly></MappedFolder>
    <MappedFolder><HostFolder>$([Security.SecurityElement]::Escape($evidence))</HostFolder><SandboxFolder>C:\Users\WDAGUtilityAccount\Desktop\Evidence</SandboxFolder><ReadOnly>false</ReadOnly></MappedFolder>
  </MappedFolders>
  <LogonCommand><Command>cmd.exe /d /c C:\Users\WDAGUtilityAccount\Desktop\Evidence\run.cmd</Command></LogonCommand>
</Configuration>
"@
$wsb = Join-Path $evidence 'ux2mri-offline.wsb'
$config | Set-Content -LiteralPath $wsb -Encoding utf8NoBOM
$guest = Start-Process -FilePath $sandbox -ArgumentList ('"' + $wsb + '"') -WindowStyle Hidden -PassThru
"SANDBOX_PID=$($guest.Id)"
$deadline = [DateTime]::UtcNow.AddSeconds(155)
$status = Join-Path $evidence 'exit.txt'
while (!(Test-Path -LiteralPath $status) -and [DateTime]::UtcNow -lt $deadline) {
    Start-Sleep -Seconds 2
}
if (!(Test-Path -LiteralPath $status)) {
    "Windows Sandbox gave no receipt. Launcher exited=$($guest.HasExited)"
    if (!$guest.HasExited) { $guest.CloseMainWindow() | Out-Null }
    exit 124
}
Get-Content -LiteralPath (Join-Path $evidence 'receipt.txt')
$code = [int](Get-Content -LiteralPath $status -TotalCount 1)
"WINDOWS_SANDBOX_EXIT=$code"
exit $code
