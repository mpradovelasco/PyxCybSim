# RDR-1 · Racionalización de la raíz de PyxCybSim

**Diagnóstico y propuesta · 2026-12-02.** Base de auditoría de `main` y de
`origin/main`: `82ef0094db26626633ee48dfa3ab6f3f4626e820`. Se inventariaron
54 entradas físicas, 46 versionadas y 8 locales. El único entregable de RDR-1
es este informe. Las fases de ejecución requieren autorización posterior.

La raíz debe servir como entrada a la instalación, la contribución y las capas
del proyecto. Se propone retirar dos entradas obsoletas, archivar cuatro y
trasladar cinco herramientas o declaraciones de desarrollo. Ocho entradas
versionadas requieren decisión antes de alterar su ubicación o soporte.
Los documentos de distribución conservan su ubicación mientras se califica
cualquier cambio en la proyección desde el checkout.

## Alcance y fuentes

- **Capa dominante.** Documentación operativa y herramientas de desarrollo.
  Packaging, Conda y configuración de agentes son contratos vecinos.
  `AGENTS.md`, `.github/copilot-instructions.md`, la
  [guía operativa de agentes](../guia_operativa_agentes_pyxcybsim.md) y el
  [ciclo documental](../documentation_lifecycle.md) rigen la auditoría. Se
  consultaron los prompts de planificación y ejecución por fases. No hay un
  `flow-*` de racionalización de raíz. Los flujos científicos quedan fuera.
- **Autoridad técnica.** Árbol e historial Git de la revisión base, archivos
  guardados, atributos y reglas de exclusión, configuración, código y tests.
  El [README](../../README.md), la [guía Windows](developer_setup_windows.md),
  la [guía de release](release_candidate_windows.md) y la
  [decisión de licencias](../legal/rc9_licensing_compliance_decision.md) aportan
  la intención de uso y distribución. Los roadmaps históricos ayudan a datar
  decisiones y no sustituyen al árbol actual.
- **Búsqueda reproducible.** Se cotejaron `Get-ChildItem -Force`,
  `git ls-tree HEAD`, `git ls-files` y sus modos para entradas ignoradas y
  sin seguimiento, `git check-ignore -v`, `git log -- <ruta>` y
  `git grep -I -i -n -E <patrón> HEAD`. Se buscaron nombres con variaciones
  de mayúsculas y extensión, separadores de rutas, comandos y descubrimiento
  implícito. Se revisaron código, scripts, tests, build, instalador,
  documentación activa y archivada, prompts, configuraciones de agentes, Git
  y VS Code. El conjunto de candidatos prioritarios y avisos legales no
  aparece por nombre en los 46 notebooks versionados. En la base no existe
  `.github/workflows/` ni se observó un hook Git ejecutable en el checkout
  auditado. Las tareas de VS Code y los controles de distribución sí existen.
- **Consumidores externos.** Se inspeccionaron los tres puntos de unión
  locales. En `Simulation@cad0f20f78254`, el capítulo
  `pyxcybsim/chapters/00a_pyxcybsim_user_guide.tex:88` nombra
  `INSTALL-TOOLCHAINS.md` como documentación del producto. La búsqueda
  de los nombres candidatos en `cybsim/` de esa revisión y en
  `CybSim@9b579ecaf7c9` no encontró coincidencias. Dos perfiles PowerShell
  accesibles mencionan `ai-shell`, aunque `ask` no estaba definido en la sesión
  auditada. Los perfiles de otros equipos, enlaces externos a `main`,
  automatizaciones privadas y consumidores no versionados quedan fuera de
  la prueba de ausencia. Repetir las búsquedas antes de aplicar los lotes.
