@echo off
echo Configurando nbstripout para este repositorio...

REM Instalar nbstripout como filtro Git y registrar reglas en .gitattributes
nbstripout --install --attributes .gitattributes

REM Limpiar metadatos ruidosos adicionales
git config filter.nbstripout.extrakeys "metadata.kernelspec metadata.language_info.version metadata.vscode"

echo Configuracion completada.