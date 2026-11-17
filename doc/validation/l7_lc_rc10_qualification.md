# L7-LC · Cumplimiento documental y RC10

Estado: **L7-LC / RC10 — TECHNICAL AND DOCUMENTARY PASS / AUTHOR REVIEW PENDING**,
17-11-2026. Autorización de una sola campaña,
`stop_after_each_phase`, sobre `codex/l7-installed-product` desde
`25f31ee63469c1859e403a552910906098f17d36`. No autoriza rebuild nativo,
publicación, nuevas llamadas de proveedor ni implementación agéntica.

## Autoridad jurídica y conservación RC9

El autor designó expresamente el dictamen consolidado
[LicYDist.md](../legal/LicYDist.md) como fuente definitiva. Se conserva el
texto íntegro y su hash en el [registro separado](../legal/rc9_licensing_compliance_decision.md).
Su conclusión favorable condicionada no autoriza por sí sola publicar en esta
campaña. No se verifica ni se atribuye una credencial profesional al emisor.

RC9 permanece inmutable, con fuente
`6df098059d2f2d2fdc2871e97f0d18db7f1b30d5`:

| Artefacto | SHA-256 |
| --- | --- |
| D1 RC9 | `82d98a686d821bc5b3b4a90f0e93fdb04d236d81c5a45059836e2304e8343140` |
| D2 RC9 | `c28faa236287603e46d46f86940ed378e441c98f4ccf2ee71a20751106369a83` |
| SOURCE v2 RC9 | `f949c88653b15f7ebbffe92dc168ce50a73e2730f9f723761cfadca56f93c51f` |

La preflight de referencias, manifiestos y hashes salió 0,
`notes/agent-runs/2026-11-17/l7_lc_rc9_reference_preflight_203747.log`.
Confirmó rama limpia inicial, ascendencia y `main` publicado
`9186bb64c832d91c04bb79b18e7b70dc66c80660`. El archivo aportado por el
autor en el checkout principal se preserva sin modificarlo.

## Cambios y autoridad

La capa afectada es presentación, documentación y release engineering.
No cambian modelos, parsers, IR, lowering, solver, eventos, unidades, datasets,
métricas, librerías científicas ni fronteras de runtimes externos.

| Condición | Fuente | Implementación | Verificación / estado |
| --- | --- | --- | --- |
| Base VS Community y copias Microsoft exactas | Dictamen §§2–4 | Aviso Microsoft separado de BSD; nativos preservados | Comparación RC10: 656/656 nativos idénticos |
| Derechos del receptor y términos Microsoft | §5 | THIRD_PARTY_NOTICES raíz, visor About e InfoBeforeFile D2 | GUI y D1/D2 pasan; aviso previo íntegro observado |
| Salvaguarda LGPL | §6.2.1 | Cláusula acotada a componentes propietarios y derechos LGPL/ley aplicable | Implementada; LICENSE BSD intacto |
| Sección 6.a GNU libiconv | §6.2.2 | REPLACING-LXML, fuentes/patches/headers/relink reales, MANIFEST SOURCE | Materiales reales y ZIP v4 verificados; relink RC9 conservado |
| Ausencia de bloqueo de reemplazo | §6.2.3 | Loaders ordinarios; locks sólo de build, prompts separados | Reuso de Qt/lxml RC9 por identidad de librerías y loaders |
| Índice maestro raíz | §6.2.4 | MANIFEST.md con hash en source-index.json | ZIP v4: 2198 materiales, 63 referencias / 61 paths únicos válidos |
| CRT/UCRT estático | §7 | Atribución y procedencia PDB existentes | Sin recompilación; todos sus bytes preservados |

## About y pruebas focales

El diálogo existente muestra BSD-3-Clause y abre «Licencias y avisos de
terceros». Un visor QPlainTextEdit de solo lectura carga el archivo raíz
real, sin navegador, red o editor externo. Su raíz se determina por módulo
e intérprete embebido, nunca por proyecto/CWD ni por hashes de bibliotecas.
Si falta el aviso o no se puede leer, muestra un diagnóstico explícito.
No duplica el texto completo dentro del código GUI.