- **Límites científicos y de distribución.** Se preservan las fuentes
  `.modelspec`, `.experimentspec` y Modelica, el binding, las APIs, las
  unidades, la orientación de matrices, el orden de estados y entradas, la
  malla temporal, el solver, ZOH y saltos de estado, los observables, los
  datasets/exportación, las métricas y los límites de runtimes externos. Se
  preservan la licencia BSD, avisos de terceros, procedimientos de reemplazo
  y contratos de D1, D2 y SOURCE. Se consultó la identidad pública con
  `git ls-remote` y `gh release view` en modo lectura. La etiqueta anotada
  `v1.3.0` es `6d2eccfd4623336b403bff5791c30c12b35fdcb2` y apunta a
  `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe`. GitHub informa una release
  estable con cuatro adjuntos, el instalador, el ZIP portable, el ZIP SOURCE
  y `SHA256SUMS.txt`. Esta comprobación usa los metadatos publicados.
  [Release v1.3.0](https://github.com/mpradovelasco/PyxCybSim/releases/tag/v1.3.0) ·
  [Cierre de publicación](pyxcybsim_1_3_gate_g2.md).

## Inventario y matriz de decisión

`V` indica una entrada versionada. `V+n` cuenta rutas versionadas bajo un
directorio, que también puede contener archivos ignorados. `D` indica un
artefacto derivado. Las fechas son de la primera incorporación observada en
la ruta Git y del último cambio en la base, o una sola fecha si coinciden. En
directorios se toma el primer y último cambio de cualquier descendiente.
El responsable es funcional y alude al componente que debe aceptar el
cambio. La base no contiene una asignación `CODEOWNERS`.

| Entrada | Estado | Git, primera → última | Responsable, finalidad y vigencia | Decisión y destino |
| --- | --- | --- | --- | --- |
| `.aider.conf.yml` | V | 2026-05-25 → 06-08 | Herramientas de agentes. Configuración de Aider descubierta automáticamente. Lee prompts que se despliegan localmente. | **REVIEW**. Mantener en raíz si se conserva Aider directo. Grupo F. |
| `.aiderignore` | V | 2026-04-09 → 07-07 | Herramientas de agentes. Filtro efectivo de Aider para binarios, generados y configuración local. | **REVIEW**. Mantener en raíz mientras se use el descubrimiento por defecto. F. |
| `.claude/` | V+1 | 2026-09-07 | Herramientas de agentes. Configuración y permisos de Claude Code por repositorio. | **KEEP_ROOT**. |
| `.codex/` | V+3 | 2026-06-03 → 07-17 | Herramientas de agentes. Configuración compartida y hook con ruta relativa a la raíz. | **KEEP_ROOT**. |
| `.condarc` | V | 2026-05-27 | Entorno de desarrollo. Canales y `allow_conda_run_stdin`. El comando `conda config --show-sources` en la sesión auditada no incluyó el archivo de la raíz. | **REVIEW**. Verificar selección explícita. Si se usa, candidato a `tools/environments/condarc.yml`; si carece de consumidores, candidato a retiro. C. |
| `.gitattributes` | V | 2026-02-10 → 11-17 | Git y mantenimiento de notebooks. Reglas de texto, binarios, filtros y excepciones. El script de configuración opera sobre esta ruta. | **KEEP_ROOT**. |
| `.github/` | V+52 | 2026-04-07 → 11-14 | Gobernanza. Instrucciones, prompts, catálogo y publicación. | **KEEP_ROOT**. |
| `.gitignore` | V | 2025-07-24 → 2026-09-22 | Git y tooling. Ignorados de proyecto, rutas locales y excepciones de seguimiento. | **KEEP_ROOT**. |
| `.vscode/` | V+3 | 2026-02-11 → 09-23 | Desarrollo. Ajustes, depuración y tareas con `${workspaceFolder}`. Incluye una tarea que invoca `ask`. | **KEEP_ROOT**. |
| `AGENTS.md` | V | 2026-05-25 → 07-07 | Gobernanza. Punto de entrada de agentes y contrato de validación. | **KEEP_ROOT**. |
| `CLAUDE.md` | V | 2026-09-07 | Gobernanza. Punto de entrada de Claude Code y referencias al contrato común. | **KEEP_ROOT**. |
| `INSTALL-TOOLCHAINS.md` | V | 2026-09-20 → 11-15 | Distribución e integraciones. Guía vigente de dependencias externas y configuración entregada al usuario. | **REVIEW**. Mantener ruta actual hasta calificar proyección. Si se aprueba, fuente en `doc/operations/INSTALL-TOOLCHAINS.md`, mismo nombre en D1/D2 y SOURCE. G. |
| `LICENSE` | V | 2026-09-20 | Distribución. Licencia BSD 3-Clause del proyecto, consumida por build e instalador. | **KEEP_ROOT**. |
| `MARKED_TESTS_MANIFEST.md` | V | 2026-04-29 → 06-25 | QA. Registro de adopción de marcas y fases de integración. El listado inicial conserva 50 rutas de test presentes, pero documenta una campaña anterior al conjunto actual. | **ARCHIVE** → `doc/archive/MARKED_TESTS_MANIFEST.md`. A. |
| `README.md` | V | 2025-12-30 → 2026-12-02 | Producto y contribución. Entrada pública y descripción que lee setuptools. | **KEEP_ROOT**. |
| `REPLACING-LXML.md` | V | 2026-11-16 → 11-17 | Licencias y packaging. Instrucciones de relink y reemplazo para receptores, con evidencia de calificación. | **KEEP_ROOT**. |
| `REPLACING-QT.md` | V | 2026-09-20 → 11-16 | Licencias y packaging. Instrucciones entregadas de reemplazo de Qt y ruta de materiales correspondientes. | **KEEP_ROOT**. |
| `THIRD_PARTY_NOTICES.md` | V | 2026-09-20 → 11-17 | Licencias y packaging. Avisos de terceros, lectura offline y presentación D2. Parte de `license-files` de la rueda. | **KEEP_ROOT**. |
| `ai-shell-deploy/` | V+21 | 2026-04-07 → 06-07 | Herramientas de agentes. Instalador, comandos, prompts y plantillas de perfil. La guía Windows mantiene el despliegue opcional. | **REVIEW**. Si continúa, consolidar fuentes en `tools/ai-shell/` tras validar despliegue. F. |
| `ai-shell/` | V+2 y espacio de despliegue | 2026-04-07 → 06-08 | Herramientas de agentes. Configuraciones versionadas `config/ai-shell.ps1` y `config/backend.ps1`. Destino de binarios de script, prompts, logs y configuración local ignorables. Este checkout solo presenta las dos configuraciones versionadas. | **REVIEW**. Resolver coexistencia con las plantillas y transición del espacio local. F. |
| `arbol.txt` | V, D | 2026-02-11 → 07-22 | Mantenimiento del repositorio. Árbol generado el 2026-07-21, 519.315 bytes. Enumera estado local e histórico. | **DELETE** tras cambiar la salida por defecto de su generador y conservar la referencia histórica en Git. B. |
| `artifacts/` | V+2 y salidas D | 2026-06-26 → 10-28 | Herramientas y evidencia. Destino de bundles y exports ignorados. `Doc1.txt` y `Doc2.txt` son fixtures preservados por `211332d`, con procedencia en RDX-1/RDX-2. | **KEEP_ROOT**. Mantener distinción entre fixtures y regenerables. |
| `core/` | V+170 | 2026-04-18 → 12-02 | Biblioteca científica. Fundaciones, modelos reutilizables, escenarios, datasets, métricas e integraciones. Paquete publicado. | **KEEP_ROOT**. |
| `data/` | V+1 | 2025-11-02 → 2026-07-07 | Datos de trabajo. Solo `.gitkeep` en la base. Varios notebooks usan `DATA_DIR`, que resuelve esta ruta en un checkout. | **REVIEW**. Conservar la ruta. Confirmar si el marcador debe crear el directorio en clones nuevos. E. |
| `disable_nbdime.ps1` | V | 2026-03-26 → 06-26 | Tooling de notebooks. Retira configuración Git local de diff/merge. | **MOVE** → `scripts/disable_nbdime.ps1`. D. |
| `doc/` | V+197 | 2026-04-07 → 12-02 | Documentación. Guías, decisiones, validación, materiales legales y archivo. | **KEEP_ROOT**. |
| `enable_nbdime.ps1` | V | 2026-03-26 → 06-26 | Tooling de notebooks. Configura diff/merge con drivers portables o rutas absolutas. | **MOVE** → `scripts/enable_nbdime.ps1`. D. |
| `experiments/` | V+123 y salidas D | 2025-07-25 → 2026-11-13 | Estudios y tutoriales. Declaraciones, notebooks, recursos y algunas evidencias versionadas. Packaging selecciona tutoriales. | **KEEP_ROOT**. |
| `gui/` | V+174 | 2026-06-28 → 12-02 | Workbench. Aplicación, recursos y ayuda empaquetados. | **KEEP_ROOT**. |
| `models/` | V+22 | 2026-07-07 → 09-22 | Modelos y artefactos declarativos o compilados seleccionados explícitamente, con procedencia. | **KEEP_ROOT**. |
| `normalize_notebooks.py` | V | 2026-03-17 | Tooling de notebooks. Migración masiva con `nbformat`; busca todos los notebooks bajo el directorio de trabajo y puede reescribirlos. | **DELETE** tras retirar la exclusión exacta del bundle y verificar que no existe un usuario de la migración. D. |
| `notes/` | V+1 y evidencias locales | 2026-04-10 → 07-22 | Operaciones. `README.md` es fuente versionada. El resto observado son logs, handoffs y rastros de worktree ignorados. | **KEEP_ROOT**. |
| `om_env.yml` | V | 2026-01-28 → 11-08 | Entorno canónico Conda de desarrollo, tests y calificación. | **KEEP_ROOT**. |
| `om_ml.yml` | V | 2026-02-05 → 11-08 | Entorno opcional de ML/LLM de CPU. Usa el nombre interno `om_env`. No es requisito de Workbench, la ruta LLM normal ni D1/D2. | **MOVE** → `tools/environments/om_ml.yml`, con invocación por nombre o prefijo aislado. C. |
| `om_run.yml` | V | 2026-02-11 | Runtime mínimo propuesto para un entorno fuente. Conserva una mención operacional y carece de pin de FMPy y dependencias base actuales como Matplotlib y SymPy. | **REVIEW**. Confirmar consumidor y cualificación del perfil; archivar en `doc/archive/om_run.yml` si se retira, o mover a `tools/environments/` si se adopta. C. |
| `packaging/` | V+73 | 2026-09-20 → 12-01 | Distribución. Build, instalador, manifiestos, patches y materiales legales. | **KEEP_ROOT**. |
| `pyproject.toml` | V | 2025-12-21 → 2026-12-01 | Distribución, entorno y QA. Metadatos, dependencias, extras, recursos, Ruff y pytest. | **KEEP_ROOT**. |
| `pytotxt.ps1` | V | 2026-04-07 → 04-18 | Tooling de contexto. Exporta un archivo por módulo. Tiene autodetección y convenciones de la etapa anterior. Los bundles actuales cubren la extracción de fuentes con otra granularidad. | **ARCHIVE** → `doc/archive/pytotxt.ps1`, identificado como histórico. B. |
| `requirements.txt` | V, D | 2025-07-24 → 2026-09-20 | Entorno de desarrollo. Snapshot de `uv pip compile --extra all` generado el 2026-04-18 y anotado después. Carece de PySide6 e incluye el antiguo Jupyter AI beta. | **ARCHIVE** → `doc/archive/requirements-2026-04-18.txt`. A. |
| `scripts/` | V+8 | 2026-02-12 → 09-24 | Herramientas de usuario/desarrollo. CLIs y generadores de contexto. | **KEEP_ROOT**. |
| `setup.py` | V | 2026-12-01 | Build Python. `BuildPy` proyecta versión, fecha y descripción de `pyproject.toml` a `core/_product.json` de la rueda. | **KEEP_ROOT**. |
| `setup_nbstripout_windows.ps1` | V | 2026-03-26 → 06-26 | Tooling de notebooks. Configura el filtro local, revisa atributos y normalmente renormaliza el índice. | **MOVE** → `scripts/setup_nbstripout_windows.ps1`. D. |
| `spyder_env.yml` | V | 2026-01-28 → 02-05 | IDE histórico. Guía con caso de reproducción y advertencia de versión. YAML sin pin de Spyder 6.0.x. | **ARCHIVE** → `doc/archive/spyder_env.yml`. A. |
| `tests/` | V+349 | 2026-02-10 → 12-02 | QA científica, GUI, tooling y empaque. Recolección declarada en `pyproject.toml`, junto con `core/llm/tests`. | **KEEP_ROOT**. |
| `tools/` | V+81 | 2026-05-22 → 11-29 | Herramientas. Wrappers canónicos, calificación y soporte. | **KEEP_ROOT**. |
| `treefolders.ps1` | V | 2026-02-11 → 07-09 | Tooling de inventario. Produce `arbol.txt` por defecto desde el directorio de ejecución. | **MOVE** → `scripts/treefolders.ps1`; salida de repositorio bajo `artifacts/`. B. |

Hay **27 KEEP_ROOT, 5 MOVE, 4 ARCHIVE, 2 DELETE y 8 REVIEW** en el árbol
versionado. Las ocho filas siguientes se cuentan aparte. `DELETE` en estado
local significa regenerable tras verificar uso y retención, y describe una
opción de mantenimiento del entorno local.

| Entrada local | Estado y antigüedad comprobable | Responsable, finalidad y vigencia | Decisión |
| --- | --- | --- | --- |
| `.git/` | Metadatos Git, ocultos NTFS, presentes en el checkout base | Git. Objetos, refs, índice y configuración del checkout. | **KEEP_ROOT**. |
| `.pytest_cache/` | Ignorado, D. Presente en la inspección; fecha de generación no verificada | QA. Caché local de pytest. La vista restringida no enumeró sus miembros. | **DELETE** local opcional, fuera del plan versionado. |
| `.pyxcybsim/` | Ignorado; se observó `config.json`, fecha de creación no establecida | Workbench. Estado local del usuario. Puede persistir configuración, por lo que su papel difiere del de una caché. | **KEEP_ROOT** local, bajo política de estado vigente. |
| `book` | Junction ignorada a `Simulation/pyxcybsim`; HEAD 2026-10-05 | Edición del libro PyxCybSim. Fuentes externas y referencias a figuras/bundles. | **KEEP_ROOT** local cuando se necesite. |
| `CybSim` | Junction ignorada al paquete del repositorio CybSim; HEAD 2026-09-26 | Modelica externa. `CybSim/package.mo` es ruta por defecto para varios flujos y wrappers. | **KEEP_ROOT** local cuando se necesite. |
| `cybsim_book` | Junction ignorada a `Simulation/cybsim`; HEAD 2026-10-05 | Edición del libro CybSim. Contexto externo para campañas de figuras. | **KEEP_ROOT** local cuando se necesite. |
| `dist/` | Ignorado, D. Contiene `pyxcybsim-1.3.0-g1` | Distribución. Material de staging/calificación conservado por el cierre de disco de 2026-12-02. | **REVIEW** local. Aplicar política de retención con el responsable de release. |
| `PyxCybSim.egg-info/` | Ignorado, D. Metadatos setuptools del checkout presente | Build/editable. Incluye `SOURCES.txt`, `PKG-INFO` y puntos de entrada. La caché puede arrastrar listas de archivos antiguas. | **KEEP_ROOT** local mientras lo use la instalación editable. |

## Dependencias, ejecución futura y criterios de aceptación

La lista de archivos de cada grupo describe el conjunto mínimo previsto. Las
rutas archivadas o listas que registran un estado anterior deben conservar
su valor probatorio. Actualizar instrucciones de uso y enlaces vivos. Para
citas históricas, conservar el texto y su revisión, o añadir un enlace fijado
al commit si el enlace relativo quedaría roto. Repetir la búsqueda sobre el
diff y revisar coincidencias sustituidas, vigentes e históricas.

### A · Archivar documentación y declaraciones históricas

**RDR-2A implementado · 2026-12-02.** Los tres traslados conservan los bytes
de los originales. El [índice de archivo](../archive/README.md) registra su
procedencia, estado histórico y fuentes vigentes. Se actualizaron el
README, el procedimiento histórico de Spyder y la fila correspondiente
de la matriz de entornos. Se conservaron las citas de la ubicación anterior
que documentan campañas y decisiones históricas.

**Validación de RDR-2A.** La revisión independiente y la comprobación
estática confirmaron tres renombrados `R100`, identidad de los blobs y
ausencia de consumidores operativos de las rutas anteriores. Se comprobaron
los enlaces locales, las anclas Markdown, la ruta y la sintaxis de los
comandos de Spyder. `git diff --check HEAD` y
`conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py`
terminaron con código 0. La validación se limitó a documentación.

**Archivos previstos.** Los tres destinos de A, sus originales,
`README.md`, `doc/operations/developer_setup_windows.md` y la fila Spyder
de `doc/pyxcybsim_workbench_operational_layer.md`. Revisar como
contexto la guía operativa de agentes, `pyproject.toml`, `run_tests.py`,
`doc/design/pyxcybsim_active_design_notes.md` y los documentos históricos.

| Origen | Dependencias y actualización requerida | Control y validación focal futura |
| --- | --- | --- |
| `requirements.txt` | El README lo cita como histórico. Cambiar a enlace a la copia datada. Las menciones de los roadmaps de readiness y LLM son evidencia de la ruta anterior. No hay lector de este archivo en build, instalación documentada, tests, configuración de agentes o notebooks. La rueda se construye desde los archivos seleccionados por `packaging/build_portable.py::build_project_wheel` y sus dependencias salen de `pyproject.toml`. El fracaso al regenerar por el build de PyFMI ya está documentado. | Cambio documental. Conservar bytes y registrar la fecha y el carácter histórico junto al enlace. `git diff --check`, comprobación del enlace y del procedimiento Conda que conserva el README. |
| `MARKED_TESTS_MANIFEST.md` | Citas en el índice externo consolidado, diseños de seguridad paralela, conocimiento CybSim, vNext y handoff externo bajo `doc/archive/`, y en la compilación `doc/design/pyxcybsim_active_design_notes.md`. Revisar si la compilación conserva enlaces vivos. La autoridad de marcas es la configuración pytest de `pyproject.toml`, las marcas de tests y las expresiones de `tools/agent/run_tests.py`. | Cambio documental. Etiquetar el archivo como histórico con fecha y sustitutos. Comprobar enlaces y que la configuración de pytest y los tests carecen de cambios. El registro inicial es verificable, pero no es el inventario actual de marcas. |
| `spyder_env.yml` | Conservar el vínculo y el ejemplo `conda env create --prefix <spyder-prefix> --file ...` en la sección histórica de la guía Windows. En la tabla de entornos de `doc/pyxcybsim_workbench_operational_layer.md`, identificar la receta archivada. El roadmap de readiness cita la ubicación anterior. | Cambio de ruta de una receta histórica. Comprobar identidad de bytes, enlace y ruta explícita del comando. La instalación o el solver de Spyder quedan para una reproducción que se autorice por separado. |

**Aceptación.** Las rutas nuevas son resolubles y el árbol científico y de
build conserva sus bytes. Ejecutar `git diff --check` y
`conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py`.
Este es el primer lote ejecutable tras RDR-1 y no depende de los otros.

### B · Inventarios y exportación de código

**RDR-2B implementado · 2026-12-02.** El generador se trasladó a
[`scripts/treefolders.ps1`](../../scripts/treefolders.ps1). Desde la raíz
del repositorio, ejecutar en PowerShell:

```powershell
.\scripts\treefolders.ps1 -Salida 'artifacts/txt/arbol.txt'
```

`-Salida` es obligatoria. Las rutas relativas se resuelven desde el
directorio de trabajo y se crean los directorios de destino que falten.
El inventario muestra los junctions y enlaces de directorio como entradas
sin recorrerlos. Si la ruta de origen pasa por uno de ellos, la ejecución
devuelve un error. Se mantuvieron los filtros, el orden, la profundidad y
UTF-8 con BOM. La exclusión de Git para `artifacts/txt/` ya cubre la salida.

La instantánea versionada `arbol.txt` se retiró. Su
[copia histórica](https://github.com/mpradovelasco/PyxCybSim/blob/82ef0094db26626633ee48dfa3ab6f3f4626e820/arbol.txt)
permanece en Git. El [índice de archivo](../archive/README.md) registra el
traslado con identidad de bytes de `pytotxt.ps1` y la diferencia entre su
exportación por módulo y los bundles vigentes.

**Validación de RDR-2B.** La revisión independiente y las pruebas aisladas
pasaron. El parser aceptó ambos scripts. Las pruebas desde dos directorios
confirmaron rutas relativas y absolutas, filtros, profundidad, creación
del destino y exclusión de la recursión por junctions y enlaces de
directorio. Omitir `-Salida` devolvió código 1 sin crear un archivo, también
después de retirar la copia versionada. `git check-ignore -v artifacts/txt/arbol.txt`,
`git diff --check` y
`conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py`
terminaron con código 0. Se verificaron los enlaces y los bytes del archivo
histórico.

**Archivos previstos.** `arbol.txt`, `treefolders.ps1` y su destino,
`pytotxt.ps1` y su destino archivado, y `.gitignore` si el nombre de salida
queda fuera de un patrón existente. Contexto de solo lectura:
`scripts/build_sources_bundles.py`, `doc/notes_audit_and_promotion_report.md`
y el historial de los tres archivos.

- `treefolders.ps1` es el productor de `arbol.txt`. El informe
  `notes_audit_and_promotion_report.md` registra el archivo anterior y su
  preservación histórica. No se encontró lector funcional. El traslado
  debe conservar el uso con `-Ruta`, `-Salida` y los filtros de profundidad
  y exclusión. Exigir `-Salida` para evitar que vuelva a aparecer el
  derivado en la raíz y documentar `-Salida 'artifacts/txt/arbol.txt'` para
  el uso en el proyecto. Verificar creación de la carpeta de salida,
  semántica de rutas desde distintos cwd y recursión ante junctions.
  El dato de salida histórica se conserva en
  `82ef009:arbol.txt`.
- `pytotxt.ps1` solo se cita en sus ejemplos y en el inventario generado.
  Conserva `RutaPkmetrics`, autodetección ascendente de una carpeta
  `PyxCybSim`, salida predeterminada `txt/` y borrado con `-Clean`.
  Archivar como herramienta histórica. `scripts/build_sources_bundles.py`
  es el reemplazo documentable para recopilar fuentes, con formato de
  bundles en vez de un archivo por módulo. Conservar el compromiso de
  archivos por módulo si un consumidor externo acredita que lo necesita.

**Aceptación.** Analizar ambos scripts con el parser de PowerShell.
Ejecutar el generador de árbol con una carpeta de prueba prescindible, una
salida explícita y una segunda invocación desde otro cwd. Verificar que
omitir `-Salida` produce un error de uso y nunca escribe en raíz. Comprobar
`git check-ignore -v artifacts/txt/arbol.txt`, nombre de salida, profundidad
y exclusiones, y `git diff --check`. El generador archivado se conserva
como texto y no requiere ejecución. No depende de A.

### C · Perfiles Conda opcionales

**Archivos previstos si se aprueba.** Los YAML del grupo que obtengan
decisión, su destino y las instrucciones activas correspondientes en
`doc/operations/developer_setup_windows.md` y en la capa operativa Workbench
si aún describe el perfil como disponible. Contexto:
`doc/pyxcybsim_llm_v1_roadmap.md`,
`doc/pyxcybsim_operational_readiness_roadmap.md`, `pyproject.toml`,
`om_env.yml`, `.vscode/` y `tools/agent/`.

- **ML.** El roadmap LLM registra ajustes de SDK/HTTPX/IPython y el carácter
  opcional. El roadmap de readiness y la tabla de entornos en
  `doc/pyxcybsim_workbench_operational_layer.md` documentan la colisión.
  Actualizar esa tabla y su instrucción sobre el nombre del perfil. No se
  halló una llamada de ejecución que dependa de la ruta raíz. Documentar
  `conda env create --name pyxcybsim-ml --file tools/environments/om_ml.yml`
  o un `--prefix` propio. Mantener los bytes en el traslado. Un eventual
  cambio del `name:` y la política para instalaciones existentes requieren
  una decisión explícita.
- **Runtime mínimo.** `doc/pyxcybsim_workbench_operational_layer.md` todavía
  lo describe en tablas como una ruta mínima. También lo mencionan
  el roadmap de readiness y `doc/validation/l6_ux3_p0_characterization.md`.
  Determinar si hay usuarios que necesitan este grafo fuente. Si se retira,
  identificar la ruta soportada en la guía y trasladarlo al archivo
  histórico. Si se conserva, revisar cobertura contra `pyproject.toml` y
  pin de FMPy antes de sostener una garantía de ejecución. La instalación
  D1/D2 usa un grafo distinto.
- **Configuración Conda.** No hay referencia textual de carga de
  `.condarc` en los scripts del repositorio. Conda documenta `CONDARC`
  como origen explícito y la configuración del prefijo activo entre sus
  ubicaciones de búsqueda. Verificar usos explícitos y perfiles de los
  equipos de desarrollo antes de retirar o documentar una nueva ruta.
  [Documentación de Conda](https://docs.conda.io/projects/conda/en/stable/user-guide/configuration/use-condarc.html).

**Aceptación.** Validar declaración y rutas desde un entorno desechable.
Para ML, pedir un solve con `--dry-run` si esta opción está disponible en
la versión instalada. Antes de declarar operativo un perfil, verificar
en un prefijo nuevo los imports y la ejecución mínima prometida. Usar
`env_check.py` para perfiles que se declaren de desarrollo y cumplan sus
prerrequisitos de QA y Jupyter. Para el entorno canónico, ejecutar
`conda run --no-capture-output -n om_env python tools/agent/env_check.py`.
Para `.condarc`, comparar fuentes efectivas y capacidad de
`conda run --no-capture-output` en un PowerShell aislado y revisar canales.
Registrar que no hubo actualización de `om_env`, de Conda global o de los
ficheros de release. Depende de resolver consumidores y alcance de soporte.

### D · Herramientas de Git para notebooks y retirada del normalizador

**RDR-2D implementado · 2026-12-02.** Los scripts
[`setup_nbstripout_windows.ps1`](../../scripts/setup_nbstripout_windows.ps1),
[`enable_nbdime.ps1`](../../scripts/enable_nbdime.ps1) y
[`disable_nbdime.ps1`](../../scripts/disable_nbdime.ps1) se trasladaron a
`scripts/`. Se actualizaron sus ayudas y las invocaciones de la
[guía Windows](developer_setup_windows.md#notebook-git-filters).
Se conservaron los parámetros, la resolución de raíz y los contratos
locales de filtro y drivers.

El normalizador masivo se retiró después de confirmar que la única
referencia operativa era su exclusión exacta del generador de bundles.
Se eliminó esa entrada de `DEFAULT_EXCLUDES`. La
[fuente histórica en `54b0acf`](https://github.com/mpradovelasco/PyxCybSim/blob/54b0acf11e11fa9c609336cc85faa5c4ace94a39/normalize_notebooks.py)
y la cita de la campaña de bundles conservan su procedencia.

**Validación de RDR-2D.** El parser aceptó los tres scripts. En un
repositorio descartable, setup con `-NoRenormalize` y con
`-KeepLocalNbdime`, enable en modos portable y absoluto, y disable
devolvieron código 0. `git check-attr filter diff merge` confirmó el filtro
en notebooks ordinarios y su exclusión en `results/`. Se comprobó el
filtrado de salidas con datos sintéticos y que disable conservó el filtro
local. El índice, la configuración local, los atributos y los bytes de
los 46 notebooks versionados del checkout principal coincidieron antes y
después de la prueba aislada.

`scripts/build_sources_bundles.py --repo-root <fuentes-temporales> --output-dir <salida-temporal>`
pasó en `om_env`. Coincidieron los manifiestos base y actual para las
fuentes sintéticas ordinarias. Una segunda ejecución con un archivo
sintético homónimo comprobó la retirada de la exclusión exacta. Las
salidas temporales sumaron 12.583 bytes y se limpiaron. La revisión
independiente comprobó las ayudas, las rutas y el alcance del diff.
El cierre comprueba los enlaces, `git diff --check` y
`conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py`.

**Archivos previstos.** Los tres PowerShell y sus destinos, la sección
«Notebook Git filters» de `developer_setup_windows.md`,
`normalize_notebooks.py` y su entrada exacta en
`scripts/build_sources_bundles.py::DEFAULT_EXCLUDES`. Contexto de solo
lectura: `.gitattributes`, guía operativa, `tools/agent/run_notebook.py` y
registros históricos de generación de bundles.

- `setup_nbstripout_windows.ps1`, `enable_nbdime.ps1` y
  `disable_nbdime.ps1` resuelven la raíz con Git desde el cwd. Actualizar
  los cuatro ejemplos activos de invocación, las ayudas de los scripts y sus
  referencias entre sí. El setup ajusta `.gitattributes`, puede ejecutar
  renormalización y elimina ajustes nbdime obsoletos. Preservar el
  orden setup/enable, `-KeepLocalNbdime`, el modo de rutas absolutas y la
  desactivación que conserva el filtro de limpieza.
- `normalize_notebooks.py` procede de la migración de marzo. Su referencia
  ejecutable actual lo excluye de bundles. El informe histórico de bundles
  lo cita como tooling. Tras verificar que nadie sigue usando la
  normalización masiva, retirar ambos, manteniendo el origen
  `54b0acf:normalize_notebooks.py`. Las herramientas canónicas de notebooks
  cubren inspección, edición acotada y ejecución, y el filtro cubre la
  higiene de staging. Cada mecanismo conserva su ámbito.

**Aceptación.** Parser PowerShell y prueba de setup con `-NoRenormalize`,
enable y disable en un clon descartable con `om_env`; comprobar
`git check-attr filter diff merge` sobre un notebook normal y uno bajo
`results/`, `git config --local --get filter.nbstripout.clean` y
`git config --show-origin --get-regexp '^(diff|merge)\.jupyternotebook'`.
Comprobar el modo de drivers absolutos y que la desactivación conserva
el filtro. Conservar el índice, los notebooks y los atributos versionados
del checkout de trabajo. Generar un bundle en una salida temporal y
contrastar su manifiesto tras retirar el normalizador, usando los parámetros
`--repo-root` y `--output-dir` de `scripts/build_sources_bundles.py`.
No depende de A o B y no requiere ejecutar notebooks científicos.

### E · Directorio de datos reservado

**Archivos previstos.** Solo `data/.gitkeep` si se confirma que el
directorio puede crearse bajo demanda. `core/config/paths.py::DATA_DIR`
resuelve `PROJECT_ROOT / "data"`. Lo importan cinco notebooks versionados.
`experiments/tests/StraubeHybrid_dataset.ipynb` y
`experiments/tutorial/Hybrid_dataset.ipynb` crean su subcarpeta con
`parents=True`. Conservar `DATA_DIR` y comprobar los demás consumidores
del contrato, plantillas de proyectos, procesos de importación externos y
la intención de presentar un directorio escribible nada más clonar.
`.aiderignore` protege datos bajo el nombre `data/`. Validar en un clon
limpio sin marcador que se resuelve la misma ruta y que los consumidores
pueden crear su subcarpeta de salida. Usar inspección de celdas y una prueba
de escritura aislada sin tocar las salidas científicas. Este lote depende
de la decisión sobre el marcador.

### F · Aider y despliegue de ai-shell

**Archivos previstos si continúa el soporte.** `ai-shell-deploy/`,
`ai-shell/` en la medida que se resuelva su propiedad, el destino
`tools/ai-shell/`, reglas de `.gitignore` y `.aiderignore`, configuración
y plantilla Aider, tarea `AI: Ask (PyxCybSim)` y guías operativa y de
desarrollo. `CLAUDE.md` y el prompt de cierre son contexto normativo que
requiere revisión separada si solo queda una ruta histórica.

El instalador calcula la raíz como padre inmediato de su directorio,
consume `templates/` adyacente y escribe scripts y prompts en
`ai-shell/`. Escribe configuración de Aider en raíz y genera un bloque de
perfil de PowerShell con la ruta absoluta de la instalación. El backend
de plantilla y el desplegado coinciden en la base, igual que los YAML
de Aider. La configuración desplegada `ai-shell.ps1` selecciona
`aider` y su plantilla selecciona `mock`. Un despliegue normal conserva
la configuración versionada existente. `-Force` puede sobrescribirla.
La guía Windows aún ofrece el procedimiento, `.vscode/tasks.json` ejecuta
`ask`, Aider lee dos prompts
de despliegue no versionados, y los perfiles y `user.local.ps1` pueden
conservar estado privado. Los nombres `.aider.conf.yml` y `.aiderignore`
participan en el descubrimiento automático de un checkout.
[Configuración oficial de Aider](https://aider.chat/docs/config/aider_conf.html).

**Aceptación.** Elegir mantener o retirar la ruta de terminal como decisión
explícita. Si continúa, mover primero las fuentes del instalador, resolver
la raíz por Git e instalar con la ubicación de despliegue actual durante la
transición. Comparar plantillas, config versionada y selección de backend.
Validar instalación y reinstalación desde checkout limpio y perfil aislado,
preservación de `user.local.ps1`, archivos ignorados, comportamiento
con y sin `-Force` y ausencia de cambios versionados en el modo normal.
Seleccionar explícitamente mock en el perfil aislado para validar
`ask "Hello"` y la tarea equivalente de VS Code. Si se mueve el destino
local después, probar migración reversible de perfiles existentes y Aider
directo desde raíz y subdirectorio. Si se retira, eliminar las invocaciones
vivas y conservar el código en Git y una nota de migración, manteniendo
privados perfiles, logs y credenciales. Lote independiente de la ruta
Workbench Assistant, Codex y Jupyter AI.

### G · Guía distribuida y contratos de licencias

**Decisión recomendada.** Mantener los cinco documentos distribuidos en
raíz. Como opción posterior, trasladar solo la fuente de
`INSTALL-TOOLCHAINS.md` a `doc/operations/` mediante una proyección
explícita y obligatoria con el nombre actual en el producto. Las fuentes
`LICENSE`, `THIRD_PARTY_NOTICES.md`, `REPLACING-QT.md` y
`REPLACING-LXML.md` permanecen donde sus consumidores las esperan.

| Contrato | Consumidores y cambios que habría que revisar |
| --- | --- |
| Fuente de la guía | README, guía Windows y notas de release de `main` enlazan al archivo. Revisar además `THIRD_PARTY_NOTICES.md` y las referencias de la guía al aviso. Un enlace de checkout y una referencia en el payload deben seguir siendo resolubles en su contexto. El capítulo externo y la ayuda instalada describen el nombre distribuido. |
| D1 y D2 | `packaging/build_portable.py::SHIPPED_DOCS` copia a la raíz del producto y omite silenciosamente una fuente ausente. El probe `tools/agent/ux2_m_r/portable_probe.py` reutiliza esa lista y también lee en raíz. Compartir la resolución de fuentes o fijar el probe a la revisión histórica que reproduce. Si se mueve la fuente, exigir su presencia y mantener nombre, bytes y ubicación del payload. Revisar `packaging/clean_host_acceptance.py`, el montaje D2 de `tools/agent/build_release_candidate.py` y `packaging/pyxcybsim_workbench.iss`. |
| Workbench y tests | `services/external_runtime_service.py` y las ayudas `launch.md`, `external-modelica-fmu.md` y `r-pknca.md` citan el nombre de entrega. Adaptar solo los lectores de checkout de `tests/gui/test_workbench_info_service.py` y `tests/test_d4a_shipped_pip_contract.py`. Conservar los controles de nombre instalado de `tests/gui/test_workbench_external_runtime_dialog.py`. |
| Avisos, rueda y SOURCE | `pyproject.toml::license-files`, `setup.py::BuildPy`, `core/_product.py` y `build_project_wheel` forman el contrato de la rueda y su identidad. D1 y D2 exponen los avisos offline y el instalador los presenta byte a byte. `prepare_repackaged_compliance.py` toma los nombres entregados en D1, `generate_source_master_index.py` vincula avisos y reemplazos, y `repackage_portable.py` lee dos fuentes legales en raíz. Preservar `doc/legal/`, `packaging/licenses/`, fuentes correspondientes, hashes y overlays históricos. |

**Aceptación si se autoriza el traslado.** Revisión de packaging y licencias.
Mantener el nombre instalado y resolver enlaces y referencias en los dos
contextos. Pruebas focales con
`conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_d4a_shipped_pip_contract.py tests/gui/test_workbench_info_service.py tests/gui/test_workbench_external_runtime_dialog.py tests/gui/test_workbench_third_party_notices.py tests/test_documentary_repackaging.py tests/test_source_master_index.py`.
Para una distribución futura, calificar desde un checkout y staging
aislados con `tools/agent/build_release_candidate.py` según
`release_candidate_windows.md`. Comparar raíz D1/D2, avisos presentados,
contenido de la rueda y materiales SOURCE y ejecutar aceptación en host
limpio. Las pruebas estáticas no acreditan el paquete instalado. Esta
opción depende de una decisión y de la calificación completa de
distribución. La release publicada `v1.3.0` queda fuera de cualquier build.

## Estructura objetivo

```text
/
├── README.md, AGENTS.md, CLAUDE.md
├── LICENSE, THIRD_PARTY_NOTICES.md, REPLACING-QT.md, REPLACING-LXML.md
├── INSTALL-TOOLCHAINS.md              # documento de distribución conservado
├── pyproject.toml, setup.py, om_env.yml
├── .github/, .claude/, .codex/, .vscode/, .gitattributes, .gitignore
├── core/, models/, experiments/, gui/, tests/, packaging/
├── doc/
│   ├── operations/                    # guías, incluido RDR-1
│   ├── legal/
│   └── archive/                       # snapshots y rutas históricas
├── scripts/                           # CLIs y utilidades Windows reubicadas
├── tools/
│   ├── agent/                         # wrappers canónicos
│   └── environments/                  # YAML opcionales aprobados
├── artifacts/, notes/
└── data/ y configuración Aider/Conda  # resolución según C, E y F
```

`tools/ai-shell/` se incorpora solo si se aprueba la continuidad de F.
`.git`, el estado local de Workbench, las cachés, staging y los junctions
dependen del checkout. El layout versionado y la raíz que recibe un usuario
instalado se gestionan como contratos distintos.

## Validación de RDR-1

Evidencia estática sobre archivos guardados. Las búsquedas sin coincidencias
devuelven el código 1 de Git. Se usó `git grep` al fallar el enlace
ejecutable de `rg` en este Windows. `git ls-tree HEAD`, `git ls-remote`,
`gh release view v1.3.0` y `conda config --show-sources` devolvieron 0.
El cotejo PowerShell del inventario contra el árbol Git y la raíz física
devolvió 0, sin diferencias ni enlaces Markdown internos rotos.
`conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py`
devolvió 0 y `PASS: notes lifecycle policy satisfied` en ejecución con
escalamiento gestionado. El primer intento devolvió 1 por permisos de
escritura en la caché de Conda. La comprobación de ciclo documental emite
su resultado en consola. El checkout partió limpio. Las pruebas
científicas, fake-first, runtime real y build quedan reservadas para
fases que cambien las entradas correspondientes.

## Roadmap execution handoff

Lotes **A**, **B** y **D** implementados. El siguiente paso recomendado
es autorizar el traslado de ML dentro de **C**. Las decisiones sobre
`om_run.yml` y `.condarc`, y los lotes E, F y G, siguen pendientes.
Ejecutor recomendado
[`.github/prompts/action-execute-roadmap-phases.prompt.md`](../../.github/prompts/action-execute-roadmap-phases.prompt.md).
Modo recomendado `ROADMAP_EXECUTION_MODE = stop_after_each_phase` y
`MAX_PHASES_PER_RUN = 1`. Cada nuevo lote requiere autorización expresa.

> ```text
> ROADMAP_EXECUTION_MODE = stop_after_each_phase
> MAX_PHASES_PER_RUN = 1
> ```
>
> Tras mi autorización expresa, ejecuta solo el traslado de ML del lote C,
> «Perfiles Conda opcionales», de `doc/operations/root_directory_rationalization.md`.
> Lee `AGENTS.md`, `.github/copilot-instructions.md`,
> `.github/prompts/action-execute-roadmap-phases.prompt.md`,
> `doc/guia_operativa_agentes_pyxcybsim.md` y `doc/documentation_lifecycle.md`.
> Vuelve a buscar consumidores en el `main` vigente. Lee como contexto
> `pyproject.toml`, `om_env.yml`, `doc/pyxcybsim_llm_v1_roadmap.md` y
> `doc/pyxcybsim_operational_readiness_roadmap.md`. Traslada `om_ml.yml`
> byte a byte a `tools/environments/om_ml.yml` y actualiza la guía
> `doc/operations/developer_setup_windows.md`, la tabla de entornos de
> `doc/pyxcybsim_workbench_operational_layer.md` y el estado del informe RDR.
> Documenta una invocación con nombre o prefijo propio. Comprueba los bytes,
> los enlaces y las rutas. Si está disponible, valida el solve con
> `conda env create --name pyxcybsim-ml --file tools/environments/om_ml.yml --dry-run`.
> Ejecuta `conda run --no-capture-output -n om_env python tools/agent/env_check.py`,
> `git diff --check` y el control de ciclo documental. Conserva el nombre
> declarado en el YAML, el entorno canónico, `om_run.yml`, `.condarc`, los
> demás lotes y la distribución publicada. Registra la decisión y detente.
