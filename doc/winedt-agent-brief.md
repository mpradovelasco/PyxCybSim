# Briefing para agente IA: WinEdt + MiKTeX (Windows)

Documento operativo para que un agente con acceso a tu shell de Windows compile
y depure proyectos LaTeX usando tu instalación de **WinEdt** y **MiKTeX**.

---

## 1. Localizar la instalación

WinEdt no se anuncia en `PATH`. El agente debe encontrarlo. Rutas típicas:

| Instalación | Ruta por defecto |
|---|---|
| CTeX (clásico) | `C:\CTEX\WinEdt\WinEdt.exe` |
| Standalone 10/11 | `C:\Program Files\WinEdt Team\WinEdt\WinEdt.exe` |
| Standalone 11 64-bit | `C:\Program Files\WinEdt Team\WinEdt 11\WinEdt.exe` |
| Portable | ruta donde esté el `WinEdt.exe` |

Comprobación rápida:
```cmd
where /R "C:\Program Files" WinEdt.exe
where /R "C:\CTEX" WinEdt.exe
```
MiKTeX sí suele estar en `PATH`; sus binarios viven normalmente en
`C:\Users\<usuario>\AppData\Local\Programs\MiKTeX\miktex\bin\x64\` o
`C:\Program Files\MiKTeX\miktex\bin\`. El agente debe verificar
`pdflatex --version`, `biber --version`, `bibtex --version` antes de empezar.

---

## 2. Línea de comandos de `winedt.exe`

WinEdt acepta un conjunto de switches y, además, **una macro entre corchetes
como argumento final**, que se ejecuta tras abrir el documento. Esto es lo que
permite automatizar la compilación.

### Switches principales (mayúsculas y minúsculas)

| Switch | Efecto |
|---|---|
| `-V` | "Virgin mode": arranca sin reabrir documentos ni restaurar sesión. Útil para invocaciones limpias desde un agente. |
| `-C` | Desactiva `RUN_ONE_INSTANCE_ONLY`: permite lanzar varias instancias simultáneas. Esencial si el agente quiere lanzar compilaciones en paralelo o en background. |
| `-c=<file>` | Carga un archivo de configuración `.ini` específico desde `%B\`. |
| `-e=<file>` | Carga un `.ini` desde el directorio Local (`%b`). |
| `-B=<ruta>` | Sobrescribe el directorio base (`%B`, donde está instalado WinEdt). |
| `-I=<ruta>` | Sobrescribe el directorio Local (`%b`). |
| `-P=<ruta>` | Especifica el directorio del proyecto a usar. |
| `-d=<file>` | Especifica un documento a abrir al arranque. |
| `-R=<file>` | Carga un archivo de macros al inicio. |

Ejemplos:
```cmd
"C:\Program Files\WinEdt Team\WinEdt\WinEdt.exe" -V "C:\proyectos\tfg\main.tex"
"C:\Program Files\WinEdt Team\WinEdt\WinEdt.exe" -C -V "C:\proyectos\tfg\main.tex" "[PDFTeXify]"
```

### Macros invocables desde la línea de comandos

Cualquier macro de WinEdt puede lanzarse como último argumento entre comillas
y corchetes. Las más útiles para el agente:

- `[TeXify]` / `[PDFTeXify]` → ciclo de compilación completa (LaTeX + bib/biber
  + LaTeX + ver referencias). Equivale al botón "PDFTeXify" del menú.
- `[LaTeX]` / `[PDFLaTeX]` → una pasada de `pdflatex` sobre el documento actual.
- `[BibTeX]` → ejecuta `bibtex` sobre el `.aux`.
- `[Biber]` → ejecuta `biber` (si el proyecto usa `biblatex` con backend biber).
- `[MakeIndex]` → ejecuta `makeindex` sobre el `.idx`.
- `[TeX]` / `[PDFTeX]` → pasada única de `tex`/`pdftex` (no LaTeX).
- `[ViewPDF]` → abre el PDF con el visor configurado (típicamente SumatraPDF).
- `[Close]` / `[Exit]` → cierra WinEdt al terminar; útil para no dejar GUI
  abiertas tras una compilación desatendida.
- `[SaveAllDoc]` → guarda todos los documentos abiertos antes de compilar.
- `[EraseWorkingFiles]` → borra `.aux`, `.log`, `.out`, `.toc`, etc.
- `[GotoLin(n)]` → salta a la línea `n` (útil para ir directo al error).
- `[Open('%P\%N.tex')]` → abre un proyecto concreto.

> **Importante**: el documento pasado como argumento debe estar abierto en
> WinEdt o haberse abierto en la misma línea para que la macro opere sobre él.
> Con `-V` no se restaura sesión previa, así que el agente debe abrir
> explícitamente el `.tex` que quiera compilar.

---

## 3. Variables de macro importantes

El agente verá estas variables en logs, menús y `.ini`:

| Variable | Significado |
|---|---|
| `%B` | Directorio base de WinEdt (donde está `WinEdt.exe`). |
| `%b` | **Directorio Local** del usuario (configuración persistida). En Windows moderno es `%APPDATA%\WinEdt`, es decir `C:\Users\<usuario>\AppData\Roaming\WinEdt`. Equivale al antiguo `C:\WinEdt` o al que se haya configurado con `-I` o en *Options → Configuration Wizard*. |
| `%P` | Ruta (sin nombre) del documento actual. |
| `%N` | Nombre del documento actual sin extensión. |
| `%O` | Nombre del documento actual con extensión. |
| `%!` | Documento activo (en compilaciones, suele ser el main del proyecto). |
| `%F` | Ruta completa del documento actual. |

---

## 4. El directorio Local (`%b`) y sus archivos clave

WinEdt separa la configuración de solo-lectura (en `%B`) de la del usuario
(en `%b`). **El agente debe mirar y, si hace falta, modificar archivos en
`%b`, no en `%B`.** El directorio Local contiene, entre otros:

- `WinEdt.ini` — registro de configuración general (tema, idioma, parsers).
- `WinEdtEx.ini` — **Extended Configuration**. Es el archivo que abre *Options
  → Configurations → Extended Configuration*. Aquí se redefinen menús,
  atajos, toolbars y se añaden macros nuevas.
- `MainMenu.ini` — definición de los menús principales (entradas con atributo
  `MACRO=`).
- `Toolbar.ini` — definición de las barras de herramientas.
- `DocTabs.ini` — pestañas de documentos (con su esquema de color).
- `Font.ini` — tamaño/tipo de fuente del editor.
- `GUI.ini` — aspecto de la GUI (colores, posición, DPI).
- `WinEdt.dnt` — datos compilados (no se edita a mano).
- Subcarpetas `Config/`, `ConfigEx/`, `Macros/`, `Exec/`, `Projects/`, `Filters/`
  con más `.ini` y `.edt` específicos.
- `Recent Project.edt` / `Recent File.edt` — lista de proyectos y archivos
  recientes.

Para localizarlos:
```cmd
echo %APPDATA%\WinEdt
dir "%APPDATA%\WinEdt"
```

> Tras editar manualmente cualquier `.ini` de `%b`, el agente debe ejecutar
> la macro `Load Current Script` (o reiniciar WinEdt) para que los cambios
> surtan efecto.

### `WinEdtEx.ini` y macros personalizadas

`WinEdtEx.ini` permite declarar macros que extienden o reemplazan
comportamientos. Formato básico:
```ini
MACRO="MyMacro"
  Exe('%b\Exec\MyScript.edt');