Comando canónico, `om_env`, import de `core` desde el worktree L7:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_third_party_notices.py tests/gui/test_workbench_info_service.py --timeout 300
```

Resultado final focal: **40 passed, 1 warning, salida 0**, 5,76 s pytest,
QSettings intacto. Log
`pytest_sandbox_tests_gui_test_workbench_third_party_notices.py_tests_gui_test_workbench_info_service.py_204351.log`.
Los logs previos de 39/40 pruebas se conservan con sus fuentes anteriores.
La revisión preliminar GPT-6 Astra `ultra` resolvió menores de raíz llamada
`app`, Qt opcional/offscreen y dependencia de provenance; actas
`l7-lc-about-preliminary-review.md` y `l7-lc-about-preliminary-review-addendum-01.md`.
No son aceptación instalada, manual ni certificación legal.

## Construcción y verificación del candidato congelado

`build_release_candidate.py --repackage-from <RC9> --overlay-policy
packaging/rc10_compliance_overlay.json` usa el wheel propio nuevo y los
builders/validators existentes; no llama al build nativo. La allowlist exige
exactamente siete cambios, cero altas/bajas y preservación de todos los
archivos nativos. Los demás módulos y paquetes deben ser idénticos.
Se reescribe RECORD del paquete propio después de retirar los wrappers
ligados al host y PEP610, como en el builder original.

El instalador conserva AppId, BSD LICENSE, copia exacta del payload y política
de estado. `InfoBeforeFile` presenta una copia textual literal de los avisos
D1, `installer-notices.txt`, fuera del payload, mediante parámetro explícito
`/DThirdPartyNoticesFile`. No modifica el archivo LICENSE del proyecto.

Fuente del producto: `94e45e41561369ee4836343aab05bb0ba0316c0f`, limpia
al construir. Commits previos LC: `c2dc8b87c9f9421558d1cf15d9497274344af0e9`
(dictamen/avisos), `7f5787c5835d40cde3867a509c901530def2c31d` (About).
La corrección del exportador SOURCE `f527b09` y su aclaración `1b6eeab`
sólo afectan herramientas documentales, tests y documentación externa.
No cambian los siete archivos entregados ni requieren reconstruir RC10.
El SOURCE separa esa revisión posterior de la fuente de aplicación 94e y
conserva el exportador de build anterior como evidencia histórica.

| Artefacto congelado | Bytes | SHA-256 |
| --- | ---: | --- |
| PyxCybSim-1.2.0-l7-rc10-portable-win64.zip | 203635933 | `bbfc5dcce0bd66e021ba5fef1166368ad5d500fe47c22e79245be839a492d4dd` |
| PyxCybSim-1.2.0-l7-rc10-installer-win64.exe | 143544133 | `10e642683b89cb8e6f0ae0651879f81d9bdc1f409cf3c9081fa2f2830641ecea` |

Están en `dist/candidates/PyxCybSim-1.2.0-l7-rc10/`. El fixture
`PyxCybSim-1.2.0-l7-rc10-upgrade-fixture-win64.exe`, 143544092 bytes,
SHA `dd8f2be54b1875f3d67139efe903911c76ed3d0fd9096c78f33760c23b081f55`,
es sólo una prueba de versión 1.1.99 y no un producto publicable.

El build canónico salió **0 / 546,125 s**; log
`l7_lc_rc10_build_211845.log`. `release-candidate.json` registra cada comando,
input, salida y log; Inno responde 1 a `/?` y el preflight lo clasifica por
su banner, no como error de compilación. D2 se compiló sólo del ZIP D1
congelado, verificado y extraído, sin resolver dependencias ni recompilar.

La comprobación independiente `l7_lc_frozen_payload_verify_v2_222243.log`,
salida **0**, releyó ambos ZIP completos, sus hashes y el instalador:
**17.963 archivos, siete cambios exactos, cero altas/bajas, 17.956 idénticos**.
Los **656 binarios nativos** conservan path y SHA RC9. Inventario exacto:
**70 distribuciones, 449 avisos/licencias, cero incidencias**. Verificados los
**323 archivos con hash del RECORD propio**, ambas fuentes GUI contra el
blob Git 94e, LICENSE intacto y aviso del instalador idéntico al raíz.
La primera verificación falló al comparar bytes LF del blob Git con CRLF
del LICENSE Windows; se conserva el log `...verify_222204.log`. La corrección
del comprobador exige identidad binaria RC9/RC10 y texto Git normalizado;
no modificó LICENSE ni los artefactos.

Los siete cambios son BUILD-PROVENANCE.json, REPLACING-LXML.md,
THIRD_PARTY_NOTICES.md, main_window.py, workbench_info_service.py, RECORD
y la copia del aviso bajo dist-info/licenses. La rueda propia queda fijada
por SHA `de42849c9ed6efbe1faf34a96fc945779ed027e25e21b4f4c4e76ed29ff5d3e5`.
No se afirma reproducibilidad byte a byte de dos builds independientes D1/D2.

## Regresión completa y evidencia reutilizada

Comando ejecutado desde el worktree, con el clon autorizado `dist/r4env`
y el wrapper canónico `run_tests.py --scope sandbox --timeout 7200 --maxfail 0`:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label l7_lc_final_full_sandbox --review-after 60 --hard-timeout 7560 --expected-max-duration 3600 dist/r4env/python.exe notes/agent-runs/2026-11-16/l7-r4-clone-regression.py full
```

