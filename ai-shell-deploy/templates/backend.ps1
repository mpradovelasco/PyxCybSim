function Invoke-AiBackend {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Mode,

        [Parameter(Mandatory = $true)]
        [string]$Prompt
    )

    if (-not $Global:AiShell) {
        throw "AiShell configuration not loaded."
    }

    switch ($Global:AiShell.Backend) {
        "mock" {
            switch ($Mode) {
                "ask" {
                    Write-Host ""
                    Write-Host "ai-shell is installed correctly." -ForegroundColor Green
                    Write-Host "Backend status: mock backend active." -ForegroundColor Yellow
                    Write-Host "Prompt received:" -ForegroundColor Cyan
                    Write-Host $Prompt
                    Write-Host ""
                    Write-Host "To use a real backend, set `\$Global:AiShell.Backend = 'aider' in user.local.ps1 and configure AIDER_MODEL plus the provider API key."
                    break
                }
                default {
                    throw "Unsupported mode for mock backend: $Mode"
                }
            }
        }

        "aider" {
            $cmd = Get-Command aider -ErrorAction SilentlyContinue
            if (-not $cmd) {
                throw "Aider backend selected, but aider is not installed or not available in PATH."
            }

            $args = @()

            if (-not [string]::IsNullOrWhiteSpace($env:AIDER_MODEL)) {
                $args += @("--model", $env:AIDER_MODEL)
            }

            $currentDir = (Get-Location).Path
            $targetDir = $currentDir

            $insideGitRepo = $false
            try {
                git rev-parse --show-toplevel *> $null
                if ($LASTEXITCODE -eq 0) {
                    $insideGitRepo = $true
                }
            } catch {
                $insideGitRepo = $false
            }

            if (-not $insideGitRepo) {
                if ($Global:AiShell.ContainsKey("RepoRoot") -and
                    -not [string]::IsNullOrWhiteSpace($Global:AiShell.RepoRoot) -and
                    (Test-Path -LiteralPath $Global:AiShell.RepoRoot)) {
                    $targetDir = $Global:AiShell.RepoRoot
                }
            }

            Push-Location $targetDir
            try {
                switch ($Mode) {
                    "ask" {
                        & aider @args --message "/ask $Prompt"
                        break
                    }
                    default {
                        throw "Unsupported mode for aider backend: $Mode"
                    }
                }
            }
            finally {
                Pop-Location
            }
        }

        default {
            throw "Unknown backend: $($Global:AiShell.Backend)"
        }
    }
}