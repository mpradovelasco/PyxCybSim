# Consolidación interna de PyxCybSim 1.3.0

El autor aceptó la Puerta F sobre el [informe técnico](../validation/pyxcybsim_1_3_gate_f.md) de `885eaf5a536dea21cf904ab9f114e864c4d0a36a`. El par D1/D2 RC5 procede de `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe`. El delta hasta la aceptación es documental. Los cierres de D (`32386c23f97b7ef6996eebe0d67fa16cbf1dcd0b`), E (`bdf415c69ff8a80f83cf89f6a9c8ee7a10700c2e`) y el PASS offline de F (`d6264528f5e4859e6230f100cb934ff852d23ae9`) pertenecen a esa historia. La fuente normativa es `pyproject.toml`, versión 1.3.0 y fecha fija 2026-12-01.

## Preservación y promoción

El archivo operativo `PyxCybSim-preservacion-RC5-20261202` se creó junto al checkout principal, fuera de `notes/worktrees/`. El inventario `archive-manifest.json` tiene SHA-256 `4da7bc05570fa176675a468c3aeec56788c85c6a02139e5454c9884511988cd4`. La preservación cotejó 230 archivos y 4.028.201.692 bytes. Contiene los dos medios originales, sus manifiestos y procedencia, la instantánea de código RC5, el dossier de redistribución, los informes D/E/F y recibos seleccionados de F-LIVE-RC5, OpenModelica/FMU y la transición desde el RC13 genuino. Los perfiles de cuenta y las trazas crudas quedaron fuera de la copia.

| Medio | SHA-256 |
| --- | --- |
| D1 RC5 portátil | `5511e0f9063847b437bc4744fdaf59a419fd91d7958a8f8712f05792deed8b34` |
| D2 RC5 instalador | `b28bffe0541236876a4ceb95c8af33ac5fb8b1f2c15a9fe00d5d70102f935d98` |
| D2 1.2.0 L7 RC13 instalador | `91d366f46f8ee3faab635f6a3b74a7d6fb511ea3bed57b484783873d92b8acaa` |

La consolidación parte de `main` y `origin/main` en `d44ac3d0c5211f6250ebac79bdbd7e444062b48f`. El servidor tiene una regla de revisión para la rama y su configuración deja habilitado el push directo de la cuenta administradora. El autor confirmó ese permiso. Se utiliza un avance rápido ordinario con las protecciones existentes. El inventario final de referencias y worktrees, el estado del editable y las comprobaciones del remoto se registran en el archivo operativo.

RC5 califica el producto instalado dentro del expediente F. Se mantienen los límites de rutas profundas de OpenModelica y del carril paralelo, la observabilidad del modelo efectivo y el estado de Undo documentados. La transición soportada desde RC13 es desinstalación e instalación limpia con preservación verificada de datos. D2 RC5 se publicó como `NotSigned` por decisión del autor.

## Resultado de la consolidación

El commit de aceptación `59b5812f78818c62eb8aa1d0a8e5b8db5b2de75a` se incorporó por avance rápido a `origin/main` y a `main`. GitHub notificó la aplicación de la excepción administrativa existente al requisito de PR durante el push normal. Se conservaron las reglas de protección. El SHA final de ambas referencias se guarda en `git-consolidation-receipts/final-heads.txt` dentro del archivo operativo.

Se retiraron 21 ramas remotas y ocho locales con commits alcanzables desde `main`. Se cotejaron los SHA anunciados por el servidor en el push atómico de borrado y se verificó la ausencia posterior de las referencias. El inventario antes y después y las salidas de Git están en `git-consolidation-receipts/`. Se conservan `main`, la referencia histórica `codex/l7-installed-product` para RC13 y la rama remota `agents-promptfile-task-execution-moments`, que tiene cuatro commits exclusivos. El worktree principal sigue activo. El worktree `notes/worktrees/a1-supervised-linear` y su rama local se conservan por sus medios, datos ignorados y material operativo histórico. La inspección encontró siete archivos con nombre `auth.json`. Esos archivos quedaron fuera del archivo operativo. La retirada requiere clasificar el material residual y acreditar que ningún proceso mantiene dependencias de esa ruta.

El editable de `om_env` se reinstaló desde `main` sin dependencias, aislamiento de build ni descargas. El primer intento con el wrapper entró en aislamiento de build y terminó con código 1. La reinstalación con opciones explícitas terminó con código 0. Un directorio residual de pip de una instalación editable 1.2.0 anterior se identificó por su metadata y `direct_url.json` y se movió íntegro a cuarentena local. Desde un directorio externo se verificaron una distribución efectiva 1.3.0, Core y Workbench del checkout principal, `direct_url.json` y los recursos de Help. `env_check.py`, la proyección de prompts, el ciclo de notas y `git diff --check` pasaron. `env_check.py` registró un aviso por Ruff opcional ausente.