**6.976 passed, 4 skipped, 37 deselected, 28 warnings; salida 0**, fuente
94e, pytest 1690,65 s, wrapper 1815,312 s. Logs
`l7_lc_final_full_sandbox_211841.log` y `pytest_sandbox_all_testpaths_211841.log`.
QSettings permanece intacto; no hubo timeout. Se conserva el diagnóstico
posterior de IPKernelApp al salir su padre, sin convertirlo en un fallo de tests.
Los cuatro skips son el módulo opcional de smoke sin variables de endpoint,
la prueba native dock dependiente de plataforma y dos checkouts CybSim
opcionales; sus condiciones se preservan. Las 36 deselecciones son del scope
canónico y la restante es la negativa OS
`test_native_worker_memory_limit_and_input_egress`, reutilizada de R2 por
la restricción conservadora del autor. No se debilitan ni excluyen fallos.

Tras el build sólo se corrigió el exportador externo: PyFMI usa
recipe.yaml/rendered_recipe.yaml/build.bat; Assimulo meta.yaml/bld.bat.
El fixture recoge nueve paths/tamaños/hashes auténticos del SOURCE RC9.
Los focales posteriores dieron **15 passed, 1 warning, salida 0**, logs
`pytest_sandbox_tests_test_source_master_index.py_tests_test_release_compliance.py_221707.log`
y `_222812.log`; el focal definitivo tras la corrección vccorlib dio
**16 passed, 1 warning, salida 0**, `_225414.log`.
No se atribuye la suite completa al HEAD documental posterior:
94e sigue siendo toda la fuente de aplicación final y no se repite su suite
por cambiar únicamente el exportador y los registros externos.

| Evidencia RC9 | Delta relevante | Disposición LC |
| --- | --- | --- |
| AppContainer/Job Object y negativas filesystem/proceso/red/WFP R2→R4 | Ningún byte nativo ni primitiva de contención cambia | Reutilizada, no se repiten pruebas intrusivas |
| Qt reemplazable y libiconv/lxml relink real | Nativos, loaders y mecanismo idénticos | Reutilizada; README de reemplazo sólo explicita §6.a |
| Ciencia/FMI/external runtimes, corpus matemático | Módulos científicos y librerías idénticos | Reutilizada y positivos ordinarios del producto |
| LOCAL/CLOUD/HYBRID reales D1/D2 R4 | Providers, SDK opcional y contratos/perfiles idénticos | Reutilizada; **cero llamadas remotas LC**, sin coste nuevo |
| Prompts y Help | Recursos y proyección idénticos | Reutilizada por hash y lectura instalada nueva |
| About/avisos e instalador | Dos módulos GUI, notices e InfoBeforeFile cambian | Pruebas focales y producto limpio nuevos |
| Lifecycle | Mismos paths/propiedad, documentos/GUI nuevos | Transición RC9→RC10 nueva, diez casos |

