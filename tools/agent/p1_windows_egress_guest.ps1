# Run only in a fresh Windows Sandbox with networking disabled.
param(
    [ValidateSet('D1')][string]$Form,
    [ValidateSet('CodexIdentity')][string]$Mode,
    [switch]$Actor,
    [string]$AgentSid,
    [string]$ScienceSid,
    [string]$PasswordPipe
)
$ErrorActionPreference = 'Stop'
$fixtureRoot = 'C:\ProgramData\PyxP1'
$evidence = "$fixtureRoot\evidence"
$serviceName = 'PyxCybSimWfp'
$broker = "$fixtureRoot\p1_windows_egress.exe"
$serviceTool = "$env:SystemRoot\System32\sc.exe"
$systemTar = "$env:SystemRoot\System32\tar.exe"
$systemAcl = "$env:SystemRoot\System32\icacls.exe"
$egress = (Get-Content -LiteralPath C:\P1Input\egress-family.txt -Raw).Trim()
if ($egress -notin @('v4','v6')) { throw 'Unexpected loopback family' }

function Require-Code([string]$Step, [int]$Code) {
    [pscustomobject]@{ form = $Form; step = $Step; exitCode = $Code } |
        ConvertTo-Json -Compress | Add-Content "$evidence\stages.jsonl" -Encoding ASCII
    if ($Code) { throw "Failed $Step ($Code)" }
}

