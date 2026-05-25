Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Get-AiShellConfig {
    if ($Global:AiShell) {
        return $Global:AiShell
    }

    $scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
    $configPath = Join-Path $scriptDir "ai-shell.ps1"
    if (Test-Path -LiteralPath $configPath) {
        . $configPath
    }

    if (-not $Global:AiShell) {
        throw "Global ai-shell configuration not loaded."
    }

    return $Global:AiShell
}

function Get-AiderExecutable {
    $cfg = Get-AiShellConfig

    if ($cfg.ContainsKey("AiderExe") -and $cfg.AiderExe) {
        if (Test-Path -LiteralPath $cfg.AiderExe) {
            return $cfg.AiderExe
        }
    }

    $cmd = Get-Command aider -ErrorAction SilentlyContinue
    if ($cmd) {
        return $cmd.Source
    }

    throw "aider executable not found in PATH and no valid AiderExe configured."
}

function Resolve-ExistingPathOrThrow {
    param(
        [Parameter(Mandatory = $true)]
        [string]$PathValue,

        [Parameter(Mandatory = $true)]
        [string]$Label
    )

    if (-not (Test-Path -LiteralPath $PathValue)) {
        throw "Path not found: $PathValue"
    }

    return (Resolve-Path -LiteralPath $PathValue).Path
}

function Resolve-PathRelativeToRepo {
    param(
        [Parameter(Mandatory = $true)]
        [string]$PathValue,

        [Parameter(Mandatory = $true)]
        [hashtable]$Config
    )

    if ([string]::IsNullOrWhiteSpace($PathValue)) {
        return $null
    }

    if ([System.IO.Path]::IsPathRooted($PathValue)) {
        return $PathValue
    }

    if ($Config.ContainsKey("RepoRoot") -and -not [string]::IsNullOrWhiteSpace($Config.RepoRoot)) {
        return (Join-Path $Config.RepoRoot $PathValue)
    }

    return $PathValue
}

function Resolve-OptionalExistingPaths {
    param(
        [string[]]$Paths,
        [string]$Label = "Path"
    )

    $resolved = New-Object System.Collections.Generic.List[string]

    if (-not $Paths) {
        return @()
    }

    foreach ($p in $Paths) {
        if ([string]::IsNullOrWhiteSpace($p)) {
            continue
        }
        $resolved.Add((Resolve-ExistingPathOrThrow -PathValue $p -Label $Label))
    }

    return $resolved.ToArray()
}

function Resolve-ConfiguredReadFiles {
    param(
        [hashtable]$Config,
        [object]$Paths,
        [switch]$IgnoreMissing
    )

    $resolved = New-Object System.Collections.Generic.List[string]

    if (-not $Paths) {
        return @()
    }

    foreach ($p in @($Paths)) {
        if ([string]::IsNullOrWhiteSpace([string]$p)) {
            continue
        }

        $candidate = Resolve-PathRelativeToRepo -PathValue ([string]$p) -Config $Config
        if (Test-Path -LiteralPath $candidate -PathType Leaf) {
            $resolved.Add((Resolve-Path -LiteralPath $candidate).Path)
        }
        elseif (-not $IgnoreMissing.IsPresent) {
            throw "Configured read file not found: $candidate"
        }
    }

    return $resolved.ToArray()
}

function Get-ProfilePromptPath {
    param(
        [string]$Profile
    )

    if ([string]::IsNullOrWhiteSpace($Profile)) {
        return $null
    }

    $cfg = Get-AiShellConfig
    if (-not $cfg.ContainsKey("PromptRoot") -or [string]::IsNullOrWhiteSpace($cfg.PromptRoot)) {
        return $null
    }

    $candidate = Join-Path $cfg.PromptRoot ("profiles\{0}.md" -f $Profile)
    if (Test-Path -LiteralPath $candidate) {
        return (Resolve-Path -LiteralPath $candidate).Path
    }

    throw "Prompt profile not found: $candidate"
}

function Add-UniquePath {
    param(
        [Parameter(Mandatory = $true)]
        [System.Collections.Generic.List[string]]$List,

        [string]$PathValue
    )

    if ([string]::IsNullOrWhiteSpace($PathValue)) {
        return
    }

    if (-not $List.Contains($PathValue)) {
        $List.Add($PathValue)
    }
}

function Write-AiShellWarning {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Message
    )

    Write-Warning $Message
}