PromptCatalog instalado: fuente de autoría
`31af5560b987f74aba4cde91bc50bfbb36088577`, proyección `l5-1`, JSON y pin
`9233b45276903f6af8a4b3028a5772e1f741d27c1f1e1adf62fb8a9e99bc8139`.
Los recibos instalados verifican las familias/recursos y Help sin `.github`,
Git, Conda ni CWD de desarrollo. Se conserva el workflow
`--report → diff revisado → --update [--acknowledge SHA256] → --check → tests → commit`.

## Windows limpio, transición y pendientes finales

Transición RC9→RC10: **10/10, salida 0**, Sandbox sin red/GPU y usuario
estándar sintético. Log `l7_lc_rc10_upgrade_221833.log`, directorio
`l7-lc-rc10-upgrade/` bajo las evidencias del 17-11. Instala RC9 exacto,
crea estado/proyecto aislados, actualiza directamente a RC10, verifica
**17.963/17.963 archivos idénticos** y conservación exacta del estado antes
y después del uninstall RC10. No toca la instalación normal del autor.

Producto limpio D1/D2: **27/27, salida 0**,
`l7_lc_rc10_functional_v6_223918.log`, directorio
`l7-lc-rc10-functional-v6/`. El aviso previo tiene un gate separado;
su separación consta en qualification-omissions.json y no lo hace opcional.
Los casos prueban arranque real, ambos About offline con avisos/licencia
raíz, visor read-only, señuelo de proyecto rechazado, diagnóstico de ausencia
inyectado sin borrar archivos, Light/Dark, ventana estrecha, 100/125 %, C3,
RAG/PDF, fake-provider, Python/IPython, migración schema 2→3, Help/prompts,
Start Menu/CWD alterno y conservación del estado en upgrade/uninstall.
`d2-installed-equivalence.log` confirma 17.963/17.963 archivos iguales y sólo
unins000.exe/dat como extras explícitos. Ninguna llamada cloud nueva.

El gate del aviso se observó en una Sandbox fresca y aislada, con el
instalador exacto, usuario estándar y teclado ordinario, sin CUA del host:
`l7_lc_rc10_notice_only_224451.log`,
`l7-lc-rc10-notice-only/d2-installer-notice-presentation.json`.
**Presentación OBSERVADA Y VERIFICADA**: 20.730 caracteres en TRichEditViewer,
texto completo normalizado igual al aviso raíz, archivo SHA
`0f248472218399499253ea02f9fcd37c80482ab7e6eec621c721d008a36f17e4`,
hash normalizado `e77239814946007d9cc0cfc481ffae82210d9698bd89b268fe8b7ac734fe0cb5`.
Se verificaron linaje, PID y foreground antes de cada entrada, Next habilitado
y cambio de página. No se inició instalación en esa prueba.

**La sonda completa salió 1**: Alt+F4 se insertó, pero no se confirmó el
cierre normal en 15 s; closed_normally=false. No hay evidencia suficiente
para atribuir la causa exclusivamente al harness. No se borra ni reclasifica
ese FAIL. La cancelación interactiva queda **PENDIENTE MANUAL DEL AUTOR**,
sin más intentos automatizados, fuerza ni cambio de privilegios. No invalida
el texto observado ni se equipara a los casos de uninstall funcional.

Se retienen los intentos funcionales v3/v4/v5 con salida 1: v3 manejó mal una
llamada modal síncrona; v4 tenía contador/regExp de navegación defectuosos;
v5 acreditó que los controles VCL no exponen patrones UIA. No se atribuyen
a denegaciones de seguridad ni se cuentan como pases. Los fixtures y hashes
se conservan aparte de los bytes del producto, que no cambiaron.

