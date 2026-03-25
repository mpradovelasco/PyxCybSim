@echo off
echo ========================================================
echo  Configurando nbdime + nbstripout para el proyecto
echo  (configuración LOCAL al repositorio - recomendada)
echo ========================================================
echo.

echo 1. Configurando nbdime como diff y merge tool (local)...
nbdime config-git --enable

echo 2. Configurando filtro nbstripout con limpieza extra de metadatos...
git config filter.nbstripout.clean "nbstripout --keep-id --keep-count"
git config filter.nbstripout.smudge "cat"
git config filter.nbstripout.extrakeys "metadata.kernelspec metadata.language_info.version metadata.vscode cell.metadata.tags"

echo 3. Creando/actualizando .gitattributes...
(
echo # Jupyter Notebooks - Configuración recomendada para el proyecto
echo *.ipynb filter=nbstripout
echo *.ipynb diff=nbdime
echo *.ipynb merge=nbdime
echo.
echo # Ignorar checkpoints y temporales de Jupyter
echo .ipynb_checkpoints/ 
echo **/.ipynb_checkpoints/
) > .gitattributes

echo.
echo 4. Renormalizando notebooks existentes (esto puede tardar unos segundos)...
git add --renormalize .

echo.
echo ========================================================
echo  Configuración completada correctamente.
echo.
echo  Ahora puedes hacer:
echo    git status
echo    git diff nombre_del_notebook.ipynb
echo.
echo  Los commits y diffs deberían ser mucho más rápidos.
echo ========================================================
pause