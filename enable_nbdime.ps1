<#
enable_nbdime.ps1
Ejecutar desde la raíz del repositorio:
    powershell -ExecutionPolicy Bypass -File .\enable_nbdime.ps1
#>
Write-Host "Activando nbdime..." -ForegroundColor Cyan

# 1) Configuración git
git config --local diff.jupyternotebook.command "git-nbdiffdriver diff"
git config --local merge.jupyternotebook.driver "git-nbdiffdriver merge %O %A %B %L"

# 2) Añadir a .gitattributes (sin duplicar)
$attrFile = ".gitattributes"

if (-not (Test-Path $attrFile)) {
    New-Item $attrFile -ItemType File | Out-Null
}

$content = Get-Content $attrFile

if ($content -notcontains "*.ipynb diff=jupyternotebook") {
    Add-Content $attrFile "*.ipynb diff=jupyternotebook"
}

if ($content -notcontains "*.ipynb merge=jupyternotebook") {
    Add-Content $attrFile "*.ipynb merge=jupyternotebook"
}

git add .gitattributes

Write-Host "nbdime ACTIVADO (diff + merge)" -ForegroundColor Green