END_MACRO="";
```
El agente puede crear aquí macros a medida (p. ej. una llamada
`[CompileAndExit]` que haga `SaveAllDoc; PDFTeXify; Exit;`) y luego
invocarlas desde la línea de comandos con `"[MyMacro]"`.

---

## 5. Compilación headless: dos enfoques

### A) Con WinEdt en CLI (lo que pediste)

Compila como lo harías a mano, pero automatizado:
```cmd
set WE="C:\Program Files\WinEdt Team\WinEdt\WinEdt.exe"

REM 1. Abrir el main en modo virgen
%WE% -V -C "C:\proyectos\tfg\main.tex"

REM 2. Forzar la compilación y cerrar al terminar
%WE% -V -C "C:\proyectos\tfg\main.tex" "[PDFTeXify; Exit]"

REM 3. (alternativa) varias macros encadenadas con ;
%WE% -V -C "C:\proyectos\tfg\main.tex" "[SaveAllDoc; PDFTeXify; ViewPDF]"
```
**Limitación real**: aunque uses CLI, WinEdt sigue siendo una app GUI de
Windows. Necesita un escritorio activo. Para tareas 100 % desatendidas
(SSH, scheduler sin sesión, CI), esto no basta — usa el enfoque B.

### B) Compilar directo con MiKTeX (recomendado para agentes)

Es lo que realmente quieres cuando un agente automatiza:
```cmd
cd /d C:\proyectos\tfg