function Invoke-AiderProcess {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Executable,

        [Parameter(Mandatory = $true)]
        [string[]]$Arguments,

        [string]$WorkingDirectory
    )

    if (-not [string]::IsNullOrWhiteSpace($WorkingDirectory)) {
        Push-Location $WorkingDirectory
    }

    try {
        & $Executable @Arguments
        $exitCode = $LASTEXITCODE
        if ($exitCode -ne 0) {
            throw "aider exited with code $exitCode"
        }
    }
    finally {
        if (-not [string]::IsNullOrWhiteSpace($WorkingDirectory)) {
            Pop-Location
        }
    }
}

function Invoke-AiBackend {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory = $true)]
        [ValidateSet("ask", "code", "architect")]
        [string]$Mode,

        [Parameter(Mandatory = $true)]
        [string]$Prompt,

        [string[]]$Files,

        [string[]]$ReadFiles,

        [string]$Profile,

        [switch]$AutoAcceptArchitect,

        [switch]$Interactive
    )

    $cfg = Get-AiShellConfig

    if (-not $cfg.ContainsKey("Backend") -or [string]::IsNullOrWhiteSpace($cfg.Backend)) {
        throw "AiShell.Backend is not configured."
    }

    $backend = [string]$cfg.Backend

    switch ($backend.ToLowerInvariant()) {
        "aider" {
            $aiderExe = Get-AiderExecutable

            $resolvedFiles = Resolve-OptionalExistingPaths -Paths $Files -Label "Editable file"
            $resolvedUserReadFiles = Resolve-OptionalExistingPaths -Paths $ReadFiles -Label "Read-only file"

            $allReadFiles = New-Object System.Collections.Generic.List[string]

            if ($cfg.ContainsKey("CoreReadFiles")) {
                foreach ($rf in (Resolve-ConfiguredReadFiles -Config $cfg -Paths $cfg.CoreReadFiles -IgnoreMissing)) {
                    Add-UniquePath -List $allReadFiles -PathValue $rf
                }
            }

            foreach ($rf in $resolvedUserReadFiles) {
                Add-UniquePath -List $allReadFiles -PathValue $rf
            }

            $profilePrompt = Get-ProfilePromptPath -Profile $Profile
            if ($profilePrompt) {
                Add-UniquePath -List $allReadFiles -PathValue $profilePrompt
            }

            $aiderArgs = New-Object System.Collections.Generic.List[string]

            if ($cfg.ContainsKey("AiderConfig") -and -not [string]::IsNullOrWhiteSpace($cfg.AiderConfig)) {
                if (Test-Path -LiteralPath $cfg.AiderConfig) {
                    $aiderArgs.Add("--config")
                    $aiderArgs.Add((Resolve-Path -LiteralPath $cfg.AiderConfig).Path)
                }
            }

            foreach ($rf in $allReadFiles.ToArray()) {
                $aiderArgs.Add("--read")
                $aiderArgs.Add($rf)
            }

            foreach ($f in $resolvedFiles) {
                $aiderArgs.Add("--file")
                $aiderArgs.Add($f)
            }

            switch ($Mode) {
                "ask" {
                    $aiderArgs.Add("--chat-mode")
                    $aiderArgs.Add("ask")
                }
                "code" {
                    $aiderArgs.Add("--chat-mode")
                    $aiderArgs.Add("code")
                }
                "architect" {
                    $aiderArgs.Add("--chat-mode")
                    $aiderArgs.Add("architect")
                    if ($AutoAcceptArchitect.IsPresent) {
                        $aiderArgs.Add("--auto-accept-architect")
                    }
                }
            }

            if (-not $Interactive.IsPresent) {
                $aiderArgs.Add("--message")
                $aiderArgs.Add($Prompt)
            }

            $workingDir = $null
            if ($cfg.ContainsKey("RepoRoot") -and -not [string]::IsNullOrWhiteSpace($cfg.RepoRoot)) {
                if (Test-Path -LiteralPath $cfg.RepoRoot) {
                    $workingDir = (Resolve-Path -LiteralPath $cfg.RepoRoot).Path
                }
            }

            Invoke-AiderProcess `
                -Executable $aiderExe `
                -Arguments $aiderArgs.ToArray() `
                -WorkingDirectory $workingDir

            return
        }

        "mock" {
            Write-Host "[mock backend][$Mode] $Prompt"
            if ($Files -and $Files.Count -gt 0) {
                Write-Host "Files:"
                foreach ($f in $Files) {
                    Write-Host "  - $f"
                }
            }
            return
        }

        default {
            throw "Unsupported backend: $backend"
        }
    }
}