Las ejecuciones de Windows y el checklist del autor son evidencias diferentes. El
[checklist RC10](l7_r1_manual_smoke.md) sigue PENDIENTE por el autor.

## SOURCE final y revisión independiente

El compañero aceptable es **PyxCybSim-1.2.0-l7-rc10-source-compliance-v4.zip**,
en `dist/`, **1.710.953.323 bytes**, SHA-256
`0ea6c8e4e2a530ae581645c870d2bc7a2cb0cc760688e2068078f92eba14a470`.
Fuente de aplicación 94e; exportadores/documentación separados en
`f2c258ad66d2313ce9e5d2fd60bbd387039716ae`. Incluye **2.198 materiales**,
MANIFEST.md raíz y su hash en source-index.json. El índice raíz tiene SHA
`12363a1a65b39d29bd1daf6f6a70fd833ecaa1974ee57944f10762ae3fcede7d`.
Mapa legible: Qt/PySide/Shiboken, PyFMI, Assimulo/DASP3/GLIMDA y el par
lxml con libiconv/libcharset estáticas, **30/15/11/2 bibliotecas** respectivas.
No convierte los runtimes Microsoft acompañantes en LGPL ni ofrece su
fuente propietaria.

La preparación salió **0 / 13,281 s**, `l7_lc_rc10_source_prepare_v4_225509.log`.
Dos generaciones a nombres distintos mediante el builder canónico:
`l7_lc_rc10_source_v4_build_1_225628.log` y
`l7_lc_rc10_source_v4_build_2_231451.log`, ambas salida **0**.
Se entregan fuentes/patches/configuración/recetas, headers, herramientas,
licencias y materiales efectivos de relink; se conserva la prueba real RC9
en dos unidades sustituibles. El índice no sustituye esos materiales.
2166 de los 2174 materiales heredados RC9 son idénticos; ocho cambios son
documentales esperados y hay 24 altas, sin pérdida de materiales nativos.

Se conserva el primer SOURCE v3 y su repetición como **NO ACEPTABLES PARA
ENTREGA**: revisión detectó dos vccorlib140.dll Microsoft mal agrupadas
como LGPL en el índice. El commit `683f1e7e52ed456c424cf0806b7d6bddb532049d`
corrige sólo el exportador y añade la prueba sobre ambas rutas reales.
El SOURCE v4 los excluye del grupo LGPL; ningún byte D1/D2 cambia.
Tampoco se borra la preparación inicial fallida por nombres de receta
incorrectos, `l7_lc_rc10_source_prepare_212907.log`, ni los borradores v2/v3.

La revisión independiente GPT-6 Astra, esfuerzo máximo `ultra`, es
favorable: **cero críticos y cero mayores abiertos demostrados** tras corregir
vccorlib. Acta `l7-lc-rc10-final-independent-review.md`, SHA
`5a6806bc69cb91b5eddeb3d83631750c8d7a858c12b0344af3b91b7f7c57bf4e`.
Verificó el dictamen íntegro, seis condiciones, las 35 copias Microsoft,
archivos/correspondencia, los 2198 materiales, índice, 61 destinos únicos,
instalación y estados, y dejó la cancelación interactiva pendiente manual.
Su acta base precede a la repetición SOURCE; el addendum final
`l7-lc-rc10-final-independent-review-addendum-01.md`, SHA
`310d2311ae744fdb2982fa20a09ccdd544b09d3394e5135a45fd98921beb6d51`,
confirma tamaño/hash iguales de ambos ZIP, resuelve el pendiente de
reproducibilidad y mantiene cero críticos/mayores abiertos. Debe leerse
junto a la base y los recibos. No emite certificación jurídica nueva.

La verificación final `l7_lc_rc10_source_v4_final_verify_231602.log`,
**salida 0 / 9,515 s**, releyó D1/RC9, D1/RC10, D2 y ambos SOURCE v4:
hashes iguales de las dos generaciones, 2198 materiales y el MANIFEST
rehasheados, **63 referencias / 61 destinos únicos existentes**, dictamen
íntegro y ningún vccorlib en los grupos LGPL. Conserva el informe
`l7-lc-rc10-final-artifact-verification.json`. Sólo SOURCE tiene esta
reproducibilidad de doble generación demostrada; no se generaliza a builds
independientes D1/D2 ni se confunde con equivalencia de payload instalado.