REM Proyecto con biblatex/biber
pdflatex -interaction=nonstopmode -halt-on-error main.tex
biber main
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex

REM Proyecto con bibtex clásico
pdflatex -interaction=nonstopmode main.tex
bibtex main
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
```
Claves para el agente:
- `-interaction=nonstopmode` evita que pdflatex se quede esperando `\input`.
- `-halt-on-error` aborta limpio si algo falla (útil en scripts).
- Trabaja siempre desde la carpeta del `.tex` (`cd /d`).
- Tras error, lee el `.log` (especialmente las líneas con `!` y el bloque
  final con `Here is how much...`).
- Si MiKTeX pregunta por paquetes faltantes, configúralo para instalar
  on-the-fly o preinstala con `mpm --install=<paquete>`.

---

## 6. Procedimiento recomendado para el agente

1. **Detectar entorno**: rutas de `winedt.exe`, `pdflatex.exe`, `biber.exe`.
   Comprobar versiones.
2. **Localizar el proyecto**: pedir al usuario la ruta del main `.tex` o
   buscarla. Identificar si es proyecto multi-archivo (`\input`, `\include`,
   archivo `.prj` de WinEdt).
3. **Decidir flujo**:
   - Si el usuario va a abrir WinEdt visualmente: usa enfoque A.
   - Si quieres compilar desatendido (true CLI): usa enfoque B.
4. **Compilar** y capturar la salida. Si hay error, parsear `.log` y `.blg`.
5. **Iterar** sobre referencias (biber/bibtex) y referencias cruzadas
   (segunda y tercera pasada de pdflatex) hasta limpio.
6. **Reportar**: ruta del PDF final, resumen de warnings/errores, y los
   paquetes nuevos instalados por MiKTeX si los hubo.

## 7. Prompt plantilla para el agente

```
Entorno: Windows. Editor: WinEdt (ruta detectada: <RUTA_WINEDT>).
Distribución TeX: MiKTeX (binarios: <RUTA_MIKTEX_BIN>).
Compilador: pdflatex | xelatex | lualatex. Bibliografía: biber | bibtex | ninguna.
Proyecto: <RUTA_PROYECTO>, main = main.tex.

Tarea:
  1. Compila main.tex con pdflatex en nonstopmode desde su carpeta.
  2. Si hay biblatex/biber, ejecuta biber main; si hay bibtex clásico,
     ejecuta bibtex main.
  3. Repite pdflatex las veces necesarias hasta que .aux y .bbl estén
     estables (mínimo 2 veces tras la bibliografía).
  4. Si aparece error de paquete faltante y MiKTeX lo puede instalar
     on-the-fly, hazlo; si no, repórtamelo con el nombre del paquete.
  5. Devuélveme: ruta del PDF generado, número de páginas, lista de
     warnings/errores (vacía si todo limpio), y los paquetes que hayas
     tenido que instalar.

Reglas:
- No toques archivos fuera de la carpeta del proyecto.
- No modifiques WinEdt.ini ni WinEdtEx.ini a menos que te lo pida.
- Si la compilación excede 3 minutos, aborta y reporta el último .log.
```

---

## 8. Referencias oficiales consultadas

- WinEdt FAQ oficial: <https://www.winedt.org/old/Doc/FAQ/>
- WinEdt FAQs (comercial): <https://www.winedt.com/FAQs.html>
- Installing WinEdt (CLI del instalador): <https://www.winedt.com/installing.html>
- QuickGuide.pdf: <https://www.winedt.com/doc/QuickGuide.pdf>
- WinEdt Macro Language Overview (PDF en Scribd): <https://www.scribd.com/document/785236891/mH>
- TeX.SX *Quick Build commands in WinEdt*: <https://tex.stackexchange.com/questions/119101>
- TeX.SX *Changing WinEdt's local folder*: <https://tex.stackexchange.com/questions/211832>
- TeX.SX *Managing the set of files to be opened when WinEdt starts* (switch `-V`): <https://tex.stackexchange.com/questions/408685>
