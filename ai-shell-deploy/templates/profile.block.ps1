# >>> ai-shell start >>>
$AiShellRoot = "__AI_SHELL_ROOT__"
$AiShellCfg  = Join-Path $AiShellRoot "config"
$AiShellBin  = Join-Path $AiShellRoot "bin"

function Invoke-AiShellScript {
    param(
        [Parameter(Mandatory = $true)][string]$ScriptName,
        [Parameter(ValueFromRemainingArguments = $true)][object[]]$Arguments
    )

    $scriptPath = Join-Path $AiShellBin $ScriptName

    if (-not (Test-Path -LiteralPath $scriptPath)) {
        Write-Warning ("ai-shell script not found: {0}" -f $scriptPath)
        return
    }

    try {
        & $scriptPath @Arguments
    }
    catch {
        Write-Warning ("Failed to run {0}: {1}" -f $ScriptName, $_.Exception.Message)
    }
}

foreach ($cfg in @("ai-shell.ps1", "backend.ps1", "user.local.ps1")) {
    $cfgPath = Join-Path $AiShellCfg $cfg
    if (Test-Path -LiteralPath $cfgPath) {
        try {
            . $cfgPath
        }
        catch {
            Write-Warning ("Failed to load config script {0}: {1}" -f $cfg, $_.Exception.Message)
        }
    }
}

function ask {
    param(
        [Parameter(ValueFromRemainingArguments = $true)]
        [string[]]$Query
    )
    Invoke-AiShellScript "ask.ps1" @Query
}

function explain {
    param(
        [Parameter(ValueFromRemainingArguments = $true)]
        [string[]]$Text
    )
    Invoke-AiShellScript "explain.ps1" @Text
}

function ai-status {
    Invoke-AiShellScript "ai-status.ps1"
}

function ask-file {
    param(
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(ValueFromRemainingArguments = $true)]
        [string[]]$Question
    )
    Invoke-AiShellScript "ask-file.ps1" $Path @Question
}

function ask-last {
    Invoke-AiShellScript "ask-last.ps1"
}

function ask-cmd {
    param(
        [Parameter(ValueFromRemainingArguments = $true)]
        [string[]]$Request
    )
    Invoke-AiShellScript "ask-cmd.ps1" @Request
}
# <<< ai-shell end <<<