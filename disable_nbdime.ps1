<#
disable_nbdime.ps1
Ejecutar desde la raíz del repositorio:
    powershell -ExecutionPolicy Bypass -File .\disable_nbdime.ps1
#>
Write-Host "Desactivando nbdime..." -ForegroundColor Yellow

# 1) Limpiar config git
git config --local --unset diff.jupyternotebook.command 2>$null
git config --local --unset merge.jupyternotebook.driver 2>$null

# 2) Limpiar .gitattributes
$attrFile = ".gitattributes"

if (Test-Path $attrFile) {
    $content = Get-Content $attrFile | Where-Object {
        $_ -notmatch "diff=jupyternotebook" -and
        $_ -notmatch "merge=jupyternotebook"
    }

    Set-Content $attrFile $content
    git add .gitattributes
}

Write-Host "nbdime DESACTIVADO (modo rápido)" -ForegroundColor Green