La consolidación queda **PARTIAL** por la retirada pendiente del worktree de integración. La **Puerta F queda AUTHOR APPROVED**. El autor aceptó el dictamen inicial [G1 BLOCKED](../validation/pyxcybsim_1_3_gate_g1.md). El [cierre G1-R](../validation/pyxcybsim_1_3_gate_g1r.md) verificó SOURCE, avisos y las cuatro identidades de staging. El [dictamen G1-R2](../validation/pyxcybsim_1_3_gate_g1r2.md) registra la resolución de la atribución técnica de Git y la autorización para conservar accesibles los cuatro PDF y los adjuntos exactos de RC13. El autor aprobó G1-R2 y autorizó G2. La apertura del repositorio y la publicación de `v1.3.0` se registran en el [acta de G2](../validation/pyxcybsim_1_3_public_release.md).

## Traspaso editorial

**BOOK_CANDIDATE.** La referencia publicada de producto es PyxCybSim 1.3.0.
El tag anotado `v1.3.0` apunta a la fuente RC5
`ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe`. La release estable del
2026-12-02 contiene D1, D2, SOURCE y sus sumas verificadas.
[Release pública de PyxCybSim 1.3.0](https://github.com/mpradovelasco/PyxCybSim/releases/tag/v1.3.0).

Consulta [D](../validation/pyxcybsim_1_3_gate_d.md),
[E](../validation/pyxcybsim_1_3_gate_e.md),
[F](../validation/pyxcybsim_1_3_gate_f.md),
[G1-R2](../validation/pyxcybsim_1_3_gate_g1r2.md),
[G2](../validation/pyxcybsim_1_3_public_release.md) y
las [notas de versión](release_notes_1_3_0.md) para capacidades, límites y
procedencia de la release. El capítulo de asistencia debe explicar el
alcance acreditado de 1.3.0 y sus límites para lectores del libro.

El checkout editorial limpio de `simulation_books/main` y su rama remota se cotejaron en `cad0f20f7825455d9ce9c659abf77ec6ca3a34f7`. El árbol editorial de PyxCybSim está en `pyxcybsim/`. Phase 9 y P9-R1 son las últimas fases aceptadas. El [roadmap editorial](../docsource_extension_external_layer.md#phase-10-llm-assisted-workflows-v1-completion) conserva Phase 10 como planificada. La [decisión separada de L7/RC13](../pyxcybsim_llm_v1_roadmap.md#45-l7--rc13--aceptación-del-autor-y-publicación-privada-21-11-2026) acredita el LLM code-readiness histórico. Antes de iniciar la fase editorial, corresponde reconciliar los estados históricos con 1.3.0 y obtener confirmación del autor sobre la revisión de software objetivo y el inicio de la fase.

El punto de entrada es `pyxcybsim/main.tex`. El capítulo principal es `pyxcybsim/chapters/13_llm_support.tex`. Debe cotejarse la asistencia de Workbench con `core/llm`, perfiles, prompts, herramientas y guías operativas vigentes. La auditoría debe distinguir recursos de asistencia/seed, Codex-managed con runtime externo opcional 0.167.1, SIWC y funcionalidades futuras. Debe conservar los límites de permisos, transmisión, Review/Undo y modelo efectivo, así como las diferencias entre resultados sintéticos y autenticados.

Revisar referencias cruzadas del capítulo 12 y de la guía de usuario a Workbench, Source, notebooks, Monitor y Help. Cotejar en los capítulos 10 y 11 la ejecución externa, `.experimentspec` 1.2 con trayectorias y la resolución del paquete Modelica del proyecto. Si se propone ilustrar la ejecución, conservar la distinción entre OpenModelica, el runtime del FMU y los límites acreditados. Revisar figuras mediante inventario de sus manifiestos y procedencia. Regenerar únicamente material que cambie en el alcance autorizado. Se conservan las cinco exportaciones históricas LTI, los oráculos TMDD y los resultados de métricas de Phase 9 como referencias.

### Prompt propuesto para admitir Phase 10

> `ROADMAP_EXECUTION_MODE = stop_after_each_phase`
> `MAX_PHASES_PER_RUN = 1`
>
> Ejecuta la admisión editorial de Phase 10 — LLM-Assisted Workflows v1 Completion tras autorización expresa. Coteja las ramas principales y registra los SHA de PyxCybSim y simulation_books. Lee sus instrucciones, el roadmap editorial y el cierre de Phase 9/P9-R1. Reconcilia la aprobación histórica de code-readiness de L7 con el expediente de 1.3.0 y solicita al autor que confirme la revisión objetivo si sigue pendiente.
>
> Inventaría afirmaciones, rutas de API/prompt, UI, ejemplos y figuras del capítulo 13. Incluye únicamente referencias cruzadas afectadas en los capítulos 10–12 y en la guía de usuario. Para cada caso registra autoridad, diferencia observada, cambio propuesto y oráculo. Separa las capacidades implementadas de la capa seed, SIWC y trabajo futuro. Coteja ejemplos externos con la declaración y los recibos de RC5. Propón actualizaciones de figuras solo ante una discrepancia demostrada.
>
> Verifica la disponibilidad de pdfLaTeX, Biber y latexminted para una futura compilación con `pyxcybsim/build.ps1 -Clean` y su control `-Release` cuando se autorice. Identifica la revisión de PDF y los recorridos reproducibles con datos sintéticos. Entrega la matriz, el alcance editable, el plan de pruebas y los bloqueos. Detente antes de editar el manuscrito, generar figuras o ejecutar una nueva fase.