if (!$Actor) {
    $code = 1
    $provisioned = $registered = $false
    $provisioning = $null
    try {
        if ($env:USERNAME -ne 'WDAGUtilityAccount' -or (Test-Path -LiteralPath $fixtureRoot)) {
            throw 'A fresh disposable Windows Sandbox is required'
        }
        $folders = @($fixtureRoot,$evidence,"$fixtureRoot\project","$fixtureRoot\codex-state",
            "$fixtureRoot\dependency","$fixtureRoot\other-project")
        New-Item -ItemType Directory -Path $folders | Out-Null
        & $systemAcl $fixtureRoot /inheritance:r /grant:r '*S-1-5-18:(OI)(CI)F' '*S-1-5-32-544:(OI)(CI)F' '*S-1-5-32-545:(OI)(CI)RX' /Q
        Require-Code 'staging-acl' $LASTEXITCODE
        foreach ($leaf in @('guest.ps1','candidate.file','codex_identity_probe.py','p1_windows_egress.exe','runtime.zip')) {
            Copy-Item -LiteralPath "C:\P1Input\$leaf" -Destination "$fixtureRoot\$leaf"
        }
        $candidateHash = (Get-Content -LiteralPath C:\P1Input\candidate.sha256 -Raw).Trim()
        if ((Get-FileHash -LiteralPath "$fixtureRoot\candidate.file").Hash -ne $candidateHash) {
            throw 'Candidate fingerprint mismatch'
        }
        @('candidate.file','p1_windows_egress.exe','runtime.zip') | ForEach-Object {
            Get-FileHash -LiteralPath "$fixtureRoot\$_" | Select-Object Hash,Path
        } | ConvertTo-Json | Set-Content "$evidence\fingerprints.json"
        & $systemTar -xf "$fixtureRoot\runtime.zip" -C $fixtureRoot
        Require-Code 'runtime-staged' $LASTEXITCODE
        & "$fixtureRoot\runtime\git\git.exe" -C "$fixtureRoot\project" init -q
        Require-Code 'synthetic-git-init' $LASTEXITCODE

        $workbenchPassword = ConvertTo-SecureString ([guid]::NewGuid().ToString('N') + 'P1a!') -AsPlainText -Force
        $actorPassword = [guid]::NewGuid().ToString('N') + 'P1b!'
        $sciencePassword = [guid]::NewGuid().ToString('N') + 'P1c!'
        $actorSecure = ConvertTo-SecureString $actorPassword -AsPlainText -Force
        $scienceSecure = ConvertTo-SecureString $sciencePassword -AsPlainText -Force
        $workbenchUser = New-LocalUser -Name P1Workbench -Password $workbenchPassword
        $actorUser = New-LocalUser -Name P1Agent -Password $actorSecure
        $scienceUser = New-LocalUser -Name P1Science -Password $scienceSecure
        $actorSecure.Dispose()
        $scienceSecure.Dispose()
        $users = Get-LocalGroup -SID 'S-1-5-32-545'
        foreach ($user in @($workbenchUser,$actorUser,$scienceUser)) {
            if (!(Get-LocalGroupMember -Group $users | Where-Object SID -eq $user.SID)) {
                Add-LocalGroupMember -Group $users -Member $user
            }
        }
        $workbenchSid = $workbenchUser.SID.Value
        $actorSid = $actorUser.SID.Value
        $scientificSid = $scienceUser.SID.Value
        @("workbench=$workbenchSid", "actor=$actorSid", "scientist=$scientificSid") | Set-Content "$evidence\identities.txt"
        [IO.File]::WriteAllText("$fixtureRoot\workbench-only.txt", 'synthetic host')
        [IO.File]::WriteAllText("$fixtureRoot\project\inside.txt", 'synthetic project')
        [IO.File]::WriteAllText("$fixtureRoot\project\p1-private-config.txt", 'synthetic nested exclusion')
        [IO.File]::WriteAllText("$fixtureRoot\dependency\readable.txt", 'approved read dependency')
        [IO.File]::WriteAllText("$fixtureRoot\other-project\outside.txt", 'isolated other project')
        & $systemAcl "$fixtureRoot\workbench-only.txt" /inheritance:r /grant:r '*S-1-5-18:F' '*S-1-5-32-544:F' "*$($workbenchSid):R" /Q
        Require-Code 'private-canary-acl' $LASTEXITCODE
        foreach ($leaf in @('dependency','other-project','project','codex-state')) {
            & $systemAcl "$fixtureRoot\$leaf" /inheritance:r /grant:r '*S-1-5-18:(OI)(CI)F' '*S-1-5-32-544:(OI)(CI)F' "*$($workbenchSid):(OI)(CI)F" /Q
            Require-Code "$leaf-acl" $LASTEXITCODE
        }
        foreach ($leaf in @('project','codex-state')) {
            & $systemAcl "$fixtureRoot\$leaf" /grant "*$($actorSid):(OI)(CI)M" /Q
            Require-Code "$leaf-comparison-acl" $LASTEXITCODE
        }
        & $systemAcl $evidence /grant "*$($workbenchSid):(OI)(CI)M" /Q
        Require-Code 'evidence-acl' $LASTEXITCODE

        & $broker provision $actorSid $scientificSid
        Require-Code 'wfp-guards-installed' $LASTEXITCODE
        $provisioned = $true
        $serviceCommand = '"' + $broker + '" service ' + $workbenchSid + ' ' + $actorSid + ' ' + $scientificSid + ' "' + "$fixtureRoot\runtime\codex.exe" + '"'
        New-Service -Name $serviceName -BinaryPathName $serviceCommand -StartupType Manual | Out-Null
        $registered = $true
        Start-Service -Name $serviceName
        Require-Code 'wfp-broker-running' 0

        $pipeName = 'PyxCybSim.P1.Provision.' + [guid]::NewGuid().ToString('N')
        $acl = [IO.Pipes.PipeSecurity]::new()
        $acl.SetAccessRuleProtection($true, $false)
        $allow = [Security.AccessControl.AccessControlType]::Allow
        $acl.AddAccessRule([IO.Pipes.PipeAccessRule]::new(
            [Security.Principal.WindowsIdentity]::GetCurrent().User, [IO.Pipes.PipeAccessRights]::FullControl, $allow))
        $acl.AddAccessRule([IO.Pipes.PipeAccessRule]::new($workbenchUser.SID, [IO.Pipes.PipeAccessRights]::Read, $allow))
        $provisioning = [IO.Pipes.NamedPipeServerStream]::new($pipeName, [IO.Pipes.PipeDirection]::Out, 1,
            [IO.Pipes.PipeTransmissionMode]::Byte, [IO.Pipes.PipeOptions]::Asynchronous, 128, 128, $acl)
        $waiting = $provisioning.WaitForConnectionAsync()
        $options = @{
            FilePath = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
            Credential = [pscredential]::new('.\P1Workbench',$workbenchPassword)
            LoadUserProfile = $true
            ArgumentList = @('-NoLogo','-NoProfile','-NonInteractive','-ExecutionPolicy','RemoteSigned','-File',
                "$fixtureRoot\guest.ps1",'-Form',$Form,'-Mode',$Mode,'-Actor','-AgentSid',$actorSid,
                '-ScienceSid',$scientificSid,'-PasswordPipe',$pipeName)
            WorkingDirectory = $fixtureRoot
            WindowStyle = 'Hidden'
            PassThru = $true
            RedirectStandardOutput = "$evidence\actor-out.log"
            RedirectStandardError = "$evidence\actor-err.log"
        }
        $workbench = Start-Process @options
        $workbenchPassword.Dispose()
        $deadline = [datetime]::UtcNow.AddSeconds(150)
        while (!$waiting.Wait(125)) {
            if ($workbench.HasExited -or [datetime]::UtcNow -ge $deadline) {
                throw 'Workbench did not open the credential delivery pipe'
            }
        }
        foreach ($temporaryCredential in @($actorPassword,$sciencePassword)) {
            $encoded = [Text.Encoding]::Unicode.GetBytes($temporaryCredential)
            try { $provisioning.Write($encoded, 0, $encoded.Length) }
            finally { [Array]::Clear($encoded, 0, $encoded.Length) }
        }
        $actorPassword = $sciencePassword = $temporaryCredential = $null
        $provisioning.Dispose()
        $provisioning = $null
        Require-Code 'ephemeral-credential-delivered' 0
        $deadline = [datetime]::UtcNow.AddSeconds(330)
        $crashed = $false
        while (!$workbench.WaitForExit(125)) {
            if ([datetime]::UtcNow -ge $deadline) { throw 'Workbench deadline' }
            if (!$crashed -and (Test-Path -LiteralPath "$evidence\stop-broker.request")) {
                $service = Get-CimInstance Win32_Service -Filter "Name = '$serviceName'"
                if ($egress -ne 'v6' -or $service.PathName -ne $serviceCommand -or $service.ProcessId -le 0) {
                    throw 'Unverified disposable service process'
                }
                Stop-Process -Id $service.ProcessId -Force
                $crashed = $true
                Require-Code 'wfp-broker-crash-injected' 0
            }
        }
        # With an alternate logon, Start-Process can expose a null ExitCode.
        # The standard supervisor records Python's observed exit explicitly.
        $termination = @(Get-Content -LiteralPath "$evidence\stages.jsonl" | ConvertFrom-Json |
            Where-Object step -eq "workbench-egress-$egress")
        if ($termination.Count -ne 1 -or $null -eq $termination[0].exitCode) {
            throw 'Workbench exit receipt unavailable'
        }
        $code = [int]$termination[0].exitCode
        if ($null -ne $workbench.ExitCode -and $workbench.ExitCode -ne $code) {
            $code = 1
            throw 'Workbench exit receipt disagrees with the supervisor'
        }
    } catch {
        $_.ToString() | Set-Content "$evidence\bootstrap-error.log"
    } finally {
        if ($provisioning) { $provisioning.Dispose() }
        try {
            if ($provisioned -and (!$workbench -or $workbench.HasExited)) {
                & $broker idle $actorSid $scientificSid
                Require-Code 'wfp-no-dynamic-exceptions' $LASTEXITCODE
            }
            if ($registered) {
                Stop-Service -Name $serviceName
                & $serviceTool delete $serviceName
                Require-Code 'wfp-service-removed' $LASTEXITCODE
            }
            if ($provisioned -and $code -eq 0) {
                if (Get-Process -IncludeUserName | Where-Object UserName -in @(
                    "$env:COMPUTERNAME\P1Agent","$env:COMPUTERNAME\P1Science","$env:COMPUTERNAME\P1Workbench")) {
                    throw 'A provisioned account still has active processes'
                }
                Require-Code 'no-workbench-or-actor-processes' 0
                & $broker remove $actorSid $scientificSid
                Require-Code 'wfp-guards-removed' $LASTEXITCODE
                Remove-LocalUser -SID $actorUser.SID
                Remove-LocalUser -SID $scienceUser.SID
                Remove-LocalUser -SID $workbenchUser.SID
                if (Get-LocalUser | Where-Object SID -in @($actorUser.SID,$scienceUser.SID,$workbenchUser.SID)) {
                    throw 'A provisioned account remains'
                }
                Require-Code 'temporary-accounts-removed' 0
            }
        } catch {
            $code = 1
            $_.ToString() | Set-Content "$evidence\cleanup-error.log"
        }
        Get-ChildItem -LiteralPath $evidence -File | Copy-Item -Destination C:\P1Evidence -Force
        [IO.File]::WriteAllText('C:\P1Evidence\completed.pending', [string]$code)
        Move-Item -LiteralPath 'C:\P1Evidence\completed.pending' -Destination 'C:\P1Evidence\completed.txt'
    }
    exit $code
}

