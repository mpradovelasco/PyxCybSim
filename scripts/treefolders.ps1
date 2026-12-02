<#
.SYNOPSIS
Genera un inventario de archivos y directorios.

.DESCRIPTION
Las rutas relativas se resuelven desde el directorio de trabajo. Los junctions
y enlaces de directorio bajo la raíz del inventario se listan sin recorrerlos.
Indica una ruta de origen que no pase por un enlace de directorio.

.PARAMETER Ruta
Directorio de origen. Por defecto se usa el directorio de trabajo.

.PARAMETER Salida
Ruta obligatoria del archivo de salida. Se aceptan rutas relativas y absolutas.
Los directorios de destino que falten se crean antes de escribir.

.PARAMETER ProfundidadMax
Profundidad máxima de exploración. Con 0 se listan solo las entradas inmediatas.

.PARAMETER IncluirOcultos
Incluye las entradas ocultas, sujetas al filtro de exclusiones.

.PARAMETER SoloDirectorios
Incluye solo las entradas de directorio.

.PARAMETER ExcluirNombres
Lista de nombres de archivo o directorio que reemplaza las exclusiones predeterminadas.

.EXAMPLE
.\scripts\treefolders.ps1 -Salida 'artifacts/txt/arbol.txt'

Desde la raíz del repositorio, escribe el inventario en una ruta ignorada por Git.

.EXAMPLE
.\treefolders.ps1 -Ruta '..' -Salida '../artifacts/txt/arbol.txt' -ProfundidadMax 2 -SoloDirectorios

Desde scripts/, inventaría solo directorios del repositorio.
#>

param(
    [string]$Ruta = ".",
    [string]$Salida,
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

if ([string]::IsNullOrWhiteSpace($Salida)) {
    throw "Uso: treefolders.ps1 -Salida <archivo> [-Ruta <directorio>]."
}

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

    $items = @(
        Get-SortedChildren `
            -Path $Path `
            -IncludeHidden:$IncludeHidden `
            -DirectoriesOnly:$DirectoriesOnly `
            -ExcludedNames $ExcludedNames
    )
    $count = $items.Count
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

        if ($item.PSIsContainer -and $CurrentDepth -lt $MaxDepth -and
            -not ($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint)) {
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

# Resolver rutas del sistema de archivos desde el directorio de trabajo de PowerShell.
$root = Get-Item -LiteralPath $Ruta -Force
if ($root -isnot [System.IO.DirectoryInfo]) {
    throw "La ruta de origen debe ser un directorio: $Ruta"
}
for ($directory = $root; $null -ne $directory; $directory = $directory.Parent) {
    if ($directory.Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
        throw "La ruta de origen pasa por un enlace de directorio: $($directory.FullName)"
    }
}
$rootPath = $root.FullName

$outputProvider = $null
$outputDrive = $null
$outputPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath(
    $Salida, [ref]$outputProvider, [ref]$outputDrive
)
if ($outputProvider.Name -ne 'FileSystem' -or -not [System.IO.Path]::GetFileName($outputPath)) {
    throw "La salida debe ser la ruta de un archivo: $Salida"
}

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

# Escritura en UTF-8 con BOM.
[void][System.IO.Directory]::CreateDirectory([System.IO.Path]::GetDirectoryName($outputPath))
$utf8Bom = [System.Text.UTF8Encoding]::new($true)
[System.IO.File]::WriteAllLines($outputPath, $lines, $utf8Bom)

Write-Host "Árbol guardado en: $outputPath" -ForegroundColor Green
