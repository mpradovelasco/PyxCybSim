<#
disable_nbdime.ps1

Desactiva la configuración local de nbdime para este repositorio.

Ejecutar desde la raíz del repositorio:
    powershell -ExecutionPolicy Bypass -File .\disable_nbdime.ps1

Importante:
- No modifica .gitattributes.
- No elimina las reglas versionadas del repositorio.
- No afecta a nbstripout.
#>

Write-Host "Desactivando nbdime..." -ForegroundColor Yellow

function Unset-GitConfigIfPresent {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Key
    )

    $value = git config --local --get $Key 2>$null

    if ($LASTEXITCODE -eq 0 -and $null -ne $value -and $value.Trim() -ne "") {
        git config --local --unset-all $Key 2>$null
        Write-Host "Eliminado: $Key" -ForegroundColor DarkGray
    } else {
        Write-Host "No configurado: $Key" -ForegroundColor DarkGray
    }
}

# Diff driver
Unset-GitConfigIfPresent "diff.jupyternotebook.command"
Unset-GitConfigIfPresent "diff.jupyternotebook.textconv"

# Merge driver
Unset-GitConfigIfPresent "merge.jupyternotebook.name"
Unset-GitConfigIfPresent "merge.jupyternotebook.driver"

Write-Host ""
Write-Host "nbdime DESACTIVADO en .git/config local." -ForegroundColor Green
Write-Host ".gitattributes no se ha modificado." -ForegroundColor Green

