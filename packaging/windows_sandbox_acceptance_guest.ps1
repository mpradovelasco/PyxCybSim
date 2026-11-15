# This runner is entered by the Windows Sandbox logon command.
param([switch] $StandardActor)

$ErrorActionPreference = 'Stop'
$releaseWindowsIdentity = [Security.Principal.WindowsIdentity]::GetCurrent()
$releaseIdentity = $releaseWindowsIdentity.Name
if (!$StandardActor -and $releaseIdentity -notmatch '\\WDAGUtilityAccount$') {
    throw 'Installer lifecycle requires a disposable Windows Sandbox desktop.'
}
if ($StandardActor -and (
        $PSScriptRoot -notmatch '^C:\\PyxR2-[a-f0-9]{8}\\Evidence$' -or
        $releaseIdentity -notmatch '\\PyxR2[a-f0-9]{8}$' -or
        [Security.Principal.WindowsPrincipal]::new($releaseWindowsIdentity).IsInRole(
            [Security.Principal.WindowsBuiltInRole]::Administrator))) {
    throw 'Expected a disposable standard Windows Sandbox user.'
}

function Start-StandardGuestQualification($Inputs) {
    $parentOutput = $PSScriptRoot
    $run = [guid]::NewGuid().ToString('N').Substring(0, 8)
    $scratch = New-Item -ItemType Directory -Path "C:\PyxR2-$run"
    $actorOutput = (New-Item -ItemType Directory -Path (Join-Path $scratch 'Evidence')).FullName
    $actorInputs = (New-Item -ItemType Directory -Path (Join-Path $scratch 'Inputs')).FullName
    foreach ($artifact in @($Inputs.archive, $Inputs.installer, $Inputs.fixture)) {
        $source = Join-Path (Join-Path (Split-Path -Parent $parentOutput) 'Inputs') $artifact
        Copy-Item -LiteralPath $source -Destination $actorInputs
    }
    Get-ChildItem -LiteralPath $parentOutput -File | Where-Object Extension -in '.py','.ps1','.json','.pdf' |
        Copy-Item -Destination $actorOutput
    $name = "PyxR2$run"
    $password = ConvertTo-SecureString ([guid]::NewGuid().ToString('N') + 'a1A!') -AsPlainText -Force
    $account = New-LocalUser -Name $name -Password $password -Description 'Disposable renderer qualification user'
    & icacls.exe $scratch.FullName /grant "*$($account.SID.Value):(OI)(CI)(RX)"
    if ($LASTEXITCODE -ne 0) { throw 'Unable to grant test input access to the standard guest.' }
    & icacls.exe $actorOutput /grant "*$($account.SID.Value):(OI)(CI)(M)"
    if ($LASTEXITCODE -ne 0) { throw 'Unable to grant test evidence access to the standard guest.' }
    $netsh = Join-Path $env:SystemRoot 'System32\netsh.exe'
    & $netsh wfp set options netevents=on > (Join-Path $actorOutput 'wfp-collector.log')
    $LASTEXITCODE | Set-Content -LiteralPath (Join-Path $actorOutput 'wfp-collector-exit.txt') -Encoding ascii
    $runner = Join-Path $actorOutput 'windows_sandbox_acceptance_guest.ps1'
    $actorOptions = @{
        FilePath = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
        ArgumentList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $runner, '-StandardActor')
        Credential = [pscredential]::new(".\$name", $password)
        LoadUserProfile = $true
        WorkingDirectory = $scratch.FullName
        PassThru = $true
        RedirectStandardError = Join-Path $actorOutput 'standard-actor.stderr.log'
        RedirectStandardOutput = Join-Path $actorOutput 'standard-actor.stdout.log'
    }
    $actor = Start-Process @actorOptions
    $deadline = [DateTime]::UtcNow.AddSeconds([Math]::Max(60, $Inputs.timeout_seconds - 15))
    $guestLog = Join-Path $actorOutput 'guest.log'
    $lastLength = 0
    while (!$actor.HasExited -and [DateTime]::UtcNow -lt $deadline) {
        foreach ($label in 'd1','d2') {
            $pending = Join-Path $actorOutput "$label-renderer-security-pending.json"
            $raw = Join-Path $actorOutput "$label-renderer-security-wfp.xml"
            if ((Test-Path -LiteralPath $pending) -and !(Test-Path -LiteralPath $raw)) {
                $temporary = Join-Path $env:TEMP "PyxR2-$run-$label-wfp.xml"
                & $netsh wfp show netevents "file=$temporary" timewindow=120 | Out-Null
                if ($LASTEXITCODE -eq 0) {
                    $localCopy = "$raw.tmp"
                    Copy-Item -LiteralPath $temporary -Destination $localCopy
                    Move-Item -LiteralPath $localCopy -Destination $raw
                }
            }
        }
        if (Test-Path -LiteralPath $guestLog) {
            $length = (Get-Item -LiteralPath $guestLog).Length
            if ($length -ne $lastLength) {
                Copy-Item -LiteralPath $guestLog -Destination $parentOutput
                $lastLength = $length
            }
        }
        Start-Sleep -Milliseconds 750
    }
    Get-ChildItem -LiteralPath $actorOutput | Where-Object Name -ne 'exit.txt' |
        Copy-Item -Destination $parentOutput -Recurse -Force
    $actorReceipt = Join-Path $actorOutput 'exit.txt'
    if (!$actor.HasExited -or !(Test-Path -LiteralPath $actorReceipt)) {
        throw 'Standard guest did not return a qualification receipt.'
    }
    Copy-Item -LiteralPath $actorReceipt -Destination $parentOutput
}

