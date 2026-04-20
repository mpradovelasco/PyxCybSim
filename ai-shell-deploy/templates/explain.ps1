param(
    [Parameter(ValueFromPipeline = $true, ValueFromRemainingArguments = $true)]
    [string[]]$Text
)

begin {
    $chunks = @()
}

process {
    if ($null -ne $Text) {
        $chunks += ($Text -join " ")
    }
}

end {
    $ErrorActionPreference = "Stop"

    if (-not $Global:AiShell) {
        Write-Error "AiShell configuration is not loaded."
        exit 1
    }

    $payload = ($chunks -join "`n").Trim()
    if ([string]::IsNullOrWhiteSpace($payload)) {
        Write-Error "Usage: explain <text>  OR  pipe text into explain"
        exit 1
    }

    $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $logDir = $Global:AiShell.LogDir
    $logFile = Join-Path $logDir ("explain-" + (Get-Date -Format "yyyyMMdd") + ".log")

    if (-not (Test-Path -LiteralPath $logDir)) {
        New-Item -ItemType Directory -Force -Path $logDir | Out-Null
    }

    "[{0}] {1}" -f $ts, $payload.Substring(0, [Math]::Min($payload.Length, 500)) | Add-Content -Path $logFile

    $prompt = @"
Explain the following terminal output, traceback, warning, or error in a concise technical way.
Identify:
1. probable root cause
2. most relevant next checks
3. suggested fix or mitigation

Text:
$payload
"@

    Invoke-AiBackend -Mode "ask" -Prompt $prompt
}

