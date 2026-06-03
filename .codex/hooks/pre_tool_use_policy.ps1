$ErrorActionPreference = "Stop"

$inputText = [Console]::In.ReadToEnd()

# Best-effort: Codex hook input is JSON, but keep this tolerant.
$cmd = $inputText

try {
    $json = $inputText | ConvertFrom-Json
    $cmd = ($json | ConvertTo-Json -Depth 20)
} catch {
    # keep raw input
}

$blockedPatterns = @(
    "apply_patch.*\.ipynb",
    "\bsh\b",
    "\bbash\b",
    "<<\s*EOF",
    "%%bash",
    "%%sh",
    "%%script\s+bash",
    "%%script\s+sh",
    "shell\s*=\s*True"
)

foreach ($pattern in $blockedPatterns) {
    if ($cmd -match $pattern) {
        Write-Output "Blocked by PyxCybSim hook: command appears incompatible with Windows/notebook policy. Pattern: $pattern"
        exit 2
    }
}

exit 0