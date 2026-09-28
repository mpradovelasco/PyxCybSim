# Read-only integration audit; run through run_monitored.py after PDF rendering.
param(
    [Parameter(Mandatory=$true)][string]$BookRoot,
    [Parameter(Mandatory=$true)][string]$EvidenceRoot,
    [string]$Manifest = 'dist/pre-metrics/artifacts/portable-manifest.json'
)
$ErrorActionPreference = 'Stop'
$payload = Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
foreach ($entry in $payload.saved_source_sha256.PSObject.Properties) {
    if ((Get-FileHash -LiteralPath $entry.Name).Hash.ToLower() -ne $entry.Value) {
        throw "Payload source changed: $($entry.Name)"
    }
}
Write-Output 'PAYLOAD_SOURCE_FINGERPRINTS=PASS'
$protected = @(git diff --name-only -- core models experiments pyproject.toml packaging/pyxcybsim_workbench.iss)
if ($LASTEXITCODE -or $protected.Count) { throw "Protected source diff: $protected" }
git diff --check
if ($LASTEXITCODE) { throw 'Software diff hygiene failed' }
git -C $BookRoot diff --check
if ($LASTEXITCODE) { throw 'Book diff hygiene failed' }
$images = @(git -C $BookRoot diff --name-only -- '*.png' '*.jpg')
if ($LASTEXITCODE -or $images.Count) { throw "Screenshot diff: $images" }
$staleHelp = @(rg -n '\bD[12]\b' gui/pyxcybsim_workbench/resources/help)
if ($LASTEXITCODE -gt 1 -or $staleHelp.Count) { throw 'Stale help labels or search error' }
$staleBook = @(rg -n '\b(?:D[12]|P[0-9]+[A-Za-z-]*|Phase [0-9]+|phase [0-9]+)\b' "$BookRoot/pyxcybsim/chapters" --glob '*.tex')
if ($LASTEXITCODE -gt 1 -or $staleBook.Count) { throw 'Stale reader labels or search error' }
$acc = @(rg -n 'acc\.py' "$BookRoot/pyxcybsim/chapters/08_pk_metrics.tex")
if ($LASTEXITCODE -gt 1 -or $acc.Count) { throw 'Stale acc.py in metrics chapter' }
$dev = Get-Content "$EvidenceRoot/book-development-final/inventory.json" -Raw | ConvertFrom-Json
$release = Get-Content "$EvidenceRoot/book-release/inventory.json" -Raw | ConvertFrom-Json
if ($dev.page_count -ne 450 -or $release.page_count -ne 450 -or $release.rotated.Count -or $release.possible_blank.Count) {
    throw 'PDF inventory mismatch'
}
if (@($release.pages | Where-Object { $_.box[2] -ne 432 -or $_.box[3] -ne 648 }).Count) {
    throw 'Nonportrait page box'
}
$thumbs = @(Get-ChildItem "$EvidenceRoot/book-development-final/thumb-*.png")
foreach ($page in $thumbs) {
    $other = Join-Path "$EvidenceRoot/book-release" $page.Name
    if ((Get-FileHash -LiteralPath $page.FullName).Hash -ne (Get-FileHash -LiteralPath $other).Hash) {
        throw "Render mismatch: $($page.Name)"
    }
}
if ($thumbs.Count -ne 450) { throw 'Incomplete rendering' }
$log = Get-Content "$EvidenceRoot/book-release/pyxcybsim-book.log" -Raw
if ($log -match 'Overfull|There were undefined references|There were undefined citations') {
    throw 'Unresolved book diagnostics'
}
Write-Output 'SCIENTIFIC_SOURCES_INSTALLER_RECIPE_IMAGES_UNCHANGED=PASS'
Write-Output 'HELP_BOOK_TERMINOLOGY_AND_ACC_CORRECTION=PASS'
Write-Output 'PDF_450_PORTRAIT_PAGES_NO_ROTATION_NO_EMPTY_PAGES=PASS'
Write-Output 'DEVELOPMENT_RELEASE_450_RENDERED_PAGES_IDENTICAL=PASS'
Write-Output 'FINAL_STATIC=PASS'
exit 0