$releaseArgs = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'inputs.json') -Raw | ConvertFrom-Json
if ($releaseArgs.renderer_security -and !$StandardActor) {
    try {
        Start-StandardGuestQualification $releaseArgs
    } catch {
        "STOP $($_.Exception.Message)" | Add-Content -LiteralPath (Join-Path $PSScriptRoot 'guest.log')
        1 | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'exit.txt') -Encoding ascii
    } finally {
        & (Join-Path $env:SystemRoot 'System32\shutdown.exe') /s /t 2
    }
    return
}
$releaseVerify = $PSScriptRoot
$releaseInput = Join-Path (Split-Path -Parent $releaseVerify) 'Inputs'
$releaseRun = [guid]::NewGuid().ToString('N').Substring(0, 8)
$releaseWork = Join-Path $env:USERPROFILE ('L7-' + $releaseRun)
New-Item -ItemType Directory -Path $releaseWork | Out-Null
Set-Location -LiteralPath $releaseWork
$releaseLog = Join-Path $releaseVerify 'guest.log'
$releaseCodes = [ordered]@{}
$releaseExit = 1

function Invoke-GuestCheck($Name, [scriptblock] $Command) {
    "START $Name" | Tee-Object -FilePath $releaseLog -Append
    $global:LASTEXITCODE = 0
    try {
        & $Command 2>&1 | Out-File -LiteralPath (Join-Path $releaseVerify "$Name.log") -Encoding utf8
        $releaseCodes[$Name] = $LASTEXITCODE
    } catch {
        "$_" | Add-Content -LiteralPath (Join-Path $releaseVerify "$Name.log")
        $releaseCodes[$Name] = 1
    }
    "EXIT $Name $($releaseCodes[$Name])" | Tee-Object -FilePath $releaseLog -Append
}
function Invoke-GuestNative($Executable) {
    # Windows PowerShell 5.1 turns redirected native stderr into ErrorRecords.
    # Keep monitoring those diagnostics without promoting them to a check failure.
    $ErrorActionPreference = 'Continue'
    & $Executable @args 2>&1 | ForEach-Object { "$_" }
}
function Invoke-RendererSecurity($Label, $Interpreter) {
    $check = "$Label-renderer-security"
    Invoke-GuestCheck $check {
        $workerArgs = @(
            '-I', '-B', (Join-Path $releaseVerify 'renderer_security_acceptance.py'),
            '--corpus', (Join-Path $releaseVerify 'assistant_laplace_replay.json'),
            '--report', (Join-Path $releaseVerify "$check-pending.json"), '--require-standard-user'
        )
        if ($releaseArgs.renderer_control_endpoint) {
            $workerArgs += @('--non-loopback', $releaseArgs.renderer_control_endpoint)
        }
        Invoke-GuestNative $Interpreter @workerArgs
        if ($LASTEXITCODE -ne 0 -or $releaseCodes['wfp-collector'] -ne 0) { return }
        $collectorPath = Join-Path $releaseVerify "$check-wfp.xml"
        $collectorDeadline = [DateTime]::UtcNow.AddSeconds(30)
        while (!(Test-Path -LiteralPath $collectorPath) -and [DateTime]::UtcNow -lt $collectorDeadline) {
            Start-Sleep -Milliseconds 500
        }
        if (!(Test-Path -LiteralPath $collectorPath)) { throw 'The guest WFP collector did not return evidence.' }
        Invoke-GuestNative $Interpreter -I -B (Join-Path $releaseVerify 'renderer_security_acceptance.py') --correlate (
            Join-Path $releaseVerify "$check-pending.json") --wfp-evidence $collectorPath --report (
            Join-Path $releaseVerify "$check.json")
    }
}
function Assert-GuestCheck($Name) {
    if ($releaseCodes[$Name] -ne 0) { throw "$Name failed. See $Name.log." }
}
function Read-Receipt($Name) {
    Get-Content -LiteralPath (Join-Path $releaseVerify "$Name.json") -Raw | ConvertFrom-Json
}
function Invoke-ScaleChecks($Label, $Interpreter, $Proof) {
    $baseline = Read-Receipt "$Label-assistant"
    $defaultScale = [double]$baseline.workbench.device_pixel_ratio
    if ($defaultScale -le 0) { throw 'The native Assistant did not report a device pixel ratio.' }
    foreach ($target in @(1.0, 1.25)) {
        $check = $Label + '-assistant-scale-' + [int](100 * $target)
        $env:QT_SCALE_FACTOR = ($target / $defaultScale).ToString('G', [Globalization.CultureInfo]::InvariantCulture)
        try {
            Invoke-GuestCheck $check {
                Invoke-GuestNative $Interpreter -I -B $Proof --screenshots --report (Join-Path $releaseVerify "$check.json")
                if ($LASTEXITCODE -eq 0) {
                    $scaled = Read-Receipt $check
                    if ([Math]::Abs([double]$scaled.workbench.device_pixel_ratio - $target) -gt 0.01) {
                        throw "Qt reported $($scaled.workbench.device_pixel_ratio), expected $target."
                    }
                }
            }
        } finally {
            Remove-Item Env:QT_SCALE_FACTOR
        }
    }
}
function Invoke-Setup($File, $Log) {
    $releaseProc = Start-Process -FilePath $File -ArgumentList @(
        '/CURRENTUSER', '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', "/LOG=`"$Log`""
    ) -WindowStyle Hidden -PassThru
    if (!$releaseProc.WaitForExit(300000)) { throw "Setup timed out: $File" }
    $global:LASTEXITCODE = $releaseProc.ExitCode
}
function Assert-ProductNativeWindow($InstallerPython, [scriptblock] $Launch) {
    if (!('PyxL7.NativeWindow' -as [type])) {
        Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using System.Text;
namespace PyxL7 {
    public static class NativeWindow {
        [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hwnd);
        [DllImport("user32.dll", CharSet=CharSet.Unicode)]
        public static extern int GetClassName(IntPtr hwnd, StringBuilder name, int count);
        [DllImport("user32.dll", EntryPoint="GetWindowLongW")] public static extern int GetWindowLong(IntPtr hwnd, int field);
        [DllImport("user32.dll", SetLastError=true)]
        public static extern bool PostMessage(IntPtr hwnd, uint message, UIntPtr w, IntPtr l);
    }
}
'@
    }
    $previous = @(Get-Process python -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id)
    & $Launch
    $deadline = [DateTime]::UtcNow.AddSeconds(45)
    do {
        Start-Sleep -Milliseconds 500
        $app = Get-Process python -ErrorAction SilentlyContinue | Where-Object {
            $_.Id -notin $previous -and $_.Path -eq $InstallerPython -and
            $_.MainWindowTitle -eq 'PyxCybSim Workbench' -and $_.MainWindowHandle -ne [IntPtr]::Zero -and
            (([PyxL7.NativeWindow]::GetWindowLong($_.MainWindowHandle, -16) -band 0x00C40000) -eq 0x00C40000)
        } | Select-Object -First 1
    } while (!$app -and [DateTime]::UtcNow -lt $deadline)
    if (!$app) { throw 'Launcher did not open the installed Workbench.' }
    $handle = $app.MainWindowHandle
    # Hold the process handle so an exited process still exposes its exit code.
    $null = $app.Handle
    Start-Sleep -Seconds 2
    $app.Refresh()
    if ($app.MainWindowHandle -ne $handle -or ![PyxL7.NativeWindow]::IsWindowVisible($handle)) {
        throw 'Native Workbench main-window handle was unstable or hidden.'
    }
    $class = New-Object System.Text.StringBuilder 256
    $null = [PyxL7.NativeWindow]::GetClassName($handle, $class, $class.Capacity)
    if ($class.ToString() -notmatch '^Qt') { throw "Expected a Qt main window, found $class." }
    $style = [PyxL7.NativeWindow]::GetWindowLong($handle, -16)
    "NATIVE_TITLE=$($app.MainWindowTitle) HWND=$handle CLASS=$class STYLE=0x$($style.ToString('X8')) CWD=$releaseWork"
    if (![PyxL7.NativeWindow]::PostMessage($handle, 0x10, [UIntPtr]::Zero, [IntPtr]::Zero)) {
        throw "WM_CLOSE was refused. Win32 error $([Runtime.InteropServices.Marshal]::GetLastWin32Error())."
    }
    if (!$app.WaitForExit(30000)) {
        $app.Refresh()
        "CLOSE_TIMEOUT_PID=$($app.Id) HWND=$($app.MainWindowHandle) MAIN_VISIBLE=$([PyxL7.NativeWindow]::IsWindowVisible($handle)) TITLE=$($app.MainWindowTitle)"
        # This process was started by the isolated guest test. Retire only it
        # so installer/uninstaller evidence remains independent of this gate.
        Stop-Process -Id $app.Id -Force
        $null = $app.WaitForExit(10000)
        'CLEANUP=terminated only the disposable launcher process after failed normal close'
        throw 'Workbench remained alive after WM_CLOSE.'
    }
    $global:LASTEXITCODE = $app.ExitCode
    "NATIVE_EXIT=$LASTEXITCODE"
}
function Invoke-Uninstall($Install, $Log) {
    $uninstaller = @(Get-ChildItem -LiteralPath $Install -Filter 'unins???.exe' -File)
    if ($uninstaller.Count -ne 1) { throw 'Expected one Inno uninstaller in the guest install.' }
    $process = Start-Process -FilePath $uninstaller[0].FullName -ArgumentList @(
        '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', "/LOG=`"$Log`""
    ) -WindowStyle Hidden -PassThru
    if (!$process.WaitForExit(300000)) { throw 'Uninstall timed out.' }
    if ($process.ExitCode -ne 0) { throw "Uninstall exited $($process.ExitCode)." }
    $deadline = [DateTime]::UtcNow.AddSeconds(45)
    while ((Test-Path -LiteralPath $uninstaller[0].FullName) -and [DateTime]::UtcNow -lt $deadline) {
        Start-Sleep -Milliseconds 300
    }
    if (Test-Path -LiteralPath $uninstaller[0].FullName) { throw 'The uninstall executable was retained.' }
    $global:LASTEXITCODE = 0
}
function Assert-MissingProjection($Label, $Root, $Interpreter, $Proof) {
    $projection = Join-Path $Root 'app\core\llm\prompt_projection.json'
    $backup = Join-Path $releaseWork "$Label-projection-original.json"
    $before = (Get-FileHash -LiteralPath $projection).Hash
    Move-Item -LiteralPath $projection -Destination $backup
    try {
        $report = "$Label-missing-prompt"
        Invoke-GuestNative $Interpreter -I -B $Proof --report (Join-Path $releaseVerify "$report.json")
        if ($LASTEXITCODE -eq 0 -or (Read-Receipt $report).error -notmatch 'prompt_resources_unavailable') {
            throw 'Missing projection did not produce the expected safe diagnostic.'
        }
    } finally {
        Move-Item -LiteralPath $backup -Destination $projection
    }
    if ((Get-FileHash -LiteralPath $projection).Hash -ne $before) {
        throw 'Projection bytes were not restored.'
    }
    'Installed PromptCatalog rejected absent resource; the disposable file was restored.'
    $global:LASTEXITCODE = 0
}

