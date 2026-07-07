# En la carpeta de interés
# .\treefolders.ps1 
# Con Profundidad
# .\treefolders.ps1 -ProfundidadMax 5
# Incluyendo ocultos
# .\treefolders.ps1 -IncluirOcultos
# Solo carpetas
# .\treefolders.ps1 -SoloDirectorios
# Excluir nombres concretos
# .\treefolders.ps1 -ExcluirNombres @("__pycache__", ".git", ".pytest_cache", "_minted", ".ruff_cache", ".ipynb_checkpoints", ".virtual_documents", "generated_outputs")
#
# Caso práctico
# .\treefolders.ps1 -ExcluirNombres @("__pycache__", ".git", ".venv", ".github", ".aider", ".vscode", "artifacts", "cybsim", "DocSources", "generated_outputs", "notes", "PyxCybSim.egg-info", ".pytest_cache", ".aider.tags.cache.v4", ".ipynb_checkpoints", ".pytest_cache/", ".ruff_cache", ".virtual_documents")

param(
    [string]$Ruta = ".",
    [string]$Salida = "arbol.txt",
    [int]$ProfundidadMax = 3,
    [switch]$IncluirOcultos,
    [switch]$SoloDirectorios,
    [string[]]$ExcluirNombres = @(
        "__pycache__",
        ".git",
        ".pytest_cache",
        ".ruff_cache",
        ".ipynb_checkpoints",
        ".virtual_documents"
    )
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Test-ExcludedItem {
    param(
        [Parameter(Mandatory = $true)]
        [System.IO.FileSystemInfo]$Item,

        [string[]]$ExcludedNames
    )

    return $ExcludedNames -contains $Item.Name
}

function Get-SortedChildren {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path,

        [bool]$IncludeHidden,
        [bool]$DirectoriesOnly,
        [string[]]$ExcludedNames
    )

    $items = Get-ChildItem -LiteralPath $Path -Force:$IncludeHidden -ErrorAction SilentlyContinue

    $items = $items | Where-Object {
        -not (Test-ExcludedItem -Item $_ -ExcludedNames $ExcludedNames)
    }

    if (-not $IncludeHidden) {
        $items = $items | Where-Object {
            -not $_.Attributes.ToString().Contains("Hidden")
        }
    }

    if ($DirectoriesOnly) {
        $items = $items | Where-Object { $_.PSIsContainer }
    }

    return $items | Sort-Object @{
        Expression = { -not $_.PSIsContainer }   # carpetas primero
    }, @{
        Expression = { $_.Name.ToLowerInvariant() }
    }
}

function Add-TreeLines {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path,

        [Parameter(Mandatory = $true)]
        [System.Collections.Generic.List[string]]$Lines,

        [int]$CurrentDepth = 0,
        [string]$Indent = "",
        [int]$MaxDepth = 3,
        [bool]$IncludeHidden = $false,
        [bool]$DirectoriesOnly = $false,
        [string[]]$ExcludedNames = @()
    )

    if ($CurrentDepth -gt $MaxDepth) {
        return
    }

    $items = Get-SortedChildren `
        -Path $Path `
        -IncludeHidden:$IncludeHidden `
        -DirectoriesOnly:$DirectoriesOnly `
        -ExcludedNames $ExcludedNames

    $count = @($items).Count
    if ($count -eq 0) {
        return
    }

    for ($i = 0; $i -lt $count; $i++) {
        $item = $items[$i]
        $isLast = ($i -eq ($count - 1))

        $branch = if ($isLast) { "└── " } else { "├── " }
        $childIndent = if ($isLast) { "    " } else { "│   " }

        $displayName = $item.Name
        if ($item.PSIsContainer) {
            $displayName = "$displayName/"
        }

        $Lines.Add("$Indent$branch$displayName")

        if ($item.PSIsContainer -and $CurrentDepth -lt $MaxDepth) {
            Add-TreeLines `
                -Path $item.FullName `
                -Lines $Lines `
                -CurrentDepth ($CurrentDepth + 1) `
                -Indent ($Indent + $childIndent) `
                -MaxDepth $MaxDepth `
                -IncludeHidden:$IncludeHidden `
                -DirectoriesOnly:$DirectoriesOnly `
                -ExcludedNames $ExcludedNames
        }
    }
}

# Resolver ruta base
$resolvedRoot = Resolve-Path -LiteralPath $Ruta
$rootPath = $resolvedRoot.Path

# Preparar líneas
$lines = [System.Collections.Generic.List[string]]::new()
$lines.Add("Árbol de: $rootPath")
$lines.Add("Profundidad máxima: $ProfundidadMax")
$lines.Add("Generado: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')")
$lines.Add(("=" * 70))

# Añadir árbol desde raíz
Add-TreeLines `
    -Path $rootPath `
    -Lines $lines `
    -CurrentDepth 0 `
    -Indent "" `
    -MaxDepth $ProfundidadMax `
    -IncludeHidden:$IncluirOcultos.IsPresent `
    -DirectoriesOnly:$SoloDirectorios.IsPresent `
    -ExcludedNames $ExcluirNombres

# Escritura robusta en UTF-8 con BOM
$utf8Bom = New-Object System.Text.UTF8Encoding($true)
[System.IO.File]::WriteAllLines((Resolve-Path -LiteralPath "." | Join-Path -ChildPath $Salida), $lines, $utf8Bom)

Write-Host "Árbol guardado en: $(Resolve-Path -LiteralPath $Salida)" -ForegroundColor Green