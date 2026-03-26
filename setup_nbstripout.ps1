# ========================================================
# Configuración nbdime + nbstripout para el proyecto
# (configuración LOCAL al repositorio)
# ========================================================

# Activar entorno conda (funciona mejor en PowerShell)
conda activate om_env

if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: No se pudo activar el entorno 'om_env'." -ForegroundColor Red
    Write-Host "Ejecuta este script desde Anaconda PowerShell Prompt o asegúrate de que conda init powershell esté configurado." -ForegroundColor Yellow
    pause
    exit 1
}

Write-Host "1. Configurando nbdime como diff y merge tool..." -ForegroundColor Green
nbdime config-git --enable

Write-Host "2. Registrando driver oficial de nbdime (mejor para TortoiseGit)..." -ForegroundColor Green
git config diff.jupyternotebook.command "git-nbdiffdriver diff"
git config diff.jupyternotebook.textconv "git-nbdiffdriver diff"
git config merge.jupyternotebook.driver "git-nbdiffdriver merge %O %A %B %L"

Write-Host "3. Configurando filtro nbstripout..." -ForegroundColor Green
git config filter.nbstripout.clean "nbstripout --keep-id --keep-count"
git config filter.nbstripout.smudge "cat"
git config filter.nbstripout.extrakeys "metadata.kernelspec metadata.language_info.version metadata.vscode cell.metadata.tags"

Write-Host "4. Actualizando .gitattributes..." -ForegroundColor Green
@"
# Jupyter Notebooks - Configuración para el proyecto
*.ipynb filter=nbstripout
*.ipynb diff=jupyternotebook
*.ipynb merge=jupyternotebook

# Ignorar checkpoints de Jupyter
.ipynb_checkpoints/
**/.ipynb_checkpoints/
"@ | Out-File -FilePath .gitattributes -Encoding utf8

Write-Host "5. Renormalizando notebooks existentes..." -ForegroundColor Green
git add --renormalize -- *.ipynb

Write-Host ""
Write-Host "========================================================" -ForegroundColor Green
Write-Host "Configuración completada correctamente." -ForegroundColor Green
Write-Host ""
Write-Host "Instrucciones para el equipo:" -ForegroundColor Yellow
Write-Host " - Ejecutar este script (.ps1) UNA SOLA VEZ después de clonar el repositorio."
Write-Host " - Los commits y diffs de .ipynb ahora serán mucho más rápidos y limpios."
Write-Host " - TortoiseGit debería mostrar diffs sin errores 'command not found'."
Write-Host ""
Write-Host "¡Listo!" -ForegroundColor Green
Write-Host "========================================================"

pause