try {
    $releaseArchive = Join-Path $releaseInput $releaseArgs.archive
    $releaseSetup = Join-Path $releaseInput $releaseArgs.installer
    $releaseFixture = Join-Path $releaseInput $releaseArgs.fixture
    $releaseInstall = Join-Path $env:LOCALAPPDATA 'Programs\PyxCybSim Workbench'
    $releaseProject = Join-Path $env:TEMP ('L7 project ' + $releaseRun)
    $releaseProof = Join-Path $releaseVerify 'installed_llm_acceptance.py'
    $releasePDF = Join-Path $releaseVerify 'research_manual.pdf'
    $releaseEquivalence = Join-Path $releaseVerify 'verify_payload_equivalence.py'
    $releaseInstallerChecks = Join-Path $releaseVerify 'd2_installer_checks.py'
    $releaseD1 = Join-Path $releaseWork 'D1'
    $releaseInstalled = Join-Path $releaseInstall 'python\python.exe'
    $releaseShortcut = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\PyxCybSim\PyxCybSim Workbench.lnk'
    $releaseManager = '\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\{8F3A1C42-7B6E-4D59-9E21-5A0C8D4F2B17}_is1'
    $releaseUnknown = Join-Path $releaseInstall 'synthetic-user-owned.txt'
    $releaseNetworkOnly = [bool]$releaseArgs.renderer_control_endpoint

    $baselineCheck = if ($releaseNetworkOnly) { 'clean-controlled-network-baseline' } else { 'clean-offline-baseline' }
    Invoke-GuestCheck $baselineCheck {
        Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,BuildNumber
        "IDENTITY=$releaseIdentity"
        "STANDARD_ACTOR=$($StandardActor.IsPresent)"
        $routeCount = @(Get-NetRoute | Where-Object DestinationPrefix -in @('0.0.0.0/0','::/0')).Count
        "DEFAULT_ROUTES=$routeCount"
        if (!$releaseNetworkOnly -and $routeCount) { throw 'Guest has a default route.' }
        if (Get-Command conda.exe,node.exe,py.exe -ErrorAction SilentlyContinue) { throw 'Unexpected external runtime.' }
        if ((Test-Path -LiteralPath $releaseInstall) -or (Test-Path -LiteralPath $releaseShortcut) -or
            (Test-Path ('HKCU:' + $releaseManager)) -or (Test-Path ('HKLM:' + $releaseManager))) {
            throw 'Guest already has registered product state.'
        }
        foreach ($receipt in @(
            @($releaseArchive, $releaseArgs.archive_sha256),
            @($releaseSetup, $releaseArgs.installer_sha256),
            @($releaseFixture, $releaseArgs.fixture_sha256)
        )) {
            $actual = (Get-FileHash -LiteralPath $receipt[0]).Hash
            "$($receipt[0]) $actual"
            if ($actual -ne $receipt[1]) { throw 'Guest artifact identity mismatch.' }
        }
    }
    Assert-GuestCheck $baselineCheck
    if ($releaseArgs.renderer_security) {
        $releaseCodes['wfp-collector'] = [int](Get-Content -LiteralPath (
            Join-Path $releaseVerify 'wfp-collector-exit.txt') -TotalCount 1)
    }

    Invoke-GuestCheck 'd1-extract' {
        New-Item -ItemType Directory -Path $releaseD1 | Out-Null
        # ZIP is large. The Windows-native reader avoids creating a second copy in memory.
        Invoke-GuestNative (Join-Path $env:SystemRoot 'System32\tar.exe') -xf $releaseArchive -C $releaseD1
    }
    Assert-GuestCheck 'd1-extract'
    $releaseRoots = @(Get-ChildItem -LiteralPath $releaseD1 -Directory)
    if ($releaseRoots.Count -ne 1) { throw 'Expected a single D1 directory.' }
    $releasePortable = Join-Path $releaseRoots[0].FullName 'python\python.exe'
    Invoke-GuestCheck 'd1-equivalence' {
        Invoke-GuestNative $releasePortable -I -B $releaseEquivalence $releaseArchive $releaseArgs.archive_sha256 $releaseRoots[0].FullName
    }
    Assert-GuestCheck 'd1-equivalence'
    if ($releaseArgs.renderer_security) { Invoke-RendererSecurity 'd1' $releasePortable }

    if ($releaseNetworkOnly) {
        Invoke-GuestCheck 'd2-install-network-only' {
            Invoke-Setup $releaseSetup (Join-Path $releaseVerify 'd2-inno.log')
        }
        Assert-GuestCheck 'd2-install-network-only'
        Invoke-GuestCheck 'd2-installed-equivalence' {
            Invoke-GuestNative $releasePortable -I -B $releaseEquivalence $releaseArchive $releaseArgs.archive_sha256 $releaseInstall --allow-extra 'unins[0-9][0-9][0-9].exe' --allow-extra 'unins[0-9][0-9][0-9].dat'
        }
        Assert-GuestCheck 'd2-installed-equivalence'
        Invoke-RendererSecurity 'd2' $releaseInstalled
        if (@($releaseCodes.Values | Where-Object { $_ -ne 0 }).Count -eq 0) { $releaseExit = 0 }
        return
    }

    Invoke-GuestCheck 'd1-clean-host' {
        Invoke-GuestNative $releasePortable -I -B (Join-Path $releaseVerify 'clean_host_acceptance.py') --auto-close 2
    }
    Invoke-GuestCheck 'd1-assistant' {
        Invoke-GuestNative $releasePortable -I -B $releaseProof --pdf-fixture $releasePDF --report (Join-Path $releaseVerify 'd1-assistant.json')
    }
    Invoke-GuestCheck 'd1-launcher-alternate-cwd' {
        Invoke-GuestNative (Join-Path $releaseRoots[0].FullName 'PyxCybSim-Workbench.cmd') --version
    }
    if ($releaseCodes['d1-assistant'] -eq 0) { Invoke-ScaleChecks 'd1' $releasePortable $releaseProof }
    Invoke-GuestCheck 'd1-prompt-tampering-rejected' {
        $projection = Join-Path $releaseRoots[0].FullName 'app\core\llm\prompt_projection.json'
        $temporaryOriginal = Join-Path $releaseWork 'original-projection.json'
        $before = (Get-FileHash -LiteralPath $projection).Hash
        Move-Item -LiteralPath $projection -Destination $temporaryOriginal
        try {
            '{}' | Set-Content -LiteralPath $projection -Encoding ascii
            Invoke-GuestNative $releasePortable -I -B $releaseProof --report (Join-Path $releaseVerify 'd1-prompt-tamper.json')
            if ($LASTEXITCODE -eq 0) { throw 'Installed catalog accepted changed prompt bytes.' }
            $tampered = Read-Receipt 'd1-prompt-tamper'
            if ($tampered.error -notmatch 'prompt_projection_changed') {
                throw 'Expected the installed catalog integrity diagnostic.'
            }
            $global:LASTEXITCODE = 0
        } finally {
            Remove-Item -LiteralPath $projection
            Move-Item -LiteralPath $temporaryOriginal -Destination $projection
        }
        if ((Get-FileHash -LiteralPath $projection).Hash -ne $before) {
            throw 'Disposable D1 tree was not restored.'
        }
        'Installed PromptCatalog rejected changed bytes; the disposable file was restored.'
    }
    Invoke-GuestCheck 'd1-missing-prompt-rejected' {
        Assert-MissingProjection 'd1' $releaseRoots[0].FullName $releasePortable $releaseProof
    }

    if (!$releaseArgs.fresh_install_only) {
    Invoke-GuestCheck 'fixture-install' {
        Invoke-Setup $releaseFixture (Join-Path $releaseVerify 'fixture-inno.log')
    }
    Assert-GuestCheck 'fixture-install'
    Invoke-GuestCheck 'fixture-state' {
        Invoke-GuestNative $releasePortable -I -B $releaseInstallerChecks installed-state --install-dir $releaseInstall --user-project $releaseProject --expect-version $releaseArgs.fixture_version
    }
    Assert-GuestCheck 'fixture-state'
    Invoke-GuestCheck 'lifecycle-seed' {
        Invoke-GuestNative $releaseInstalled -I -B $releaseProof --report (Join-Path $releaseVerify 'lifecycle-seed.json') --lifecycle seed --project $releaseProject
    }

    Invoke-GuestCheck 'd2-legacy-ownership-upgrade-refused' {
        $registry = 'HKCU:\Software\PyxCybSim\Installer'
        $name = 'PyxCybSimInstallerSafety'
        $old = (Get-ItemProperty -LiteralPath $registry -Name $name).$name
        if ($old -ne ('ownership-log-v1|' + $releaseInstall)) { throw 'Fixture has no matching safety ownership path.' }
        Remove-ItemProperty -LiteralPath $registry -Name $name
        try {
            $log = Join-Path $releaseVerify 'd2-legacy-inno.log'
            Invoke-Setup $releaseSetup $log
            if ($LASTEXITCODE -eq 0) { throw 'Installer accepted a legacy ownership log.' }
            if (!(Select-String -LiteralPath $log -SimpleMatch 'legacy installation')) { throw 'Wrong legacy refusal reason.' }
            'Legacy refusal exit code: ' + $LASTEXITCODE
        } finally {
            Set-ItemProperty -LiteralPath $registry -Name $name -Value $old
        }
        $global:LASTEXITCODE = 0
        Invoke-GuestNative $releasePortable -I -B $releaseInstallerChecks installed-state --install-dir $releaseInstall --user-project $releaseProject --expect-version $releaseArgs.fixture_version
    }
    'synthetic file not owned by the installer' | Set-Content -LiteralPath $releaseUnknown -Encoding ascii
    Invoke-GuestCheck 'd2-unknown-file-upgrade-refused' {
        $keep = (Get-FileHash -LiteralPath $releaseUnknown).Hash
        $log = Join-Path $releaseVerify 'd2-unknown-inno.log'
        Invoke-Setup $releaseSetup $log
        if ($LASTEXITCODE -eq 0) { throw 'Installer upgraded despite an unknown file.' }
        if (!(Select-String -LiteralPath $log -SimpleMatch 'file outside this version')) { throw 'Wrong unknown-file refusal reason.' }
        if ((Get-FileHash -LiteralPath $releaseUnknown).Hash -ne $keep) { throw 'Unknown file was altered.' }
        'Refusal exit code: ' + $LASTEXITCODE
        $global:LASTEXITCODE = 0
        Invoke-GuestNative $releasePortable -I -B $releaseInstallerChecks installed-state --install-dir $releaseInstall --user-project $releaseProject --expect-version $releaseArgs.fixture_version
    }
    # The guest runner created this controlled fixture. Preserve it outside the
    # installation until the ordinary upgrade and uninstall have completed.
    Move-Item -LiteralPath $releaseUnknown -Destination $releaseWork
    }
    $installCheck = if ($releaseArgs.fresh_install_only) { 'd2-install-fresh' } else { 'd2-install-upgrade' }
    Invoke-GuestCheck $installCheck {
        Invoke-Setup $releaseSetup (Join-Path $releaseVerify 'd2-inno.log')
    }
    Assert-GuestCheck $installCheck
    if ($releaseArgs.fresh_install_only) {
        Invoke-GuestCheck 'lifecycle-seed' {
            Invoke-GuestNative $releaseInstalled -I -B $releaseProof --report (Join-Path $releaseVerify 'lifecycle-seed.json') --lifecycle seed --project $releaseProject
        }
    }
    Invoke-GuestCheck 'd2-installed-equivalence' {
        Invoke-GuestNative $releasePortable -I -B $releaseEquivalence $releaseArchive $releaseArgs.archive_sha256 $releaseInstall --allow-extra 'unins[0-9][0-9][0-9].exe' --allow-extra 'unins[0-9][0-9][0-9].dat'
    }
    Invoke-GuestCheck 'd2-installed-state' {
        Invoke-GuestNative $releasePortable -I -B $releaseInstallerChecks installed-state --install-dir $releaseInstall --user-project $releaseProject --expect-version $releaseArgs.version
    }
    if ($releaseArgs.renderer_security) {
        Assert-GuestCheck 'd2-installed-equivalence'
        Invoke-RendererSecurity 'd2' $releaseInstalled
    }
    Invoke-GuestCheck 'd2-launcher-alternate-cwd' {
        Invoke-GuestNative (Join-Path $releaseInstall 'PyxCybSim-Workbench.cmd') --version
    }
    if (!$releaseArgs.fresh_install_only) {
    Invoke-GuestCheck 'lifecycle-upgrade-preserved' {
        Invoke-GuestNative $releaseInstalled -I -B $releaseProof --report (Join-Path $releaseVerify 'lifecycle-upgrade.json') --lifecycle verify --project $releaseProject
        if ($LASTEXITCODE -eq 0) {
            $before = Read-Receipt 'lifecycle-seed'
            $after = Read-Receipt 'lifecycle-upgrade'
            if (($before.lifecycle | ConvertTo-Json) -ne ($after.lifecycle | ConvertTo-Json)) { throw 'Upgrade changed a user/project receipt.' }
        }
    }
    }
    Invoke-GuestCheck 'd2-assistant' {
        Invoke-GuestNative $releaseInstalled -I -B $releaseProof --pdf-fixture $releasePDF --report (Join-Path $releaseVerify 'd2-assistant.json')
        if (($LASTEXITCODE -eq 0) -and ($releaseCodes['d1-assistant'] -eq 0)) {
            $portable = Read-Receipt 'd1-assistant'
            $installed = Read-Receipt 'd2-assistant'
            if (($portable.resources | ConvertTo-Json -Depth 10) -ne ($installed.resources | ConvertTo-Json -Depth 10)) {
                throw 'D1 and D2 prompt/Help receipts differ.'
            }
        }
    }
    if ($releaseCodes['d2-assistant'] -eq 0) { Invoke-ScaleChecks 'd2' $releaseInstalled $releaseProof }
    Invoke-GuestCheck 'd2-missing-prompt-rejected' {
        Assert-MissingProjection 'd2' $releaseInstall $releaseInstalled $releaseProof
    }

    Invoke-GuestCheck 'start-menu-native-launch' {
        Assert-ProductNativeWindow $releaseInstalled { Start-Process -FilePath $releaseShortcut }
    }
    Invoke-GuestCheck 'alternate-cwd-native-launch' {
        $launcher = Join-Path $releaseInstall 'PyxCybSim-Workbench.cmd'
        $alternate = Join-Path $releaseWork 'alternate-start'
        New-Item -ItemType Directory -Path $alternate | Out-Null
        "ALTERNATE_CWD=$alternate"
        Assert-ProductNativeWindow $releaseInstalled {
            Start-Process -FilePath $launcher -WorkingDirectory $alternate -WindowStyle Hidden
        }
    }
    Invoke-GuestCheck 'd2-pre-uninstall' {
        Invoke-GuestNative $releasePortable -I -B $releaseInstallerChecks pre-uninstall --install-dir $releaseInstall --user-project $releaseProject
    }
    Invoke-GuestCheck 'd2-uninstall' {
        Invoke-Uninstall $releaseInstall (Join-Path $releaseVerify 'd2-uninstall-inno.log')
    }
    Invoke-GuestCheck 'd2-post-uninstall' {
        Invoke-GuestNative $releasePortable -I -B $releaseInstallerChecks post-uninstall --install-dir $releaseInstall --user-project $releaseProject
    }
    Invoke-GuestCheck 'lifecycle-uninstall-preserved' {
        Invoke-GuestNative $releasePortable -I -B $releaseProof --report (Join-Path $releaseVerify 'lifecycle-uninstall.json') --lifecycle verify --project $releaseProject
        if ($LASTEXITCODE -eq 0) {
            $before = Read-Receipt 'lifecycle-seed'
            $after = Read-Receipt 'lifecycle-uninstall'
            if (($before.lifecycle | ConvertTo-Json) -ne ($after.lifecycle | ConvertTo-Json)) { throw 'Uninstall changed a user/project receipt.' }
        }
    }
    Invoke-GuestCheck 'lifecycle-explicit-scoped-deletion' {
        Invoke-GuestNative $releasePortable -I -B $releaseProof --report (Join-Path $releaseVerify 'lifecycle-delete.json') --lifecycle delete --project $releaseProject
    }
    Invoke-GuestCheck 'd2-install-for-uninstall-ownership' {
        Invoke-Setup $releaseSetup (Join-Path $releaseVerify 'd2-ownership-install-inno.log')
    }
    if ($releaseCodes['d2-install-for-uninstall-ownership'] -eq 0) {
        if ($releaseArgs.fresh_install_only) {
            'synthetic file not owned by the installer' | Set-Content -LiteralPath (Join-Path $releaseWork 'synthetic-user-owned.txt') -Encoding ascii
        }
        Move-Item -LiteralPath (Join-Path $releaseWork 'synthetic-user-owned.txt') -Destination $releaseInstall
        Invoke-GuestCheck 'd2-uninstall-preserves-unknown-file' {
            $keep = (Get-FileHash -LiteralPath $releaseUnknown).Hash
            Invoke-Uninstall $releaseInstall (Join-Path $releaseVerify 'd2-ownership-uninstall-inno.log')
            if ((Get-FileHash -LiteralPath $releaseUnknown).Hash -ne $keep) { throw 'Unknown file was altered.' }
            $remaining = @(Get-ChildItem -LiteralPath $releaseInstall -Recurse -Force -File)
            if ($remaining.Count -ne 1 -or $remaining[0].FullName -ne $releaseUnknown) {
                throw 'Installation-owned files remain after uninstall.'
            }
            'Uninstaller removed recorded product files and preserved the unknown file.'
        }
    }
    if (@($releaseCodes.Values | Where-Object { $_ -ne 0 }).Count -eq 0) { $releaseExit = 0 }
} catch {
    "STOP $($_.Exception.Message)" | Tee-Object -FilePath $releaseLog -Append
} finally {
    $releaseCodes | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $releaseVerify 'exit-codes.json') -Encoding utf8
    $releaseExit | Set-Content -LiteralPath (Join-Path $releaseVerify 'exit.txt') -Encoding ascii
    if (!$StandardActor) { & (Join-Path $env:SystemRoot 'System32\shutdown.exe') /s /t 2 }
}
