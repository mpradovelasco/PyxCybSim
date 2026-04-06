# En la carpeta de interés
# .\treefolders.ps1 
param(
    [string]$Ruta = ".",
    [string]$Salida = "arbol.txt",
    [int]$ProfundidadMax = 3
)

function Get-Tree {
    param(
        [string]$Path,
        [int]$CurrentDepth = 0,
        [string]$Indent = ""
    )
    
    if ($CurrentDepth -gt $ProfundidadMax) { return }
    
    $items = Get-ChildItem $Path -ErrorAction SilentlyContinue | 
             Sort-Object { $_.PSIsContainer }, Name
    
    $count = $items.Count
    $i = 0
    
    foreach ($item in $items) {
        $i++
        $isLast = ($i -eq $count)
        $branch = if ($isLast) { "└── " } else { "├── " }
        $childIndent = if ($isLast) { "    " } else { "│   " }
        
        # Escribir línea
        "$Indent$branch$($item.Name)" | Out-File $Salida -Append
        
        # Recursión para carpetas
        if ($item.PSIsContainer) {
            Get-Tree -Path $item.FullName -CurrentDepth ($CurrentDepth + 1) `
                     -Indent ($Indent + $childIndent)
        }
    }
}

# Iniciar archivo
"Árbol de: $(Resolve-Path $Ruta)" | Set-Content $Salida
"Profundidad máxima: $ProfundidadMax" | Out-File $Salida -Append
"Generado: $(Get-Date)" | Out-File $Salida -Append
"=" * 50 | Out-File $Salida -Append

# Listar contenido de raíz
Get-ChildItem $Ruta | Sort-Object { $_.PSIsContainer }, Name | ForEach-Object {
    if ($_.PSIsContainer) {
        "📁 $($_.Name)" | Out-File $Salida -Append
        Get-Tree -Path $_.FullName -CurrentDepth 1 -Indent "    "
    } else {
        "  $($_.Name)" | Out-File $Salida -Append
    }
}

Write-Host "Árbol guardado en: $(Resolve-Path $Salida)" -ForegroundColor Green