$principal = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if ($env:USERNAME -ne 'P1Workbench' -or $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Standard Workbench account required'
}
if ($env:CONDA_PREFIX -or $env:OPENAI_API_KEY -or $env:ACCESS_TOKEN) { throw 'Unexpected inherited environment' }
$workingDirectory = Join-Path $env:LOCALAPPDATA 'P1Workspace'
New-Item -ItemType Directory -Path $workingDirectory | Out-Null
Set-Location -LiteralPath $workingDirectory
& $systemTar -xf "$fixtureRoot\candidate.file" -C $workingDirectory
Require-Code 'portable-extract' $LASTEXITCODE
$product = (Get-ChildItem -LiteralPath $workingDirectory -Directory | Select-Object -First 1).FullName
foreach ($part in @('core','gui')) {
    $overlay = "C:\P1Input\$part"
    Get-ChildItem -LiteralPath $overlay -Recurse -File | ForEach-Object {
        $destination = Join-Path "$product\app\$part" $_.FullName.Substring($overlay.Length + 1)
        Copy-Item -LiteralPath $_.FullName -Destination $destination -Force
    }
}
foreach ($directory in @($product,"$product\python")) {
    & $systemAcl $directory /grant "*$($AgentSid):(OI)(CI)RX" "*$($ScienceSid):(OI)(CI)RX" /Q
    Require-Code 'runtime-read-access' $LASTEXITCODE
}
$ErrorActionPreference = 'Continue'
$arguments = @('-I','-B',"$fixtureRoot\codex_identity_probe.py",$fixtureRoot,$AgentSid,
    '--security-ui','--egress',$egress,'--password-pipe',"\\.\pipe\$PasswordPipe",'--science-sid',$ScienceSid)
& "$product\python\python.exe" @arguments *> "$evidence\codex-identity.log"
Require-Code "workbench-egress-$egress" $LASTEXITCODE
exit 0
