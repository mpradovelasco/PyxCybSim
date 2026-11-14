# This runner is entered by the Windows Sandbox logon command.
$ErrorActionPreference = 'Stop'
$releaseIdentity = [Security.Principal.WindowsIdentity]::GetCurrent().Name
if ($env:USERNAME -ne 'WDAGUtilityAccount' -or $releaseIdentity -notmatch '\\WDAGUtilityAccount$') {
    throw 'Installer lifecycle requires a disposable Windows Sandbox desktop.'
}
$releaseVerify = $PSScriptRoot
$releaseInput = Join-Path (Split-Path -Parent $releaseVerify) 'Inputs'
$releaseWork = Join-Path $env:TEMP ('PyxCybSim-L7-' + [guid]::NewGuid().ToString('N'))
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
function Assert-GuestCheck($Name) {
    if ($releaseCodes[$Name] -ne 0) { throw "$Name failed. See $Name.log." }
}
function Read-Receipt($Name) {
    Get-Content -LiteralPath (Join-Path $releaseVerify "$Name.json") -Raw | ConvertFrom-Json
}
function Invoke-Setup($File, $Log) {
    $releaseProc = Start-Process -FilePath $File -ArgumentList @(
        '/CURRENTUSER', '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', "/LOG=`"$Log`""
    ) -WindowStyle Hidden -PassThru
    if (!$releaseProc.WaitForExit(300000)) { throw "Setup timed out: $File" }
    $global:LASTEXITCODE = $releaseProc.ExitCode
}

try {
    $releaseArgs = Get-Content -LiteralPath (Join-Path $releaseVerify 'inputs.json') -Raw | ConvertFrom-Json
    $releaseArchive = Join-Path $releaseInput $releaseArgs.archive
    $releaseSetup = Join-Path $releaseInput $releaseArgs.installer
    $releaseFixture = Join-Path $releaseInput $releaseArgs.fixture
    $releaseInstall = Join-Path $env:LOCALAPPDATA 'Programs\PyxCybSim Workbench'
    $releaseProject = Join-Path $releaseWork 'Lifecycle Project'
    $releaseProof = Join-Path $releaseVerify 'installed_llm_acceptance.py'
    $releaseEquivalence = Join-Path $releaseVerify 'verify_payload_equivalence.py'
    $releaseInstallerChecks = Join-Path $releaseVerify 'd2_installer_checks.py'
    $releaseD1 = Join-Path $releaseWork 'D1'
    $releaseInstalled = Join-Path $releaseInstall 'python\python.exe'
    $releaseShortcut = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\PyxCybSim\PyxCybSim Workbench.lnk'
    $releaseManager = '\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\{8F3A1C42-7B6E-4D59-9E21-5A0C8D4F2B17}_is1'

    Invoke-GuestCheck 'clean-offline-baseline' {
        Get-ComputerInfo -Property WindowsProductName,WindowsVersion,OsBuildNumber
        "IDENTITY=$releaseIdentity"
        "DEFAULT_ROUTES=$(@(Get-NetRoute | Where-Object DestinationPrefix -in @('0.0.0.0/0','::/0')).Count)"
        if (@(Get-NetRoute | Where-Object DestinationPrefix -in @('0.0.0.0/0','::/0')).Count) { throw 'Guest has a default route.' }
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
    Assert-GuestCheck 'clean-offline-baseline'

    Invoke-GuestCheck 'd1-extract' {
        New-Item -ItemType Directory -Path $releaseD1 | Out-Null
        # ZIP is large. The Windows-native reader avoids creating a second copy in memory.
        & (Join-Path $env:SystemRoot 'System32\tar.exe') -xf $releaseArchive -C $releaseD1
    }
    Assert-GuestCheck 'd1-extract'
    $releaseRoots = @(Get-ChildItem -LiteralPath $releaseD1 -Directory)
    if ($releaseRoots.Count -ne 1) { throw 'Expected a single D1 directory.' }
    $releasePortable = Join-Path $releaseRoots[0].FullName 'python\python.exe'
    Invoke-GuestCheck 'd1-equivalence' {
        & $releasePortable -I -B $releaseEquivalence $releaseArchive $releaseArgs.archive_sha256 $releaseRoots[0].FullName
    }
    Assert-GuestCheck 'd1-equivalence'
    Invoke-GuestCheck 'd1-clean-host' {
        & $releasePortable -I -B (Join-Path $releaseVerify 'clean_host_acceptance.py') --auto-close 2
    }
    Invoke-GuestCheck 'd1-assistant' {
        & $releasePortable -I -B $releaseProof --report (Join-Path $releaseVerify 'd1-assistant.json')
    }
    Invoke-GuestCheck 'd1-launcher-alternate-cwd' {
        & (Join-Path $releaseRoots[0].FullName 'PyxCybSim-Workbench.cmd') --version
    }
    $env:QT_SCALE_FACTOR = '1.25'
    Invoke-GuestCheck 'd1-assistant-125' {
        & $releasePortable -I -B $releaseProof --report (Join-Path $releaseVerify 'd1-assistant-125.json')
    }
    Remove-Item Env:QT_SCALE_FACTOR
    Invoke-GuestCheck 'd1-prompt-tampering-rejected' {
        $projection = Join-Path $releaseRoots[0].FullName 'app\core\llm\prompt_projection.json'
        $temporaryOriginal = Join-Path $releaseWork 'original-projection.json'
        $before = (Get-FileHash -LiteralPath $projection).Hash
        Move-Item -LiteralPath $projection -Destination $temporaryOriginal
        try {
            '{}' | Set-Content -LiteralPath $projection -Encoding ascii
            & $releasePortable -I -B $releaseProof --report (Join-Path $releaseVerify 'd1-prompt-tamper.json')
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

    Invoke-GuestCheck 'fixture-install' {
        Invoke-Setup $releaseFixture (Join-Path $releaseVerify 'fixture-inno.log')
    }
    Assert-GuestCheck 'fixture-install'
    Invoke-GuestCheck 'fixture-state' {
        & $releasePortable -I -B $releaseInstallerChecks installed-state --install-dir $releaseInstall --user-project $releaseProject --expect-version $releaseArgs.fixture_version
    }
    Assert-GuestCheck 'fixture-state'
    Invoke-GuestCheck 'lifecycle-seed' {
        & $releaseInstalled -I -B $releaseProof --report (Join-Path $releaseVerify 'lifecycle-seed.json') --lifecycle seed --project $releaseProject
    }

    $releaseUnknown = Join-Path $releaseInstall 'synthetic-user-owned.txt'
    Invoke-GuestCheck 'd2-legacy-ownership-upgrade-refused' {
        $registry = 'HKCU:' + $releaseManager
        $name = 'PyxCybSimInstallerSafety'
        $old = (Get-ItemProperty -LiteralPath $registry -Name $name).$name
        if ($old -ne 'ownership-log-v1') { throw 'Fixture has no matching safety record.' }
        Remove-ItemProperty -LiteralPath $registry -Name $name
        try {
            Invoke-Setup $releaseSetup (Join-Path $releaseVerify 'd2-legacy-inno.log')
            if ($LASTEXITCODE -eq 0) { throw 'Installer accepted a legacy ownership log.' }
            'Legacy refusal exit code: ' + $LASTEXITCODE
        } finally {
            Set-ItemProperty -LiteralPath $registry -Name $name -Value $old
        }
        $global:LASTEXITCODE = 0
        & $releasePortable -I -B $releaseInstallerChecks installed-state --install-dir $releaseInstall --user-project $releaseProject --expect-version $releaseArgs.fixture_version
    }
    'synthetic file not owned by the installer' | Set-Content -LiteralPath $releaseUnknown -Encoding ascii
    Invoke-GuestCheck 'd2-unknown-file-upgrade-refused' {
        $keep = (Get-FileHash -LiteralPath $releaseUnknown).Hash
        Invoke-Setup $releaseSetup (Join-Path $releaseVerify 'd2-unknown-inno.log')
        if ($LASTEXITCODE -eq 0) { throw 'Installer upgraded despite an unknown file.' }
        if ((Get-FileHash -LiteralPath $releaseUnknown).Hash -ne $keep) { throw 'Unknown file was altered.' }
        'Refusal exit code: ' + $LASTEXITCODE
        $global:LASTEXITCODE = 0
        & $releasePortable -I -B $releaseInstallerChecks installed-state --install-dir $releaseInstall --user-project $releaseProject --expect-version $releaseArgs.fixture_version
    }
    # The guest runner created this controlled fixture. Preserve it outside the
    # installation until the ordinary upgrade and uninstall have completed.
    Move-Item -LiteralPath $releaseUnknown -Destination $releaseWork
    Invoke-GuestCheck 'd2-install-upgrade' {
        Invoke-Setup $releaseSetup (Join-Path $releaseVerify 'd2-inno.log')
    }
    Assert-GuestCheck 'd2-install-upgrade'
    Invoke-GuestCheck 'd2-installed-equivalence' {
        & $releasePortable -I -B $releaseEquivalence $releaseArchive $releaseArgs.archive_sha256 $releaseInstall --allow-extra 'unins[0-9][0-9][0-9].exe' --allow-extra 'unins[0-9][0-9][0-9].dat'
    }
    Invoke-GuestCheck 'd2-installed-state' {
        & $releasePortable -I -B $releaseInstallerChecks installed-state --install-dir $releaseInstall --user-project $releaseProject --expect-version $releaseArgs.version
    }
    Invoke-GuestCheck 'd2-launcher-alternate-cwd' {
        & (Join-Path $releaseInstall 'PyxCybSim-Workbench.cmd') --version
    }
    Invoke-GuestCheck 'lifecycle-upgrade-preserved' {
        & $releaseInstalled -I -B $releaseProof --report (Join-Path $releaseVerify 'lifecycle-upgrade.json') --lifecycle verify --project $releaseProject
        if ($LASTEXITCODE -eq 0) {
            $before = Read-Receipt 'lifecycle-seed'
            $after = Read-Receipt 'lifecycle-upgrade'
            if (($before.lifecycle | ConvertTo-Json) -ne ($after.lifecycle | ConvertTo-Json)) { throw 'Upgrade changed a user/project receipt.' }
        }
    }
    Invoke-GuestCheck 'd2-assistant' {
        & $releaseInstalled -I -B $releaseProof --report (Join-Path $releaseVerify 'd2-assistant.json')
        if (($LASTEXITCODE -eq 0) -and ($releaseCodes['d1-assistant'] -eq 0)) {
            $portable = Read-Receipt 'd1-assistant'
            $installed = Read-Receipt 'd2-assistant'
            if (($portable.resources | ConvertTo-Json -Depth 10) -ne ($installed.resources | ConvertTo-Json -Depth 10)) {
                throw 'D1 and D2 prompt/Help receipts differ.'
            }
        }
    }
    $env:QT_SCALE_FACTOR = '1.25'
    Invoke-GuestCheck 'd2-assistant-125' {
        & $releaseInstalled -I -B $releaseProof --report (Join-Path $releaseVerify 'd2-assistant-125.json')
    }
    Remove-Item Env:QT_SCALE_FACTOR

    Invoke-GuestCheck 'start-menu-native-launch' {
        $releasePrevious = @(Get-Process python -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id)
        Start-Process -FilePath $releaseShortcut
        $releaseLaunchDeadline = [DateTime]::UtcNow.AddSeconds(40)
        do {
            Start-Sleep -Milliseconds 300
            $releaseApp = Get-Process python -ErrorAction SilentlyContinue | Where-Object {
                $_.Id -notin $releasePrevious -and $_.Path -eq $releaseInstalled -and $_.MainWindowTitle -match 'PyxCybSim Workbench'
            } | Select-Object -First 1
        } while (!$releaseApp -and [DateTime]::UtcNow -lt $releaseLaunchDeadline)
        if (!$releaseApp) { throw 'Start Menu launch did not open the installed Workbench.' }
        "NATIVE_TITLE=$($releaseApp.MainWindowTitle)"
        if (!$releaseApp.CloseMainWindow() -or !$releaseApp.WaitForExit(15000)) {
            throw 'Installed Workbench did not close cleanly.'
        }
        $global:LASTEXITCODE = $releaseApp.ExitCode
    }
    Invoke-GuestCheck 'd2-pre-uninstall' {
        & $releasePortable -I -B $releaseInstallerChecks pre-uninstall --install-dir $releaseInstall --user-project $releaseProject
    }
    Invoke-GuestCheck 'd2-uninstall' {
        $releaseUninstaller = @(Get-ChildItem -LiteralPath $releaseInstall -Filter 'unins???.exe' -File)
        if ($releaseUninstaller.Count -ne 1) { throw 'Expected one Inno uninstaller in the guest install.' }
        $releaseProc = Start-Process -FilePath $releaseUninstaller[0].FullName -ArgumentList @(
            '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART'
        ) -WindowStyle Hidden -PassThru
        if (!$releaseProc.WaitForExit(300000)) { throw 'Uninstall timed out.' }
        $global:LASTEXITCODE = $releaseProc.ExitCode
    }
    Invoke-GuestCheck 'd2-post-uninstall' {
        & $releasePortable -I -B $releaseInstallerChecks post-uninstall --install-dir $releaseInstall --user-project $releaseProject
    }
    Invoke-GuestCheck 'lifecycle-uninstall-preserved' {
        & $releasePortable -I -B $releaseProof --report (Join-Path $releaseVerify 'lifecycle-uninstall.json') --lifecycle verify --project $releaseProject
        if ($LASTEXITCODE -eq 0) {
            $before = Read-Receipt 'lifecycle-seed'
            $after = Read-Receipt 'lifecycle-uninstall'
            if (($before.lifecycle | ConvertTo-Json) -ne ($after.lifecycle | ConvertTo-Json)) { throw 'Uninstall changed a user/project receipt.' }
        }
    }
    Invoke-GuestCheck 'lifecycle-explicit-scoped-deletion' {
        & $releasePortable -I -B $releaseProof --report (Join-Path $releaseVerify 'lifecycle-delete.json') --lifecycle delete --project $releaseProject
    }
    Invoke-GuestCheck 'd2-install-for-uninstall-ownership' {
        Invoke-Setup $releaseSetup (Join-Path $releaseVerify 'd2-ownership-install-inno.log')
    }
    if ($releaseCodes['d2-install-for-uninstall-ownership'] -eq 0) {
        Move-Item -LiteralPath (Join-Path $releaseWork 'synthetic-user-owned.txt') -Destination $releaseInstall
        Invoke-GuestCheck 'd2-uninstall-preserves-unknown-file' {
            $keep = (Get-FileHash -LiteralPath $releaseUnknown).Hash
            $releaseUninstaller = @(Get-ChildItem -LiteralPath $releaseInstall -Filter 'unins???.exe' -File)
            if ($releaseUninstaller.Count -ne 1) { throw 'Expected one Inno uninstaller.' }
            $releaseProc = Start-Process -FilePath $releaseUninstaller[0].FullName -ArgumentList @(
                '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART'
            ) -WindowStyle Hidden -PassThru
            if (!$releaseProc.WaitForExit(300000)) { throw 'Uninstall timed out.' }
            if ($releaseProc.ExitCode -ne 0) { throw 'Uninstall failed.' }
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
    & (Join-Path $env:SystemRoot 'System32\shutdown.exe') /s /t 2
}