Los directorios de pruebas conservan una frase histórica RC8 en
qualification-omissions.json; los comandos, inputs y diez recibos de la
transición LC prueban **RC9→RC10**, no una nueva ejecución RC8. Esa metadata
heredada no cambia la identidad de los ensayos ni se usa como autoridad.

## Procedimiento y decisión del autor

Para mantenimiento posterior: usa `manage_prompt_projection.py --report`,
revisa el diff y ejecuta `--update [--acknowledge SHA256]`, `--check`, focales
y commit conjunto. Una modificación de prompts requiere el build normal
D1/D2 con nombre explícito nuevo; la overlay estricta RC10 sólo sirve para
esta integración documental. Sigue el [procedimiento Windows](../operations/release_candidate_windows.md),
congela D1 antes de construir D2, valida equivalencia e inventarios y genera
su SOURCE compañero antes de solicitar publicación. Nunca reutilices un
checksum después de mutar un árbol aceptado.

La siguiente decisión es revisar el [smoke manual RC10](l7_r1_manual_smoke.md),
incluida la cancelación del instalador, y aceptar o rechazar **estas tres
huellas exactas**. Si se pretende publicar, debe existir después una
autorización explícita; debe acompañarse el SOURCE exacto sin coste
adicional en la entrega online u offline. La opinión aportada no sustituye
esa autorización operativa ni la aceptación personal.

No se concede L7 AUTHOR ACCEPTED ni LLM CODE-READINESS AUTHOR APPROVED.
A1/A2/A3/A4 y Book Phase 10 permanecen NOT STARTED. RDX3 continúa
OPEN / UNIMPLEMENTED / NOT WAIVED.

## Comprobaciones finales y conservación

Todas las órdenes siguientes se ejecutaron desde el worktree L7 con
`conda run --no-capture-output -n om_env python tools/agent/run_monitored.py
--review-after 60 --hard-timeout 180`, con **salida 0**:

| Orden interior | Log bajo notes/agent-runs/2026-11-17 |
| --- | --- |
| `python tools/agent/manage_prompt_projection.py --check` | `l7_lc_final_prompt_check_232120.log` |
| `python tools/agent/check_notes_lifecycle.py` | `l7_lc_final_notes_lifecycle_232120.log` |
| `git ls-remote origin refs/heads/main` | `l7_lc_final_main_remote_232121.log`; conserva `9186bb64c832d91c04bb79b18e7b70dc66c80660` |
| `python notes/agent-runs/2026-11-17/l7-lc-final-doc-check.py` | `l7_lc_final_doc_static_232120.log`; siete docs, dieciséis gates exactos, catorce enlaces nuevos y scope posterior al build permitidos; `git diff --check` incluido |
| `powershell.exe -NoProfile -File notes/agent-runs/2026-11-17/l7-lc-final-guest-guard.ps1` | `l7_lc_final_guest_guard_232120.log`; cero clientes Sandbox residuales |

El wrapper sandbox usa el clon RC9 autorizado sólo para la suite completa;
los focales de documentación/empaquetado usan om_env. No se reconstruyeron
dependencias, no se hizo otra adquisición Microsoft, no se tocó Hyper-V ni
se reclamó Computer Use. Los invitados usaron la configuración RemoteSigned
normal autorizada por el autor en R4, sin Bypass/Process ni políticas del
host/GPO. La VM de adquisición anterior se conserva Off/sin red según el
recibo del autor R4; no se inventa una nueva observación de Hyper-V.

Los logs, ZIP rechazados, borradores, capturas/recibos y revisiones se retienen
como evidencia operacional ignorada. Los contratos y procedimiento están en
doc; no se promueven logs brutos ni credenciales a Git. No hay trabajo de
libro, publicación o nueva fase. La aceptación y autorización de entrega
quedan reservadas al autor para D1/D2/SOURCE v4 exactos.
