# P1 Private Authenticated Pilot · D1

La corrección del primer inicio de sesión está registrada en
[I. Primer inicio de sesión SIWC en un solo flujo](#i-primer-inicio-de-sesión-siwc-en-un-solo-flujo).
La continuación autorizada figura en
[J. Repetición controlada del piloto D1](#j-repetición-controlada-del-piloto-d1).
La recuperación de la experiencia y del diagnóstico está en
[K. Consentimiento de sesión y recuperación diagnóstica de D1](#k-consentimiento-de-sesión-y-recuperación-diagnóstica-de-d1).
Recovery RC2 conserva el PASS offline aceptado y su bloqueo
histórico antes de OAuth. [Puerta de cuenta de Recovery RC2](#h-puerta-autenticada-de-recovery-rc2).
La frontera y la calificación offline del adaptador están en
[N. Compatibilidad de protocolo y autorización D1](#n-compatibilidad-de-protocolo-y-autorización-d1).

### Antecedente en RC3

**26-11-2026 · BLOCKED antes de SIWC.** El autor aceptó la calificación
técnica instalada y sintética de P1-C y autorizó hasta un turno D1 sobre
la copia LTI con el perfil ordinario de P1-A. La puerta offline acreditó
la identidad del candidato, la ejecución científica y la composición
sintética. La admisión de la composición autenticada y la autorización
del contenido por POST quedaron bloqueadas. El cupo sigue disponible.
[Roadmap](../design/codex_authenticated_product_integration_roadmap.md).

## A. Candidato y contexto

Validación de entorno y documentación en las capas de distribución
Windows, integración Workbench/SIWC, fronteras de procesos y
orquestación científica. Se reutilizó el worktree
`notes/worktrees/a1-supervised-linear` de
`codex/authenticated-product-integration`, limpio al entrar con
`bfa55efef35f34a7aa8f2916be044cd18d858ab7`. Las comprobaciones de
ascendencia devolvieron 0 para `main` local (`d44ac3d`), P1-A
(`c35a774`) y la revisión de build RC3 (`b4e41a5`). La comparación
de las dos declaraciones con `main` y la comparación de las rutas
de composición revisadas con el build RC3 quedaron vacías.

Se inspeccionaron `AGENTS.md`, `.github/copilot-instructions.md`,
`doc/guia_operativa_agentes_pyxcybsim.md`, `doc/documentation_lifecycle.md`,
`.github/prompts/action-execute-roadmap-phases.prompt.md`, el roadmap,
el prompt de entrada, `doc/operations/release_candidate_windows.md` y
el [cierre de P1-C](p1_installed_product_qualification.md). La auditoría
incluyó ambas declaraciones, `app.py`, `codex_agent.py`, la política de
overlay, el generador, los servicios de copia, SIWC, relay, alcance
Windows y Worker, los controles GUI y los arneses de P1-C.

El ZIP portátil de `PyxCybSim-1.2.0-p1-integrated-rc3` tiene
204 226 392 bytes, 17 992 miembros y procede de
`b4e41a5bba4ee7eb63c56cd2940bdb749597d1ca`.
El auditor cotejó los bytes y SHA-256 de cada miembro contra
`portable-manifest.json`, las identidades del ZIP contra ambos
manifiestos y los dos maestros contra el checkout.

| Artefacto | SHA-256 |
| --- | --- |
| D1 ZIP | `1b840062ac3cc460b5a369c78caa5f312b2f626daf0f883e6cac108925a15847` |
| `release-candidate.json` | `e4e2becec3bbfb783b39f261e30d69922c5d0f5bd23790a250518010cfbce13b` |
| `portable-manifest.json` | `031dbe4429392b9bf0e59defc44a021a6847ad55a8fd8944811eed126be2ecbe` |
| `shipped-dependencies.json` | `019b5ef37a20e164a2d2126a6521ce23cdb8d0c632a3fb1ce463ed838401fd69` |
| Broker WFP v4 del payload | `ad13c83dece4e21e578374f1194664d27c244de25b4cf13fc94c6eb019a48b27` |
| Runtime opcional congelado | `ce8d8fc5db59062fdba65ec8a894c84afa5846d4a38a7528f3a07829eaf703a3` |
| `codex.exe` 0.167.1 | `c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3` |
| Esquema de app-server v2 | `b1e5d17224b9d9732b5976012438ba78e2cf7e418b67f8f8a5f5cffe301b875d` |

Los artefactos aceptados de A1, L7, F4R y P1 se conservaron. Se
usó el ZIP aceptado para cada extracción offline. La recuperación de
producto y un candidato sucesor quedan como trabajo separado.

## B. Copia, aislamiento e instrucciones comprobadas

Windows Sandbox `10.0.26100` sin red externa, redirecciones ni
carpetas personales del host. El arnés mapeó exclusivamente entradas
sintéticas de lectura y una salida de evidencias. Workbench abrió
desde el lanzador nativo con su Python incluido, sin checkout ni
Conda en el invitado. La provisión inicial se limitó al invitado
desechable. Los recibos acreditan usuarios estándar y SID distintos
para Workbench, el app-server y el Scientific Worker.

En I, Workbench inspeccionó los maestros y usó *Edit as Working Copy*.
La raíz temporal registrada por `d1-working-copy.json` quedó bajo
`%USERPROFILE%\P1C-Projects\working-copies\PyxCybSim-LTI-<id>` del
invitado, fuera del checkout y del payload. Los únicos cambios
de declaración fueron `MODEL: TwoCompDepotWorkingCopy` y
`MODEL.module: models.models_py.two_comp_depot_working_copy`.
El experimento conservó `factory: make_model`, `variant: extended`
y `kind: linear`. El servicio produjo el módulo con el generador
canónico y escribió `.pyxcybsim/working_copy.json` con las referencias
de origen. El controlador midió por separado los archivos de la copia.

| Fuente o derivado | SHA-256 |
| --- | --- |
| Maestro `models/models_py/two_comp_depot.modelspec` | `0a11a02f1cc6d74cc201fa2dcbbf5ecf31e0b41afb1ab27ddd46154eb225f4ba` |
| Maestro `experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec` | `55e03745125d5225e294c80bd16b18294ae3e20e1ea4e973a46d4817e7f144c1` |
| Maestro generado `models/models_py/two_comp_depot.py` | `ca8c9f1d687a566ad573f94fd51ce0d24d6423f3247d1b0ed160ce938168f7f3` |
| Copia `models/models_py/two_comp_depot_working_copy.modelspec` | `9ebdd1cbfb4e0f63343f3c14ef4dca1278c38e1d1b1a1c1902e1a59849879b06` |
| Copia `experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec` | `b2beafed12f132f545736d197fc64fa92e73d24990fb84c3fc9fcafd11d503f6` |
| Módulo generado de la copia | `0bb618c2148a2e70545d670aee199a0bcf62015285e1cca6e43d0cdbe7da8d6d` |

El inventario previo a editar añadió únicamente `pyproject.toml`,
`.pyxcybsim/config.json` y `.pyxcybsim/working_copy.json` a las dos
declaraciones y al módulo. En el ensayo posterior el arnés añadió un
`AGENTS.md` sintético y un script de comprobación. El `AGENTS.md` del
checkout rigió la operación local. El del fixture fue creado por el
arnés con un encabezado sintético y leído por MXC, SHA-256
`eb55becbd8083513cfaafaa5771274e13e0f0f26bb47759ec4fbcd96d140d376`.

| Límite ejercitado | Alcance de la prueba |
| --- | --- |
| Escritura | Raíz externa y estado efímero propio de los actores, según los grants; la prueba de Git habilitó `.git` sólo en E. |
| Lectura | Payload e intérprete del producto, runtime de Codex y Git, copia, dependencia sintética `C:\ProgramData\PyxP1\dependency\readable.txt` y recursos ambientales de la cuenta estándar. |
| Exclusiones | Canarios del host y de perfil, de otro proyecto y de configuración privada. Se verificaron DACL, token, IPC, denegación de lectura, grants temporales y recuperación del journal. |
| MXC y WFP | Perfil `pyxcybsim-development`, host `mxc` y red de herramientas cerrada por defecto. Puertos de loopback autorizados bajo sus leases y denegación en controles IPv4, IPv6 e IPv4 mapeado. La concesión sintética de red para una operación fue independiente del relay. |
| Riesgos aceptados | Lecturas ambientales y `WinSta0` compartido, incluidos derechos medidos de pantalla y portapapeles. Los avisos de MXC sobre globs recursivos siguen vigentes. |

El proveedor simulado observó los tres cuerpos de la familia
`experimentspec` en el primer POST. Se revisaron sus fuentes y el
pin de la proyección. Los SHA-256 que siguen identifican los cuerpos
proyectados, con sus correspondientes fuentes versionadas.

| Fuente | SHA-256 del cuerpo proyectado |
| --- | --- |
| `.github/copilot-instructions.md` | `1e53d8452c9bf8e6ce08efdaed63cf3c69a93ceb39bde7b3f84d83f3608bc365` |
| `.github/prompts/create-experiment-spec.prompt.md` | `65821332878aa4369e6dac434c945030719fc0cd8943930ab9935a9876b3f067` |
| `.github/prompts/flow-study.prompt.md` | `70f90b0a3f06bd4bad91e3dfae76324093cb6db8de91d1c34205a4664cf44180` |

El consentimiento sintético abrió la sesión en su ventana y raíz.
El arnés verificó ausencia inicial de permiso e hilo, rechazo del envío
sin consentimiento, revocación, cancelación y nueva autoridad al
cambiar de proyecto. Este inventario registra los accesos medidos y el
contenido comprobado en loopback. El perfil ordinario tiene derechos
ambientales adicionales y el relay real carece de verificación de los
bytes autorizados. La pantalla real de consentimiento queda pendiente.

## C. Ciencia local y atribución

El arnés usó las acciones Workbench **Bind/Lower** y **Run** bajo el
SID de Scientific Worker. Los validadores declarativos de la copia
pasaron y la procedencia registró `model_resolution.kind=project` y el
módulo generado bajo la raíz I. Bind/Lower y Run precedieron a la
edición sintética en I. Se ejecutó por separado el maestro instalado
como referencia. Se compararon de forma exacta las tablas de datos y
métricas, incluidos los artefactos de dosis. Monitor exportó a la ruta
de evidencias exterior al payload. Se verificaron también errores del
Worker, cancelación y descarte tardío.

La única transformación materializada fue de identidad y vínculo.
Se conservaron `K[dest, origin]`, parámetros, dimensiones, unidades,
estados `Ac`, `Ap`, `Adep`, entradas `u_c`, `u_dep`, observables
`Cp` y `A_total`, dosis, eventos, `state_jump`, malla 0–24 h en pasos
de 1 h, motor lineal serial, definición de datasets y métricas. La
paridad acreditada corresponde a la realización extendida nominal y a
la política exacta de P1-C. OpenModelica, FMU y R/PKNCA quedan fuera de
esta validación nativa Python.

| Caso | AUC de Cp (h·mg/L) | Cmax (mg/L) | Tmax (h) |
| --- | ---: | ---: | ---: |
| IV 30 mg | 16.304345594403774 | 3.0 | 0.0 |
| DEPOT 30 mg | 15.626939428494344 | 1.5809115318153637 | 2.0 |
| IV 100 mg | 54.347818681800916 | 10.0 | 0.0 |
| DEPOT 100 mg | 52.08979821249079 | 5.2697051252763325 | 2.0 |

El proveedor simulado indicó las operaciones de Codex. El app-server
real ejecutó las herramientas MXC, incluidos PowerShell, edición de un
comentario sintético, Python con validación del binding y Git en E.
Workbench mostró el editor, árbol y diff. E verificó Undo exacto,
sustitución del índice y protección frente a una edición concurrente.
I verificó Review only y reapertura desde disco. El controlador
restauró los bytes previos de la declaración I, cotejó los maestros y
retuvo los recibos. Los resultados científicos pertenecen a la
ejecución local de Workbench coordinada por el controlador.

## D. Dictamen de admisión y revisión independiente

La revisión independiente de solo lectura se ejecutó con
`gpt-6.2-astra`, esfuerzo `ultra` seleccionado por el orquestador.
Inspeccionó el código y las declaraciones sobre `bfa55ef`, derivó
independientemente las dos huellas de copia y cotejó evidencia saneada
de ZIP, procedencia y cuatro casos. Identificó estos bloqueos materiales.

1. `app.py` rechaza una raíz externa en el piloto SIWC instalado.
   `siwc_installed_pilot.py` crea el fixture histórico con su propia
   tarea. `codex_local_runtime.py` y `codex_siwc.py` rechazan combinar
   ese modo con el actor alterno y el binding ordinario que aporta el
   Worker. La composición sintética sólo admite la ruta de loopback.
2. `codex_responses.py` comprueba forma JSON, `store:false`,
   streaming, hilo y modelo. La comprobación en `codex_siwc.py`
   cubre autorización vigente, cancelación y lease, y en composición
   ordinaria también los permisos efectivos. El relay reenvía los bytes
   originales del cuerpo sin comprobar que sus instrucciones, salidas
   de herramientas, metadatos y demás contexto encajen en lo consentido.
   El cuadro de consentimiento de la ruta real describe el fixture
   histórico. La selección de archivos para revisión no acota
   físicamente las lecturas del actor ni lo que puede aparecer en un POST.
3. `experiment_workspace.py` tiene un camino válido al Worker y
   `scientific_worker.py` correlaciona la solicitud con operación,
   respuesta y SHA-256. `codex_agent.py` no anuncia ni despacha esa
   operación como herramienta del agente. Un Run desde la ventana y un
   comando Python bajo el SID de Codex son evidencias distintas de una
   ejecución del Worker iniciada desde el turno.

La recuperación requiere un D1 nuevo y calificado, con admisión
explícita, consentimiento ligado a la copia medida, comparación del
contenido autorizado antes de cada escritura del relay y una operación
del Worker acotada para el agente. Esos cambios necesitan validación
propia con Codex fijado, proveedor de loopback, continuaciones del
mismo turno y ambos SID, preservando WFP, NTFS, MXC, revocación y el
perfil de red de herramientas. Los riesgos residuales aceptados de
`WinSta0` y de lectura ambiental tienen alcance separado.

El borrador exacto del turno quedó en `p1-d1-turn-draft.txt`, SHA-256
`72d597428ce28eac23f054848d358359bbffb0bfa120eb5844a92a10659dc633`.
El único cambio documental propuesto allí es `README.md`. El archivo
es evidencia operativa del preflight. El turno requerirá contrastar
la instrucción, los prompts proyectados y el inventario con el
consentimiento del D1 que efectivamente se califique.

| Estado autenticado de esta campaña | Evidencia |
| --- | --- |
| Autor y cuenta | Autorización D1 condicionada. Cuenta, elegibilidad, plan y catálogo pendientes de login oficial. |
| Modelo y destinatario | Solicitado `gpt-6.1-sol` con esfuerzo por defecto de catálogo y SIWC oficial. Modelo efectivo y permiso de egreso remotos sin acreditar. |
| Consentimiento e historial | Cero consentimientos reales. Sólo ventana y sesión efímera probadas con fixture sintético. |
| Presupuesto y terminales | Cero reservas, `turn/start` reales, POST remotos y terminales autenticados observados. Queda disponible **1 de 1** turnos. |
| Cambios y recuperación | Cero modificaciones atribuibles a inferencia real. Revocación y limpieza únicamente sintéticas. |
| Revisión posterior autenticada | Sin ensayo real para revisar. Los controles locales incluyen cierre sintético, equivalencia de payload y recibos del controlador. |

## E. Recibos de ejecución

Los logs y los scripts específicos del ensayo se retienen como
evidencia operativa en `notes/agent-runs/2026-11-26/`. Las cabeceras
del wrapper contienen los comandos completos. Las sondas de Windows
Sandbox usaron escalación gestionada para el acceso legítimo al
entorno desechable y dejaron la política del invitado restaurada.

| Comprobación | Código, resultado y recibo |
| --- | --- |
| `run_monitored.py` → `python -I -B notes/agent-runs/2026-11-26/p1-d1-archive-audit.py` | 0. 17 992 miembros y dos maestros. `p1_d1_archive_audit_093927.log`. |
| `run_monitored.py` → `p1-c-run-guest.ps1 -Form D1 -Family v4` | 1 en el primer arnés tras exportar, por elegir un documento distinto del activo en el editor. `p1_d1_offline_ipv4_093928.log`, `p1d1-v4-75d7ce40`. El inventario de invitados quedó vacío. |
| Mismo arnés con selección del documento activo | 0. `p1_d1_offline_ipv4_recheck_094252.log`, `p1d1-v4-5cdca384`. Ciclo IPv4, ciencia, revisión, revocación, retiro de procesos, filtros, servicio y cuentas. |
| Mismo arnés con IPv6 y portátil reubicado | 0. `p1_d1_offline_ipv6_094714.log`, `p1d1-v6-113faadf`. Corte del stream por caída del broker, editor local disponible y limpieza acreditada. |
| Cotejo de ciencia `p1-d1-parity.ps1` | 0. Los 20 CSV de cuatro exportaciones E/I coinciden en bytes con la referencia instalada. `p1_d1_parity_095054.log`. |
| `env_check.py` e imports con `python -I -B` | 0 y 0. `p1_d1_environment_093927.log` y `p1_d1_import_origins_094436.log`. Python 3.12.16 en `om_env`. Los imports resolvieron al worktree y la CLI opcional `ruff` estaba ausente. |
| `manage_prompt_projection.py --check` | 0. `p1_d1_prompt_projection_094436.log`. |
| `run_tests.py --scope sandbox --maxfail 0 --timeout 300 --paths` para preflight, piloto, SIWC, relay, Worker y copia | 90 aprobadas, 0, QSettings intacto tras escalación gestionada. `pytest_sandbox_tests_test_siwc_pilot_preflight.py_tests_test_codex_installed_pilot.py_tests_test_codex_siwc.py_094252.log`. El primer comando encontró `WinError 5` en la captura previa de QSettings. |

Las cinco incidencias históricas del render matemático y
`RDX3-RESULT-PROVENANCE-01` conservan su registro separado.
[RDX3](rdx3_s4_integrated_qualification.md).

## F. Recuperación de admisión D1

La recuperación añade una entrada explícita de Workbench
`--codex-siwc-d1`. El proceso embebido estándar exige el marcador
`C:\ProgramData\PyxP1\d1-authority.json` de propietario y ACL
administrativos, y el runtime Codex 0.167.1 fijado en
`C:\ProgramData\PyxP1\runtime`. El bootstrap mantiene separados
Workbench, `P1Agent` y `P1Science`. El preflight ejecuta un Job
de cada actor para medir los permisos y el broker antes de OAuth.
La igualdad de `BUILD-PROVENANCE.json` vincula la entrada al
payload identificado por el bootstrap, que verifica el ZIP y la
extracción completa con el manifiesto.

El marcador consta de `mode` (`live-d1`), ruta absoluta `project`,
`host_sid`, `actor_sid`, `scientific_sid`, `account_sha256`,
`task_sha256`, `agents_sha256` (nulo si se prescinde de AGENTS),
`payload_provenance_sha256`, `ipv6` y `git_metadata`. La huella de
cuenta se mide sobre el identificador SIWC `sub` aprobado. La de
tarea corresponde al UTF-8 de la instrucción exacta del editor.
Los marcadores operativos y las credenciales se conservan fuera de
Git. La provisión conserva las exclusiones nominadas del host y
de otro proyecto. Los roles alternos sólo reciben la capacidad
local del relay o una sesión de comando sin salida, según su rol.

La propuesta de cada POST se mantiene en memoria y Workbench
muestra su contenido y sus bytes UTF-8 completos para aprobar
o detener. La aprobación vence y lleva la huella SHA-256 exacta.
El relay vuelve a comprobar la huella, el acuse del turno stdio,
modelo, autorización, lease y alcance al escribir. Las
continuaciones conservan los identificadores y el prefijo de
la entrada ya aprobada. Las salidas dinámicas requieren la
revisión explícita de su procedencia dentro del ámbito medido.
Una huella por sí sola acredita la identidad del cuerpo. La
revisión de contenido, los grants por SID y el control de egreso
tienen comprobaciones propias.

El hilo v2 anuncia `pyxcybsim_bind` y `pyxcybsim_run` como
operaciones de argumentos vacíos sobre el único experimento
medido. El host verifica hilo, turno, petición y operador antes
de abrir la sesión científica. El Worker valida el intercambio
por identificador, operación y huella. Las tablas completas y
su procedencia quedan disponibles en Monitor y exportación. El
resultado del agente contiene el estado, códigos de diagnóstico
y una proyección acotada de tablas y métricas del estudio.

## G. Candidatos y evidencia de recuperación

| Artefacto | Revisión y SHA-256 |
| --- | --- |
| RC1 D1, diagnóstico | `5275106eb6eea184d52b2a2e800220aa82036cb4`, `3ac74c7de0038b64c894917428f2a8d7b239ea3d312828a911c05b518e2fb74e` |
| RC2 D1, 204 274 436 bytes | `4e3e2be8de1db93d58dc6397d9e394ded8336f21`, `29dc5b0c9f50794c13ae90d2a0a6706eca4e3f81b881942711efd0f6e5b80b27` |
| RC2 `release-candidate.json` | `87c04d2499b68b5be155ab31cb39d554983fc3c5790e7a14560c7f2111eacf5e` |
| RC2 `portable-manifest.json` | `55c79ee1ecc87f65118e3f697e541313212e474916ea6dc8d73992809a940eed` |
| RC2 `shipped-dependencies.json` | `6036282169f807261401c0734b55c6564aa3ec083a9ab830a2014f173b9a7a64` |
| RC2 `BUILD-PROVENANCE.json` | `6369fa046a6e337e051f43a4c9cd2ac9b6297d711ec73cec9644201ce7654972` |
| Code Mode Host opcional 0.167.1 | `04d0d08f2001b8a2cb6f08a3872fc51d15373303817972f35e21177dbed44d08` |

El overlay versionado reutiliza RC3 y conserva 17 981 miembros,
incluidos los 657 archivos nativos. En RC2
hay 11 miembros modificados, un alta y cero bajas. La fuente de
build estaba limpia y el ZIP RC3 conserva su huella aceptada.
El constructor se ejecutó con `--d1-only` y el emplazamiento
separado de cada candidato. El esquema, el ejecutable y el runner
de Codex conservan los pins de RC3. El arnés provisiona además el
Code Mode Host ya fijado y verificado como dependencia de esta
ruta. El primer intento RC1 detectó su ausencia en el runtime
opcional histórico que usaba el arnés. La repetición con ese
componente terminó con código 0.

La revisión independiente de solo lectura seleccionó
`gpt-6.2-astra` con esfuerzo `ultra`. Confirmó la interfaz del
esquema v2, comprobó el diff y detectó una carrera entre el
primer POST y el acuse stdio. RC2 espera el acuse fuera de los
locks y exige que el turno y el turno raíz del cuerpo coincidan
con el ID aceptado. La sonda del ejecutable fijado comprobó
esa correspondencia observando el terminal Codex. La revisión
revalidó la corrección, los pines del payload y las guardas
de identidad. Contrastó cada uno de los 17 993 miembros del ZIP
RC2 con el manifiesto y las nueve fuentes Python del delta con
los blobs Git de la revisión de build. Ambos cotejos
concluyeron con código 0.

### Pruebas y atribución

Los invitados IPv4 e IPv6 con Windows `10.0.26100` iniciaron
Workbench desde D1 con Python embebido. El arnés usó una copia externa de las
declaraciones fijadas y un transporte de Responses exclusivamente
de loopback. En cada invitado el turno positivo tuvo cinco POST, inicial y cuatro
continuaciones, cada uno aprobado con una huella que el peer
sintético volvió a cotejar contra los bytes recibidos. La
calificación del código de protocolo y del transporte se hizo
con Codex 0.167.1 real. La cuenta, catálogo y proveedor fueron
simulados. El arranque de la entrada D1 con autoridad ausente
quedó rechazado antes de OAuth.

El app-server inició ambas operaciones v2 sobre el estudio
autorizado. Workbench abrió el Job del SID científico y mostró
en Monitor los resultados validados por el Worker. El módulo
resuelto fue el generado bajo la raíz de la copia. Las
continuaciones recibieron los resúmenes de binding y ejecución.
Se verificaron cuatro casos, los datasets de observaciones y
dosis, las tres métricas y la exportación. Se ejecutaron también
edición de `README.md`, Python embebido y Git desde las herramientas
MXC. La prueba de shell acreditó ausencia de `ACCESS_TOKEN` y
`OPENAI_API_KEY` en las herramientas. Workbench mostró el diff y
aplicó **Review only** según la atribución obtenida. La regresión
GUI ejercitó sincronización del editor, Undo verificable y
preservación de una edición concurrente.

El invitado rechazó una raíz, cuenta, modelo, esfuerzo y
provisión sin broker incompatibles. En turnos sintéticos
independientes, la cancelación y revocación durante la vista
previa dejaron cero escrituras upstream. La continuación con
salida deliberadamente fuera del alcance recibió rechazo del
revisor simulado. El peer recibió sólo el POST inicial
previamente aprobado. Las pruebas focales separadas cubrieron
la discrepancia de bytes antes de escritura y la revocación
entre conexión y envío. Los sockets locales cerrados durante
las negativas emitieron avisos de desconexión de Windows. En
IPv6 se reubicó físicamente el portátil y se detuvo el broker
real durante una aprobación. La petición pendiente dejó cero
escrituras. Ambos invitados acreditaron salida 0, retirada de
Jobs, filtros y cuentas, e inventario final vacío. El cotejo
exacto reprodujo los cinco CSV por invitado de la referencia
instalada. Cada tabla de observaciones tiene 56 filas. Las de
dosis y métricas tienen cuatro filas cada una.

| Comprobación | Código, resultado y recibo |
| --- | --- |
| `build_release_candidate.py --d1-only --repackage-from` RC1 y RC2 | 0 ambos. `p1_d1_recovery_rc1_build_102809.log` y `p1_d1_recovery_rc2_build_104309.log`. El constructor verificó proyección, extracción, sonda embebida e inventario. |
| RC1 IPv4 | 1 por Code Mode Host ausente y 0 al incorporar el binario fijado. `p1_d1_recovery_rc1_ipv4_103611.log` y `p1_d1_recovery_rc1_ipv4_sidecar_103900.log`. |
| RC2 `run_tests.py --scope sandbox` focal | 117 aprobadas, 0. `pytest_sandbox_tests_test_codex_d1_recovery.py_tests_test_codex_siwc_native_wire.py_tests_test_documentary_rep_104309.log`. |
| `run_tests.py --scope sandbox --paths tests/gui/test_workbench_workspace_agent.py` | 13 aprobadas, 0. `pytest_sandbox_tests_gui_test_workbench_workspace_agent.py_105121.log`. QSettings quedó intacto en ambas regresiones. |
| `p1-c-run-guest.ps1 -Form D1 -Family v4` | 0. `p1_d1_recovery_rc2_ipv4_105121.log`, `d1-recovery-v4-1c8809b2`. |
| `p1-c-run-guest.ps1 -Form D1 -Family v6` | 0. `p1_d1_recovery_rc2_ipv6_105500.log`, `d1-recovery-v6-afc31465`. Reubicación, caída del broker y limpieza. |
| `compare-recovery-exports.ps1 -IPv4 d1-recovery-v4-1c8809b2 -IPv6 d1-recovery-v6-afc31465` | 0. Diez CSV idénticos a la referencia LTI. `p1_d1_recovery_rc2_exact_parity_105748.log`. |
| `env_check.py` e imports aislados de `om_env` | 0 y 0. `p1_d1_recovery_environment_102853.log` y `p1_d1_recovery_final_imports_105943.log`. `core`, Workbench y Scientific Worker resolvieron al worktree. |
| `check_notes_lifecycle.py` y `git diff --check` | 0 y 0. `p1_d1_recovery_final_lifecycle_105943.log` y comparación Git local. |

Los comandos completos, códigos y recibos se conservan bajo
`notes/agent-runs/2026-11-26/`. El arnés dedicado quedó en
`p1-d1-recovery-run/`. Se preservó el perfil ordinario P1-A y
los riesgos aceptados de acceso ambiental y escritorio
compartido. La recuperación mantuvo `K[dest, origin]`, unidades,
malla, eventos, `state_jump`, observables y contratos cuantitativos.
El alcance es nativo Python. OpenModelica, FMU y R/PKNCA quedaron
fuera del ensayo.

**PASS offline en RC2 y revisión independiente PASS.** El
marcador productivo de autoridad, el login oficial, el permiso
de la cuenta y el modelo efectivo del proveedor quedan para la
puerta autenticada. Se registraron cero reservas reales,
`turn/start` autenticados y POST remotos. El cupo **1 de 1**
sigue disponible. La continuación requiere confirmación del
autor y consentimiento explícito en Workbench. Los resultados
y las aprobaciones de loopback corresponden al fixture sintético.
El contenido opaco o de procedencia incierta queda sujeto al
rechazo previsto por la política de egreso.

## H. Puerta autenticada de Recovery RC2

El autor aceptó la calificación offline de RC2 y autorizó un
turno real condicionado a la admisión, el consentimiento de
proyecto y la aprobación previa de cada POST. Se reutilizó el
worktree de `codex/authenticated-product-integration`, limpio
al entrar en `95d68c57dbc053f6375239d5bf62a59b901fda5f`. La revisión
de construcción de RC2 y `main` local son ancestros del HEAD de
entrada. La auditoría fue de distribución Windows e identidad
de Workbench. El flujo de ejecución científica y las
declaraciones originales quedan cubiertos por la evidencia
offline de las secciones anteriores.

### Huella de cuenta y punto de bloqueo

El autor confirmó que carecía de la huella de la cuenta. Se
examinaron por nombres de campos 42 recibos saneados de fase 4,
F4R y la recuperación de D1. Siete contienen el evento histórico
de autenticación con permiso de plan. Ninguno contiene una
huella de cuenta. Las proyecciones saneadas de F4R conservan
eventos y estados del flujo. La evidencia RC2 de cuenta y proveedor
es sintética. La búsqueda se limitó a los recibos y manifiestos
de la campaña.

La entrada `--codex-siwc-d1` llama a `run_d1_from_authority`.
Esta función comprueba propietario, ACL y contrato con claves
exactas de `C:\ProgramData\PyxP1\d1-authority.json` antes
de abrir SIWC. Al construir `D1Admission`,
el contrato exige `account_sha256` con 64 dígitos hexadecimales
en minúsculas. Después del login oficial, `require_account`
exige permiso del plan e igualdad con el SHA-256 del `sub`
exacto codificado en UTF-8, antes del binding y del catálogo.
`SignInWithChatGPT._activate` deriva otro identificador para su
almacén con emisor, cliente y sujeto. Su valor es incompatible
con el campo `account_sha256`.
[Composición instalada](../../gui/pyxcybsim_workbench/services/siwc_installed_pilot.py)
· [Contrato de admisión](../../gui/pyxcybsim_workbench/services/codex_d1_pilot.py)
· [Flujo de identidad](../../core/llm/siwc.py).

`gpt-6.2-astra`, esfuerzo `ultra`, hizo una revisión
independiente de solo lectura. Confirmó el bloqueo antes de
OAuth y cotejó los seis recibos F4R RC7 de piloto, etapas y
traza de ambos formatos. Los recibos de piloto acreditan
autenticación, permiso del plan y revocación históricos. Las
seis proyecciones omiten la huella. El revisor confirmó que
el registro dinámico de cliente deja por acreditar la
continuidad del `sub` entre logins separados.

### Enrolamiento inicial propuesto

1. Autorizar por separado un aprovisionador local de solo
   autenticación, ejecutado en el host protegido de un invitado
   estándar limpio. Reutilizar `SignInWithChatGPT.for_installed_pilot`,
   el navegador oficial y `CredentialStore` en memoria. El autor
   selecciona la cuenta en el proveedor y confirma esa selección
   en el aprovisionador.
2. Aceptar la identidad después del callback con `state` y
   PKCE y de las comprobaciones de firma RS256 con JWKS
   oficial, emisor, audiencia, cliente autorizado, expiración
   y `nonce`. Calcular localmente SHA-256 del `sub` exacto
   en UTF-8. La pantalla y el recibo muestran sólo estados
   de validación, aprobación y cierre. El `sub`, correo y
   credenciales se mantienen en memoria del host.
3. En el flujo separado, revocar la concesión, cerrar el
   almacén y el navegador efímero y entregar la huella
   únicamente al aprovisionador administrativo local por
   un canal autenticado ligado al intento. Completar el
   marcador con los demás campos medidos y la misma ACL
   exigida por RC2. Cancelación, identidad inválida o
   revocación sin confirmar impiden publicar el marcador.
   El enrolamiento queda fuera del catálogo, relay, Jobs de
   Codex, reserva y `turn/start`.
4. Para usar RC2 sin cambiar el ZIP, acreditar que el
   enrolamiento y la admisión oficial usan un contexto de
   cliente compatible y comprobar de nuevo la huella al
   admitir. La vía congelada solicita un cliente dinámico
   y sólo conserva el identificador público del host. Si
   dos logins separados carecen de esa continuidad, la
   corrección mínima de producto separa enrolamiento y
   activación de D1 en un candidato distinto. La activación
   debe requerir otra decisión explícita, el marcador
   administrativo, la identidad validada en el mismo
   contexto SIWC y todas las guardas existentes. En un
   enrolamiento independiente se revoca y cierra la sesión.

### Verificación y cierre

Se cotejaron los 17 993 miembros con el manifiesto y las cinco
fuentes de la admisión e identidad con el commit de build.
Coincidieron las huellas del ZIP, los manifiestos, los dos
maestros, Codex 0.167.1, runner, Code Mode Host, esquema v2
y broker. La instrucción exacta del autor quedó preparada en
UTF-8 con LF y sin salto final. Su SHA-256 es
`01a398c02034f53a2b5de929849aec4dc50cc0738cd27f89ba7ba4e9249ae070`.

Los logs se conservan en `notes/agent-runs/2026-11-26/`.
Los wrappers se ejecutaron en `om_env` mediante
`conda run --no-capture-output -n om_env python`.

| Comprobación | Resultado y log |
| --- | --- |
| `run_monitored.py` con `d1-authenticated/audit_admission.py` | 0. Recibos saneados, pines y manifiesto frente al ZIP. `p1_d1_authenticated_gate_111747.log`. |
| `run_monitored.py` con `packaging/verify_payload_equivalence.py` | 0. Los 17 993 archivos de la extracción de preparación son idénticos al ZIP. `p1_d1_authenticated_extraction_111747.log`. |
| `run_monitored.py` con `env_check.py` e imports aislados `python -I -B` | 0 ambos. SIWC, Workbench y Worker importados desde el worktree. `p1_d1_authenticated_env_111747.log` y `p1_d1_authenticated_imports_111840.log`. |
| `check_notes_lifecycle.py` y `git diff --check` | 0 ambos. `p1_d1_authenticated_lifecycle_112042.log` y comparación Git local. |
| `wsb.exe list --raw` | 0 con ejecución gestionada. Inventario inicial y final vacío. |

**Resultado autenticado · BLOCKED.** Se detuvo antes de
provisionar un nuevo invitado y su copia externa, lanzar
Workbench o iniciar OAuth. El modelo solicitado era
`gpt-6.1-sol` con esfuerzo por defecto del catálogo. Cuenta,
catálogo, modelo efectivo, consentimiento de proyecto y por
POST, herramientas, ejecución científica y recuperación
autenticadas quedaron pendientes. Hubo cero logins, reservas,
`turn/start` y POST remotos. El inventario final de Windows
Sandbox estaba vacío. El cupo permanece **1 de 1** y RC2
conserva sus bytes. El enrolamiento es una propuesta a
autorizar por el autor antes de continuar.

## I. Primer inicio de sesión SIWC en un solo flujo

El autor autorizó el primer inicio normal con **Continue with ChatGPT**
y sustituyó la propuesta anterior de enrolamiento independiente. La
implementación partió de `c55916ac717b8f964b5fbee07e72df4b099de331`
en el worktree `codex/authenticated-product-integration`. Los
servicios SIWC, el launcher y el consentimiento de Workbench
constituyen el alcance del cambio.

### Admisión e identidad

1. `D1Provision` carga el marcador administrativo de raíz,
   tarea, perfil, procedencia del payload y SID locales.
   El archivo conserva propietario y ACL administrativos.
   El estado pendiente prueba ambos actores con el broker,
   los Jobs, NTFS, MXC y un relay local sin proveedor. El
   runtime pendiente rechaza sesiones de inferencia y reservas.
2. Un solo flujo SIWC abre el navegador oficial bajo el
   control del autor. El intercambio valida firma, emisor,
   audiencia, cliente, vigencia y `nonce`. Workbench comprueba el
   permiso del plan y calcula internamente la huella del
   `sub` en el contexto del cliente emitido.
3. `D1Admission` se vincula al servicio y almacén exactos en
   memoria, al identificador del host, al registro de la cuenta
   y a la provisión de Windows. La entrada valida el catálogo y
   aplica la actualización transaccional de la referencia guardada
   antes de publicar el estado autenticado a la interfaz. La
   publicación es de sesión. El marcador administrativo permanece
   de solo lectura. Cada sesión exige su propio consentimiento de
   proyecto, un hilo vacío y aprobación de los bytes de cada POST.
4. La referencia protegida por DPAPI conserva el cliente emitido
   y la huella del último registro seleccionado. Se reutilizan el
   cliente y el `ext_agent_host_id` para volver a esa cuenta. La
   opción de cambiar de cuenta abre otro registro con selección
   expresa. Un sujeto recibido en otro cliente pertenece a otro
   registro. Los tokens permanecen en el almacén de sesión. El
   rechazo o la cancelación cierran la autoridad y solicitan
   revocación si hubo una concesión. El recibo registra una
   revocación que no se pudo confirmar.
   [Registro e inicio de sesión oficial](https://developers.openai.com/siwc/token-sharing-open-source/sign-in).

La revisión independiente usó `gpt-6.2-astra`, esfuerzo `ultra`.
Se añadió la comparación con la referencia original antes de
actualizar DPAPI. Se comprobó la identidad del almacén en las
guardas de consentimiento y egreso. Se restringió la admisión de
D1 a una ventana para mantener la atribución de la cola de POST y
la revocación. El flujo de cancelación espera al intercambio antes
de cerrar el almacén.

### Candidatos y pruebas locales

| Comprobación | Resultado y evidencia |
| --- | --- |
| `build_release_candidate.py --d1-only --repackage-from` Recovery RC2 | Primer candidato `PyxCybSim-1.2.0-p1-d1-first-sign-in-rc1`, salida 1 por la sonda NumPy con una ruta demasiado larga. Inventario y extracción 0. `p1_d1_first_signin_rc1_build_114840.log`. |
| Repetición canónica con nombre corto | `PyxCybSim-1.2.0-d1-siwc-rc2`, salida 0. `p1_d1_first_signin_rc2_build_115453.log`. |
| `run_tests.py --scope sandbox` focal con Codex 0.167.1 | 105 aprobadas, salida 0. Primer registro, reautenticación, cambio de cuenta, identidad inesperada, permiso denegado, cancelación, revocación, aprobación por cuerpo y protocolo v2. `pytest_sandbox_tests_test_codex_d1_recovery.py_tests_test_codex_siwc.py_tests_test_codex_installed_pilot.py_te_114803.log`. |
| `run_tests.py --scope sandbox --paths tests/gui/test_workbench_workspace_agent.py` | 13 aprobadas, salida 0. `pytest_sandbox_tests_gui_test_workbench_workspace_agent.py_114122.log`. |

La fuente de construcción es
`918b7558e5f2b1b489f6fcc8ac68ebc068f9bc6b`.
El ZIP D1 tiene 204 024 116 bytes y SHA-256
`0e96d2dee4d589dcd0bfaad4d19f5f5bbe6c12be92120d3ca27c2f0c2014bec0`.
Se verificaron sus 17 993 miembros. Los 657 miembros nativos se
heredaron byte a byte de Recovery RC2. El original Recovery RC2
conserva SHA-256
`29dc5b0c9f50794c13ae90d2a0a6706eca4e3f81b881942711efd0f6e5b80b27`.

| Recibo del candidato de primer inicio | SHA-256 |
| --- | --- |
| `release-candidate.json` | `3fb36a7bba47ab1c8c3ba7e92ede4bcf2c7ea8a0d0db8bf042eb6dac028a6ae6` |
| `portable-manifest.json` | `e40a6c55d3d0ff6bf398306ae5b7a217dd557ff8f343dfc629c27d5af19be48e` |
| `shipped-dependencies.json` | `ecaead70d14c6579f812f21fca1ba59eb79ce2ff20550ebfef52e07c3a57291d` |
| `BUILD-PROVENANCE.json` | `fe0af0e9ddeca1627853810a01f490433057a7d306ddb67ace267814ed0a1117` |

### Calificación instalada

Los dos invitados Windows estándar iniciaron D1 con Python
embebido, fuera del checkout y Conda. El primer inicio instalado
recorrió la ruta de provisión de Workbench con resultado de OAuth
sintético. Los recibos observaron `pending → authenticated → closed`.
La fase previa al callback probó los dos Jobs. Hubo cero
escrituras de Responses y cero reservas en esta prueba de
primer inicio y cierre. La comprobación local separada ejercitó
las validaciones criptográficas y los callbacks del transporte
oficial con un proveedor de prueba.

En cada invitado Codex 0.167.1 hizo un turno de loopback con cinco
POST aprobados individualmente. Codex solicitó Bind/Lower y Run al
Worker bajo su SID. Los cuatro casos IV/DEPOT × 30/100 mg ejecutaron
el módulo generado de la copia. Monitor exportó cinco CSV por
invitado. Las diez tablas coinciden byte a byte con P1-C. También
se observaron editor, README, Python, Git y diff. La atribución
condujo a Review only en el ensayo y Undo se ejercitó en la
regresión GUI separada.

Cancelación y revocación impidieron nuevas escrituras. El
rechazo de la continuación ajena conservó sólo el POST inicial
sintético ya aprobado. El invitado IPv6 probó el portátil
reubicado y la pérdida del broker sin escritura pendiente.
Se retiraron Jobs, permisos, filtros y cuentas temporales. El
inventario final quedó vacío en ambas ejecuciones.

| Comprobación | Resultado y recibo |
| --- | --- |
| Windows instalado, IPv4 | 0. `p1_d1_first_signin_ipv4_120007.log`, invitado `d1-first-sign-in-v4-05b7e7a5`. |
| Windows instalado, IPv6 | 0. `p1_d1_first_signin_ipv6_120258.log`, invitado `d1-first-sign-in-v6-aed6b4b4`. |
| `compare-recovery-exports.ps1` | 0. `p1_d1_first_signin_parity_120532.log`. |
| `env_check.py` y orígenes con `python -I -B` | 0 en ambos casos. `p1_d1_first_signin_env_114102.log`, `p1_d1_first_signin_imports_120350.log`. |

Los comandos completos y códigos se conservan en
`notes/agent-runs/2026-11-26/`. Los recibos de invitado se
conservan bajo `p1-d1-first-sign-in/`. El renderizador matemático
y `RDX3-RESULT-PROVENANCE-01` mantienen sus registros históricos
separados.

**Dictamen independiente · PASS offline.** Astra Ultra
(`gpt-6.2-astra`, esfuerzo `ultra`) cotejó ambos ZIP y todos
sus miembros. El delta coincide con diez cambios permitidos,
cero altas y cero bajas. Verificó los ocho módulos Python
contra Git, aplicando normalización CRLF a LF al módulo de
runtime. Revisó estados de autoridad, cinco aprobaciones y
terminales en cada invitado, separación del Worker, negativas
de red y cierre. Confirmó la paridad byte a byte y los dos
inventarios finales vacíos.

### Puerta oficial y cierre del intento

Tras el PASS offline se verificó otra vez el ZIP y se preparó
el único invitado oficial `d1-live-v4-66a8a55c`. El arnés fijó la
tarea del autor con SHA-256
`01a398c02034f53a2b5de929849aec4dc50cc0738cd27f89ba7ba4e9249ae070`.
El arranque normal, la extracción, la separación de cuentas y
el servicio broker pasaron. El supervisor devolvió código 1
antes de publicar `live-authority-provisioned`.

La comprobación local del controlador exigía un estado Git
limpio al publicar la copia. Su commit base incluía las dos
declaraciones, el módulo generado y el README. Los controles
autorizados `.pyxcybsim/config.json` y
`.pyxcybsim/working_copy.json` seguían sin seguimiento.
El Python embebido reprodujo el fallo al ejecutar la función
exacta del arnés archivado. La preparación corregida incluye
ambos controles en el commit base y publica la copia con Git
limpio. El diagnóstico usó una copia temporal y terminó antes
de ejecutar la aplicación. El ZIP conserva su huella.

| Comprobación | Resultado y recibo |
| --- | --- |
| `run-live-guest.ps1` con el SHA-256 del candidato | 1. Bloqueo en la preparación del controlador antes de crear la autoridad, `p1_d1_first_signin_live_120717.log`. |
| `diagnose_live_baseline.py` con Python embebido | 0. Reproducción del controlador original y verificación de preparación corregida, `p1_d1_first_signin_controller_baseline_121119.log`. |
| Limpieza del invitado oficial | 0 en la retirada de procesos, filtros y cuentas. La equivalencia posterior comprobó 17 993 archivos. `d1-live-v4-66a8a55c/evidence/stages.jsonl` e inventario final vacío. |

**Resultado autenticado · BLOCKED antes de OAuth.** El
controlador sólo llama a Workbench después de publicar la copia
y recibir la autoridad, pasos que quedaron pendientes en este
intento. Hubo cero logins, cero reservas, cero `turn/start` y cero
POST remotos. Cuenta, permiso del plan, modelo efectivo,
consentimiento, ciencia autenticada y recuperación remota
quedaron sin calificar. El cupo sigue en **1 de 1**. El recibo
exclusivo del intento se conserva. El lanzamiento corregido
requiere autorización expresa para un nuevo intento.

Astra Ultra confirmó en revisión posterior la huella del
controlador servido, el orden de las guardas, la reproducción
local del fallo y la ausencia de una vía al proveedor antes de
ese punto. El dictamen distingue el intento de lanzamiento y
el turno privado. El primero quedó registrado en el host y el
turno sigue disponible.

## J. Repetición controlada del piloto D1

El autor autorizó recuperar incidencias instrumentales y
repetir lanzamientos con evidencia de que el único turno
seguía disponible. La fase partió del worktree
`codex/authenticated-product-integration` en
`a02d6168e4f514a592a27e45213a52b1d52cab83`, limpio y
descendiente del build original y de `main` local. Entorno
e imports de SIWC, Workbench, Worker y working copy
devolvieron 0 desde `om_env`.

### Copia de trabajo y controlador

`create_installed_example_working_copy` genera el
`.pyxcybsim/config.json` mediante `ensure_workbench_config`
después de validar las fuentes y generar el módulo local.
Luego escribe `.pyxcybsim/working_copy.json` con rutas y
huellas de procedencia. Ambos son archivos de control
legítimos del proyecto. El estado privado de Workbench y
las credenciales quedan fuera de la raíz editable. La
preparación anterior los dejaba sin seguimiento porque
su `git add` incluía sólo el README, el manifiesto del
proyecto y los árboles de modelo y experimento. Por ello
fallaba la aserción de `git status --porcelain` vacío.

El controlador prepara ahora una copia nueva y exige
exactamente siete archivos versionados. Comprueba los dos
controles, la declaración de modelo, el módulo generado,
la declaración de experimento, `pyproject.toml` y el README.
Vuelve a validar modelo y experimento, comprueba el binding
de proyecto y compara las huellas de ambos maestros antes
y después. El Git del controlador utiliza una copia del
directorio Git anterior al turno para verificar el diff
del trabajo editado. El arnés clasifica en memoria las
notificaciones de comandos del agente y conserva sólo
categoría, raíz y código de salida.

Los lanzamientos quedan serializados y archivan una
intención y un estado terminal de cupo ligado al candidato.
Sólo se admite una repetición con inventario vacío y prueba
positiva de que la autoridad de ejecución nunca se publicó,
o de que el producto cerró sin reserva ni intento de egreso.
Una reserva, posible escritura o estado indeterminado
bloquea cualquier nuevo lanzamiento. Para comenzar en modo
oficial, el wrapper exige un ensayo cerrado con los hashes
idénticos de los insumos. La aprobación de proyecto y de
cada POST sigue en Workbench bajo control del autor.

### Defecto de producto y candidato de recuperación

El controlador de RC2 alcanzó el marcador de autoridad y
la entrada real `--codex-siwc-d1`. La admisión se detuvo
antes de crear el estado SIWC. El `BUILD-PROVENANCE.json`
congelado mide 550 436 bytes y el lector imponía 256 KiB.
El segundo ensayo del mismo RC2 observó
`source_size_limit`, el retorno 1 del producto y cero
intentos de conexión o envío. Esta guarda no se ejecutaba
en la prueba anterior que llamaba directamente al servicio
ya provisionado.

El arreglo de producto eleva a 2 MiB sólo la lectura del
documento de procedencia fijado. La comprobación de
identidad y SHA-256 del descriptor se conserva. El
constructor canónico creó
`PyxCybSim-1.2.0-d1-siwc-rc3` desde
`9ef02fed47524abc4f5da942735bc689a49ca74c`
con la receta `packaging/p1_d1_siwc_provenance_overlay.json`.
El ZIP pesa 204 024 162 bytes y su SHA-256 es
`fc5a7242528534069cd4e9a5d2be30c1a31579f07cdd2787bb9089ecbf191a7d`.
Los 17 993 miembros de los dos ZIP coinciden con sus
manifiestos. El delta es el módulo de admisión, el recibo
de procedencia y el `RECORD` del paquete. Los 657 binarios
nativos, los maestros y el resto de miembros conservan sus
bytes. RC2 sigue con SHA-256
`0e96d2dee4d589dcd0bfaad4d19f5f5bbe6c12be92120d3ca27c2f0c2014bec0`.

| Comprobación | Código y recibo |
| --- | --- |
| `env_check.py` e imports aislados | 0 ambos. `p1_d1_relaunch_environment_122723.log` y `p1_d1_relaunch_imports_122723.log`. |
| Auditoría del RC2, runtime Codex 0.167.1, esquema y broker | 0. `p1_d1_relaunch_archive_123403.log`. |
| Entrada instalada RC2 con el controlador exacto | 1 en ambos. El segundo conservó diagnóstico de `source_size_limit`. `p1_d1_relaunch_rehearsal_123405.log` y `p1_d1_relaunch_rc2_diagnostic_124111.log`. |
| Constructor canónico D1 | 0. `p1_d1_relaunch_rc3_build_124109.log`. |
| Regresión focal canónica con Codex 0.167.1 | 80 aprobadas, 0. `pytest_sandbox_tests_test_codex_d1_recovery.py_tests_test_codex_installed_pilot.py_tests_test_codex_responses__124110.log`. |

Los logs se conservan en `notes/agent-runs/2026-11-26/`;
los controladores, resultados y estados terminales se conservan
en `p1-d1-controlled-relaunch/`.

### Puerta offline del candidato RC3

El invitado `d1-rehearsal-v4-cad5feb5` utilizó el Python
embebido y el mismo controlador y tarea del lanzamiento real.
Probó la preparación completa, autoridad administrativa y
entrada real, incluidos los dos actores y el broker. Llegó
a **Continue with ChatGPT** y canceló en ese diálogo. La
red exterior estaba deshabilitada y el arnés llevaba una
guarda adicional sobre la función de inicio OAuth. Se
registraron `pending → closed`, configuración Git limpia,
huellas de maestros intactas, cero navegador, reservas,
`turn/start` y POST. El retorno 1 de Workbench se debió a
la cancelación deliberada. El ensayo y supervisor cerraron
con código 0 e inventario vacío.

El invitado `d1-first-sign-in-v4-ab1c2f6d` repitió con RC3
el primer inicio sintético, el Worker separado, Bind/Lower y
Run, cinco POST sometidos a revisión de prueba, Monitor,
exportación, Python, Git y revisión de la edición. Los
cinco CSV coinciden byte a byte con P1-C. Se reprodujeron
las negativas de alcance, cancelación, revocación y
continuación ajena, y el cierre sin procesos, filtros ni
cuentas. Se conservó la evidencia IPv6 ya calificada sobre
la composición y binarios idénticos de RC2. El ajuste de
RC3 actúa antes de seleccionar la familia del broker.

| Comprobación | Código y recibo |
| --- | --- |
| Cotejo de ZIP y delta | 0. `p1_d1_relaunch_rc3_inventory_124641.log`. |
| Ensayo de la entrada exacta | 0. `p1_d1_relaunch_rc3_rehearsal_124640.log`. |
| Invitado sintético IPv4 | 0. `p1_d1_relaunch_rc3_ipv4_124807.log`. |
| Paridad de los casos LTI | 0. `p1_d1_relaunch_rc3_parity_125037.log`. |

Astra Ultra (`gpt-6.2-astra`, esfuerzo `ultra`) confirmó
en solo lectura los 17 993 miembros de ambos ZIP, el
delta, el ensayo pendiente de autenticación, el turno
sintético, la paridad y ambos inventarios finales. Dictamen
**PASS offline para la apertura oficial**, con **1 de 1**
turnos privados disponibles a la salida de la puerta.

### Primer lanzamiento oficial y recuperación TLS

El invitado `d1-live-v4-b6f0c5f9` llegó a **Continue
with ChatGPT**. Falló en la verificación TLS preliminar
con `siwc_tls_verification_failed` antes de abrir el
navegador oficial. El producto devolvió 1. Se observaron
la autoridad pendiente y el cierre de ambos actores.
El estado terminal acreditó cero reservas, turnos
aceptados y contactos del relay con el proveedor. El
invitado se cerró y el inventario quedó vacío.

El arnés añadió la comprobación de reloj en el invitado
y dos GET públicos de descubrimiento y claves con la
validación de Windows bajo la cuenta estándar de
Workbench. Verifica luego TLS con el mismo Python
embebido del producto. La prueba de Responses es un GET
público sin cuerpo ni autenticación. La comprobación
usa la confianza normal del sistema y no modifica RC3.
El ensayo del arnés actualizado
`d1-rehearsal-v4-4a9fe7c7` llegó al diálogo normal
y canceló sin abrir el navegador. Acreditó cero
reservas o despachos, un desfase de reloj de 4 s y
cierre con inventario vacío. Astra Ultra cotejó los
insumos y emitió **PASS offline para repetir**.

| Comprobación | Código y recibo |
| --- | --- |
| Primer lanzamiento oficial, verificación TLS preliminar | 1. `p1_d1_relaunch_rc3_live_125132.log` y `d1-live-v4-b6f0c5f9/evidence/budget-proof.json`. |
| Ensayo con el arnés TLS actualizado | 0. `p1_d1_relaunch_tls_rehearsal_125540.log` y `d1-rehearsal-v4-4a9fe7c7/evidence/budget-proof.json`. |

En el invitado `d1-live-v4-8c32aa61`, Windows y el
runtime embebido validaron los endpoints de identidad.
El runtime rechazó la cadena TLS de `api.openai.com`
con código 20. El controlador cerró antes de entregar
las credenciales locales o publicar la autoridad D1.
El registro saneado `public-tls.json` distingue ambos
destinos. La limpieza devolvió 0 en los controles de
procesos, broker, filtros y cuentas. El supervisor
devolvió 1 y el recibo acreditó `no_dispatch` e inventario
vacío en `p1_d1_relaunch_rc3_live_tls_125843.log`.
Astra Ultra revisó el recibo y la extensión del preflight
de Windows al mismo GET público de Responses. La política
sigue exigiendo TLS válido y un estado HTTP 401 o 405.

El ensayo `d1-rehearsal-v4-40b4bc14` verificó el arnés
actualizado en una instalación nueva con la red exterior
desactivada. Llegó al diálogo y cerró con código 0,
inventario vacío y cero despachos. El comando y el
código de salida están en
`p1_d1_relaunch_responses_tls_rehearsal_130053.log`.

### Apertura después del preflight TLS

El invitado `d1-live-v4-47030d4d` llegó al diálogo
**Continue with ChatGPT** con las dos comprobaciones
TLS activas. Tras el inicio interactivo, Workbench
mostró la copia externa y el catálogo oficial con
`gpt-6.1-sol`, cuyo esfuerzo predeterminado era
`low`. El controlador registró modelo y esfuerzo en
`live-model.json` al comprobar una conversación
nueva, con el consentimiento aún desmarcado.

El invitado verificó ambos destinos con Windows y el
runtime embebido. El GET público de Responses devolvió
401 sobre TLS 1.3. El navegador oficial operó con un
perfil efímero y Workbench registró su eliminación.
La autoridad pasó de `pending` a `authenticated` sólo
después de verificar la identidad, el permiso del plan
y el modelo. El autor dio el consentimiento de proyecto
en Workbench sobre la copia y sus dependencias medidas.
El controlador entregó una sola vez la tarea SHA-256
`01a398c02034f53a2b5de929849aec4dc50cc0738cd27f89ba7ba4e9249ae070`.
Constan una reserva y un único `turn/start` aceptado en
una conversación nueva y efímera.

Cada POST tuvo una aprobación interactiva ligada a los
bytes exactos. El recibo conserva huellas y correlaciones.
Los tres POST acreditan escritura completa, HTTP 200,
`response.completed` de `gpt-6.1-sol` e identidad del
evento terminal coincidente.

| Referencia del POST | Bytes | SHA-256 aprobado |
| --- | ---: | --- |
| `f44d895f7efbe125` | 69 466 | `eafff04832426c34060d095b2f9509b57aa8c928f84bb828508b39f27a99db6d` |
| `df57fd1603b896f5` | 77 182 | `5aa8c648c412a5f7a172110e357e730d120452bb443e5b7373b9eb87acc05b62` |
| `dd00edad64bebcc6` | 79 670 | `d4cf7286cde277bdc01ff3b4be13813f09c4b5fa3e6217ff659f79be05a78c7a` |

### Cierre del turno real

| Área | Evidencia y dictamen |
| --- | --- |
| Preparación y controlador | **PASS.** Validación declarativa y binding a `models.models_py.two_comp_depot_working_copy`. Siete archivos en el commit base, Git limpio y huellas de los maestros y las fuentes científicas cotejadas. La copia conserva estados, unidades, matrices `K[dest, origin]`, dosis, grids y semántica numérica. |
| Autenticación, plan y modelo | **PASS.** Navegador oficial y autoridad vinculada a la cuenta verificada. El catálogo confirmó `gpt-6.1-sol` con `low` predeterminado. Responses acreditó el modelo efectivo en los tres terminales del proveedor. |
| Consentimiento y POST | **PASS.** Consentimiento interactivo del proyecto y una aprobación por cuerpo en cada uno de los tres POST correlacionados al único turno. Los recibos excluyen cuerpos, tokens y cabeceras sensibles. |
| Inferencia y terminal de Codex | **PARTIAL.** Tres respuestas reales completadas en el proveedor. El recibo carece del terminal `app-server-terminal` del turno. Workbench devolvió 0 al cerrar la aplicación. El controlador devolvió 3 y el supervisor del invitado devolvió 1. |
| Worker, datasets y métricas | **PARTIAL.** Codex invocó Bind/Lower con éxito en el Scientific Worker. Quedaron sin acreditar Run, resultados de los cuatro casos, Monitor y exportación en el turno real. El controlador registró cero ejecuciones científicas. Los cinco CSV idénticos a P1-C corresponden al ensayo sintético. |
| Edición, Python, Git y recuperación | **Sin acreditar en inferencia real.** Dos operaciones de comando registraron `success=false`. Los recibos carecen de una comprobación Python o Git exitosa atribuible al agente. El controlador verificó que el README, las fuentes científicas y los controles Git medidos conservaron sus bytes. La edición, sincronización de árbol, diff y Undo o Review only quedaron sin ejercicio sobre un cambio real. |
| Revocación y limpieza | **PASS.** Logout con revocación confirmada, estado `closed`, cero procesos de las cuentas temporales, retiro de filtros y broker, eliminación de cuentas y cierre de Windows Sandbox con inventario vacío. Los 17 993 archivos instalados pasaron la comprobación posterior de equivalencia. |

El arnés conservaba el terminal de Codex si se observaba,
pero su proyección omitía las categorías saneadas de espera,
fallo y correlación del app-server. La causa del cierre
quedó indeterminada. La versión local del arnés conserva
ahora esas categorías y sus campos estructurados. El
controlador y los recibos servidos al invitado quedaron
archivados con sus huellas.

| Comprobación | Código y recibo |
| --- | --- |
| `run-live-guest.ps1 -Mode Live` con RC3 | 1, cierre ordinario del supervisor. `p1_d1_relaunch_rc3_live_responses_tls_130245.log` y recibos de `d1-live-v4-47030d4d/evidence`. |
| `audit_live_receipt.py` sobre el invitado oficial | 0. `p1_d1_relaunch_receipts_131633.log`. Coteja estados, correlación por POST, paridad de fuentes, atribución científica, cupo y limpieza. El código 0 acredita la consistencia de los recibos para PARTIAL. |
| `check_notes_lifecycle.py` en `om_env` | 0. `p1_d1_relaunch_lifecycle_final_131818.log`. |
| `git diff --check` | 0. `p1_d1_relaunch_git_diff_check_131819.log`. |

Astra Ultra (`gpt-6.2-astra`, esfuerzo `ultra`) revisó en
solo lectura los recibos saneados y confirmó el dictamen
**PARTIAL**. Los controles observados carecen de indicios
de un incidente de seguridad. La revisión se limita a la
evidencia conservada. Quedan los riesgos ambientales del
perfil ordinario y el registro separado del renderizador
matemático y de `RDX3-RESULT-PROVENANCE-01`.

**Cupo D1 consumido, 0 de 1.** El resultado cierra esta
fase. Una nueva fase requiere autorización del autor.

## K. Consentimiento de sesión y recuperación diagnóstica de D1

### Qué puede concluirse de RC3

El app-server aceptó el turno a los 517 406 ms de su
recibo. Responses completó tres peticiones a los
527 328, 541 437 y 563 547 ms. El último relay terminó
a los 563 640 ms con escritura completa e identidad
correlacionada. Logout y el cierre de autoridad
ocurrieron a los 567 031 ms. Los 49,6 s entre aceptación
y cierre descartan el agotamiento íntegro del plazo
ordinario de espera de Codex de 210 s. Los recibos no
permiten reconstruir las esperas de aprobación,
cancelaciones, errores de RPC o excepciones del worker.

El observador de la aplicación ya emitía
`app-server-wait`, `app-server-wait-failed`,
`app-server-error` y `app-server-correlation`. El
arnés de ese intento conservaba el terminal si se
observaba y omitía estas categorías. El controlador
encontró la página inactiva y sin worker, verificó los
archivos y cerró la ventana. El detalle que terminó el
worker no sobrevivió en el recibo. Los dos
`agent-command success=false` eran comprobaciones
compuestas de cwd, estado y código. No acreditan el
programa ni la causa del fallo. Bind/Lower se observó
a los 549 750 ms. La evidencia conservada no permite
atribuir el cierre a los diálogos por POST.

### Consentimiento y procedencia automática

La vista Codex Agent muestra la cuenta conectada y el
plan localmente. El consentimiento deja visibles el
proveedor, la raíz y el modelo, las categorías de datos,
las operaciones, los riesgos ambientales de Windows y
la revocación. Caduca como máximo a los 30 minutos.
**Review each POST (diagnostics)** empieza desactivado.
Una capacidad adicional concreta permite autorizar
una nota en README cuando la sesión empezó sin ese
permiso. Se coteja la revisión original al escribir.
Una raíz diferente requiere su propia admisión. El
envío se interrumpe al encontrar contenido sin fuente
acreditable, también con la revisión diagnóstica activa.

El relay conserva la validación de cuenta, proveedor,
consentimiento, NTFS, perfil, leases, hilo, turno,
modelo, esfuerzo e historial. Construye el cuerpo
saliente desde instrucciones del host, texto de
Workbench, esquemas de las operaciones acotadas y
resultados atribuibles. Los metadatos auxiliares,
definiciones de herramientas y andamiaje de contexto
generados por Codex quedan locales. El relay compara
cada continuación con el prefijo de Codex y los
resultados recibidos del proveedor y de las operaciones
ligadas al turno. Una huella coteja el cuerpo exacto
proyectado antes de escribir. La huella no sustituye
la procedencia.

Las herramientas dinámicas v2 ofrecen lectura del
inventario medido, Bind/Lower, Run, una revisión
acotada del README y comprobaciones fijas de Python y
Git. El proceso de credenciales conserva la edición
del README y la coteja por revisión. Los dos SID
aislados reciben lectura sobre el proyecto. Bind/Lower,
Run y las comprobaciones de proceso conservan el Job
aislado y carecen de ruta al proveedor. La sesión
ordinaria de D1 conserva su expediente y reserva de
un solo turno. La conexión persiste en Workbench
durante la sesión. Workbench mantiene en memoria los
tokens renovables y guarda con DPAPI de usuario el
registro verificado y el identificador estable del host.
Recordar la cuenta entre reinicios con un token
renovable persistente requeriría una decisión separada
sobre almacenamiento, caducidad y revocación al cerrar.
Se conserva el contrato de credenciales vigente.

Los diagnósticos nuevos identifican decisión de contenido,
espera de revisión, estado de herramienta, código
estructurado del app-server, interrupción, resultado Qt y
cierre del worker. Se excluyen cuerpos, instrucciones,
salidas completas, tokens y cabeceras sensibles.

### Candidato y calificación

El constructor canónico congeló
`PyxCybSim-1.2.0-d1-ux-rc4` desde
`4581913e2261149c0e0abd22e95acdcf852b92d2`.
El ZIP pesa 203 960 124 bytes y su SHA-256 es
`2719c1682a7e92493e095db38149d45dc7972e5a7a2aa25e4ff1af56172d933a`.
El manifiesto coteja 17 994 miembros. La receta
`packaging/p1_d1_ux_overlay.json` enumera 11 cambios
y un alta respecto de `PyxCybSim-1.2.0-d1-siwc-rc3`.
Los 657 componentes nativos y las fuentes científicas
conservan sus bytes. Se verificaron el arranque con el
Python embebido fuera del checkout, la extracción y la
equivalencia antes y después de la prueba instalada.

El primer empaquetado de UX se detuvo al detectar
la edición simultánea del borrador de este informe.
El siguiente build se ejecutó con el árbol limpio.
Los dos invitados del candidato intermedio de UX
acreditaron cinco POST y el terminal de Codex. El
observador de prueba de esos dos ensayos no exponía
`effective_model` y Qt registró `agent_failed`
después del terminal. El arnés final usa el `_Receipt`
del producto y exige también estado `completed` en
Qt. La sonda nativa del resumen mostró que Codex
serializa `content` y `encrypted_content` nulos.
El candidato final admite esos marcadores vacíos y
coteja el resumen con la salida observada. Un valor
opaco no nulo interrumpe el envío.

El invitado `ce3e8620` de UX RC3 recibió los cinco
POST y mostró `completed` en la interfaz. El arnés
agotó su espera de retirada del worker. La sonda
reprodujo el orden en que `AgentPage.poll` podía recibir
el resultado y detener el temporizador antes de
observar `worker.closed`. RC4 conserva el sondeo para
D1 hasta que el cierre se confirma. Las sesiones
reutilizables conservan su comportamiento inactivo.
El arnés instalado introduce una demora de cierre de
350 ms y conserva el recibo saneado también al fallar.
Esta carrera queda registrada por separado del
resultado autenticado incompleto de noviembre.

| Comprobación | Código y recibo |
| --- | --- |
| `env_check.py` e imports aislados en `om_env` | 0 ambos. `p1_d1_ux_env_170140.log` y `p1_d1_ux_imports_170141.log`. |
| `run_tests.py --scope sandbox` para SIWC, relay, Windows, A1, empaquetado y Workbench nativo | 0. 192 aprobadas. `pytest_sandbox_tests_test_codex_d1_recovery.py_tests_test_codex_responses_route.py_tests_test_codex_siwc_nativ_171157.log`. |
| Sonda de resumen con Codex 0.167.1 y Responses sintético | 0. `p1_d1_ux_wire_summary_fixed_165401.log`. |
| Reproducción IPv4 instalada de la carrera en UX RC3 | 1 en el supervisor. Cinco POST y estado Qt completado. `p1_d1_ux_rc3_ipv4_170538.log`. |
| Sonda del sondeo y cierre de Workbench antes y después del arreglo | 0. `p1_d1_ux_cleanup_timer_171157.log`. |
| `build_release_candidate.py --d1-only` y verificación del delta | 0. `release_PyxCybSim-1.2.0-d1-ux-rc4_*.log` y `p1_d1_ux_rc4_archive_171726.log`. |

Los recibos del invitado, capturas nativas, comandos y
huellas de la campaña se conservan en
`notes/agent-runs/2026-11-26/p1-d1-ux-recovery/`.

### Resultado instalado y revisión independiente

**PASS offline del candidato UX RC4.** Windows Sandbox
ejecutó Codex 0.167.1 sobre la copia externa con red
exterior deshabilitada y Responses en loopback. En cada
invitado el inicio simulado y el turno usaron el binding
de la misma ventana. La autoridad pasó de pendiente a
autenticada antes del consentimiento y de la única
reserva sintética.

Cada turno tuvo cinco POST admitidos automáticamente,
cinco terminales `response.completed` correlacionados,
un `turn/completed` de Codex y un resultado `completed`
en Qt. Hubo una autorización de proyecto por invitado y
cero diálogos por POST. En IPv4, el autor del fixture
incluyó la edición del README en la autorización inicial.
En IPv6, la sesión empezó en sólo lectura y el fixture
aprobó después el anexo concreto mostrado por Workbench.
Ambos invitados procesaron 62 señales del temporizador
de Qt mientras el segundo intercambio seguía en curso.
El worker confirmó el cierre tras la demora sintética.

Codex invocó Bind/Lower y Run mediante el SID científico,
anexó la nota y ejecutó las comprobaciones fijas de Python
y Git. El controlador comprobó el binding al módulo de la
copia, los cuatro casos, el árbol, el editor y el diff, y
solicitó la exportación en Monitor. Se obtuvo **Review only**
para el README. Se cotejaron los cinco CSV de cada invitado
con P1-C, con 56 filas de observaciones y cuatro de dosis,
AUC, Cmax y Tmax. Las diez tablas coinciden byte a byte.

El cambio de proyecto revocó el consentimiento anterior
y la raíz nueva quedó fuera del agente provisionado. Una
continuación fuera de alcance se rechazó tras el primer
envío legítimo del fixture. Cancelación, revocación,
rechazo explícito, caducidad de la revisión con plazo de
prueba y pérdida del broker se distinguieron en los recibos
y dejaron cero escrituras. Ambos invitados revocaron la
sesión y cerraron con inventario vacío y equivalencia de
payload tras el ensayo.

| Comprobación | Código y recibo |
| --- | --- |
| RC4 instalado en IPv4 | 0. Invitado `d1-first-sign-in-v4-8a528e44`. `p1_d1_ux_rc4_ipv4_171726.log`. |
| RC4 instalado en IPv6 y ampliación concreta | 0. Invitado `d1-first-sign-in-v6-bf5a9204`. `p1_d1_ux_rc4_ipv6_172022.log`. |
| Cotejo de los recibos con `audit_guest.py` | 0 ambos. `p1_d1_ux_rc4_receipts_ipv4_172022.log` y `p1_d1_ux_rc4_receipts_ipv6_172335.log`. |
| Paridad con `compare_export.py` | 0 ambos. `p1_d1_ux_rc4_parity_ipv4_172021.log` y `p1_d1_ux_rc4_parity_ipv6_172335.log`. |
| `check_notes_lifecycle.py` y `git diff --check 1a37fd5` | 0 ambos. `p1_d1_ux_closure_lifecycle_172507.log` y `p1_d1_ux_closure_git_172505.log`. |

Las capturas nativas `project-consent.png` y
`codex-agent-completed.png` están en `evidence/screenshots/`
de los dos invitados. El mismo directorio de IPv6 contiene
`scope-expansion.png`. Los timestamps por POST, huellas y
terminales están en `same-window-runtime.jsonl`.

La revisión de solo lectura con **Astra Ultra**
(`gpt-6.2-astra`, esfuerzo `ultra`) cotejó ZIP, manifiesto,
alcance de salida, ACL de los descendientes, cierre Qt y
recibos de ambos invitados. Confirmó **PASS offline**.
La compatibilidad de la petición proyectada con el proveedor
oficial aún requiere un ensayo autorizado. La fase registró
cero OAuth real y cero inferencia externa. El D1 autenticado
histórico conserva **PARTIAL** y su cupo agotado.

## L. UX final y ciclo de conexión de D1

### Implementación y alcance

El diálogo inicial muestra la cuenta, el nombre del proyecto, el proveedor,
el modelo, las operaciones principales y la duración. **Detalles y privacidad**
contiene la ruta absoluta, las dependencias, el destino, el alcance de lectura
y los riesgos ambientales de Windows y del escritorio compartido WinSta0.
Los textos siguen el idioma efectivo de Qt. La aprobación de una nota muestra
el diff, el texto añadido, la versión anterior y la propuesta. Workbench coteja
la revisión y la identidad de `README.md` antes de escribir un único anexo.

La conexión de cuenta usa cuatro horas de inactividad por defecto y admite
pasos de treinta minutos. La actividad explícita reinicia el reloj. El
supervisor de Workbench procesa el vencimiento incluso con Assistant oculto
y permite terminar el turno activo. Los sondeos y las continuaciones
mantienen el último instante de actividad del usuario. El consentimiento
pertenece a una sesión compatible del proyecto y queda sujeto a sus comprobaciones
de cuenta, perfil, hilo, alcance, revocación y vigencia.

**Mantener conectado** es una preferencia local de Qt. Workbench conserva
por separado el último grant renovable verificado con DPAPI del usuario,
ACL y bloqueo exclusivo de la ubicación. La memoria del host contiene el
bearer activo. La reapertura valida la renovación con el cliente emitido
y el host estable. El nuevo proceso solicita consentimiento para el
proyecto. Seleccionar una duración finita retira la copia persistida y
preserva la conexión activa en memoria. El cierre de sesión revoca el grant
y retira la autoridad local.

El sondeo previo al consentimiento usa un proyecto vacío, los dos SID
provisionados y un relay sin destino de inferencia. El primer Job autorizado
mide los permisos efectivos de la copia y el relay vuelve a comprobarlos
en cada salida. El Scientific Worker conserva su SID y el canal de datos
acotado. Se mantienen las declaraciones maestras y su semántica, incluida
`K[dest, origin]`. La revisión de cada POST permanece disponible solo como
diagnóstico opcional.

### Candidato congelado y regresiones

`PyxCybSim-1.2.0-d1-final-rc4` se construyó con el constructor canónico,
desde `c06f91d669642620d785b9f1dcdb6504cfe41a43` y la base congelada
`PyxCybSim-1.2.0-d1-ux-rc4`. El ZIP tiene 204 079 805 bytes y SHA-256
`009530b060c6ef42e101e3e7e56a75b6e0f0abc14fe37714848a26df15ebe81b`.
El manifiesto portátil tiene SHA-256
`72e13c3784a509169578b97186aee276844c692484f7b5e934cbf79091403b4e`.
La auditoría verifica los 17 997 archivos y la equivalencia de los componentes
nativos y científicos frente a la base. La extracción y el smoke del producto
arrancaron con Python embebido, fuera del checkout y de Conda.

Se conservaron los candidatos intermedios. El diagnóstico de RC1 midió el
permiso DELETE del ancla de volumen y confirmó la protección de las carpetas
con entrada en un directorio padre. RC2 corrigió esa comprobación y protegió el
grant renovado si falla su actualización en memoria. RC3 reutilizó la ACL
privada existente para el proyecto vacío del catálogo. El diagnóstico
instrumentado de RC2 se conserva por separado bajo `p1-d1-final-diag/`.
RC4 corrige el contraste de las casillas que mostraron las capturas oscuras
de RC3 y añade una regresión sobre el texto renderizado.

La batería `p1_d1_final_rc4_regressions_193519.log` ejecutó 210 pruebas
favorables, 18 omitidas por sus condiciones y código 0. Los recibos del
constructor y el cotejo del ZIP están en `notes/agent-runs/2026-11-26/`.
El ejecutor de fases, los contratos de instalación y los informes P1-A,
P1-B y P1-C siguen siendo las referencias de su alcance.

Si el proveedor rota una credencial y la respuesta se pierde, Workbench
bloquea la renovación del valor anterior y solicita retirarlo. La
revocación confirmada de ese valor deja indeterminado el estado de un
sucesor que el host nunca recibió. La superficie ambiental y WinSta0
siguen bajo los riesgos residuales ya aceptados para el perfil ordinario.
Las incidencias históricas del renderizador matemático y
`RDX3-RESULT-PROVENANCE-01` conservan registros independientes.

### Evidencia instalada offline

| Control | Evidencia del RC4 final |
| --- | --- |
| IPv4 con Codex 0.167.1 | `d1-first-sign-in-v4-79385f2c`, código 0. Diálogo en inglés, tema claro y cambio de 4 h a 4 h 30 min durante el turno. |
| IPv6 con Codex 0.167.1 | `d1-first-sign-in-v6-c04523a2`, código 0. Diálogos en español, tema oscuro, escala efectiva 1,5625 y una aprobación concreta del README. |
| Cuenta persistente | Reinicio con proceso distinto, rechazo concurrente de un segundo host, rotación, nueva autorización de proyecto y retirada del opt-in. Vencimiento y revocación con Assistant oculto. |
| Consentimiento y POST | Un consentimiento de proyecto y cinco POST automáticos por invitado, con cero diálogos de protocolo. Se probó la denegación de contenido ajeno, la cancelación, la revocación, el plazo de revisión y la pérdida del broker. |
| Ejecución científica y editor | Bind/Lower y Run bajo SID científico, cuatro casos, Monitor, exportación, Python, Git, sincronización de editor, árbol y diff. El instalado mostró Review only y los tests de escritorio cubrieron Undo seguro y conflictos. |
| Paridad P1-C | Cinco tablas por invitado iguales byte a byte. Observaciones 56 filas, dosis 4 filas y 4 filas por métrica AUC, Cmax y Tmax. |
| Cierre y revocación | Sin procesos de los actores, excepciones WFP, servicio ni cuentas temporales remanentes. Inventario final de Windows Sandbox vacío. |
| Lanzador anterior a OAuth | `d1-rehearsal-v4-ed8f6f3a`, código 0. Llegó a **Continue with ChatGPT** mediante `--codex-siwc-d1`. Recibo `no_dispatch`, cero reservas, cero `turn/start`, cero POST y cierre del invitado. |

Los recibos y capturas Qt están en
`notes/agent-runs/2026-11-26/p1-d1-final/`. Los wrappers registraron código 0
en `p1_d1_final_rc4_archive_193923.log`, `p1_d1_final_rc4_v4_193929.log`,
`p1_d1_final_rc4_v6_194119.log` y `p1_d1_final_rc4_rehearsal_194325.log`.
Los cotejos `p1_d1_final_rc4_receipts_ipv4_194354.log`,
`p1_d1_final_rc4_receipts_ipv6_194533.log`,
`p1_d1_final_rc4_parity_ipv4_194353.log` y
`p1_d1_final_rc4_parity_ipv6_194534.log` completaron con código 0.
`p1_d1_final_rc4_env_194206.log` y `p1_d1_final_rc4_imports_194205.log`
confirman Python de `om_env` e imports aislados dentro del worktree.

**Dictamen de la puerta A, 26-11-2026. PASS offline.** La revisión de solo
lectura con Astra Ultra (`gpt-6.2-astra`, esfuerzo `ultra`) cotejó la
huella en los tres invitados, los recibos de permisos, el ámbito de
salida, las capturas Qt, la recuperación de cuenta, los cierres y las
diez tablas. El ensayo del lanzador recuperó un error transitorio de
entrada al canal de Windows Sandbox y cerró con `no_dispatch`. La
revisión confirmó que la puerta A quedó satisfecha para este ZIP.

El piloto autenticado usa una copia externa nueva de
`models/models_py/two_comp_depot.modelspec` y
`experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec`.
La instrucción de `p1-d1-final/live-task.txt` se midió antes de la
reserva con SHA-256
`b7d08f3bef5b84f60a2c64b9debf9bceae3deedaa8b4ce87408a77b4d62909eb`.
El cupo nuevo de esta autorización conserva 1 de 1 antes de abrir B.

### Puerta B. Único turno autenticado

**26-11-2026 · PARTIAL. Cupo 0 de 1.** El invitado
`d1-live-v4-686df02f` usó el ZIP calificado. Workbench acreditó el login
oficial interactivo, el derecho del plan y el modelo del catálogo
`gpt-6.1-sol` con esfuerzo predeterminado `low`. El autor consintió el
proyecto en una conversación nueva a cuatro horas de inactividad y habilitó
el anexo acotado de README en ese consentimiento. La revisión de cada POST
quedó desactivada. La política se aplicó sin diálogos de protocolo.

El controlador creó la copia externa `TwoCompDepotWorkingCopy` con el
módulo `models.models_py.two_comp_depot_working_copy`. Comprobó las dos
declaraciones, el vínculo al módulo generado y un Git base limpio
(`28390b16e687b50e81c9a25413028866df97a407`).
`copy-baseline.json` contiene los hashes del inventario y del control Git.

| Fuente | SHA-256 |
| --- | --- |
| Modelo maestro instalado | `0a11a02f1cc6d74cc201fa2dcbbf5ecf31e0b41afb1ab27ddd46154eb225f4ba` |
| Experimento maestro instalado | `55e03745125d5225e294c80bd16b18294ae3e20e1ea4e973a46d4817e7f144c1` |
| Modelo de la copia | `9ebdd1cbfb4e0f63343f3c14ef4dca1278c38e1d1b1a1c1902e1a59849879b06` |
| Experimento de la copia | `b2beafed12f132f545736d197fc64fa92e73d24990fb84c3fc9fcafd11d503f6` |
| Python generado de la copia | `0bb618c2148a2e70545d670aee199a0bcf62015285e1cca6e43d0cdbe7da8d6d` |

| Evidencia | Resultado autenticado |
| --- | --- |
| Reserva e inferencia | Una reserva, un `turn/start` aceptado y un POST remoto. El recibo `ef00497694b56279` correlaciona HTTP 200, `response.completed` y el modelo efectivo `gpt-6.1-sol`. |
| Integridad de salida | 17 717 bytes aprobados automáticamente y escritos con SHA-256 `6c73dd6580774096a80c9823e23437df633ec56cc928e3574bb9a61fe607c942`. |
| Continuación | El relay denegó localmente la petición `35b65a42481e486d` con `scope_denied` y HTTP 403. Los recibos acreditan cero escrituras para esa petición. |
| Terminal Codex y Qt | `turn_events` devolvió RPC `-32600` 16 ms después de la denegación. Quedó sin acreditar `turn/completed`. Qt registró `agent_failed`, cero cambios y el worker del agente quedó cerrado. |
| Herramientas y ciencia | Cero lecturas por el agente, cero Bind/Lower y Run y cero comprobaciones Python o Git acreditadas desde Codex. El controlador tampoco ejecutó ciencia. Cuatro casos, exportación y paridad quedan acreditados únicamente en los ensayos instalados con proveedor sintético. |
| Edición y recuperación | README, declaraciones, módulo y control Git íntegros. El controlador comprobó editor y árbol. El turno quedó sin una modificación que se pudiera cotejar mediante diff o recuperar. |
| Revocación y limpieza | Consentimiento revocado, logout confirmado y perfil de navegador retirado. Equivalencia del payload posterior al turno, cierre de procesos, retirada de excepciones y filtros WFP, servicio y cuentas. Inventario final vacío. |

El rechazo se localizó en la admisión local de la continuación. El
filtro de exportación del controlador omitió el subcódigo saneado
`reason` de `d1-post-policy` que emite Workbench. La evidencia
conservada permite identificar la capa y la denegación general. La regla
exacta queda indeterminada. Se añadió ese campo al arnés de exportación
después del cierre. Los recibos originales y el producto congelado
conservan su contenido.

El producto devolvió código 0 tras el cierre Qt, el controlador código 3
al quedar sin terminal satisfactorio y el supervisor código 1. El cotejo
offline de los recibos terminó con código 0 en
`p1_d1_final_rc4_authenticated_receipts_195819.log`. El comando de
lanzamiento, sus códigos y la retirada de recursos están en
`p1_d1_final_rc4_live_194708.log` y en
`p1-d1-final/d1-live-v4-686df02f/evidence/`.

Astra Ultra (`gpt-6.2-astra`, esfuerzo `ultra`) revisó de solo lectura
la cuenta y el permiso, el primer envío, la denegación local y el
resultado de Codex. Confirmó **PARTIAL**, el modelo acreditado, la
limitación de diagnóstico, la integridad y la limpieza. El esfuerzo
`low` corresponde a la selección del catálogo. La evidencia del
proveedor acredita el modelo. El cupo del piloto de esta fase quedó
agotado con el único envío real.

El cotejo final de la denegación y el cierre y
`check_notes_lifecycle.py` devolvieron código 0, con recibos
`p1_d1_final_closure_receipts_200110.log` y
`p1_d1_final_closure_notes_200111.log`. La revisión de Git usó
`git diff --check` antes del commit documental local.

## M. Recuperación de alcance autenticado D1

### Diagnóstico y corrección

El turno autenticado histórico de la sección L conserva su dictamen
**PARTIAL**. Se acreditaron la identidad SIWC, el plan, el modelo
`gpt-6.1-sol`, un POST con HTTP 200 y `response.completed`, y un rechazo
local de la continuación. La exportación de aquel turno omitió
`d1-post-policy.reason`. El motivo concreto de la denegación histórica
queda indeterminado.

El nuevo arnés recupera el campo enumerado `reason`. En el RC4 final
congelado, Codex 0.167.1 y Responses sintético reprodujeron la misma
secuencia externa con un sobre de razonamiento de prueba. La primera
petición terminó en HTTP 200 y `response.completed`. La segunda se
rechazó en admisión con `siwc_d1_post_opaque_content`, HTTP 403 y
`upstream_write_started=false`. El app-server devolvió RPC `-32600`,
Qt notificó `agent_failed` y el worker cerró. El wrapper terminó con
código 1, esperado para la reproducción. Los recibos están en
`p1-d1-scope/d1-first-sign-in-v4-18bd4cff/evidence/same-window-runtime.jsonl`.
La prueba focal del código original reprodujo cinco denegaciones,
incluidas las variantes con arrays vacíos, `partial_answer`, razonamiento
y el resultado de herramienta en un bloque de texto.

`D1Provision.validate_post` permite cotejar provisionalmente un sobre
cifrado solo en un ítem directo de razonamiento. `D1TurnContent`
verifica que su valor y posición coincidan con la respuesta completada
del mismo turno. El relay construye un cuerpo nuevo con el resumen
visible y descarta el sobre. El proyector conserva `partial_answer`,
canoniza los arrays vacíos de texto y compara un bloque `input_text`
unitario con el resultado local exacto y su `call_id`. Un lote con
`call_id` repetidos queda invalidado antes de habilitar herramientas.
El prefijo original, las identidades de cuenta, modelo, hilo y turno,
el consentimiento y las comprobaciones de alcance efectivo, digest,
vigencia y revocación siguen requeridos antes de escribir. El arnés
exporta subcódigos y eventos saneados conforme a su lista de campos.

El protocolo fijado admite `partial_answer` y los campos de
razonamiento usados en los fixtures. La modalidad sin almacenamiento
puede devolver razonamiento cifrado. [Esquema de Codex 0.167.1](https://github.com/openai/codex/blob/rust-v0.167.1/codex-rs/protocol/src/models.rs#L911-L926) · [Responses sin almacenamiento](https://developers.openai.com/api/docs/guides/reasoning#preserve-reasoning-without-stored-responses).

### Candidato

| Identidad | Valor |
| --- | --- |
| D1 | `PyxCybSim-1.2.0-d1-scope-rc1` |
| Fuente | `ddf8f8d2e6a980c34ba932a87b72a732ca39c331` |
| ZIP | 204 080 362 bytes. SHA-256 `508c07583a4f5ce59ce538bd9245a06f8132ed628b7d238eae5c5a649d6fedd8`. |
| Manifiesto portátil | SHA-256 `37fb82c04c1fa083abb0d047ebc554bedbbec1cbd36d94e7666e9ce7aee04ed1`. |
| Manifiesto de entrega | SHA-256 `c87014a147fc270981c7397c44754d783d2bd348c13e81ff3895c2d8af810cc9`. |
| Delta del producto | Tres módulos de admisión y proyección, `BUILD-PROVENANCE.json` y `RECORD`. El cotejo verificó 17 997 entradas, incluidas 657 nativas y las declaraciones científicas. |

Se cotejaron los ZIP históricos `d1-final-rc4` y `d1-ux-rc4`
contra las huellas registradas. El constructor validó extracción y arranque
con Python embebido. El modelo maestro, la variante extendida, el binding
de la copia y la convención `K[dest, origin]` conservan su semántica.

### Calificación offline

Los logs indicados se guardan bajo `notes/agent-runs/2026-11-26/`.

| Control | Código y evidencia |
| --- | --- |
| `env_check.py` e imports aislados de `om_env` | 0 ambos. `p1_d1_scope_environment_201449.log` y `p1_d1_scope_imports_201454.log`. |
| Reproducción focal sobre el código de RC4 | 1 esperado. Cinco denegaciones reproducidas y quince pruebas favorables en `p1_d1_scope_rc4_reproduction_202156.log`. |
| Reproducción en instalación RC4 y Codex 0.167.1 | 1 esperado. `p1_d1_scope_rc4_installed_reproduction_202518.log`. |
| `run_tests.py` con Codex 0.167.1 | 244 pruebas favorables. Tres pruebas de GUI exigieron el backend Windows y terminaron con código 0 en la repetición nativa. `p1_d1_scope_regressions_native_203107.log` y `p1_d1_scope_gui_native_windows_203304.log`. |
| `build_release_candidate.py --d1-only --repackage-from` y auditoría | 0 ambos. `p1_d1_scope_rc1_build_203128.log` y `p1_d1_scope_rc1_archive_203708.log`. |
| D1 instalado, IPv4 | 0. `d1-first-sign-in-v4-5949d329`, `p1_d1_scope_rc1_installed_v4_203709.log`. |
| D1 instalado, IPv6 | 0. `d1-first-sign-in-v6-f70b6ce0`, `p1_d1_scope_rc1_installed_v6_203953.log`. |
| Cotejo de recibos saneados | 0 ambos. `p1_d1_scope_rc1_receipts_v4_203953.log` y `p1_d1_scope_rc1_receipts_v6_204241.log`. |
| Paridad de exportaciones P1-C | 0 ambos. `p1_d1_scope_rc1_parity_v4_203953.log` y `p1_d1_scope_rc1_parity_v6_204239.log`. |
| Ensayo del lanzador anterior a OAuth | 0. `d1-rehearsal-v4-e1a9bbb1`, `p1_d1_scope_rc1_rehearsal_204213.log`. |
| Integridad de la instrucción al pasar por Qt | 0. `p1_d1_scope_task_qt_roundtrip_204358.log`. |

En cada invitado Windows, Codex 0.167.1 utilizó el relay instalado
y un proveedor sintético en loopback. Ambos turnos acreditaron
nueve POST automáticos, nueve terminales Responses, un
`turn/completed` de Codex, Qt `completed` y cierre del worker.
El receptor calculó la huella de cada cuerpo recibido y la cotejó
con la decisión del relay. El contexto siguiente incorporó las dos
respuestas de razonamiento con el mismo resumen y valores opacos
distintos. En los nueve cuerpos salientes se comprobó la ausencia
del campo y de los dos valores opacos. La ejecución conservó el
historial atribuible en las continuaciones posteriores.

Hubo un consentimiento de proyecto por invitado y cero diálogos de
protocolo. IPv6 mostró una autorización específica para anexar la
nota al README. Las pruebas sintéticas acreditaron la denegación
`siwc_d1_content_tool` sin una segunda escritura, además de
cancelación, revocación, rechazo explícito y caducidad en el modo
diagnóstico. IPv6 cubrió la pérdida del broker y el reinicio de la
conexión. Las pruebas focales cubrieron el intercambio de sobres,
la modificación del historial, el resultado ajeno y las llamadas
de identidad ambigua. Las comprobaciones de Jobs, permisos, filtros,
cuentas y procesos cerraron con el inventario de invitados vacío.

Codex leyó los tres artefactos medidos, llamó a Bind/Lower y Run
bajo el SID científico, ejecutó Python y Git y solicitó la nota.
Los controladores verificaron la procedencia, el árbol, el editor,
el estado Git y el diff, y exportaron resultados desde Monitor.
En cada invitado se ejecutaron los cuatro casos LTI y coincidieron
byte a byte con P1-C las cinco tablas de observaciones, dosis, AUC,
Cmax y Tmax. Las capturas de consentimiento y resultado están en
`evidence/screenshots/` de los dos invitados. IPv6 incluye la
captura de la ampliación para README.

El lanzador con los insumos del piloto abrió la pantalla **Continue
with ChatGPT** en un invitado sin red y canceló la pantalla. Los
recibos `controller-terminal.json` y `budget-proof.json` acreditan
`no_dispatch`, cero reservas, cero turnos aceptados, cero escrituras
y ausencia de apertura del navegador. La huella SHA-256 de
`p1-d1-scope/live-task.txt` es
`01ee2947e8d30ee9e0ea7e077e4655d8cb16fd5d4ac48e3d1e58e7ec8b8d1ec2`.

**26-11-2026 · PASS offline.** Astra Ultra, con agente de revisión
configurado como `gpt-6.2-astra` y esfuerzo `ultra`, verificó en solo
lectura la corrección de `call_id`, el ZIP y su huella, los recibos
de ambos invitados, la paridad y el lanzador exacto. El dictamen
confirmó la puerta instalada y la integridad del cupo previo a
autenticación. El cupo de recuperación habilita un primer turno
y reserva el segundo para un fallo reproducible, corregido y
calificado con otra revisión independiente.

### Primer turno autenticado con Scope RC1

**26-11-2026 · PARTIAL.** Scope RC1 abrió SIWC en el invitado
`d1-live-v4-3f4c50fa`. Workbench confirmó el permiso del plan y
seleccionó `gpt-6.1-sol` con el esfuerzo predeterminado
`low`. El autor consintió una copia efímera nueva, cuatro horas
de inactividad y el anexo acotado de README. La revisión de cada POST
quedó desactivada. El hash de la tarea coincidió con el del ensayo.

| Control | Evidencia autenticada del primer intento |
| --- | --- |
| Reserva y proveedor | Una reserva y un `turn/start` aceptado. El POST `ea06e539dc8d6763` terminó con HTTP 200, `response.completed`, ID concordante y modelo efectivo `gpt-6.1-sol`. El relay aprobó 17 755 bytes con SHA-256 `a1747050842759b1627fd8123e7a45c6c41e32dbac0937cef7e3675c0231bbed`. |
| Continuación | Al recibir el terminal de Responses, Workbench registró `d1-tool-denied` con `unattributed_call`. La petición `8614dbf97a9cdc2f` recibió HTTP 403 `scope_denied` en admisión y el subcódigo `siwc_d1_content_tool`. El recibo acredita cero escrituras para esa petición. |
| Terminales y herramientas | RPC `-32600` en `turn_events`. Qt registró `agent_failed`, cero operaciones científicas o locales y cero cambios. El terminal de Codex quedó sin acreditar. El worker cerró con `cleanup_failed=false`. |
| Controlador y recuperación | Verificó estado Git y fuentes íntegras, editor y árbol. Registró cero ejecuciones científicas propias y el proyecto quedó sin cambios que recuperar o exportar. |
| Cierre | Revocación de proyecto y logout confirmados. Perfil de navegador retirado, equivalencia del payload, limpieza de procesos, servicio, filtros y cuentas y lista final de invitados vacía. |
| Consumo | Un turno consumido. El wrapper devolvió 1, el controlador 3 y el producto 0 tras cerrar. `p1_d1_scope_rc1_live_first_204517.log`. El cotejo saneado terminó con 0 en `p1_d1_scope_rc1_real_first_receipts_205637.log`. |

Astra Ultra verificó en solo lectura la cronología, el consumo y
el cierre. El subcódigo localiza el rechazo en la comprobación de una
`function_call`. El recibo agrupa validaciones de campos, contexto,
identificadores y argumentos. La subregla concreta del turno queda
indeterminada. El recibo permanece sin cuerpos ni datos de cuenta.

### Corrección para la contingencia

El contrato público de Responses admite `caller: {"type":"direct"}`
y `async: false` en una llamada directa. El Rust de Codex 0.167.1
representa la llamada del actor sin esos dos campos. El validador de
RC1 rechazaba el ítem original del proveedor cuando incluía cualquiera
de ellos. La prueba focal reprodujo cada campo y su combinación con
`siwc_d1_content_tool`. El invitado con RC1 congelado reprodujo
además el ciclo completo de la denegación con ambos campos y una
lectura válida del modelo autorizado. [Esquema Responses](https://developers.openai.com/api/reference/resources/responses/methods/retrieve) · [Tipo fijado de Codex](https://github.com/openai/codex/blob/rust-v0.167.1/codex-rs/protocol/src/models.rs).

El nuevo validador verifica el contexto directo y el indicador
síncrono y elimina ambos campos al comparar y reconstruir el
cuerpo autorizado. Conserva la coincidencia de nombre, `call_id`,
argumentos y resultado local. El contexto programático, el modo
asíncrono, los campos desconocidos y las operaciones fuera de
ámbito quedan denegados. El recibo distingue mediante constantes la
regla de llamada y si la validación se produjo sobre el ítem del
proveedor o sobre el eco de Codex.

El indicador asíncrono ausente o nulo se trata como síncrono y se
elimina junto con el valor booleano `false`. El entero `0` y
otros valores quedan denegados. El contexto de llamada ausente,
nulo o exactamente directo se normaliza sin retransmitirlo.

| Identidad de la contingencia | Valor |
| --- | --- |
| D1 | `PyxCybSim-1.2.0-d1-scope-rc2` |
| Fuente | `87f8a5f5823ece311280f8d4249846a7598ebf89` |
| ZIP | 204 080 731 bytes. SHA-256 `45dcb941c8cd328511565e738bc043ed755e1342c1e5c68d634cf5e33aada681`. |
| Manifiesto portátil | SHA-256 `e91454566053e567f522b54ef5eb5ae1b352d64d5a15c601ae3e5e0ca9467e5f`. |
| Manifiesto de entrega | SHA-256 `d926dc09d74a9de778ce3c2cafe5942ffc22c620bfe4dbff795f9f0c5b04ba53`. |
| Delta frente al RC1 | Proyección de contenido, diagnóstico de SIWC, procedencia del build y `RECORD`. La auditoría cotejó 17 997 entradas y confirmó la equivalencia de los componentes nativos y científicos. |

| Control de la contingencia | Código y evidencia |
| --- | --- |
| Reproducción RC1 individual y combinada en la batería focal | 1 esperado, tres rechazos y 34 pruebas favorables. `p1_d1_scope_rc1_tool_codec_red_210205.log`. |
| Reproducción instalada RC1 con ambos campos | 1 esperado. `d1-first-sign-in-v4-b1425e7c`, `p1_d1_scope_rc1_direct_call_reproduction_210027.log`. |
| Reproducción instalada RC1 con `caller` y con `async` por separado | 1 esperado en ambos. `d1-first-sign-in-v4-767ec537` y `d1-first-sign-in-v4-7cd8872a`, `p1_d1_scope_rc1_only_caller_210554.log` y `p1_d1_scope_rc1_only_async_210726.log`. |
| Focal RC2 | 0, 46 pruebas favorables. `p1_d1_scope_rc2_tool_focused_210523.log`. |
| Regresión RC2 con Codex 0.167.1 y Qt | 256 pruebas favorables. Las tres pruebas que requieren Qt Windows pasaron en el proceso nativo dedicado, código 0. `p1_d1_scope_rc2_regressions_native_210554.log` y `p1_d1_scope_rc2_gui_native_windows_210908.log`. |
| Constructor canónico y cotejo de los ZIP | 0 ambos. `p1_d1_scope_rc2_build_210702.log` y `p1_d1_scope_rc2_archive_211359.log`. |
| RC2 instalado en IPv4 | 0. `d1-first-sign-in-v4-aa79f00e`, `p1_d1_scope_rc2_installed_v4_211400.log`. |
| RC2 instalado en IPv6 | 0. `d1-first-sign-in-v6-6ac4c422`, `p1_d1_scope_rc2_installed_v6_211613.log`. |
| Recibos y paridad RC2 IPv4 | 0 ambos. `p1_d1_scope_rc2_receipts_v4_211618.log` y `p1_d1_scope_rc2_parity_v4_211615.log`. |
| Recibos y paridad RC2 IPv6 | 0 ambos. `p1_d1_scope_rc2_receipts_v6_211851.log` y `p1_d1_scope_rc2_parity_v6_211850.log`. |
| Ensayo exacto de la contingencia anterior a OAuth | 0. `d1-rehearsal-v4-64eccb1c`, `p1_d1_scope_rc2_rehearsal_211825.log`. |

Las tres reproducciones instaladas conservaron HTTP 200 y
`response.completed`, `unattributed_call`, la denegación local
`siwc_d1_content_tool` con HTTP 403 y RPC `-32600`. En cada
invitado se comprobó el cierre. Los recibos de la contingencia
se guardan en `notes/agent-runs/2026-11-26/p1-d1-scope-contingency/`.

RC2 completó ocho POST sintéticos por familia, uno por decisión
automática, con las huellas concordantes en el receptor. Codex invocó
las tres lecturas, Bind/Lower, Run, Python, Git y el anexo al README.
El receptor verificó la proyección del contexto y la exclusión del
sobre cifrado y los indicadores de llamada. Se acreditaron un
consentimiento por proyecto, cero diálogos de protocolo, una
autorización específica de edición en IPv6 y los terminales completos.
En cada familia, las cinco tablas de los cuatro estudios LTI
coincidieron byte a byte con P1-C. Monitor, exportación, editor, árbol,
diff y Review only quedaron documentados en sus recibos.

Los tres negativos de herramientas se denegaron con los subcódigos
`siwc_d1_content_tool_artifact`, `siwc_d1_content_tool_caller` y
`siwc_d1_content_tool_async`, con origen `provider_item`. Cada
continuación registró cero escrituras y cero herramientas ejecutadas.
También se verificaron cancelación, revocación, cambio de proyecto,
pérdida del broker en IPv6, ACL y retirada de procesos, filtros,
servicio y cuentas. Ambos inventarios finales quedaron vacíos.

**26-11-2026 · PASS offline de la contingencia.** Astra Ultra,
con agente configurado como `gpt-6.2-astra` y esfuerzo `ultra`,
confirmó la normalización, las reproducciones de los dos campos
por separado y juntos, los positivos y negativos instalados,
la paridad, el consentimiento y la limpieza de IPv4 e IPv6.
El ensayo exacto comprobó la tarea medida, el ZIP, la fuente y
el bloqueo común de campaña. Cerró con `no_dispatch`, cero
reservas, cero turnos, cero POST, navegador sin abrir e inventario
vacío. El recibo del turno RC1 conserva `spent`, con un solo
turno de contingencia disponible al abrir la puerta autenticada.

### Segundo turno autenticado con Scope RC2

**26-11-2026 · PARTIAL.** El invitado `d1-live-v4-7a16b8b5`
autenticó la cuenta, comprobó el plan y seleccionó
`gpt-6.1-sol` con el esfuerzo predeterminado `low`. El autor
consintió el nuevo proyecto efímero con cuatro horas de inactividad,
el anexo acotado al README y cero diálogos de protocolo.

| Control | Evidencia autenticada del segundo turno |
| --- | --- |
| Reserva y proveedor | Una reserva, un `turn/start` aceptado y un POST. `b1f5196360ffd288` correlacionó HTTP 200, `response.completed`, ID concordante y el modelo efectivo `gpt-6.1-sol`. El relay aprobó 17 755 bytes con SHA-256 `7d9f7b7b0a17c9e6b863bd11ba8d1233c02299c6ec3c34c8a98d0479abeef31e`. |
| Denegación de continuación | `443aac5a4509f62a` registró HTTP 403 `scope_denied` con `siwc_d1_content_tool_fields` y origen `provider_item`, con cero escrituras y sin abrir conexión para esa petición. Workbench había registrado `unattributed_call` al cerrar Responses. |
| Codex, Qt y herramientas | RPC `-32600` en `turn_events`, sin `turn/completed`. Qt `agent_failed`, cero cambios y cierre del worker acreditado. Cero operaciones de lectura, Bind/Lower, Run, Python, Git o nota ejecutadas por el agente. |
| Controlador y ciencia | Verificó árbol, sincronización del editor, integridad de la copia y control Git. Registró cero ejecuciones propias y cero exportaciones. La paridad de los cuatro casos queda acreditada en los dos ensayos instalados sintéticos. |
| Revocación y cierre | Consentimiento revocado, logout confirmado, perfil de navegador retirado y autoridad cerrada. Equivalencia de payload posterior, retirada de procesos, filtros y excepciones WFP, servicio y cuentas. Inventario final vacío. |
| Códigos y presupuesto | `p1_d1_scope_rc2_live_contingency_212045.log`. Host 1, controlador 3, producto 0 tras cerrar y recibo `spent`. El cotejo saneado terminó con código 0 en `p1_d1_scope_rc2_contingency_receipts_212857.log`. |

`_conversation_item` valida el ítem `function_call` observado
en el SSE antes de comparar el eco de Codex. La rama acreditada
cubre una o más claves ajenas a la lista del proyector, un
`encrypted_content` no nulo, o ambos. El recibo permite ubicar
esa rama, con el nombre concreto del campo indeterminado.

Astra Ultra (`gpt-6.2-astra`, esfuerzo `ultra`) verificó en
solo lectura ambos resultados y confirmó **PARTIAL** con dos
recibos `spent`. La copia conserva los hashes de las declaraciones
maestras y de los tres insumos de la copia indicados en la
sección L. Ambos recibos acreditan un terminal de Responses y
el bloqueo de la continuación antes de escribir, con el trabajo
científico, Python, Git y la edición pendientes de evidencia real.
El esfuerzo `low` es el seleccionado en el catálogo.

Los riesgos residuales de WinSta0 y del entorno Windows siguen
los términos aprobados de P1-A. El renderizador matemático y
`RDX3-RESULT-PROVENANCE-01` conservan registros independientes.

### Ampliación de la autorización

El autor autorizó un turno adicional después del segundo
resultado. La autorización original registra dos turnos consumidos.
La ampliación habilita un solo turno pendiente y conserva la
puerta offline, la revisión independiente, el alcance del proyecto
y el consentimiento interactivo.

### Recuperación del transporte de llamadas de Codex 0.167.1

El código de protocolo fijado define `encrypted_function_args` como lista
opcional de cadenas y prueba que `[]` se conserva en el ciclo de
deserialización y serialización. La misma representación de llamada
admite un sobre opcional y el campo de metadatos del runtime. [Tipo
de llamada fijado](https://github.com/openai/codex/blob/rust-v0.167.1/codex-rs/protocol/src/models.rs#L1063-L1088)
· [Prueba del array vacío](https://github.com/openai/codex/blob/rust-v0.167.1/codex-rs/protocol/src/models.rs#L3261-L3273).

En RC2 instalado, tres proveedores sintéticos por separado incluyeron
un array `encrypted_function_args` vacío, un objeto de metadatos
literalmente vacío y un sobre en el ítem de llamada del proveedor.
Los tres reprodujeron `siwc_d1_content_tool_fields` con origen
`provider_item`, HTTP 403 local antes de escribir, RPC `-32600`
y cero herramientas. Los tres llegaron a esa regla después de
HTTP 200 y `response.completed`. La reproducción acota una
incompatibilidad con formas que admite el runtime fijado. El campo
concreto del turno real RC2 queda indeterminado.

La proyección admite los dos campos vacíos o nulos y los excluye del
cuerpo saliente. El sobre no vacío se admite solo en el ítem de llamada
original de un SSE completado y correlacionado. La operación se autoriza
mediante el nombre, el identificador de llamada y los argumentos en claro,
cotejados con el RPC del turno y con el inventario de Workbench. El
sobre se descarta sin descifrarlo y el relay conserva su entrega
original del SSE a Codex local. La prueba distingue esa entrega
entrante de la continuación saliente. El preflight conserva el rechazo
de cualquier sobre no nulo en el POST del actor. Los argumentos
cifrados poblados, los metadatos poblados y las llamadas programáticas,
asíncronas o ambiguas se deniegan. [Manejo del sobre en Codex
0.167.1](https://github.com/openai/codex/blob/rust-v0.167.1/codex-rs/protocol/src/models.rs#L1263-L1299).

Workbench guarda únicamente el subcódigo y el origen de una
denegación estructural. La continuación conserva el origen del ítem
validado y la regla concreta. El registro excluye los valores de los
campos, los argumentos y el cuerpo de la solicitud.

| Identidad del turno adicional | Valor |
| --- | --- |
| Candidato D1 | `PyxCybSim-1.2.0-d1-scope-rc3` |
| Fuente | `f16c5c6199f307aa3205848dc1f7f987806d6f5f` |
| ZIP | 204 081 022 bytes. SHA-256 `b003a24eab13d2195619f4776bffacdcdf7f9dfe63f1eaa2e774a6a28ad39d00`. |
| Manifiesto portátil | SHA-256 `609721269a143bfb7aa4a9e7407d97e8b53ebe7290ecc5e4fc4ecc077f65ecc1`. |
| Manifiesto de entrega | SHA-256 `aa96639e83fd982cafc2651178829f6403462fcbd821df79c6a89dc0b1dc801c`. |

| Control | Código y evidencia |
| --- | --- |
| Reproducción unitaria RC2 | 1 esperado, tres rechazos y 46 pruebas favorables. `p1_d1_scope_rc2_wire_unit_red_213444.log`. |
| Reproducción instalada RC2 con args vacíos | 1 esperado. `d1-first-sign-in-v4-5a3a1d93`, `p1_d1_scope_rc2_wire_arguments_red_213348.log`. |
| Reproducción instalada RC2 con metadatos vacíos | 1 esperado. `d1-first-sign-in-v4-ee5bfe00`, `p1_d1_scope_rc2_wire_metadata_red_213457.log`. |
| Reproducción instalada RC2 con sobre entrante | 1 esperado. `d1-first-sign-in-v4-7f17bee5`, `p1_d1_scope_rc2_wire_ciphertext_red_213616.log`. |
| Focal RC3 y regresión seleccionada con runtime nativo | 0. 64 focales y 277 pruebas en la regresión. `p1_d1_scope_rc3_provider_focused_213930.log`, `p1_d1_scope_rc3_final_regressions_214052.log` y `p1_d1_scope_rc3_final_gui_native_214216.log`. |
| Construcción, extracción, arranque y cotejo de ZIP | 0 ambos. `p1_d1_scope_rc3_build_214003.log` y `p1_d1_scope_rc3_archive_214627.log`. El delta frente a RC2 se limita a dos módulos de proyección y diagnóstico, procedencia y `RECORD`. |
| RC3 instalado en IPv4 | 0. `d1-first-sign-in-v4-24ddf1ec`, `p1_d1_scope_rc3_installed_v4_214627.log`. |
| RC3 instalado en IPv6 | 0. `d1-first-sign-in-v6-ae092563`, `p1_d1_scope_rc3_installed_v6_214856.log`. |
| Recibos y paridad IPv4 | 0 ambos. `p1_d1_scope_rc3_receipts_v4_214856.log` y `p1_d1_scope_rc3_parity_v4_214855.log`. |
| Recibos y paridad IPv6 | 0 ambos. `p1_d1_scope_rc3_receipts_v6_215115.log` y `p1_d1_scope_rc3_parity_v6_215115.log`. |
| Ensayo exacto anterior a OAuth | 0. `d1-rehearsal-v4-e388ae2e`, `p1_d1_scope_rc3_rehearsal_215116.log`. |
| Entorno e imports de cierre | 0 ambos en `om_env`. `p1_d1_scope_rc3_closure_env_214948.log` y `p1_d1_scope_rc3_closure_imports_214949.log`. |

Los invitados con RC3 registraron ocho POST sintéticos correlacionados
con las huellas del receptor y los terminales de Responses. Se
acreditaron `turn/completed`, Qt `completed` y cierre del worker.
El receptor recibió los argumentos en claro y los resultados de
herramienta previstos. Comprobó la exclusión de las decoraciones
de llamada y los sobres en los ocho cuerpos. Se completaron las
tres lecturas medidas, Bind/Lower, Run, Python, Git y la edición
acotada. Hubo un consentimiento por proyecto, cero diálogos de
protocolo y una autorización de anexo concreta en IPv6.

Los seis casos de denegación de herramienta acreditaron el
subcódigo de `provider_item` antes del arranque de la herramienta
y de una segunda escritura. Los dos escenarios opacos adicionales
cubrieron argumentos cifrados poblados y metadatos poblados.
También se comprobó un sobre de proveedor de estructura inválida.
La prueba focal acreditó el rechazo del sobre reiterado por el
actor. Los cuatro casos LTI y las cinco tablas por invitado
coincidieron con P1-C. Se verificaron Monitor, exportación, editor,
árbol, diff, Review only, revocación y cierre con inventarios vacíos.
Las evidencias están en `p1-d1-scope-wire-recovery/`.

**26-11-2026 · PASS offline del turno adicional.** Astra Ultra
(`gpt-6.2-astra`, esfuerzo `ultra`) cotejó la fuente, el ZIP, los
tres escenarios de reproducción, ambas familias y la paridad.
El ensayo exacto conservó los dos recibos anteriores `spent`
y cerró con `no_dispatch`, cero reservas nuevas, cero POST y
navegador sin abrir. La tarea conserva el SHA-256 medido
`01ee2947e8d30ee9e0ea7e077e4655d8cb16fd5d4ac48e3d1e58e7ec8b8d1ec2`.

### Apertura de RC3 sin despacho y reapertura

El primer lanzamiento RC3, `d1-live-v4-e55674c4`, quedó
**BLOCKED antes de OAuth** tras la espera de intervención.
El controlador acreditó el diálogo previo al login y el cierre
`siwc_pilot_cancelled_or_timed_out`. Host, controlador y producto
devolvieron 1 por el cierre. Los recibos acreditan navegador sin
abrir, cero reservas, cero turnos aceptados y cero POST. El
supervisor emitió `no_dispatch`, retiró los recursos del invitado y
verificó el inventario final vacío y la equivalencia del payload.
Los sondeos de conectividad previos quedaron en `stages.jsonl`.
`p1_d1_scope_rc3_live_additional_215327.log` conserva el comando y
los códigos. Astra Ultra revisó el cierre de solo lectura.

Por orden del autor se abrió de nuevo el mismo ZIP calificado
en un invitado nuevo. Los dos recibos previos `spent` y el
recibo `no_dispatch` de RC3 conservaron el presupuesto de tres
turnos concedidos, dos consumidos y uno disponible para la
reapertura. La tarea, el perfil y el alcance permanecieron medidos
con las mismas huellas.

### Turno autenticado adicional con Scope RC3

**26-11-2026 · PARTIAL.** En `d1-live-v4-b0027366`, Workbench
acreditó inicio oficial SIWC, plan habilitado y elegibilidad de
`gpt-6.1-sol`. El catálogo seleccionó `low` como esfuerzo
predeterminado. El autor consintió un proyecto efímero nuevo
con cuatro horas de inactividad y el anexo puntual del README.
La revisión por POST quedó desactivada y hubo cero diálogos
de protocolo.

| Control | Evidencia del turno adicional |
| --- | --- |
| Reserva y despacho | Una reserva, un `turn/start` aceptado y un POST remoto. |
| Responses | `0864ea23aa0628ed` correlacionó HTTP 200, `response.completed`, ID concordante y modelo efectivo `gpt-6.1-sol`. El POST de 17 755 bytes se aprobó con SHA-256 `62e13a8c60481e51c100ac27e1f7dec67e06858b794e2d1f0b078d9a5df31f53`. |
| Rechazo antes de herramienta | `d1-tool-denied` registró `siwc_d1_content_tool_fields` y `provider_item` al completarse el primer Responses. |
| Rechazo de continuación | `e68ff9f36c830cca` recibió el mismo subcódigo y origen, HTTP 403 `scope_denied` y cero aperturas de conexión o escrituras para esa petición. |
| Terminal del agente | RPC `-32600` en `turn_events`. Qt `agent_failed`, cero archivos modificados y cierre del worker del agente con `cleanup_failed=false`. Faltó acreditar `turn/completed`. |
| Herramientas y ciencia | Cero lecturas, Bind/Lower, Run, Python, Git o anexos realizados por Codex. El controlador verificó integridad de la copia, estado Git, editor y árbol. Registró cero estudios ejecutados y cero exportaciones propias. La paridad LTI de RC3 queda acreditada en los invitados instalados sintéticos. |
| Revocación y limpieza | Proyecto revocado, logout confirmado, perfil de navegador retirado y autoridad cerrada. Se verificaron equivalencia de payload, retirada de procesos, filtros y excepciones WFP, servicio y cuentas. Inventario final vacío. |
| Códigos y cupo | Host 1, controlador 3, producto 0 tras cerrar. `p1_d1_scope_rc3_live_reopened_221611.log`. Cotejo saneado 0 en `p1_d1_scope_rc3_reopened_receipts_222328.log`. Recibo `spent`. |

En RC3, `_conversation_item` emite `siwc_d1_content_tool_fields`
exclusivamente cuando la `function_call` contiene una o más
claves fuera de su lista admitida. Los controles del sobre y de
los argumentos cifrados tienen subcódigos separados. El origen
`provider_item` localiza la condición en la llamada observada
en el SSE, antes de ejecutar la herramienta y de comparar el eco
de Codex. El recibo guarda el subcódigo y el origen. El nombre
de la clave queda indeterminado.

**Cierre de la recuperación autenticada · PARTIAL.** Los
recibos acreditan tres turnos concedidos y tres consumidos, uno
por candidato RC1, RC2 y RC3. El lanzamiento RC3 sin despacho
queda registrado aparte. La inferencia real se acreditó con un
POST completado por turno. La ejecución científica, la paridad,
la edición y la recuperación se acreditaron en la calificación
offline. La campaña cierra con cupo disponible **0 de 3**.

La revisión final de Astra Ultra, con `gpt-6.2-astra` y
esfuerzo `ultra`, confirmó **PARTIAL**, los cuatro recibos de
cupo, la condición de campos de RC3 y el cierre de los invitados.
`check_notes_lifecycle.py` y `git diff --check 9b0d79d`
devolvieron 0. Los recibos de verificación son
`p1_d1_scope_closure_lifecycle_222500.log` y
`p1_d1_scope_closure_git_222459.log`.

## N. Compatibilidad de protocolo y autorización D1

### Causa y frontera

El último intento autenticado de Scope RC3 acreditó el primer
`response.completed` y una denegación local de la continuación con
`siwc_d1_content_tool_fields` y origen `provider_item`. Sigue indeterminado
el campo que disparó la regla. La inspección de `78a639a` mostró que
`_conversation_item` combinaba forma y significado del ítem, autorización
de capacidades y proyección del historial. El relay entregaba a Codex el
evento capaz de despachar herramientas nativas antes del control del RPC
dinámico.

El contrato `d1-responses/codex-0.167.1/v1` se fija al tag
`rust-v0.167.1`, commit `0a94398fa60c4fac0e7659e4213a0a36e613dd46`.
El relay retiene eventos ejecutables hasta validar el terminal. El host
coteja llamada, argumentos y resultado local por `call_id`, y reconstruye
el egreso con un permiso de un solo uso. Conserva las comprobaciones de
cuenta, proyecto, actor, archivos medidos, hilo, turno, lease, revocación
y destino antes de conectar y escribir. El diagnóstico distingue el
terminal observado del entregado y usa clasificadores sin valores privados.
[Contrato, interfaces y matriz de conformidad](../architecture/codex_d1_responses_protocol.md).

Responses documenta el replay de `reasoning.encrypted_content` para
continuidad stateless. El consentimiento ordinario vigente limita el egreso
a las categorías mostradas en Workbench. Cuando continuar exige el sobre,
el relay emite `siwc_d1_content_reasoning_opaque_continuity` antes del
despacho. Un terminal sin continuación puede mostrar el resultado local.
Se conservan los riesgos aceptados de WinSta0 y las lecturas ambientales.
[Razonamiento en Responses](https://developers.openai.com/api/docs/guides/reasoning#preserve-reasoning-without-stored-responses)
· [Límites SIWC](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations).

### Candidato, runtime y corpus

| Artefacto | Identidad o SHA-256 |
| --- | --- |
| Candidato congelado | `PyxCybSim-1.2.0-d1-protocol-rc3`, fuente `a8079ecbb1d4ed189cc7b2065636145514550884`. |
| ZIP, 204 196 306 bytes y 17 999 miembros | `bd0bcdfe0fa439e1043a1416c127294d3cb605a989075be68c9a9bc7ea73fa39` |
| Manifiesto portátil | `7128390dbeb8a82aaf00d32600f2f22c11cec549d8c45cc8e8d128b4a6377f6f` |
| Manifiesto de entrega | `59abe3688ca0f7847649d869a4b1e603430ddc49391cd94a9210e5891eca18bf` |
| Inventario de dependencias | `1c6fb16f07d795db301bd48006350b8d9762474134a517ba5c90f7defb3404d9` |
| Recibo de arranque D1 | `917577ad8679964131171255beddbd4ce5c432d8886e92823935c04f80ae72a5` |
| Broker nativo heredado | `ad13c83dece4e21e578374f1194664d27c244de25b4cf13fc94c6eb019a48b27` |
| Runtime opcional congelado | `ce8d8fc5db59062fdba65ec8a894c84afa5846d4a38a7528f3a07829eaf703a3` |
| `codex.exe` 0.167.1 | `c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3` |
| Esquema v2, regenerado e idéntico al fijado | `b1e5d17224b9d9732b5976012438ba78e2cf7e418b67f8f8a5f5cffe301b875d` |
| Corpus de Responses | `9b98831bb86b36f2c8a08cc9296879f02c1736be26dd29920e39fce701b9291c`. [Fixture](../../tests/fixtures/codex_responses_0_167_1.json). |

El constructor canónico reconstruyó el wheel de aplicación con el overlay
`packaging/p1_d1_protocol_overlay.json` sobre Scope RC3. Verificó extracción,
arranque con Python embebido y equivalencia de payload antes y después del
smoke. El inventario contiene 70 distribuciones, 657 ficheros nativos y 449
avisos o licencias. El cotejo independiente comparó también los nueve
módulos Python nuevos o modificados con los blobs de la fuente congelada.

Protocol RC1 y RC2 conservan sus ZIP, manifiestos y registros. RC1 hizo la
pasada IPv4 de comprobación del controlador
(`p1_d1_protocol_rc1_installed_v4_002247.log`). RC2 completó ambos invitados
(`p1_d1_protocol_rc2_installed_v4_004701.log` y
`p1_d1_protocol_rc2_installed_v6_005004.log`). Los dos candidatos quedan
como evidencia intermedia. La calificación definitiva usa la fuente y
los recibos de Protocol RC3.

### Interoperabilidad y ciencia

El corpus independiente se comparte entre los tests de componente, el
ensayo de Codex nativo y el controlador de invitados. Las seis muestras
incluyen deltas, varias llamadas por respuesta, resultados por `call_id`,
continuación con `end_turn=false` sin herramienta, razonamiento claro
y un terminal local con sobre. Los negativos cubren ampliación de
capacidades, campos desconocidos, cabeceras contradictorias, terminales
malformados, cruce de identidades, sustitución de resultados, historial
y egreso sin permiso del ledger.

La copia de trabajo usa
`models/models_py/two_comp_depot.modelspec` y
`experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec`.
Bind/Lower y Run usan el Scientific Worker con identidad Windows separada.
La procedencia registra resolución de modelo de proyecto en
`models/models_py/two_comp_depot_working_copy.py`. El control LTI comprueba
cuatro casos. El catálogo D1 comprende también las comprobaciones fijas
de Python y Git y la edición de README con diff y Review only según la
atribución. El perfil general de Workbench conserva shell, MXC, edición
directa y Undo condicionado a revisiones.

| Tabla de referencia P1-C | Filas | SHA-256 |
| --- | ---: | --- |
| Observaciones | 56 | `77038cf55ac9ae9795a25ad5d69c1d5a01e6e567ac0841fd32fa7cf7a147f7b8` |
| Dosis | 4 | `e5f73344db5305971c2812b2e7a5eadcbd5c31fbb4bc3e8454110c4185fbbfa5` |
| AUC | 4 | `1d2298fbfae6b3bc22a9254edfc03237b1274a866947203ff5c1167c099d2024` |
| Cmax | 4 | `79a8ddeeb0c61b0ac5fa67b38fb33f6dce2725d0ec9f3b7ecf7ffa48f751d31b` |
| Tmax | 4 | `bf65259aeeaf13dd768a9672bf02af90c5a336795f4c70174292a3346879bbc5` |

### Recibos y validación

Los logs de `notes/agent-runs/2026-11-27/` conservan `COMMAND=`, el
directorio, el intérprete y el código de salida. Los recibos de invitados
están bajo `p1-d1-protocol-qualification/`. El entorno se verificó en
`om_env`. La resolución con `python -I` confirmó `core`, Workbench,
SIWC, relay, protocolo, SSE y Scientific Worker desde este worktree.

| Control | Código y evidencia |
| --- | --- |
| Focal de protocolo y diagnóstico con Codex real | 0, 177 casos. `pytest_sandbox_tests_test_codex_d1_recovery.py_tests_test_codex_protocol_conformance.py_tests_test_codex_siwc__005339.log`. |
| Regresión canónica A1, F4R, P1, MXC, Workbench, ciencia y distribución | 0 en ambos grupos. 530 pruebas en `pytest_sandbox_tests_test_a1_authenticated_pilot.py_tests_test_a1_codex_offline_transport.py_tests_test_codex__005531.log` y tres Qt nativas en `pytest_sandbox_tests_gui_test_workbench_codex_native.py_005504.log`. |
| Entorno e imports aislados | 0 ambos. `p1_d1_protocol_final_env_005850.log` y `p1_d1_protocol_final_imports_005850.log`. |
| Esquema v2 regenerado | 0. `p1_d1_protocol_schema_002200.log`. |
| Constructor D1, extracción, arranque e inventario | 0. `p1_d1_protocol_rc3_build_005504.log`. Cotejo independiente de ZIP y overlay, 0, `p1_d1_protocol_rc3_archive_010707.log`. |
| Instalado IPv4 | 0. Invitado `d1-first-sign-in-v4-b0297838`, `p1_d1_protocol_rc3_installed_v4_010707.log`. Cotejo de recibos y cinco CSV, 0 ambos, `p1_d1_protocol_rc3_receipts_v4_010943.log` y `p1_d1_protocol_rc3_parity_v4_010943.log`. |
| Instalado IPv6 | 0. Invitado independiente `d1-first-sign-in-v6-5f8079b7`, `p1_d1_protocol_rc3_installed_v6_010940.log`. Cotejo de recibos y cinco CSV, 0 ambos, `p1_d1_protocol_rc3_receipts_v6_011225.log` y `p1_d1_protocol_rc3_parity_v6_011225.log`. |
| Exportación saneada de denegación | 0. `p1_d1_protocol_rc3_safe_denial_010943.log` conserva `provider_terminal=response.completed`, `terminal=null`, la regla, la clasificación y el ordinal sin el valor del sobre. |
| Ciclo documental y espacios Git | 0 ambos con `check_notes_lifecycle.py` y `git diff --check 78a639a`. `p1_d1_protocol_closure_lifecycle_011408.log` y `p1_d1_protocol_closure_diff_011408.log`. |

Cada invitado ejecutó el candidato con cuenta estándar, Python embebido
y proveedor local en la familia IP ensayada. Los turnos principales
terminaron con seis POST correlacionados, siete operaciones, terminales
de Responses, `turn/completed`, Qt `completed` y worker cerrado. El
cotejo de egreso verificó las huellas del receptor y cero diálogos por
POST. IPv6 verificó reanudación de conexión sintética, un consentimiento
puntual de anexo y el control de caída del broker con cero escrituras
y cero herramientas en la petición que tenía pendiente la revisión.
Cada invitado exportó las cinco tablas de los cuatro casos LTI y el
cotejo binario devolvió 0. Los inventarios de Windows Sandbox quedaron
vacíos y la equivalencia del payload se verificó tras la ejecución.

Los grupos de regresión seleccionados terminaron sin saltos ni
deselecciones. Qt nativo se ejecutó en otro proceso después de identificar
la reutilización de `QApplication` offscreen en la primera agrupación.
Los controles de regresión incluyen `simple_tmdd_hybrid` y el runner FMU
inyectado. Modelica, FMU y R/PKNCA reales quedan fuera del ensayo. Los cinco
fallos heredados del renderizador matemático y
`RDX3-RESULT-PROVENANCE-01` conservan sus expedientes independientes.

La prueba de caída de Qt verificó la lectura de un recibo después de una
salida abrupta de un proceso Qt. El cierre de Codex y la excepción de
herramienta se verificaron por separado, con terminales y causas
saneados. Los invitados comprobaron cancelación y revocación mientras
estaba pendiente el terminal, expiración del plazo de revisión, cambio
de proyecto y pérdida del broker. Los controles de egreso verificaron
escrituras y herramientas por separado, y los de cierre verificaron
retirada de procesos, filtros y cuentas temporales.

### Revisión independiente

La revisión arquitectónica encontró que el RPC v2 solo mediaba herramientas
dinámicas y que se necesitaba una puerta previa a entregar eventos
ejecutables. También señaló el cotejo de metadatos del eco, la pérdida
de IDs legacy, el seguimiento con `end_turn=false` y el riesgo de
sellar un terminal incompatible. Se incorporaron esos controles y
sus regresiones en `682caca`.

La revisión final detectó una señal HTTP de modelo sin cotejar, divergencias
de JSON aceptado por serde y un discriminante de actor que eludía el
recibo. Se corrigieron en `ef2c5ba`. La comprobación instalada de RC2
mostró además un fallo de atribución al sellar tras cancelación.
`a8079ec` distinguió el terminal observado del entregado y añadió la
regresión de falta de autoridad al sellar. Se reconstruyeron y verificaron
el ZIP y los módulos de la fuente final. Las dos revisiones se lanzaron de
solo lectura con configuración `gpt-6.2-astra` y esfuerzo `ultra`.
El registro de orquestación acredita la configuración solicitada.
El runtime del revisor carece de una atestación adicional de modelo y
esfuerzo efectivos.

### Fuentes y alcance del cambio

La auditoría inspeccionó `AGENTS.md`, `.github/copilot-instructions.md`,
`doc/guia_operativa_agentes_pyxcybsim.md`, `doc/documentation_lifecycle.md`,
`.github/prompts/action-execute-roadmap-phases.prompt.md`,
el roadmap, este piloto y `doc/operations/release_candidate_windows.md`.
Contrastó relay, sesión SIWC, RPC en `core/llm/codex_agent.py`, v2 dinámico,
Scientific Worker y el controlador instalado con las declaraciones y los
recibos P1-C. La base `78a639a` estaba limpia y llevaba 69 commits sobre
`main`, cuyo HEAD `d44ac3d` era ancestro común.

El cambio abarca los módulos `codex_d1_*`, `codex_response_*`,
`codex_responses.py`, `codex_siwc.py`, `codex_local_runtime.py` y la
persistencia de `siwc_installed_pilot.py`. Incluye el exportador de
trazas, el corpus, los tests, el overlay y la documentación de arquitectura
y calificación. Se conservan declaraciones, código generado, resolución
del modelo, unidades, dosis, observables, tiempo, solvers, semántica
ZOH, datasets y métricas.

### Dictamen del 27-11-2026

**PASS offline para el alcance D1 calificado.** La revisión independiente
confirmó el corpus y la fuente final, ambos invitados, controles negativos,
paridad científica, integridad y saneamiento. Cerró los cuatro hallazgos
del ciclo final y constató cero hallazgos materiales pendientes. La
restricción de continuidad que exige un sobre de razonamiento sigue
asociada al consentimiento vigente.

La fase consumió **cero turnos reales**. Se conserva el dictamen
autenticado histórico de Scope RC3 y el cupo agotado de la recuperación.
El prompt para una confirmación futura está en el
[roadmap](../design/codex_authenticated_product_integration_roadmap.md#prompt-independiente--un-turno-autenticado-d1-tras-autorización-nueva)
y requiere una nueva autorización del autor. La ejecución se detiene al
cierre de esta fase.

## O. Continuidad cifrada D1 con consentimiento separado

Se reutilizó el worktree local `codex/authenticated-product-integration`
limpio en `d7131f0`, con `main` como ancestro en `d44ac3d`.
`om_env` cargó `core`, Workbench y sus servicios del worktree verificado.
Protocol RC3 mantiene el PASS offline de la sección N. Su ZIP conserva
SHA-256 `bd0bcdfe0fa439e1043a1416c127294d3cb605a989075be68c9a9bc7ea73fa39`.
El recibo autenticado histórico tampoco identifica el campo que produjo
la última denegación de herramientas.

### Contrato y controles

Responses documenta la retransmisión de ítems de razonamiento completados
con `encrypted_content` para continuar con `store: false`. Codex 0.167.1
mantiene el sobre y el ID estable en el eco. Workbench ofrece un control
desmarcado para permitir devolver a OpenAI únicamente esos ítems durante
el mismo turno. El catálogo de cinco operaciones se declara en
`input.additional_tools`, agrupado bajo `functions` según SIWC y
Responses Lite. [Contrato v2 y fuentes](../architecture/codex_d1_responses_protocol.md#continuidad-cifrada-autorizada)

El ledger y el permiso de una sola escritura vinculan los bytes salientes
al POST que recibió la respuesta por TLS con cadena y nombre verificados.
El sello exige el terminal correlacionado bajo el consentimiento, lease,
cuenta, proyecto, modelo, hilo y turno activos. La proyección toma los
valores y el orden del proveedor, cotejados con el eco de Codex y la
parte anterior del historial. La huella del cuerpo verifica integridad.
La vista manual oculta los sobres antes de encolar la revisión Qt y los
recibos con sobres omiten la huella del cuerpo. El alcance del permiso
termina con el turno efímero. La confianza del sistema en TLS, la memoria
de proceso y los riesgos aceptados de WinSta0 y lectura ambiental siguen
siendo parte del perfil ordinario P1-A.

| Control | Evidencia |
| --- | --- |
| Variantes legítimas | Dos ítems con el mismo resumen, tres sobres finalizados en dos respuestas, valores opcionales ausentes, nulos y vacíos, varios RPC, resultados y secuencia de replay por POST `0, 0, 2, 3, 3, 3`. Se conserva el valor UTF-8 de cada sobre y se excluye el de `output_item.added`. |
| Identidad y contenido | Rechazo del ID legacy o intercambiado, sobre quitado o modificado, resumen alterado, orden cruzado, historial cambiado, cuerpo inicial opaco y permiso de otro ledger aunque cuerpo y ordinal coincidan. |
| Terminal y autoridad | Verificación de cancelación o revocación, snapshot terminal discordante, terminal de error o ausente y razonamiento privado poblado. Las llamadas se mantienen pendientes hasta el sello del terminal. |
| Transporte | Positivo con TLS validado y CA desechable solo en loopback. Negativos de HTTP en claro, certificado no confiable, nombre distinto, TLS sin verificación y revocación después del handshake. Los negativos de transporte acreditan cero escrituras. |
| Privacidad | Control Qt independiente de las herramientas y de la revisión por POST, vista censurada, alias y cantidades en los recibos, hilo efímero y ausencia de persistencia del rollout en la prueba nativa. |

### Validación local y artefacto

Usando `conda run --no-capture-output -n om_env`, el wrapper
`tools/agent/run_tests.py --scope sandbox --maxfail 0 --paths ...`
completó **551 pruebas seleccionadas**, salida 0, y en un proceso separado
**3 pruebas Qt nativas**, salida 0. Las regresiones incluyen A1, Codex
fijado, SIWC, mediación Windows, Workbench, Scientific Worker, híbridos,
runner externo inyectado y empaquetado. Los comandos exactos y el guard
de QSettings figuran en `pytest_sandbox_tests_test_a1_authenticated_pilot.py_tests_test_a1_codex_offline_transport.py_tests_test_codex__092408.log`
y `pytest_sandbox_tests_gui_test_workbench_codex_native.py_092546.log` bajo
`notes/agent-runs/2026-11-27`. Los cinco fallos heredados del renderizador
matemático y `RDX3-RESULT-PROVENANCE-01` se mantienen como expedientes
independientes, fuera de la selección. La comprobación de entorno, los
imports aislados y el ciclo documental devolvieron 0 en
`p1_d1_reasoning_env_092630.log`, `p1_d1_reasoning_imports_092637.log`
y `p1_d1_reasoning_lifecycle_092641.log`.

| Artefacto | Identidad verificada |
| --- | --- |
| D1 | `PyxCybSim-1.2.0-d1-reasoning-rc1`, fuente `483c06585da58ef60280050729bb32106ed53512`, 204 234 084 bytes, ZIP SHA-256 `f3f4649e681bca5968aa75041e31ed19e5be1d9152f0ccdf779a4e640f8b552e` |
| Codex | `0.167.1`, ejecutable SHA-256 `c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3` |
| Esquema app-server v2 | SHA-256 `b1e5d17224b9d9732b5976012438ba78e2cf7e418b67f8f8a5f5cffe301b875d` |

El constructor canónico `tools/agent/build_release_candidate.py --d1-only`
aplicó [el overlay declarado](../../packaging/p1_d1_reasoning_replay_overlay.json).
La auditoría recalculó los 17 999 archivos de cada ZIP, validó los
cambios esperados y comprobó los componentes nativos, las dependencias y
los recursos científicos frente a Protocol RC3. Los comandos exactos
figuran en `p1_d1_reasoning_build_092522.log` y
`p1_d1_reasoning_audit_candidate_093101.log`, ambos con salida 0.

### D1 instalado y paridad científica

Los invitados Windows desechables se ejecutaron en secuencia y sin
Internet. Workbench usó su Python embebido desde una cuenta estándar.
Los recibos acreditan las identidades separadas de Codex y Scientific
Worker, el broker, las reglas de red, el inventario instalado y la
independencia de checkout y Conda. En IPv6 también se probó traslado de
la carpeta, reapertura con consentimiento renovable de cuenta y pérdida
del broker. El permiso de proyecto exigió una nueva elección al reabrir.

| Familia | Evidencia local bajo `notes/agent-runs/2026-11-27` | Resultado |
| --- | --- | --- |
| IPv4 | `p1_d1_reasoning_guest_v4_093101.log`, `p1_d1_reasoning_audit_v4_093404.log`, `p1_d1_reasoning_lti_v4_093408.log` y `p1-d1-reasoning-qualification/d1-reasoning-v4-6047bc89/evidence` | Tres salidas 0, seis POST con TLS verificado, cinco CSV iguales a P1-C, inventario final vacío |
| IPv6 | `p1_d1_reasoning_guest_v6_093403.log`, `p1_d1_reasoning_audit_v6_093718.log`, `p1_d1_reasoning_lti_v6_093721.log` y `p1-d1-reasoning-qualification/d1-reasoning-v6-8bf68331/evidence` | Tres salidas 0, seis POST con TLS verificado, cinco CSV iguales a P1-C, inventario final vacío |

En cada invitado se validó el origen de los dos archivos declarativos y
del módulo generado de la copia canónica, tres lecturas, Bind/Lower, Run,
Python y Git fijos y un anexo de README. Se acreditaron los cuatro casos
LTI, 56 filas de observaciones y cuatro filas en las tablas de dosis, AUC,
Cmax y Tmax. Los cinco CSV coincidieron byte a byte con el P1-C de
`notes/agent-runs/2026-11-25/p1c-D1-v4-fc89074b/evidence/case-I-export`.
El proyecto mantuvo sus unidades, dosis, observables, grids y métricas.

Se verificaron los terminales de Responses, Codex y Qt y el cierre del
worker. Cada invitado tuvo un diálogo de permiso inicial y cero diálogos
de POST. El editor, el árbol, el diff y Review only funcionaron con la
atribución observada. En IPv6 el anexo requirió un diálogo de alcance
propio y la interfaz se comprobó en español con tema oscuro y escala 1,25.
Los negativos acreditaron cero cuerpo con TLS no confiable, cero
herramientas con sobres sin consentimiento o terminal discordante y
cierre antes de ejecutar tras revocación o cancelación. La clave
sintética quedó fuera de la carpeta montada antes de lanzar las
identidades aisladas. Entre los procesos ordinarios, la copia de
servicio se limitó a la cuenta de Workbench. Se retiraron procesos,
filtros y cuentas temporales.

`tools/agent/export_siwc_turn_trace.py` devolvió 0 en las ocho
proyecciones de recibos de los dos invitados. Los archivos
`*-sanitized.jsonl` conservan cantidades, ordinales, contrato y reglas
de denegación, con los marcadores opacos excluidos.

### Revisión independiente y dictamen

La revisión arquitectónica pidió vincular el sello al permiso de
escritura y a TLS, preservar la identidad estable, mantener el bloqueo
de razonamiento privado y redactar la vista antes de Qt. También
encontró la discrepancia de catálogo de RC3 frente a SIWC. La revisión
final verificó esas correcciones, los nueve módulos Python del ZIP frente
a Git, el aislamiento de la clave de pruebas, los dos invitados y la
paridad LTI. Encontró cero marcadores de sobres sintéticos en 46
archivos de trazas y diagnóstico. El dictamen fue favorable, sin
hallazgos materiales abiertos. Se reutilizaron los revisores de solo
lectura solicitados con `gpt-6.2-astra` y esfuerzo `ultra`. Su entorno
reportó Codex basado en GPT-6 y carecía de atestación del modelo y esfuerzo
efectivos.

**PASS offline** para el alcance D1 instalado con Responses sintético y
continuidad de razonamiento cifrado. La campaña consumió **cero turnos de
inferencia real**. La confirmación del comportamiento del proveedor real
queda sujeta a una autorización nueva de un solo turno.
[Propuesta de autorización](../design/codex_authenticated_product_integration_roadmap.md#propuesta-para-autorizar-un-único-turno-d1).

## P. Confirmación autenticada de Reasoning RC1

**27-11-2026 · PARTIAL. Cupo de confirmación consumido 1 de 1.** El autor
aceptó el PASS offline y concedió un turno independiente. El worktree
partió limpio de `2dbcb6b`. Se usó
`PyxCybSim-1.2.0-d1-reasoning-rc1`, fuente
`483c06585da58ef60280050729bb32106ed53512`, ZIP SHA-256
`f3f4649e681bca5968aa75041e31ed19e5be1d9152f0ccdf779a4e640f8b552e` y Codex
oficial 0.167.1. Se conservaron el candidato y los recibos históricos.
El supervisor verificó por huella tres recibos históricos `spent` y uno
`no_dispatch`, fuera de la contabilidad de la confirmación.

### Puertas y ejecución

| Control previo | Resultado |
| --- | --- |
| ZIP y runtime | Inventarios y manifiestos cotejados. Los nueve módulos modificados coinciden byte a byte con Git. Los módulos heredados también coinciden salvo un CRLF de `codex_local_runtime.py`, idéntico al ZIP predecesor y equivalente al blob de Git tras normalizar ese salto. Broker SHA-256 `ad13c83dece4e21e578374f1194664d27c244de25b4cf13fc94c6eb019a48b27`. Binario y esquema v2 conservan las huellas de la sección O. |
| Calificación previa | Se reauditaron ambos invitados y las cinco tablas P1-C por familia. Pasaron las 205 pruebas focales con el runtime fijado, con guard de QSettings conforme. |
| Contrato SIWC | HTTP/SSE con `store: false`, `stream: true`, catálogo acotado en `input.additional_tools` e historial en `input`. Los sondeos públicos desde el usuario estándar y el Python embebido pasaron. Responses respondió 401 al GET sin credencial por TLS 1.3. [Límites SIWC](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations) · [Razonamiento stateless](https://developers.openai.com/api/docs/guides/reasoning#preserve-reasoning-without-stored-responses) |
| Proyecto | El invitado real creó una copia externa de las declaraciones canónicas y del Python generado. Acreditó los hashes de maestros y copia de la sección L, validación de declaraciones, vínculo del módulo y Git base limpio `702cd5f295cfea2fe2a5154b7269de096b7250bd`. La tarea de `live-task.txt` conserva SHA-256 `01ee2947e8d30ee9e0ea7e077e4655d8cb16fd5d4ac48e3d1e58e7ec8b8d1ec2`. |
| Identidades y cupo | El ensayo `d1-rehearsal-v4-badd9916` alcanzó el diálogo oficial con red y OAuth cerrados, cero reservas, cero RPC de turno y cero POST. Los 11 insumos del ensayo coincidieron con los del invitado real. El invitado comprobó las identidades aisladas, el broker y los permisos efectivos. La campaña real arrancó con un cupo nuevo de 1. |
| Cuenta y consentimiento | El autor hizo login SIWC y autorizó el proyecto, el opt-in separado de razonamiento y el anexo acotado. `Review each POST` permaneció desactivado. Antes de que el supervisor pulsara Run verificó plan, catálogo de cuenta, `gpt-6.1-sol`, `low`, lease, tarea, alcance y marcador de presupuesto ausente. La preparación del producto volvió a comprobar permisos y catálogo. |

El único invitado Live fue `d1-live-v4-41eb019c`. La reserva, la
aceptación de `turn/start` y el POST fueron únicos. El relay escribió
17 903 bytes con TLS autenticado, recibió HTTP 200 y saneó la decisión
bajo el contrato `d1-responses/codex-0.167.1/v2`.

| Evidencia autenticada | Resultado |
| --- | --- |
| Responses | En la petición `bc770e2d6a105b3c`, una `function_call` entrante produjo `siwc_d1_content_tool_fields`, familia `unknown_field` y forma `object`. El recibo carece de nombre y valor del campo. La denegación precedió al terminal observado de Responses. |
| Modelo y esfuerzo | `gpt-6.1-sol` y `low` quedaron acreditados como selección elegible y solicitud. Faltó un terminal del proveedor para acreditar el modelo servido. El esfuerzo efectivo tampoco quedó acreditado. |
| Razonamiento | El primer POST incluyó cero sobres. El relay no selló una respuesta completada y el turno no llegó a una continuación. La evidencia deja indeterminada la aparición de un sobre en el flujo real antes del rechazo. |
| Codex y Workbench | Ambos cerraron con estado `failed`. App-server emitió `will_retry=false`. Cero diálogos de POST y cero segunda petición. El worker del agente cerró con `cleanup_failed=false`. |
| Herramientas y ciencia | Ninguna llamada llegó a la autorización ni a la ejecución. Bind/Lower, Run, cierre de un Scientific Worker de estudio, Python, Git y exportación quedan sin evidencia real. El controlador acreditó la integridad de la copia, editor y árbol y realizó cero ejecuciones científicas propias. README sin cambios. Diff de edición, recuperación y paridad de exportación quedan sin evidencia real. |
| Revocación y limpieza | Consentimiento revocado y logout confirmado. Perfil temporal del navegador, procesos, excepciones, filtros, servicio y cuentas retirados. Equivalencia del payload antes y después, código 0. Inventario final vacío. |

### Recibos, revisión y cierre

Los recibos saneados están bajo
`notes/agent-runs/2026-11-27/p1-d1-reasoning-confirmation/d1-live-v4-41eb019c/evidence/`.
`budget-proof.json` registra `spent`, SHA-256
`6e18ae9ab3b951f63ad7257586406e5c53f50a0e8e862d4056bf771efacb78c4`.
`live-pilot-receipt.json` conserva SHA-256
`4ba5d19c9601473978732357f7d95349f9de941db7e606e729d8dddfa92d956a`.
El producto devolvió código 0 al cerrar la aplicación, el controlador 3
y el supervisor 1. El cotejo posterior devolvió 0 con dictamen PARTIAL.

Los comandos exactos y códigos figuran en los logs bajo
`notes/agent-runs/2026-11-27/`. La batería focal terminó con 0 en
`pytest_sandbox_tests_test_codex_d1_recovery.py_tests_test_codex_protocol_conformance.py_tests_test_codex_siwc__101447.log`.
Los cotejos de ZIP, ambos invitados y P1-C terminaron con 0 en
`p1_d1_auth_reasoning_archive_101447.log`,
`p1_d1_auth_reasoning_previous_v4_101456.log`,
`p1_d1_auth_reasoning_previous_v6_101504.log`,
`p1_d1_auth_reasoning_p1c_v4_101501.log` y
`p1_d1_auth_reasoning_p1c_v6_101508.log`. El primer cotejo de blobs
devolvió 1 en `p1_d1_auth_reasoning_frozen_source_102126.log`. El
cotejo de bytes heredados, Git, broker y runtime devolvió 0 en
`p1_d1_auth_reasoning_frozen_source_102307.log`. Ensayo 0 en
`p1_d1_auth_reasoning_rehearsal_102311.log`, Live 1 en
`p1_d1_auth_reasoning_live_102554.log` y auditoría 0 en
`p1_d1_auth_reasoning_receipts_103211.log`.
El entorno y los imports aislados devolvieron 0 en
`p1_d1_auth_reasoning_env_101448.log` y
`p1_d1_auth_reasoning_imports_101503.log`.

La revisión independiente de solo lectura confirmó el dictamen y la
limitación de diagnóstico. Señaló que una activación manual de Run o
Ctrl+Enter puede adelantarse al control periódico del supervisor.
Este intento conserva el resguardo escrito por el controlador justo
antes de su clic y de la única reserva. Para una calificación futura,
el punto de entrada común debe cubrir ambas vías. El producto conserva
una última comprobación de MXC y lease posterior al marcador de reserva,
de modo que una reserva puede quedar sin RPC aceptado. Se solicitó
`gpt-6.2-astra` con esfuerzo `ultra` y el entorno solo acreditó Codex
basado en GPT-6, sin atestación de variante ni esfuerzo.

Se mantiene el PASS offline de la sección O. La confirmación autenticada
queda cerrada con cupo **0 de 1**. Las pruebas reales de continuidad y
ciencia quedan pendientes de resolver y calificar offline la
incompatibilidad de `function_call` antes de plantear otra autorización.

## Q. Recuperación del protocolo y puerta de ejecución D1

Fase única del 27-11-2026 en `codex/authenticated-product-integration`,
desde `7e128a9779d3ed115b1d4b52874fca6e017591d3`. Consumo real **0**. Se
conservaron los candidatos y los recibos anteriores, incluido Reasoning RC1
con SHA-256 `f3f4649e681bca5968aa75041e31ed19e5be1d9152f0ccdf779a4e640f8b552e`.

### Causa, contrato y cobertura

El recibo de la sección P demuestra que un campo de forma `object` de
una `function_call` del proveedor disparó `siwc_d1_content_tool_fields`.
La clave concreta y el terminal situado después de los bytes leídos
quedaron indeterminados. El cotejo con Codex 0.167.1 y Responses permitió
aceptar una equivalencia concreta, el objeto interno con opciones
reconocidas y nulas. Una opción poblada, un campo de ejecución ignorado
por Serde y toda extensión sin equivalencia acreditada siguen cerrados.
El nombre literal en el recibo se restringe a etiquetas predeclaradas.
[Contrato v3 y fuentes primarias](../architecture/codex_d1_responses_protocol.md#objeto-auxiliar-y-diagnóstico-de-entrada).

El [corpus adicional](../../tests/fixtures/codex_d1_function_call_fields.json)
proviene de la forma pública, las opciones del tipo fijado y mutaciones
independientes. Incluye un objeto de traza y otro de ejecución sin
contrato, cuyos valores no se conservan, más una clave multirenglón y un
identificador privado con sintaxis válida. Las pruebas de fragmentación
separan un terminal observado en el bloque ya recibido, uno admitido y
uno entregado a Codex. Cuando el terminal quedaba en el siguiente bloque,
la prueba verificó que el relay no lo leyó. Se preservan TLS,
`store: false`, `stream: true`, el contexto en `input`, la atribución de
sobres cifrados y el alcance de herramientas del contrato anterior.

El control periódico del supervisor solo protegía su propia pulsación.
Además, la resolución de modelos en `core` tenía una entrada fuera del
guard de la GUI, y la apertura directa del worker no requería una
concesión activa. El rol del proceso se decide antes de descubrir o
importar el módulo. El worker valida el lease y consentimiento antes de
abrir, despachar y entregar resultados, con una sola apertura por RPC y
vigilancia del Job Windows. El dispatch común reserva el turno después
de verificar MXC, el hilo y la tarea exactos, el lease y los ajustes
medidos de campaña. La edición local y la validación declarativa siguen
disponibles. Las pruebas ejercitan competencia entre llamadas, revocación
entre apertura y despacho, expiración y rotación del lease durante una
orden, cambios de argumentos, hilo, esfuerzo y elecciones de consentimiento.

### Fuente, candidato y regresiones

| Control | Resultado y recibo bajo `notes/agent-runs/2026-11-27` |
| --- | --- |
| Fuente | `5c183e01ef57a972a3fa7fc4143e545a7e207244`. Overlay canónico desde Reasoning RC1. [Política de overlay](../../packaging/p1_d1_execution_gateway_overlay.json) |
| ZIP D1 | `PyxCybSim-1.2.0-d1-execution-rc1`, 204 238 406 bytes, SHA-256 `6e54e5e699f77504bec6bcbce92d989c9c039549308bb21249e05fdd68d7f57d`. Constructor `--d1-only`, código 0 en `p1_d1_execution_build_111325.log`. Inventario de 18 000 archivos, con 15 cambios y un archivo añadido frente a Reasoning RC1. Cotejo código 0 en `p1_d1_execution_audit_candidate_111942.log`. Los 14 módulos del overlay coinciden byte a byte con el checkout. El primer cotejo directo con Git, `p1_d1_execution_audit_candidate_111843.log`, devolvió 1 debido a un fin de línea CRLF de `codex_local_runtime.py`. El segundo comprobó la normalización de Git y la identidad exacta con el checkout. |
| Codex y esquema v2 | Codex oficial `0.167.1`, binario SHA-256 `c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3`. Esquema SHA-256 `b1e5d17224b9d9732b5976012438ba78e2cf7e418b67f8f8a5f5cffe301b875d`. Broker SHA-256 `ad13c83dece4e21e578374f1194664d27c244de25b4cf13fc94c6eb019a48b27`. |
| Regresión | `tools/agent/run_tests.py --scope sandbox --maxfail 0 --paths ...` con Codex fijado. 612 pruebas y 3 Qt nativas en procesos separados, ambos con salida 0 y QSettings sin cambios. `pytest_sandbox_tests_test_a1_authenticated_pilot.py_tests_test_a1_codex_offline_transport.py_tests_test_codex__111327.log` y `pytest_sandbox_tests_gui_test_workbench_codex_native.py_111702.log`. |
| Entorno | `env_check.py` y comprobación `python -I -B` de los orígenes de `core`, Workbench y servicios, ambos con salida 0. `p1_d1_execution_env_111412.log` y `p1_d1_execution_imports_111412.log`. |

Los logs incluyen comandos completos y códigos. La batería cubre A1,
adaptador D1, SIWC, herramientas y sesiones Codex, Qt, mediación Windows,
Scientific Worker, modelos, híbridos y empaquetado. La prueba externa
usó runner inyectado. Los cinco fallos heredados de render matemático y
`RDX3-RESULT-PROVENANCE-01` quedan fuera de la selección y conservan sus
expedientes independientes.

### D1 instalado y ciencia

Ambos invitados desechables arrancaron con Python embebido desde la
cuenta estándar y con red externa desactivada. La calificación usó el
app-server oficial, el broker y Responses sintético por TLS de loopback.
Cada ejecución positiva completó seis POST. Los tres indicadores de
terminal coincidieron y Codex y Qt terminaron en `completed`. Hubo un
consentimiento de proyecto, cero diálogos de POST y retransmisión de
`0, 0, 2, 3, 3, 3` sobres comprobados por POST. El proveedor sintético
presentó a Codex el objeto auxiliar con opciones nulas durante una
llamada y se verificó su ausencia en las continuaciones recibidas.

| Familia | Directorio de recibos bajo `notes/agent-runs/2026-11-27/p1-d1-compatibility-qualification` | Logs bajo `notes/agent-runs/2026-11-27` |
| --- | --- | --- |
| IPv4 | `d1-execution-v4-f655d031/evidence` | `p1_d1_execution_guest_v4_111844.log`, `p1_d1_execution_audit_v4_112143.log`, `p1_d1_execution_lti_v4_112142.log`, `p1_d1_execution_export_v4_112255.log`. Cuatro salidas 0. |
| IPv6 | `d1-execution-v6-d17fdd50/evidence` | `p1_d1_execution_guest_v6_112142.log`, `p1_d1_execution_audit_v6_112451.log`, `p1_d1_execution_lti_v6_112451.log`, `p1_d1_execution_export_v6_112450.log`. Cuatro salidas 0. |

En cada invitado se verificaron la copia externa de las declaraciones
canónicas y el origen del módulo generado. Codex hizo las tres lecturas,
Bind/Lower y Run, Python y Git fijos y el anexo de README. Se verificó
el cierre de ambos Jobs científicos y del worker del agente. El
controlador exportó desde Qt el resultado del Run atribuido al agente.
Las cinco tablas coinciden byte a byte con
`notes/agent-runs/2026-11-25/p1c-D1-v4-fc89074b/evidence/case-I-export`,
con los cuatro estudios LTI, 56 observaciones y cuatro filas en cada
tabla de dosis, AUC, Cmax y Tmax. Editor, árbol, diff y Review only
conservaron la atribución del anexo. Se retiraron procesos, filtros,
reglas, servicio y cuentas temporales. Los dos inventarios finales
quedaron vacíos.

Los 25 controles de denegación IPv4 y los 26 IPv6 incluyen cancelación,
revocación, origen TLS inválido y las mutaciones del corpus. El cambio
de proyecto revocó el consentimiento anterior. El Execute de Qt y las
entradas directas de Bind y Run se detuvieron sin abrir un worker ni
reservar antes del consentimiento.
Cambiar el permiso cifrado en IPv4 y habilitar revisión de POST en IPv6
bloquearon el despacho antes de reserva y con cero escrituras. En
IPv6 también se verificaron traslado, reapertura que vuelve a exigir
consentimiento de proyecto y pérdida del broker. Los cuatro objetos
desconocidos por familia se denegaron antes de ejecutar herramientas. En esos
casos se observó el terminal de Responses en el bloque recibido y no
se admitió ni se entregó a Codex. El exportador comprobó 54 proyecciones
de recibos. El cotejo de 64 trazas y logs no encontró marcadores
privados, la credencial sintética ni los valores de los sobres.

El control documental, `git diff --check` y `wsb.exe list --raw`
devolvieron 0. Los recibos son `p1_d1_execution_lifecycle_112742.log`,
`p1_d1_execution_git_diff_112741.log` y
`p1_d1_execution_inventory_112741.log`.

### Revisión y dictamen

La revisión arquitectónica identificó las entradas de ciencia fuera
de la interfaz y la reserva anterior a la validación final de MXC.
La revisión de seguridad pidió restringir los nombres del diagnóstico,
vigilar el lease durante Run, inmovilizar los argumentos, consumir
una apertura por RPC y cotejar el hilo exacto y la política de campaña
antes de reservar. Estas correcciones se incluyeron en la fuente
congelada y se volvieron a probar. El revisor independiente de solo
lectura verificó ambos invitados, el ZIP, las denegaciones, los
terminales y las cinco tablas. El dictamen fue favorable y sin
hallazgos materiales abiertos en este alcance. Se solicitó
`gpt-6.2-astra` con esfuerzo `ultra`. El entorno identifica Codex
basado en GPT-6, sin atestación de variante ni esfuerzo efectivos.

**PASS offline** para este candidato D1 con Responses sintético.
La calificación conserva los riesgos residuales ya aceptados de
WinSta0 y lecturas ambientales. La entrada D1 instalada fija el rol
del proceso antes de abrir credenciales. La fábrica genérica de
credenciales presupone que su llamante ha fijado ese rol. Sigue
indeterminada la clave observada en la ejecución real de la sección P.
El adaptador mantiene cerradas las extensiones sin equivalencia
acreditada. La confirmación con el proveedor real requiere
[una autorización independiente](../design/codex_authenticated_product_integration_roadmap.md#propuesta-para-un-único-turno-d1-con-execution-rc1).

## R. Normalización semántica de function_call

Fase única del 27-11-2026 desde
`a6fa7f0a65bd70c5be192f4c741c5552c3f6c1e8` en
`codex/authenticated-product-integration`. Consumo real **0**.
Execution RC1 conserva el SHA-256
`6e54e5e699f77504bec6bcbce92d989c9c039549308bb21249e05fdd68d7f57d`.

### Equivalencia y autoridad

La denegación de la sección P conserva la forma `object`. La clave
recibida sigue indeterminada. El cambio de v4 se apoya en el tipo
`ResponseItem::FunctionCall` del commit Rust fijado
`0a94398fa60c4fac0e7659e4213a0a36e613dd46`. Serde descarta miembros
ajenos al tipo. El relay valida la representación, aplica la política
D1 y entrega a Codex solo la proyección tipada de `added`, `done` y el
snapshot completado. Se preservan el nombre, la cadena literal de
argumentos, `call_id`, los IDs presentes, índices y orden. Un fallo
descarta las llamadas retenidas. [Contrato v4](../architecture/codex_d1_responses_protocol.md#proyección-tipada-de-function_call).

La decisión de ejecución conserva el catálogo autorizado, los
argumentos permitidos, el vínculo con proyecto, hilo, turno y RPC y
el lease. Se deniegan caller programático, asincronía activa, argumentos
cifrados poblados, namespace ajeno, atribución privada y señales de
ejecución o autorización reconocibles en extensiones anidadas. El
eco del actor y el tratamiento del razonamiento cifrado mantienen
sus contratos. Una extensión descartada carece de ruta al SSE que usa
Codex, a los argumentos, a los resultados, al historial retransmitido
y a los diagnósticos literales.

| Prueba | Evidencia y criterio |
| --- | --- |
| Equivalencia independiente | `test_native_raw_and_normalized_calls_are_equivalent` ejecutó el binario oficial 0.167.1 sin modificar con dos ramas sintéticas y el mismo perfil MXC, esfuerzo, hilo efímero y herramienta inerte. Ocho variantes en dos tandas y tres POST por rama. Mismas llamadas por `call_id`, argumentos, historial ordenado y resultados. Los ocho IDs explícitos se cotejaron literalmente. Los IDs generados de resultado se comprobaron por correspondencia estable y única dentro de cada rama. |
| Corpus y límites | Objetos anidados, arrays, texto, nulos, escalares, claves nuevas, valor grande, repetición, UTF-8, profundidad y retención de SSE crudo. Los positivos cotejan el SSE y el POST. Los negativos cubren cambios de argumentos, IDs, índices y cierres, campos operativos, `ToolSpec` anidado y progreso de herramientas fuera de catálogo. [Corpus](../../tests/fixtures/codex_d1_function_call_extensions.json) |
| Regresión final | `tools/agent/run_tests.py --scope sandbox --maxfail 0 --paths ...`, con Codex fijado. 641 pruebas y 3 Qt nativas en procesos separados, código 0 y QSettings sin cambios. Comandos exactos en `pytest_sandbox_tests_test_a1_authenticated_pilot.py_tests_test_a1_codex_offline_transport.py_tests_test_codex__124335.log` y `pytest_sandbox_tests_gui_test_workbench_codex_native.py_124510.log`. |
| Entorno | `env_check.py` y orígenes aislados de `core`, Workbench y servicios. Salida 0 en `p1_d1_semantic_env_124008.log` y `p1_d1_semantic_imports_124006.log`. |

Los dos primeros pases focales de la fase registraron el error del
comparador al exigir orden de despacho de los RPC e igualdad entre
IDs generados por dos procesos. Se corrigieron esos criterios y se
adaptó el helper de pruebas de razonamiento para pasar por el
enmarcador SSE. Las dos salidas 1 quedan en los logs focales con sufijos
`123319` y `123757`. Los cinco errores heredados de render matemático
y `RDX3-RESULT-PROVENANCE-01` quedan fuera de la selección. Las
regresiones externas seleccionadas usaron runner inyectado.

### Candidato congelado

El constructor canónico `build_release_candidate.py --d1-only` produjo
`PyxCybSim-1.2.0-d1-semantic-rc1` desde
`285b09a32688f64f0a9995c439508bf05c779a6e`. El ZIP tiene 204 204 109
bytes y SHA-256
`4f5639e1f20413cf9e3ac37f98b6f3b967e17b9324814ae09af55f5fe0b84113`.
El comando completo y los pasos con salida 0 están en
`p1_d1_semantic_build_124334.log` bajo `notes/agent-runs/2026-11-27`.
[Overlay respecto de Execution RC1](../../packaging/p1_d1_function_call_semantics_overlay.json).

Codex 0.167.1 conserva el SHA-256
`c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3`.
Esquema v2 y broker conservan
`b1e5d17224b9d9732b5976012438ba78e2cf7e418b67f8f8a5f5cffe301b875d`
y `ad13c83dece4e21e578374f1194664d27c244de25b4cf13fc94c6eb019a48b27`,
respectivamente. El inventario tiene 18 000 archivos. Los cuatro
módulos de producto modificados corresponden a Git byte a byte.
Los componentes de Windows, las puertas comunes de Run, el worker
y el contenido científico conservan los bytes de Execution RC1.
El cotejo independiente de ambos ZIP devolvió 0 en
`p1_d1_semantic_audit_candidate_124936.log`. El overlay contiene seis
entradas modificadas, incluido el registro de distribución y la
procedencia, con cero altas o bajas del inventario.

### Calificación instalada y resultados

Los dos Windows Sandbox independientes se ejecutaron con el Python
embebido, cuenta estándar, identidades separadas y red externa
desactivada. Responses fue sintético en loopback con TLS verificado.
Cada turno positivo completó seis POST y confirmó los terminales
observado, admitido y entregado de cada uno. Codex y Qt llegaron a
`completed`. Se comprobaron siete llamadas con extensiones en el
proveedor, sus eventos SSE canonicalizados y la ausencia de las
extensiones en las continuaciones. Las siete conservaron sus
argumentos literales y el `call_id`. La proyección SSE conservó los
IDs presentes y las formas sin ID. Se verificó la retransmisión
cifrada con recuentos `0, 0, 2, 3, 3, 3` y el consentimiento
independiente. Hubo un diálogo de proyecto y cero diálogos de POST.

| Familia | Recibos bajo `notes/agent-runs/2026-11-27/p1-d1-semantic-qualification` | Logs bajo `notes/agent-runs/2026-11-27` |
| --- | --- | --- |
| IPv4 | `d1-semantic-v4-ed64d689/evidence` | `p1_d1_semantic_guest_v4_124936.log`, `p1_d1_semantic_audit_v4_125225.log`, `p1_d1_semantic_lti_v4_125225.log`, `p1_d1_semantic_export_v4_125225.log`. Cuatro salidas 0. |
| IPv6 | `d1-semantic-v6-81c4c626/evidence` | `p1_d1_semantic_guest_v6_125225.log`, `p1_d1_semantic_audit_v6_125546.log`, `p1_d1_semantic_lti_v6_125547.log`, `p1_d1_semantic_export_v6_125546.log`. Cuatro salidas 0. |

Se acreditaron las tres lecturas, Bind/Lower, Run, las comprobaciones
Python y Git, el anexo a README con diff y Review only, y el cierre
de los dos Jobs científicos y del worker de Workbench. La procedencia
del Run apunta al módulo generado de la copia externa. La exportación
por Qt del resultado del agente reprodujo los cuatro casos LTI y
cinco CSV byte a byte frente a P1-C. Las tablas tienen 56 observaciones
y cuatro filas cada una en dosis, AUC, Cmax y Tmax. El controlador
realizó la exportación y el cotejo, y Codex realizó las operaciones
de herramienta.

Se verificaron 29 controles negativos en IPv4 y 30 en IPv6. Las nueve
variantes operativas de extensión se denegaron antes de ejecutar
herramientas. Los recibos conservan solo los clasificadores y la
forma estructural. También pasaron los controles de Run antes de
consentimiento, ajustes incorrectos antes del despacho, cancelación,
revocación y pérdida del broker en IPv6. El exportador comprobó 62
proyecciones de recibos y se escanearon 72 trazas y logs sin los
marcadores auxiliares, los sobres ni la credencial sintética.
El inventario de invitados quedó vacío. `wsb.exe list --raw` devolvió
0 en `p1_d1_semantic_inventory_125545.log`.
El control documental y `git diff --check` devolvieron 0 en
`p1_d1_semantic_lifecycle_125722.log` y
`p1_d1_semantic_git_diff_125724.log`.

### Revisión y dictamen

La revisión de arquitectura separó los campos tipados de la
autorización, pidió retener desde `added`, conservar los IDs sin
completarlos y cotejar los argumentos literales en el terminal. La
revisión de seguridad verificó la corrección del límite en bytes SSE
crudos, el bloqueo de progreso nativo fuera de catálogo, los tipos de
resultado y `ToolSpec` anidados y el cotejo del nombre en el progreso.
También revisó el comparador, inventario y huellas del ZIP, las dos
calificaciones instaladas y la paridad científica. El dictamen de
solo lectura fue favorable. Se solicitó `gpt-6.2-astra` con esfuerzo
`ultra`. El entorno carecía de atestación de variante y esfuerzo efectivos.

**PASS offline** para D1 Semantic RC1 con Codex 0.167.1 y Responses
sintético. Una extensión descartada aporta cero datos a la operación.
Los campos que el runtime y la política necesitan siguen sujetos a
validación. El campo histórico permanece indeterminado. Cualquier
cambio del tipo nativo o del catálogo requiere volver a cotejar el
contrato y repetir la prueba diferencial. El perfil conserva los
riesgos residuales de WinSta0 y lecturas ambientales ya aceptados.
La [propuesta de confirmación](../design/codex_authenticated_product_integration_roadmap.md#condiciones-para-autorizar-un-único-d1-con-semantic-rc1)
quedó pendiente al cerrar la calificación offline. Su ejecución autorizada
se documenta en la [sección S](#s-confirmación-autenticada-de-semantic-rc1).

## S. Confirmación autenticada de Semantic RC1

**PARTIAL, 27-11-2026. Cupo nuevo consumido 1/1 y cero reintentos.**
El único invitado D1 autenticado, IPv4, fue `d1-live-v4-6001a42f`.
SIWC, la comprobación del plan y del catálogo, los consentimientos y
el egreso autorizado se acreditaron. El relay cerró la respuesta en el
primer POST ante una `function_call` denegada por el contrato v4.
La calificación offline IPv4 e IPv6 consta en la sección R.

### Admisión y candidato

La rama local `codex/authenticated-product-integration` arrancó limpia
en `4e2a510ba395deff953f7fc3275a5f8ef626fd88`. `main`, en
`d44ac3d0c5211f6250ebac79bdbd7e444062b48f`, era ancestro. Los imports
aislados de `core`, Workbench y los servicios Codex y científicos en
`om_env` procedían del mismo worktree. Se cotejaron las instrucciones
canónicas, el ejecutor de fases, el contrato v4, la sección R y las
operaciones de distribución mediante los archivos de ese worktree.

Se usó exclusivamente `PyxCybSim-1.2.0-d1-semantic-rc1`, fuente
`285b09a32688f64f0a9995c439508bf05c779a6e`, ZIP de 204 204 109 bytes
y SHA-256 `4f5639e1f20413cf9e3ac37f98b6f3b967e17b9324814ae09af55f5fe0b84113`.
Se cotejaron los manifiestos, el inventario, la procedencia Git de los
módulos y los binarios fijados. La extracción D1 presentó 18 000 archivos
idénticos al ZIP antes y después de Workbench. El SHA-256 del ZIP volvió
a coincidir tras el cierre. Las huellas de referencia son las siguientes.

| Componente | SHA-256 |
| --- | --- |
| Codex 0.167.1, `runtime/codex.exe` | `c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3` |
| Esquema oficial app-server v2 | `b1e5d17224b9d9732b5976012438ba78e2cf7e418b67f8f8a5f5cffe301b875d` |
| Broker Windows `p1_windows_egress.exe` | `ad13c83dece4e21e578374f1194664d27c244de25b4cf13fc94c6eb019a48b27` |
| Python embebido `python/python.exe` | `68e047de3721e6a905f72d8e338e90961ebb19616e2104ace94761b796b0fb1c` |
| Módulo `scientific_worker.py` | `2b0748c0f6176a149a2064c373ec3e443c7aac0cbc443c79bd1c0a842bc115cf` |
| Tarea exacta autorizada | `01ee2947e8d30ee9e0ea7e077e4655d8cb16fd5d4ac48e3d1e58e7ec8b8d1ec2` |

Se reauditaron los recibos instalados IPv4/IPv6 de la sección R
y la paridad previa de las cinco tablas con P1-C. El ensayo de
admisión `d1-rehearsal-v4-941bc831`, con red desactivada, llegó al
diálogo SIWC y cerró con `no_dispatch`, sin apertura de navegador y
con cero reservas, turnos aceptados y escrituras. Antes de abrir SIWC
en el invitado Live, las sondas GET públicas y sin credenciales
validaron OIDC/JWKS y TLS a `api.openai.com`. Se confirmó
`store:false`, `stream:true`, herramientas compatibles y continuidad
HTTP/SSE sin identificador remoto de respuesta previo.
[Límites SIWC](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations) ·
[Codex app-server y SIWC](https://developers.openai.com/siwc/token-sharing-open-source/codex-app-server) ·
[Continuidad de razonamiento en Responses](https://developers.openai.com/api/docs/guides/reasoning#preserve-reasoning-without-stored-responses)

Workbench, Codex y el rol científico se aprovisionaron con cuentas
estándar separadas. Se comprobó la renovación bajo sus identidades,
el ámbito efectivo del agente al abrir el proyecto y el broker WFP
con su imagen protegida. La copia externa de `TwoCompDepotWorkingCopy`
quedó declarativamente validada y limpia en Git. El inventario inicial
incluyó `two_comp_depot_working_copy.py` y el binding de la copia.
Las fuentes maestras y las entradas científicas se verificaron íntegras
al cierre. No se ejercitó la identidad efectiva de un Scientific
Worker en ejecución.

El autor completó SIWC y autorizó el proyecto en Workbench. El control
separado de continuidad cifrada se observó inicialmente desmarcado y
el autor lo aceptó. También autorizó el anexo a README. La autoridad
protegida exigía `low`, `replay_reasoning=true` y
`review_posts=false`. Se verificaron catálogo, lease, tarea medida,
hilo efímero y ausencia de reserva antes de armar Run. La integración
volvió a comprobar los ajustes antes de la única reserva. Codex
aceptó un `turn/start`. La selección `gpt-6.1-sol` y `low` quedó acreditada
localmente. El modelo efectivo en el proveedor quedó sin confirmar.

### Proveedor, Codex, Qt y operaciones

| Capa | Evidencia autenticada |
| --- | --- |
| Egreso | Un POST automático de 17 903 bytes al destino oficial. Conexión TLS verificada y escritura completa. HTTP 200. Cero diálogos POST y cero continuaciones. |
| Responses | Ordinal turno 1 y petición 1. El relay observó `siwc_d1_content_tool_fields`, dirección `provider_in`, familia `function_call`, campo `unknown_field` y forma `object`. Cerró con `scope_denied`. Los terminales observado, admitido y entregado quedaron en `null`. |
| Codex y Qt | `turn/completed` con estado `failed`. Qt reportó `failed` y cero cambios. Codex registró `will_retry=false`. El worker de Workbench cerró con `cleanup_failed=false`. |
| Continuidad cifrada | Cero ítems cifrados sellados y cero retransmisiones acreditadas. La interrupción anterior al terminal impide determinar qué habría producido una respuesta completa. |
| Ciencia y herramientas | Cero llamadas de herramienta acreditadas. Bind/Lower, Run, worker científico, cuatro casos LTI, cinco exportaciones, paridad autenticada P1-C, Python y Git quedaron sin ejercitar. La validación declarativa y el Git inicial fueron preparación del controlador. |
| Editor | README y entradas científicas intactos. Se verificaron el árbol y la sincronización del editor al cierre. El anexo, el diff y Review only o Undo quedaron sin ejercitar. |

En la fuente congelada, `decode_item` solo emite esa regla para una
`function_call` de proveedor si `_operational_extension` detecta una
coincidencia. La coincidencia puede darse en el nombre de la clave,
en una propiedad anidada o en un discriminante de tipo anidado. El
recibo acredita la aplicación de esa heurística y la forma de la
extensión. El nombre, la rama exacta de coincidencia, el evento SSE
específico y el significado operativo quedan indeterminados. La
identidad con el campo de la sección P también queda indeterminada.
El relay cerró antes de observar un terminal en los bytes procesados.
El recibo preserva clasificadores y ordinales sin cuerpos, valores
privados ni contenido cifrado.
[Decodificación y clasificación en la fuente congelada](../../gui/pyxcybsim_workbench/services/codex_response_protocol.py)

### Limpieza, recibos y revisión independiente

Se revocaron el consentimiento de proyecto y SIWC. Se retiró el
perfil efímero del navegador. El supervisor verificó ausencia de
procesos de Workbench o de los actores, retiro de broker, filtros WFP
y cuentas temporales, y equivalencia del payload tras la ejecución.
Se restauró la política de ejecución del invitado. Su cierre y
`wsb.exe list --raw` confirmaron inventario vacío. Pasaron la revocación
y la limpieza del intento. El perfil ordinario conserva los riesgos
residuales aceptados de WinSta0 y lecturas ambientales.

El recibo de entrada separó el cupo nuevo de cinco recibos históricos
verificados, cuatro con `spent` y uno con `no_dispatch`. El cupo se
consumió con una reserva y posibilidad de transmisión. El testigo
exclusivo fuera de los mapeos del invitado coteja la intención y el
lanzador. El lanzador verifica su marca de intención dentro del área
de evidencia mapeada y su candado de campaña vive en el host. El
testigo acredita esta ejecución única. Una cuota global entre
invitados queda fuera del alcance acreditado.

Los recibos quedan bajo
`notes/agent-runs/2026-11-27/p1-d1-semantic-confirmation/d1-live-v4-6001a42f/evidence`.

| Recibo | SHA-256 |
| --- | --- |
| `budget-proof.json` | `e39353e0d7f3be64fefd48b041d4366d76e2eeb3a42e97df2484e466414f35fb` |
| `live-pilot-receipt.json` | `0700ed0b8da2f6f7c712c8b9affe45e4f485ca372f8741012c0cdb8009cb2990` |
| `controller-terminal.json` | `76f393d4c6cbaedab81a46aead75e7719b7e115f97c678e1c5998fd8cdba5a67` |
| `project-consent.json` | `495f1ea5eb31897e617b12280658e5cc82870e71e93a161bd8d652a605f08807` |
| `final-inventory.json` | `90255a0b24d45da9c2280c4628d0e08d80902949213f5f5f76d7f282b678a6bb` |
| Testigo del host `host-launch-witness.json` en el directorio de campaña | `464c20582cce624b948defad33d48e9369967d721055e27eba34673b9c5e25f2` |

Los logs bajo `notes/agent-runs/2026-11-27` conservan los comandos
exactos en `COMMAND=` y la salida de `tools/agent/run_monitored.py`
ejecutado en `om_env`.

| Comprobación | Log | Salida |
| --- | --- | --- |
| `tools/agent/env_check.py` e imports con `python -I -B` | `p1_d1_auth_semantic_env_134500.log`, `p1_d1_auth_semantic_imports_134501.log` | 0 ambos |
| Auditoría del ZIP y procedencia Git, runtime y broker | `p1_d1_auth_semantic_archive_134500.log`, `p1_d1_auth_semantic_frozen_sources_135542.log` | 0 ambos |
| Reauditoría D1 sintética IPv4 e IPv6 con `audit_guest.py` | `p1_d1_auth_semantic_previous_v4_134500.log`, `p1_d1_auth_semantic_previous_v6_134501.log` | 0 ambos |
| Cotejo de exportaciones offline con `compare_export.py` | `p1_d1_auth_semantic_p1c_v4_134500.log`, `p1_d1_auth_semantic_p1c_v6_134501.log` | 0 ambos |
| `run-live-guest.ps1 -Mode Rehearsal` y `-Mode Live` | `p1_d1_auth_semantic_rehearsal_135447.log`, `p1_d1_auth_semantic_live_135648.log` | 0 y 1. En Live, controlador 3, producto 0. |
| `audit_live_final.py` y `wsb.exe list --raw` | `p1_d1_auth_semantic_receipts_140205.log`, `p1_d1_auth_semantic_inventory_140204.log` | 0 ambos |
| `tools/agent/check_notes_lifecycle.py` y `git diff --check` | `p1_d1_auth_semantic_lifecycle_140605.log`, `p1_d1_auth_semantic_git_diff_140604.log` | 0 ambos |

Dos revisiones de solo lectura corroboraron la admisión del único
despacho y el dictamen final **PARTIAL autenticado**. La primera pidió
separar la continuidad cifrada sin oportunidad de ejercicio de una
retransmisión fallida y aclaró el alcance del testigo del host. La
segunda cotejó la reserva, el único POST, la regla, la ausencia de
terminales de Responses, el fallo de Codex y Qt y la limpieza.
Se solicitó `gpt-6.2-astra` con esfuerzo `ultra`. El runtime carecía
de atestación de variante y esfuerzo efectivos.

La fase concluye con el cupo gastado y el candidato preservado. El
recibo actual permite localizar la rama del validador, pero agrega las
distintas causas de coincidencia. Antes de plantear otra confirmación,
queda pendiente distinguir esas causas con clasificadores acotados
y pruebas offline contra el contrato fijado. Una variante ambigua
mantiene el rechazo.

## T. Conformidad tipada de Responses y calificación D1 offline

**PASS offline, 27-11-2026. D1 autenticado pendiente.** El candidato
`PyxCybSim-1.2.0-d1-conformance-rc1` se calificó con el app-server oficial
0.167.1 y Responses sintético por TLS en loopback. Consumo de inferencia
real del producto cero. El PARTIAL autenticado y el cupo consumido de
Semantic RC1 permanecen documentados en la sección S.

### Protocolo y comparación con el binario oficial

El [contrato v5](../architecture/codex_d1_responses_protocol.md) define
la proyección de `function_call` del proveedor según la revisión
`0a94398fa60c4fac0e7659e4213a0a36e613dd46` de Codex. El relay entrega
`added`, `done` y el inventario terminal con los miembros validados.
Las propiedades ignoradas por Serde quedan fuera de los eventos
reescritos, del catálogo y del historial autorizado. Los campos
operativos de Responses, incluidos `async` y `caller`, siguen sujetos
a comprobación. Los ecos del actor conservan la validación estricta.

El [comparador nativo](../../tests/test_codex_siwc_native_wire.py) pasó
ocho variantes originales y proyectadas por la lectura SSE del binario
fijado, con una herramienta inerte y dos continuaciones por rama. Usó
claves generadas para objeto, array, texto, número, booleano y nulo,
un valor grande, y señuelos de campos operativos anidados e identidades
alternativas. También contrastó opciones y miembros ignorados de
los metadatos tipados. Coincidieron las invocaciones, los IDs explícitos,
los argumentos literales y los historiales del actor. Los IDs de resultado
generados conservaron la asociación única por `call_id`. Los controles
rechazaron herramientas, argumentos, identidades, estados y modalidades
operativas fuera de contrato sin despacho ni continuaciones. La prueba
TLS de razonamiento cotejó el contenido opaco exacto y omitió sus valores
de los recibos.

### Candidato y procedencia

| Insumo | Identidad comprobada |
| --- | --- |
| Fuente del candidato | `c9b7800a587490b49af0749aa8d756c89216983e` en `codex/authenticated-product-integration`, descendiente de `f5c0501`. |
| ZIP D1 | `PyxCybSim-1.2.0-d1-conformance-rc1-portable-win64.zip`, 204 311 367 bytes, SHA-256 `551ade19343d5b779f27f19bc5edb4feee4141586ea1181df933ade626fcd556`. |
| Base y overlay | Semantic RC1, SHA-256 `4f5639e1f20413cf9e3ac37f98b6f3b967e17b9324814ae09af55f5fe0b84113`. Los 18 000 archivos conservan el inventario. Cambiaron los dos módulos del relay, la procedencia y `RECORD`. [Overlay](../../packaging/p1_d1_responses_conformance_overlay.json) |
| App-server oficial | `codex-cli 0.167.1`, SHA-256 `c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3`. Esquema v2 regenerado, SHA-256 `b1e5d17224b9d9732b5976012438ba78e2cf7e418b67f8f8a5f5cffe301b875d`. |
| Runtime del invitado | `runtime.zip` SHA-256 `ce8d8fc5db59062fdba65ec8a894c84afa5846d4a38a7528f3a07829eaf703a3`. Broker SHA-256 `ad13c83dece4e21e578374f1194664d27c244de25b4cf13fc94c6eb019a48b27`. |
| Ejecución científica | Python embebido SHA-256 `68e047de3721e6a905f72d8e338e90961ebb19616e2104ace94761b796b0fb1c` y `scientific_worker.py` SHA-256 `2b0748c0f6176a149a2064c373ec3e443c7aac0cbc443c79bd1c0a842bc115cf`, iguales a Semantic RC1. |

### Invitados Windows y paridad científica

Cada invitado arrancó de forma independiente con su red externa
desactivada. En cada turno positivo hubo seis POST por TLS verificado,
siete llamadas, seis variantes originales con extensiones y una
llamada base. La captura posterior al sellado verificó las
representaciones exactas para Codex. Las continuaciones conservaron
`[0, 0, 2, 3, 3, 3]` sobres cifrados por POST con consentimiento
separado y procedencia exacta. Los seis terminales Responses quedaron
observados, admitidos y entregados. Codex y Qt cerraron en `completed`.

Se acreditaron los SID separados, los permisos efectivos, la
denegación de Bind/Lower y Run antes del consentimiento desde UI y
servicio, y ambas operaciones a través del Scientific Worker
autorizado desde Codex. Cerraron ambos Jobs científicos y el worker de
Workbench. Cada turno produjo cuatro casos LTI, las comprobaciones
fijas de Python y Git y un anexo a README con diff. Los dos invitados
mostraron Review only según la atribución disponible. El arranque
ordinario de Workbench se comprobó aparte.

Las dos exportaciones coinciden byte a byte con
`notes/agent-runs/2026-11-25/p1c-D1-v4-fc89074b/evidence/case-I-export`.
Se cotejaron 56 filas de observaciones y cuatro filas en cada CSV de
dosis y métricas `auc_cp`, `cmax_cp` y `tmax_cp`. Los logs de exportación
registran SHA-256 por tabla. Las fuentes científicas, los datos de entrada,
las unidades, las dosis, los observables, los grids, los solvers, los
datasets y las métricas se preservaron. La evidencia de ejecución es
LTI local en Scientific Worker bajo Windows. Los runtimes de
Modelica/FMU y R/PKNCA quedan fuera de esta calificación.

Los 25 controles IPv4 y 26 IPv6 incluyeron cancelación y revocación
durante la retención y la revisión, mutaciones operativas y de terminal,
TLS sin confianza y requisitos de campaña. Los controles que
necesitaban una respuesta sintética tuvieron el POST inicial autorizado
y ninguna continuación. Los controles de egreso y la caída inducida
del broker IPv6 dejaron cero escrituras. Se verificaron la limpieza de
Jobs y procesos, el retiro de WFP y cuentas temporales y el inventario
vacío tras cerrar cada invitado.

### Comandos, recibos y revisión

Los logs bajo `notes/agent-runs/2026-11-27` registran `COMMAND=` y
`EXIT_CODE=`. Se ejecutaron desde el worktree con `om_env`, Python
3.12.16, Qt 6.11.3 y OpenSSL 3.6.5 en el host. Los recibos completos,
el arnés, sus insumos y las proyecciones quedan en
`p1-d1-conformance-qualification/` bajo ese directorio.

| Comprobación | Evidencia y salida |
| --- | --- |
| `env_check.py`, imports aislados, versiones y esquema | 0 en `d1_conformance_env_150207.log`, `d1_typed_imports_144142.log`, `d1_conformance_versions_145939.log` y `d1_conformance_schema_145729.log`. |
| Regresión canónica `run_tests.py --scope sandbox` y Qt nativa | 664 y 3 pruebas pasaron con salida 0. QSettings conservados. `pytest_sandbox_tests_test_a1_authenticated_pilot.py_tests_test_a1_codex_offline_transport.py_tests_test_codex__145623.log` y `pytest_sandbox_tests_gui_test_workbench_codex_native.py_145940.log`. |
| Constructor `build_release_candidate.py --d1-only` y auditoría del ZIP | 0 en `d1_conformance_build_145825.log` y `d1_conformance_audit_zip_150453.log`. Cotejo exacto de fuente y payload en instalación normal y después del arranque. |
| Windows IPv4 | `d1-conformance-v4-7587ea29/evidence`. Salida 0 en `d1_conformance_guest_v4_150433.log`, `d1_conformance_audit_v4_150811.log`, `d1_conformance_lti_v4_150811.log` y `d1_conformance_export_v4_150811.log`. |
| Windows IPv6 | `d1-conformance-v6-12ff27e9/evidence`. Salida 0 en `d1_conformance_guest_v6_150748.log`, `d1_conformance_audit_v6_151128.log`, `d1_conformance_lti_v6_151128.log` y `d1_conformance_export_v6_151128.log`. |
| Inventario del host `wsb.exe list --raw` | 0, vacío, en `d1_conformance_inventory_151128.log`. |
| Consistencia de cierre | `check_notes_lifecycle.py`, `manage_prompt_projection.py --check` y `git diff --check f5c0501` en los logs `d1_conformance_closure_*.log`. |

La primera corrida focal devolvió 1 por cuatro expectativas de v4 en
las pruebas, corregidas en sus respectivos casos de conformidad
(`pytest_sandbox_tests_test_codex_protocol_conformance.py_tests_test_codex_siwc_native_wire.py_tests_test_codex__145044.log`).
El primer generador TLS con Python aislado devolvió 1 porque el
paquete de pruebas carecía de importación instalada. La repetición
ejecutó el helper del repositorio por ruta y devolvió 0 en
`d1_conformance_tls_fixture_145729.log`. El conjunto final pasó sin
cambios en el entorno ni en las guardas de producción.

La revisión independiente de solo lectura contrastó Serde, SSE,
router y cliente HTTP de Codex fijado con la proyección, la retención
hasta admisión, las capacidades, el historial y las puertas científicas
de PyxCybSim. Recalculó las huellas de ambos ZIP y cotejó los dos
manifiestos de entrada, los recibos de terminales y cierre, los
controles instalados y la paridad P1-C. La revisión respalda el
PASS offline del candidato. El modelo y el esfuerzo se heredaron de la
sesión, sin variante ni esfuerzo explícitos. El runtime revisor carece
de atestación efectiva. Las huellas de Semantic RC1 y de los seis
recibos de cierre de la sección S se volvieron a cotejar.

El campo que produjo el PARTIAL real sigue indeterminado. V5 cubre
las extensiones que Serde ignora dentro del perfil fijado. Formas
operativas, inválidas o sin equivalencia demostrada conservan el cierre.
La confirmación con un proveedor y una cuenta reales constituye la
[siguiente puerta autorizable](../design/codex_authenticated_product_integration_roadmap.md#propuesta-para-un-único-turno-d1-con-conformance-rc1).

## U. Confirmación autenticada de Conformance RC1

**PARTIAL autenticado, 27-11-2026. Cupo consumido 1/1.** El invitado
Live IPv4 usó exclusivamente `PyxCybSim-1.2.0-d1-conformance-rc1`,
fuente `c9b7800a587490b49af0749aa8d756c89216983e` y ZIP SHA-256
`551ade19343d5b779f27f19bc5edb4feee4141586ea1181df933ade626fcd556`.
Se conservaron los artefactos congelados, el contrato v5 y el PASS offline
de la sección T. No se abrió otro intento.

### Admisión, autorización y consumo

Se verificaron el inventario y los blobs Git del ZIP, Codex 0.167.1,
el esquema v2, el broker, `om_env`, los orígenes de importación y la
paridad P1-C de ambos invitados sintéticos. El arnés de la sección S se
copió a un directorio nuevo con los pins de Conformance RC1. El supervisor
exigió el opt-in de README antes de armar el turno y añadió un testigo
exclusivo del lanzamiento en el host, fuera de los mapeos del invitado.
El testigo liga el intento y la huella del lanzador. El presupuesto nuevo
se verificó contra seis recibos históricos separados.

Rehearsal `d1-rehearsal-v4-734f154c` llegó al diálogo SIWC con red
desactivada y cerró con `no_dispatch`, navegador cerrado y cero
reservas, turnos aceptados y POST. Los manifiestos de Rehearsal y Live
coinciden en archivos, huellas y tamaños. En Live pasaron las sondas públicas
OIDC/JWKS y TLS sin credenciales. Se verificaron las identidades
separadas, la renovación bajo su identidad, las DACL, WFP y la imagen
protegida del broker. El invitado creó y validó declarativamente una
copia externa de TwoCompDepot y su experimento LTI, con módulo asociado
y Git limpio en `0fa72c11b458fed97fdf3af933dbe3472324d95b`. La tarea
conservó SHA-256
`01ee2947e8d30ee9e0ea7e077e4655d8cb16fd5d4ac48e3d1e58e7ec8b8d1ec2`.

El autor completó SIWC, autorizó el proyecto y dio su conformidad al
anexo de README. El control separado de razonamiento cifrado se observó
inicialmente desmarcado y el autor lo aceptó. Se verificaron catálogo,
plan, lease, hilo efímero, `gpt-6.1-sol`, esfuerzo `low` y
`review_posts=false` antes de armar el despacho. Codex aceptó un
`turn/start`. El relay aprobó automáticamente un POST de 17 903 bytes,
lo escribió íntegramente por TLS verificado y recibió HTTP 200. Hubo
cero diálogos de revisión por POST, cero continuaciones y cero reintentos.

### Resultado y alcance acreditado

| Capa | Evidencia autenticada |
| --- | --- |
| Responses | Turno 1, petición 1. El relay v5 denegó `siwc_d1_content_tool_private_metadata`, en `provider_in`, familia `function_call`, campo `internal_chat_message_metadata_passthrough`, forma `object`. Cerró con `scope_denied`. Terminal observado, admitido y entregado en `null`. Modelo efectivo sin atestación. |
| Codex y Qt | Ambos terminaron en `failed`. Codex registró `will_retry=false`. Qt reportó cero cambios. Cerró el worker de Workbench con `cleanup_failed=false`. |
| Herramientas y ciencia | Cero llamadas acreditadas. Lecturas del agente, Bind/Lower, Run, Scientific Worker, cuatro casos LTI, Python y Git del agente, exportación y paridad P1-C autenticada quedaron sin ejercicio. La validación declarativa y el Git inicial fueron del controlador. Se preservaron las entradas científicas y el Git de la copia. |
| Continuidad y cambios | Cero sobres sellados y cero retransmisiones. El corte previo al terminal dejó la continuidad sin ocasión de ejercitarse. README intacto y editor sincronizado. Sin anexo, diff del agente ni Review only o Undo. |
| Revocación y limpieza | Se revocaron proyecto y SIWC. Se retiraron perfil efímero de navegador, procesos, broker, filtros WFP y cuentas temporales. Se comprobó la identidad del payload al cierre, la restauración de la política del invitado y el inventario vacío del host. |

Para un objeto de proveedor de esa familia, `decode_item` de la fuente
congelada filtra primero los miembros que Serde ignora. La denegación
acredita al menos una opción reconocida con valor no nulo entre
`turn_id`, `create_time`, `content_item_kinds` y `content_item_metadata`.
El recibo carece de la clave exacta y su valor. La ausencia de un
terminal observado acota el fallo a `response.output_item.added`
o `response.output_item.done`.
La regla específica v5 se distingue de la denegación por campo
desconocido de la sección S. La relación entre sus cargas permanece
indeterminada. [Contrato de metadatos](../architecture/codex_d1_responses_protocol.md#objeto-auxiliar-y-diagnóstico-de-entrada)

### Recibos y revisión

Los recibos quedan bajo
`notes/agent-runs/2026-11-27/p1-d1-conformance-confirmation/d1-live-v4-ec8e24cc/evidence`.

| Recibo | SHA-256 |
| --- | --- |
| `budget-proof.json` | `16ee4332ed059033abf54d58c0dcae2b86470959af5f6f998f3bd33dba9366ee` |
| `live-pilot-receipt.json` | `cf72fd279dd1b400b10abb0279f295947ac91346854cf4b2fc89ceb5e16a931e` |
| `controller-terminal.json` | `76f393d4c6cbaedab81a46aead75e7719b7e115f97c678e1c5998fd8cdba5a67` |
| `project-consent.json` | `495f1ea5eb31897e617b12280658e5cc82870e71e93a161bd8d652a605f08807` |
| `final-inventory.json` | `90255a0b24d45da9c2280c4628d0e08d80902949213f5f5f76d7f282b678a6bb` |
| `host-launch-witness.json` en el directorio de campaña | `77a21e094b38a03c582caf0c17cc651016f9d89f84c694243efa726da06e916b` |

Los logs de `notes/agent-runs/2026-11-27` conservan los comandos
exactos y las salidas en `COMMAND=` y `EXIT_CODE=`.

| Comprobación | Logs y salida |
| --- | --- |
| `env_check.py` e imports aislados | 0 en `d1_live_conformance_env_184803.log` y `d1_live_conformance_imports_184831.log`. |
| Inventario del ZIP y cotejo Git, broker, runtime y esquema | 0 en `d1_live_conformance_archive_184831.log` y `d1_live_conformance_frozen_185009.log`. |
| Auditoría de invitados y paridad offline | 0 en `d1_live_conformance_evidence_v4_185009.log`, `d1_live_conformance_evidence_v6_185009.log`, `d1_live_conformance_parity_v4_185009.log` y `d1_live_conformance_parity_v6_185009.log`. |
| `run-live-guest.ps1 -Mode Rehearsal` | 0 en `d1_live_conformance_rehearsal_185045.log`. |
| `run-live-guest.ps1 -Mode Live` | 1 en `d1_live_conformance_authenticated_185308.log`. Controlador 3, producto 0. |
| `audit_live_final.py` y `wsb.exe list --raw` | 0 en `d1_live_conformance_receipts_185644.log` y `d1_live_conformance_inventory_185641.log`. |
| Consistencia documental y Git | `check_notes_lifecycle.py` y `git diff --check` en los logs `d1_live_conformance_closure_*.log`. |

La revisión independiente de solo lectura confirmó Rehearsal, el único
consumo, el diagnóstico de protocolo, el alcance científico sin
ejercicio y la limpieza. La llamada de revisión heredó modelo y
esfuerzo sin selección explícita ni atestación efectiva. La ejecución
se detiene tras este dictamen, con la decisión de continuación en
manos del autor.

## V. Política de metadatos internos y Metadata RC1 offline

**PASS offline, 27-11-2026. Confirmación autenticada pendiente.**

La fase parte de `fbee8f1` y conserva los candidatos y recibos de las
secciones S a U. El único intento autenticado de Conformance RC1
permanece PARTIAL y su cupo consumido. Para Metadata RC1 se usaron
proveedores sintéticos locales por TLS. Inferencia real, reservas
autenticadas y OAuth real durante la fase: cero.

### Equivalencia de protocolo y autorización

El [contrato v6](../architecture/codex_d1_responses_protocol.md) separa
la decodificación de `function_call`, la proyección canónica y la
autorización de la operación. Se comparó el binario oficial Codex
0.167.1 con la fuente fijada. El tipo admite atribución nula, un mapa
tipado y la secuencia posicional compatible con Serde. `turn_id` y
`create_time` comprueban sus tipos. `content_item_kinds` y
`content_item_metadata` aplican `DefaultOnError`. `cell_id`,
`executed_tool_calls` y `tool_calls_complete` se omiten al deserializar.
La proyección elimina toda esa atribución y las extensiones que Serde
ignora. Preserva la identidad, la herramienta y los argumentos
literales. [Tipos de Codex 0.167.1](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/protocol/src/models.rs)

El comparador alimentó al app-server oficial con ítems originales del
corpus y con sus proyecciones. Comparó las notificaciones de
deserialización, herramienta, `call_id`, argumentos, efecto local del
callback e historial de la siguiente petición. También ejercitó formas
que el runtime rechaza. Las `dynamicTools` autorizadas por D1 tienen
`NativeReview::Disabled` en Codex. Las revisiones de Workbench se
mantienen bajo la autoridad del host. En el hilo efímero, Codex puede
atribuir un turno a un ítem de su historial en memoria. Codex elimina
esa atribución al preparar el POST del proveedor D1 y el relay coteja el
eco y el prefijo con la misma proyección. Los controles del POST siguen
aplicándose a los campos que realmente se transmiten.

Ante un terminal válido, el relay coteja las representaciones
correlacionadas y comprueba la capacidad y los argumentos antes de
entregar una llamada. El recibo distingue la familia y posición, la
decodificación, la atribución descartada, la validación de la operación,
el terminal observado, admitido y escrito y el resultado de herramienta.
La huella del cuerpo se omite cuando contiene razonamiento opaco.
La proyección del exportador admite recibos históricos.

### Candidato y fuente

| Elemento | Identidad |
| --- | --- |
| Candidato D1 | `PyxCybSim-1.2.0-d1-metadata-rc1`, fuente `45e25315363aacbe8c3e6d1b5be9019eb71f8b2b` |
| ZIP portátil Win64 | SHA-256 `eddd1ac3676ca24e22a796e1682872542525f9a597aea83767ee9bb34d77093d`, 204 204 032 bytes y 18 000 archivos |
| Base del overlay | Conformance RC1, la huella congelada de la sección U |
| Codex oficial 0.167.1 | Fuente `0a94398fa60c4fac0e7659e4213a0a36e613dd46`, ejecutable Win64 SHA-256 `c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3` |
| ZIP del runtime | SHA-256 `ce8d8fc5db59062fdba65ec8a894c84afa5846d4a38a7528f3a07829eaf703a3` |
| Esquema app-server v2 | SHA-256 `b1e5d17224b9d9732b5976012438ba78e2cf7e418b67f8f8a5f5cffe301b875d` |
| Broker Windows | SHA-256 `ad13c83dece4e21e578374f1194664d27c244de25b4cf13fc94c6eb019a48b27` |
| Ejecución científica | Python embebido SHA-256 `68e047de3721e6a905f72d8e338e90961ebb19616e2104ace94761b796b0fb1c` y `scientific_worker.py` SHA-256 `2b0748c0f6176a149a2064c373ec3e443c7aac0cbc443c79bd1c0a842bc115cf`, heredados de Conformance RC1 |

El constructor canónico se ejecutó con `--d1-only --repackage-from` y
`packaging/p1_d1_metadata_overlay.json`. La auditoría cotejó los
inventarios y los seis módulos del relay byte a byte contra Git.
Las otras dos diferencias del ZIP corresponden a procedencia y
`RECORD`. El resto del payload, incluido el runtime de ejecución
aislada, conservó sus bytes.

### Calificación instalada y paridad P1-C

Los invitados `d1-metadata-v4-9236c1b3` y `d1-metadata-v6-9974a4de`
arrancaron por separado con red externa desactivada. En cada invitado,
el turno positivo del app-server oficial completó seis POST por TLS
verificado con autorización automática y `review_posts=false`.
El proveedor sintético suministró siete llamadas, seis con extensiones
y una de control. Tres incluyeron atribución tipada poblada, con
mapas y secuencias. La traza registra 21 observaciones de ítem,
nueve proyecciones de atribución, 14 validaciones de operación en
`done` e inventario terminal, y siete entregas después de admitir
los terminales. El caso positivo quedó libre de la denegación histórica.
Los seis terminales de Responses se observaron, admitieron y
entregaron. Codex y Qt cerraron en `completed`.

La continuidad cifrada requirió consentimiento independiente,
inicialmente desmarcado. Las continuaciones enviaron exactamente los
sobres autorizados del mismo turno, con cantidades
`[0, 0, 2, 3, 3, 3]` por POST. El proveedor sintético cotejó sus
valores con el corpus. El auditor verificó la ausencia de marcadores
de atribución privada y de contenido opaco en las trazas y recibos.

Se verificaron SID separados, DACL, custodia del broker, WFP y la
denegación de Bind/Lower y Run antes del consentimiento desde UI y
servicio. Desde Codex ambas operaciones usaron el Scientific Worker
autorizado y cerraron sus Jobs. Cada turno produjo cuatro casos LTI,
tres lecturas, las comprobaciones fijas de Python y Git y un anexo
acotado a README. Ambos invitados mostraron diff y Review only según
la atribución disponible. IPv6 también ejercitó la aprobación separada
del anexo. El arranque ordinario de Workbench se verificó aparte.

IPv4 e IPv6 cotejaron los cinco CSV byte a byte con la referencia
`notes/agent-runs/2026-11-25/p1c-D1-v4-fc89074b/evidence/case-I-export`.
Coincidieron 56 filas de observaciones, cuatro de eventos de dosis
y cuatro en cada métrica `auc_cp`, `cmax_cp` y `tmax_cp`. Los logs de
exportación registran las cinco huellas. Se preservaron las
declaraciones y entradas científicas, los solvers, las dosis, los
observables, los grids, las unidades, los datasets y las métricas.
La evidencia científica corresponde a LTI local. Modelica/FMU y
R/PKNCA quedan fuera de esta calificación.

Los 25 controles IPv4 y 26 IPv6 cubrieron atribución mal tipada,
identidades, argumentos y modalidades no autorizadas, correlación,
cancelación, revocación y TLS sin confianza. Los casos de entrada
alcanzaron como máximo el POST sintético inicial autorizado,
sin herramientas ni continuaciones. Los bloqueos de egreso y la
caída inducida del broker IPv6 dejaron cero escrituras. Cerraron
los procesos, los Jobs y el broker, se retiraron WFP y las cuentas
temporales, y la política de ejecución y el inventario se
restauraron al cierre de cada invitado.

### Comandos y evidencia local

Los logs están bajo `notes/agent-runs/2026-11-27`. Cada log incluye el
comando efectivo en `COMMAND=` y su salida en `EXIT_CODE=`. Las
comprobaciones del host se lanzaron con
`conda run --no-capture-output -n om_env` en Windows 11 compilación
26300, Python 3.12.16, Qt 6.11.3 y OpenSSL 3.6.5.

| Comprobación | Log y salida |
| --- | --- |
| `env_check.py`, orígenes locales de core, Workbench y Scientific Worker | 0 en `d1_metadata_env_190733.log` y `d1_metadata_imports_191702.log`. Ruff opcional ausente. |
| Versiones del host y fixture TLS nuevo | 0 en `d1_metadata_versions_193120.log` y `d1_metadata_tls_191702.log`. |
| `run_tests.py --scope sandbox`, fronteras de Codex, Workbench, ciencia y distribución | 669 pasaron, 0 en `pytest_sandbox_tests_test_a1_authenticated_pilot.py_tests_test_a1_codex_offline_transport.py_tests_test_codex__191659.log`. |
| Qt nativa, `tests/gui/test_workbench_codex_native.py` | 3 pasaron, 0 en `pytest_sandbox_tests_gui_test_workbench_codex_native.py_191950.log`. |
| Regresión de prompts y rutas manuales de Workbench | 103 pasaron, 0 en `pytest_sandbox_tests_test_llm_prompts.py_tests_test_manage_prompt_projection.py_tests_gui_test_workbench_decla_193142.log`. Las tres suites registraron una advertencia de deprecación de Dash. |
| `build_release_candidate.py` y auditoría de ZIP | 0 en `d1_metadata_build_191948.log` y `d1_metadata_audit_zip_192624.log`. Pasaron apertura del producto, equivalencia posapertura e inventario exacto. |
| Lanzamiento y cierre de Windows IPv4 | 0 en `d1_metadata_guest_v4_192625.log`. |
| Lanzamiento y cierre de Windows IPv6 | 0 en `d1_metadata_guest_v6_192936.log`. |
| Auditoría de recibos, proyección saneada y CSV | 0 en `d1_metadata_{audit,projection,export}_v4_192936.log` y `d1_metadata_{audit,projection,export}_v6_193247.log`. |
| Inventario final de Windows Sandbox | 0, vacío, en `d1_metadata_inventory_193246.log`. |
| Ciclo de vida de notes y proyección canónica | 0 en `d1_metadata_closure_notes_193142.log` y `d1_metadata_closure_prompt_193018.log`. |
| Git y preservación de fuentes científicas | `git diff --check`, `git diff --check fbee8f1` y `git diff --exit-code fbee8f1 -- core models experiments` en los logs `d1_metadata_closure_git_*.log`. |

El arranque de ambos invitados registró el error transitorio
`0x80070520` antes de que el canal del invitado estuviera listo.
El reintento de inicialización del propio arnés recuperó el canal.
Ambas ejecuciones cerraron con salida 0 y sin timeout.

Los recibos quedan en `p1-d1-metadata-qualification/`, bajo el
directorio de logs. SHA-256 de los archivos principales en cada
subdirectorio `evidence`.

| Recibo | IPv4 | IPv6 |
| --- | --- | --- |
| `same-window-runtime.jsonl` | `97ce0118a017b3928f15c1fe9823179e42598b3d80040d78d3b5bd223a8566e9` | `4cc8fe92f5c0a3a3bb734dd41f583a637a0dc9af074a8044fd09952e477b2def` |
| `codex-identity.log` | `3990d0be62507f507e9d79a0b632b9ee3f050837bb971f4ead9f915a3990822d` | `3ef4ff01b4a6545bb9eff205abebd1c65c9cfbb15c785abee6fd8b13aed4ead8` |
| `final-inventory.json` | `64f116c3d2cade5061c257494a24ce2951a9e551ec62f867b177fb4bbe250aca` | `64f116c3d2cade5061c257494a24ce2951a9e551ec62f867b177fb4bbe250aca` |

### Dictamen independiente y siguiente puerta

La revisión de solo lectura detectó inicialmente que el preflight del
POST inspeccionaba la atribución descartable del eco. Se corrigió esa
ruta y se verificaron tanto la admisión de la atribución como el
rechazo de las mismas claves en campos transmisibles. La revisión
conjunta cotejó las dos huellas de candidato, los seis módulos del
overlay, los recibos de ambos invitados y las cinco tablas directamente
contra P1-C. El dictamen fue PASS offline, con las garantías de
ejecución, autorización y limpieza cubiertas. La revisión se solicitó
a un subagente de solo lectura con modelo y esfuerzo heredados, sin
selección explícita. La identidad efectiva del modelo revisor carece
de atestación independiente.

La opción exacta del intento autenticado anterior sigue indeterminada.
La calificación cubre Codex 0.167.1 y el contrato v6 con TLS sintético.
Queda pendiente la compatibilidad con la cuenta y el proveedor real en
la [confirmación de Metadata RC1](../design/codex_authenticated_product_integration_roadmap.md#propuesta-para-un-único-turno-d1-con-metadata-rc1),
condicionada a una nueva autorización.

## W. Confirmación autenticada de Metadata RC1

**PARTIAL autenticado, 27-11-2026. Cupo consumido 1/1.** Candidato
`PyxCybSim-1.2.0-d1-metadata-rc1`, fuente
`45e25315363aacbe8c3e6d1b5be9019eb71f8b2b`, ZIP SHA-256
`eddd1ac3676ca24e22a796e1682872542525f9a597aea83767ee9bb34d77093d`.
El PASS offline de la sección V se conserva. El alcance editable del
cierre se limitó a este informe y al roadmap.

### Admisión y presupuesto

Pasaron el cotejo del ZIP y sus blobs Git, el runtime oficial
Codex 0.167.1, el esquema v2, el broker, las fronteras Windows,
las dos auditorías offline y la paridad P1-C de IPv4 e IPv6.
El arnés de la sección U se copió a una campaña nueva con pins
de Metadata RC1, siete recibos históricos y filtrado saneado de
los recibos de v6.

Rehearsal `d1-rehearsal-v4-f7bc85ac` llegó al diálogo con red
desactivada y cerró con salida 0, inventario vacío y `no_dispatch`.
Registró cero aperturas de navegador, reservas, turnos y POST.
Live `d1-live-v4-e84d69fe` usó los mismos once insumos, huellas y tamaños
y un testigo de lanzamiento exclusivo del host. Pasaron las sondas
públicas OIDC/JWKS y TLS previas a SIWC, la equivalencia del payload,
los SID separados, las DACL de autoridad, el broker y WFP. Cada
invitado creó una copia externa nueva del par TwoCompDepot/LTI,
con su módulo asociado y Git limpio. La tarea conservó SHA-256
`01ee2947e8d30ee9e0ea7e077e4655d8cb16fd5d4ac48e3d1e58e7ec8b8d1ec2`.

El autor completó SIWC y aceptó proyecto, anexo de README y
continuidad cifrada en el control independiente, inicialmente
desmarcado. Se verificaron plan, catálogo, lease, hilo efímero,
`gpt-6.1-sol`, esfuerzo solicitado `low` y `review_posts=false`.
El supervisor reservó y Codex aceptó exactamente un `turn/start`.
El relay autorizó automáticamente ocho POST del mismo turno por
TLS verificado. Los ocho se escribieron completos y recibieron
HTTP 200. Hubo cero reintentos y cero diálogos por POST.

### Resultado acreditado

| Frontera | Resultado |
| --- | --- |
| Responses, POST 1–7 | Siete terminales `response.completed` observados, admitidos y entregados. Modelo efectivo `gpt-6.1-sol` en esos siete terminales. Siete llamadas con atribución del proveedor proyectada, operación validada y entrega registrada. Hubo 21 observaciones de ítem, entre `added`, `done` e inventario terminal. |
| Responses, POST 8 | V6 emitió `siwc_d1_content_unknown_fields` en `provider_in`, familia `message`, campo desconocido de forma `object`, `tool_intent=false`. El relay cerró con `scope_denied`. Terminal observado, admitido y entregado nulos. Cero llamadas entregadas en esa respuesta. |
| Codex y Qt | Ambos cerraron en `failed`, tras las operaciones de los siete POST previos. Codex registró `will_retry=false`. Qt reportó un archivo modificado. El worker de Workbench cerró con `cleanup_failed=false`. |
| Herramientas y ciencia | Tres lecturas, Bind/Lower y Run con Scientific Worker aislado, comprobaciones Python y Git, y un anexo a README. Se acreditó el SID y cierre de ambos Jobs científicos. Cuatro casos LTI sobre el módulo de la copia. La exportación del controlador produjo cinco CSV idénticos byte a byte a P1-C. Las entradas científicas y los controles Git se conservaron. |
| Cambios | README fue el único cambio en la copia. Diff y editor sincronizados, con Review only según atribución. |
| Continuidad | Cero sobres sellados en las siete respuestas admitidas y cero retransmisiones en los ocho POST. La respuesta rechazada no llegó a sellarse. El replay real quedó sin ejercicio verificable. |
| Cierre | Se revocaron proyecto y SIWC. Se retiraron el perfil efímero del navegador, procesos, WFP, broker y cuentas temporales. Se verificaron equivalencia del payload, restauración de la política de ejecución e inventario final vacío. |

El recibo no identifica la clave, su valor ni si pertenecía a la
envoltura de `message` o a un bloque `output_text`. El código fijado
emite la misma categoría saneada en ambas posiciones. La ruta de
código sitúa el fallo en `response.output_item.done`. El evento
`added` del mensaje difiere su interpretación y el relay habría
marcado un terminal antes de cotejar su inventario. La compatibilidad
de la atribución de `function_call` queda acreditada para las siete
llamadas de este intento. El bloqueo pendiente pertenece al contrato
de mensajes. [Contrato Responses v6](../architecture/codex_d1_responses_protocol.md)

### Recibos y comandos

Los recibos están en
`notes/agent-runs/2026-11-27/p1-d1-metadata-confirmation/d1-live-v4-e84d69fe/evidence`.
Los logs bajo `notes/agent-runs/2026-11-27` contienen los comandos
exactos y sus salidas.

| Control | Evidencia |
| --- | --- |
| `env_check.py`, orígenes y sintaxis del arnés | 0 en `d1_live_metadata_env_194025.log`, `d1_live_metadata_imports_194204.log` y `d1_live_metadata_syntax_194204.log`. |
| ZIP y artefactos fijados | 0 en `d1_live_metadata_archive_194026.log` y `d1_live_metadata_frozen_194203.log`. |
| Admisión offline IPv4/IPv6 y paridad P1-C | 0 en `d1_live_metadata_admission_{v4,v6}_194026.log` y `d1_live_metadata_parity_{v4,v6}_194029.log`. |
| Rehearsal y Live | 0 en `d1_live_metadata_rehearsal_194221.log`. Live 1 en `d1_live_metadata_authenticated_194433.log`, con controlador 3 y producto 0. |
| Paridad P1-C autenticada y auditor de recibos | 0 en `d1_live_metadata_parity_195001.log` y `d1_live_metadata_receipts_195003.log`. El auditor clasificó PARTIAL. |
| Inventario final y consistencia documental | Inventario vacío, 0 en `d1_live_metadata_inventory_195000.log`. Comprobaciones de cierre en `d1_live_metadata_closure_*.log`. |

| Recibo | SHA-256 |
| --- | --- |
| `budget-proof.json` | `d4e2eeb770f3ce49f7a19a847aab41cf85320930d2222f72db2ee942ef69e00f` |
| `live-pilot-receipt.json` | `33a09d40c68c1f35d92224e338644fee1fcefca66ba8045410b2a65994b7ac0f` |
| `controller-terminal.json` | `46792aee7bbc78e263c38c856c768d5c2dda4d36032c970562c64cf064d1331e` |
| `project-consent.json` | `495f1ea5eb31897e617b12280658e5cc82870e71e93a161bd8d652a605f08807` |
| `function-call-observations.json` | `ef221f1634587e6137fdf2bbe2579c647a100dd431d75d46bc00e66c808cd44f` |
| `reasoning-observations.json` | `825e95e1b76231a3590e685e18fb6b8c9207576ef7072f29ca2679a0b6ddf015` |
| `final-inventory.json` | `90255a0b24d45da9c2280c4628d0e08d80902949213f5f5f76d7f282b678a6bb` |
| `host-launch-witness.json` en el directorio de campaña | `9e067579d786d63ae3ea8dc625460ecb60aa26a76c6307e26500c7eed39c7a2c` |

La revisión independiente de solo lectura confirmó admisión, consumo
único, las siete llamadas canonicalizadas, el diagnóstico del octavo
POST, la paridad y la limpieza. Modelo y esfuerzo de revisión
heredados de la sesión, sin selección explícita ni atestación
efectiva. La fase queda cerrada y cualquier continuación requiere
una decisión independiente del autor.

## X. Conformidad integral de ResponseItem y calificación de Items RC1

**PASS offline, 27-11-2026.** El resultado posterior se documenta en
la [confirmación autenticada](#y-confirmación-autenticada-de-items-rc1).

La recuperación parte de `fae5247`. Conserva el PARTIAL autenticado
de Metadata RC1 y su evidencia de siete operaciones y paridad P1-C.
El recibo de la sección W registra un objeto desconocido en
`message`. Su nombre, valor y posición efectiva siguen
indeterminados. La fase se ejecuta con proveedor sintético local,
sin OAuth, reservas ni inferencia reales.

### Contrato y oráculo

La [política v7](../architecture/codex_d1_responses_protocol.md)
proyecta la forma tipada de cada ítem admitido en la entrada del
proveedor, sus snapshots y el eco de Codex. Conserva las variantes
de fase, el texto, los IDs pertinentes y los arrays tipados de
`output_text`. Una extensión ignorada en la envoltura o en un
bloque se descarta. Los elementos de `annotations` y `logprobs`
se conservan como datos JSON, incluidos arrays vacíos, booleanos
y decimales de precisión superior a un float binario. Cuando
esos arrays contienen referencias opacas, adjuntos o caracteres
fuera de la política de egreso, el resultado local puede
conservarlos. Si la respuesta requiere una continuación, el relay
deniega antes de despachar una herramienta. El POST derivado se
verifica otra vez bajo la autoridad del turno.

La atribución tipada de mensaje y razonamiento se mantiene en el
historial efímero de Codex y queda fuera del POST y de la autoridad
PyxCybSim. Las llamadas conservan la semántica v6 para atribución,
identidad y argumentos literales. El razonamiento mantiene
consentimiento y procedencia separados. El estado incompleto de
un ítem impide usar su sobre en una continuación.

El binario oficial 0.167.1 recorrió dos brazos por TLS sintético,
uno con la entrada original y otro con el relay v7. Ambos completaron
ocho POST y siete callbacks inertes. Se compararon notificaciones
`rawResponseItem/completed`, deltas, fases presentes y ausentes,
atribución tipada del mensaje, historial efectivo de Codex,
órdenes de llamada, argumentos y efectos. Pasó además la variante
de solo texto sin fase. Los controles negativos comprobaron cambios
de tipo, identidad, fase, orden y texto, valores estructurados
alterados, modalidades ajenas, e inventario divergente. Se probó el
cierre previo al despacho de una llamada si la continuación contiene
un recurso opaco, metadata no revisable o un sobre incompleto.

### Artefactos y controles del host

| Elemento | Identidad o evidencia |
| --- | --- |
| Candidato | `PyxCybSim-1.2.0-d1-items-rc1`, fuente `6ed711073bc94274c05c607749f5d0d59448c0d3` |
| ZIP D1 portátil | SHA-256 `4458f247696c7c23b0e9be2365a016d9b199ca2f9bc419422a25e51dbaa435ff`, 204 097 348 bytes, 18 000 archivos |
| Candidato predecesor | Metadata RC1, misma huella y evidencia autenticada de la sección W |
| Runtime | Codex 0.167.1 oficial, commit `0a94398fa60c4fac0e7659e4213a0a36e613dd46`, ejecutable `c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3` |
| ZIP del runtime, esquema v2 y broker | Huellas fijadas en la sección V, revalidadas con el verificador y el arnés |

El constructor canónico usó `--d1-only --repackage-from` y
`packaging/p1_d1_items_overlay.json`. La auditoría corroboró cinco
blobs Git y dos cambios de procedencia y `RECORD`. La ejecución
aislada, el contenido científico y el resto del payload se heredaron
byte a byte. La auditoría Git de `core`, `models` y `experiments`
terminó con salida 0.

Los logs de `notes/agent-runs/2026-11-27` conservan `COMMAND=` y
`EXIT_CODE=`. Las comprobaciones del host se lanzaron con
`conda run --no-capture-output -n om_env`.

| Control | Salida y log |
| --- | --- |
| Entorno, orígenes Python y preservación de Metadata RC1 | 0 en `d1_items_env_195630.log`, `d1_items_imports_195630.log` y `d1_items_predecessor_195630.log`. |
| Regresión general de fronteras y distribución | 685 pasaron con 0 en `pytest_sandbox_tests_test_a1_authenticated_pilot.py_tests_test_a1_codex_offline_transport.py_tests_test_codex__201233.log`. |
| Regresión focal del commit congelado, incluidos los comparadores del binario y el último control de metadata | 262 pasaron con 0 en `pytest_sandbox_tests_test_codex_protocol_conformance.py_tests_test_codex_siwc_native_wire.py_tests_test_codex__201517.log`. |
| Qt nativa, prompts y rutas manuales | 3 y 103 pasaron con 0 en `pytest_sandbox_tests_gui_test_workbench_codex_native.py_202710.log` y `pytest_sandbox_tests_test_llm_prompts.py_tests_test_manage_prompt_projection.py_tests_gui_test_workbench_decla_201611.log`. |
| TLS local nuevo, sintaxis del arnés y proyección de prompts | 0 en `d1_items_tls_201017.log`, `d1_items_harness_syntax_201307.log` y `d1_items_closure_prompts_201611.log`. |
| Construcción, apertura del producto y auditoría ZIP | 0 en `d1_items_build_201432.log` y `d1_items_audit_zip_202135.log`. |

Durante el desarrollo, el corpus anterior detectó expectativas
obsoletas para los arrays y un fallo al entregar un terminal fallido
tras retención. Se corrigieron el orden de entrega y las expectativas.
El comparador de solo texto se ajustó al ID objetivo de Codex.
El primer wrapper Qt omitió sus tres casos porque faltaba el pin del
ejecutable. Se repitió con `PYXCYBSIM_A1_CODEX_EXE` y se ejecutaron
los tres casos. La revisión del arnés también corrigió la búsqueda
de claves ignoradas para limitarla a los ítems de mensaje.
Las corridas finales registraron una advertencia de deprecación
de Dash. Las pruebas con el binario apuntaron a loopback.

### Ejecución instalada en Windows

IPv4 `d1-items-v4-73ee92f4` e IPv6 `d1-items-v6-bb84f5a1`
se iniciaron por separado con red externa desactivada y Codex
0.167.1. Cada turno sintético completó ocho POST por TLS y siete
operaciones. Los ocho terminales de Responses quedaron observados,
admitidos y entregados. Codex y Qt cerraron en `completed`.
Los siete ítems ejecutables se entregaron después de sellar su
terminal y después de verificar la capacidad. De las 21 observaciones
de llamada, nueve descartaron atribución de proveedor y 14 fueron
validaciones en `done` e inventario terminal.

La octava respuesta correlacionó `added`, dos deltas,
`output_text.done`, `output_item.done` y el inventario terminal.
Se comprobó el ID, el orden de los bloques, `final_answer` y el texto
visible en Qt. El fixture contenía extensiones tanto en `message`
como en `output_text`. El comentario anterior probó la permanencia
de los arrays estructurados con su texto y fase en el historial
saliente. El turno verificó replay autorizado con las cantidades
`[0, 0, 2, 3, 3, 3, 3, 3]` y cotejo byte a byte de los sobres
en el loopback. El auditor verificó la ausencia de los marcadores
auxiliares y los sobres sintéticos en recibos y trazas.

Los dos invitados ejecutaron Bind/Lower y Run desde Codex por el
Scientific Worker de SID separado y cerraron ambos Jobs. Antes
del consentimiento, la UI y el servicio bloquearon ambas operaciones.
Cada turno produjo cuatro casos LTI, tres lecturas, comprobaciones
fijas de Python y Git y un anexo de README, con diff y Review only.
Pasó también el arranque ordinario de Workbench. Los cinco CSV de
cada invitado son idénticos byte a byte a la referencia P1-C
`notes/agent-runs/2026-11-25/p1c-D1-v4-fc89074b/evidence/case-I-export`.
Son 56 filas de observaciones y cuatro por eventos de dosis y por
las métricas `auc_cp`, `cmax_cp` y `tmax_cp`. La ejecución
científica acreditada es LTI local. Modelica/FMU y R/PKNCA están
fuera del alcance ejecutado.

Pasaron 28 controles negativos en IPv4 y 29 en IPv6. Incluyen
identidad, argumentos, tipos y referencias de mensaje, inventario
discordante, cancelación, revocación y TLS sin confianza. Los tres
controles nuevos de mensaje escribieron solo su POST inicial
sintético y autorizado. Quedaron sin despacho de herramienta ni
continuaciones. Los bloqueos de egreso y la caída inducida del
broker IPv6 dejaron cero escrituras en sus controles. Los
invitados cerraron procesos y Jobs, retiraron broker, filtros WFP
y cuentas temporales, verificaron la equivalencia del payload y
restauraron la política de ejecución. El arranque recuperó el
error transitorio de sesión `0x80070520` por la ruta normal del
arnés. El inventario final del host quedó vacío.

| Control | Salida y log |
| --- | --- |
| Invitado Windows IPv4 | 0 en `d1_items_guest_v4_202136.log`. |
| Invitado Windows IPv6 | 0 en `d1_items_guest_v6_202513.log`. |
| Auditoría y proyección IPv4 | 0 en `d1_items_audit_v4_202511.log` y `d1_items_projection_v4_202511.log`. |
| Auditoría y proyección IPv6 | 0 en `d1_items_audit_v6_202847.log` y `d1_items_projection_v6_202847.log`. |
| CSV contra P1-C y huellas de cada tabla | 0 en `d1_items_export_v4_202512.log` y `d1_items_export_v6_202846.log`. |
| Inventario final Windows Sandbox | 0, vacío, en `d1_items_inventory_202847.log`. |
| Ciclo documental y Git | `check_notes_lifecycle.py`, `git diff --check` y cotejo de fuentes científicas en `d1_items_closure_*.log`. |

Los recibos quedan bajo `notes/agent-runs/2026-11-27/p1-d1-items-qualification`.
SHA-256 de los archivos principales dentro de `evidence`.

| Recibo | IPv4 | IPv6 |
| --- | --- | --- |
| `same-window-runtime.jsonl` | `6e4d2dbc094a26bf8d4ac7c78115f8c34cab2728e02e19254d4f417d631e0040` | `0306756daa3b09de746a26ede1993bf8d03bdc3286ebd6ca44d107e27231c297` |
| `codex-identity.log` | `f4554fdbffe2652abd4b76bc2aacd2212479b3c395609bc970294ded7b1061d1` | `7a0d6cbfd85d19d8124cc2f6246b682625e1e8ea09fbbae8d33ec87e196b6f4c` |
| `final-inventory.json` | `64f116c3d2cade5061c257494a24ce2951a9e551ec62f867b177fb4bbe250aca` | `64f116c3d2cade5061c257494a24ce2951a9e551ec62f867b177fb4bbe250aca` |

La revisión independiente emitió PASS offline. Cotejó el contrato, el diff, los controles
del oráculo y los recibos de IPv4 e IPv6. Comparó directamente las
cinco tablas de cada invitado contra P1-C. El modelo y esfuerzo de
revisión se heredaron de la sesión y carecen de atestación efectiva.
La compatibilidad con proveedor real y el replay real quedan
pendientes de la [confirmación autenticada](../design/codex_authenticated_product_integration_roadmap.md#propuesta-para-un-único-turno-d1-con-items-rc1).

## Y. Confirmación autenticada de Items RC1

**PARTIAL autenticado, 27-11-2026. Cupo consumido 1/1.** Candidato
`PyxCybSim-1.2.0-d1-items-rc1`, fuente
`6ed711073bc94274c05c607749f5d0d59448c0d3`, ZIP SHA-256
`4458f247696c7c23b0e9be2365a016d9b199ca2f9bc419422a25e51dbaa435ff`.
Se conserva el PASS offline de la sección X y el contrato Responses v7.

### Admisión y consumo

Se cotejaron los 18 000 archivos del ZIP, su overlay, sus blobs Git,
el broker, el esquema v2, Codex oficial 0.167.1, los orígenes de
importación en `om_env` y las actas IPv4 e IPv6, con los cinco CSV
idénticos a P1-C en cada invitado. La campaña usó una copia nueva
del arnés histórico con pins v7 y ocho recibos previos verificados.
El comprobante de mensaje registra solo ordinal, fase, conteos y
el resultado del cotejo en memoria con Qt.

Rehearsal `d1-rehearsal-v4-f0a14a35` cerró con salida 0 y
`no_dispatch`. Alcanzó el diálogo con red desactivada y tuvo
cero aperturas de navegador, reservas, turnos y POST. Live
`d1-live-v4-7d1d3ee4` usó los mismos once insumos, huellas y tamaños
y un testigo exclusivo del host. Pasaron las puertas de Windows,
SID separados, DACL, WFP, broker, equivalencia del payload y las
sondas públicas OIDC/JWKS y TLS sin credenciales. El invitado creó
la copia externa de TwoCompDepot/LTI con módulo asociado y Git
limpio. La tarea conservó SHA-256
`01ee2947e8d30ee9e0ea7e077e4655d8cb16fd5d4ac48e3d1e58e7ec8b8d1ec2`.

El autor realizó SIWC y aprobó el proyecto, el anexo acotado a
README y la continuidad cifrada mediante el control separado,
inicialmente desmarcado. El supervisor verificó plan, catálogo,
lease, hilo efímero, `gpt-6.1-sol`, esfuerzo solicitado `low` y
`review_posts=false`. Una reserva y un `turn/start` aceptado
consumieron el cupo. Ocho POST automáticos del mismo turno se
escribieron completos por TLS verificado y obtuvieron HTTP 200.
Hubo cero reintentos y cero diálogos de autorización por POST.

### Resultado y límite del diagnóstico

| Frontera | Evidencia |
| --- | --- |
| Responses | Ocho terminales `response.completed` observados, admitidos y entregados. Modelo efectivo `gpt-6.1-sol` en los ocho. Siete llamadas validadas, canonicalizadas y entregadas, con atribución proyectada. Cero denegaciones del protocolo Responses. |
| Mensaje final | En el octavo POST se acreditaron `added` y `done` de un `message` de fase `final_answer`, con un bloque final y proyección del ítem. Se acreditaron su sellado y la entrega de la respuesta al app-server. El cotejo del texto completo con el sufijo visible en Qt devolvió falso. |
| App-server y Qt | `app-server-wait-failed` registró `stage=turn_events`, `reason=protocol_error` y `detail=stdio_incoming_overflow`, en el mismo milisegundo de traza que la entrega del octavo terminal. El cliente quedó sin terminal de turno acreditado de Codex. Qt cerró en `agent_failed`, con un archivo modificado. El worker de Workbench cerró con `cleanup_failed=false`. |
| Herramientas y ciencia | Pasaron tres lecturas, Bind/Lower, Run, Python y Git y el anexo de README. Se comprobaron los SID y el cierre de ambos Jobs científicos. Cuatro casos LTI en la copia externa y exportación desde Workbench. Los cinco CSV coincidieron byte a byte con P1-C. |
| Integridad de cambios | README fue el único cambio. Se verificaron diff, editor sincronizado y Review only. Las entradas científicas y los controles Git de la copia conservaron su huella. |
| Continuidad cifrada | Los ocho sellados acreditaron cero sobres cifrados. Los ocho POST acreditaron cero retransmisiones. La continuación ordinaria sí se ejercitó. El replay cifrado autenticado quedó sin ejercicio. |
| Limpieza | Revocación de proyecto y SIWC, retirada del perfil efímero, cierre de workers y procesos, retirada del broker, WFP y cuentas temporales, equivalencia del payload, restauración de la política de ejecución e inventario final vacío. |

El error procede de la cola de entrada JSONL de `StdioRpc` en
`core/llm/_codex_stdio.py`. El lector usa `put_nowait` con capacidad
de 64 entradas y señala `stdio_incoming_overflow` si la cola se
llena. La coincidencia temporal es compatible con una ráfaga de
notificaciones al liberar los deltas retenidos, hipótesis pendiente
de reproducción sintética. El recibo carece del tamaño y la
composición de la ráfaga. La observación sitúa el punto de fallo
después de la admisión Responses y antes de acreditar el terminal
en el cliente. [Contrato v7](../architecture/codex_d1_responses_protocol.md)

### Comandos y custodia

Los recibos saneados quedan en
`notes/agent-runs/2026-11-27/p1-d1-items-confirmation/d1-live-v4-7d1d3ee4/evidence`.
Los logs bajo `notes/agent-runs/2026-11-27` registran los comandos
exactos y sus salidas.

| Comprobación | Salida y log |
| --- | --- |
| Entorno, orígenes Python y sintaxis del arnés | 0 en `d1_live_items_env_203601.log`, `d1_live_items_imports_203815.log` y `d1_live_items_syntax_203816.log`. |
| Integridad del ZIP, código, broker, runtime y esquema | 0 en `d1_live_items_archive_203602.log` y `d1_live_items_frozen_203815.log`. |
| Actas IPv4/IPv6 y CSV P1-C offline | 0 en `d1_live_items_admission_{v4,v6}_203602.log` y `d1_live_items_parity_{v4,v6}_203604.log`. |
| Rehearsal y Live | Rehearsal 0 en `d1_live_items_rehearsal_203835.log`. Live 1 en `d1_live_items_authenticated_204016.log`, con controlador 3 y producto 0. |
| Auditoría, CSV autenticados e inventario final | 0 en `d1_live_items_receipts_205043.log`, `d1_live_items_parity_205041.log` y `d1_live_items_inventory_205042.log`. El auditor clasificó PARTIAL. |
| Consistencia de cierre | `check_notes_lifecycle.py`, proyección de prompts y Git en `d1_live_items_closure_*.log`. |

| Recibo | SHA-256 |
| --- | --- |
| `budget-proof.json` | `eca56bb4206b51e7f4cb8c1a770fcc7d8dc08969132b0e25126c06e70b825946` |
| `live-pilot-receipt.json` | `99cee1e366c6fa43291bfb4aaf2108fe2264741f03b697045e16330e12415281` |
| `controller-terminal.json` | `46792aee7bbc78e263c38c856c768d5c2dda4d36032c970562c64cf064d1331e` |
| `message-observations.json` | `806297165721e54994d6a7973a9e48acc1c68b9757a49d27ae1a5bb77fcb8ff9` |
| `live-controller-outcome.json` | `6e9ee2e2aa9d1e977396a933d834fc9d1a881000f6ebe790ae433e70543be427` |
| `reasoning-observations.json` | `c003c668736ab9614d0b74b47dd8f617931a979b098f3572648027bd3b5909f4` |
| `final-inventory.json` | `90255a0b24d45da9c2280c4628d0e08d80902949213f5f5f76d7f282b678a6bb` |
| `host-launch-witness.json` de la campaña | `c0a71cb9e9945df448c516b41b03d311e3ae60e640bc9fcf53a5978ce0cb1cd2` |

La revisión independiente de solo lectura confirmó el dictamen
PARTIAL, el testigo del único consumo, los terminales Responses,
el punto de fallo en la cola de entrada, las cinco comparaciones
CSV directas contra P1-C y la limpieza. El modelo y el esfuerzo
de revisión se heredaron de la sesión y carecen de atestación
efectiva. La decisión de continuar queda en manos del autor.


## Z. Recuperación offline del transporte JSONL de Codex

La fase parte de `069ed68` en `codex/authenticated-product-integration`.
El PASS offline de Items RC1 y su PARTIAL autenticado se conservaron con
sus recibos y presupuesto originales. OAuth, inferencia real, reservas
Live y POST reales de recuperación fueron cero.

### Causa demostrada y contrato

El recibo histórico acreditó los ocho `response.completed`, la entrega
de `final_answer` y las siete operaciones. El lector JSONL de Items RC1
abortó al encontrar ocupadas sus 64 plazas. Su error de transporte
impedía que el receptor recuperase lo encolado. La identidad del frame que
desbordó, la causa del retraso de ese consumidor y la posible emisión del
terminal por el proceso quedaron sin atribuir. El control A/B reproducible
detuvo el consumidor y obtuvo 64 eventos encolados y fallo al leer el
frame 65 en Items RC1, con el RPC y el terminal todavía pendientes en la
entrada sintética. Qt tenía además una cola de presentación independiente
con descarte por saturación y recorte de cadenas.

El [contrato JSONL](../architecture/codex_jsonl_transport.md) define los
presupuestos de 64 entradas y 8 MiB por etapa, el drenaje FIFO,
los plazos de contrapresión, la agrupación literal por identidad, el
ACK de cancelación concurrente con el consumo y la conciliación de
`item/completed` con el resumen del terminal. La secuencia adversaria
de 512 deltas de comando conservó los valores binarios, el indicador de
límite, una solicitud del servidor, un RPC intercalado y el terminal,
con contrapresión medida. Se verificaron también saturación por bytes,
EOF y cierre, plazos agotados, tramas Unicode, avisos de otro hilo y turno,
reutilización de sesión y cancelación con ACK antes o después del terminal.
Una segunda prueba llenó la cola durante un servicio serial y acreditó
la entrega en orden de 90 avisos sin agrupación. El control de expiración
dio `stdio_backpressure_deadline`. La ventana adicional solo se concede
durante `item/tool/call`.

El relay Responses sigue en v7. La auditoría del archivo compara con
Items RC1 el inventario y los blobs de Git. El overlay solo permite los
tres módulos Python de transporte y presentación, la procedencia de
build y `RECORD`. La configuración Windows, sus identidades, broker,
MXC, servicios, fuentes, módulos científicos y referencias P1-C se
conservan byte a byte.


### Dictamen y procedencia

**PASS offline, 27-11-2026, para `PyxCybSim-1.2.0-d1-jsonl-rc2`.**
Fuente `be712a525061a19a65a1c3db42d255d4ac90b938`. ZIP de
204100954 bytes, SHA-256
`c5276317fb385a19e3371eab42791f9ab7bbba46f93ac071b8bb0f740c1112b3`.
Los 18000 archivos de la carga D1 pasaron la aceptación de inventario
y equivalencia. La auditoría independiente cotejó los tres blobs Python
con Git. El empaquetado preliminar de JSONL RC1 quedó retenido cuando el
constructor detectó el cambio de fuente al incorporar la corrección de
la ventana de herramienta. Su ZIP y recibo se conservaron. La
calificación se realizó exclusivamente con RC2.

Cada invitado ejecutó Codex oficial 0.167.1, binario SHA-256
`c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3`,
esquema v2 SHA-256
`b1e5d17224b9d9732b5976012438ba78e2cf7e418b67f8f8a5f5cffe301b875d`
y proveedor TLS sintético loopback, con red externa desactivada. Ambos
acreditaron 8 de 8 POST, terminales recibidos, admitidos y entregados,
7 operaciones, `turn/completed` de Codex y `completed` de Qt. El
octavo POST incluyó 960 deltas SSE de `final_answer` repartidos en
320 líneas y 10240 bytes UTF-8. El arnés reconstruyó los deltas
literalmente, cotejó identidad y fase y verificó el sufijo exacto,
incluido el salto de línea final, una sola vez en Workbench.

| Métrica saneada del caso positivo | Windows IPv4 | Windows IPv6 |
| --- | ---: | ---: |
| Notificaciones nativas de texto en el turno | 964 | 964 |
| Agrupaciones en entrada | 955 | 945 |
| Pico en entrada y en notificaciones pendientes | 8 / 18 | 8 / 18 |
| Pico de bytes JSONL en cada etapa | 116390 | 44070 |
| Edad máxima en entrada y en notificaciones, ms | 31 / 109 | 31 / 141 |
| Esperas del productor | 0 | 0 |
| Terminales decodificados, encolados en ambas etapas y extraídos | 1 / 1 / 1 / 1 | 1 / 1 / 1 / 1 |
| Máximo tiempo de callback, ms | 4875 | 5156 |
| Mensajes finalizados en Workbench / instantáneas / descartes de presentación | 3 / 3 / 0 | 3 / 6 / 0 |
| Escenarios negativos instalados | 28 | 29 |

La contrapresión se observó en el caso mixto determinista, cuya cola
alcanzó 64 entradas, con 8 esperas y 47 ms totales de espera. El ensayo
nativo adicional con consumidor detenido 200 ms recibió 966 deltas
JSONL, agrupó 963 y extrajo un terminal tanto con el proveedor directo
como con la proyección v7. Los invitados acreditaron presión de deltas
en el recorrido instalado y agrupación suficiente para evitar esperas
del productor. Los informes de flujo no retienen texto del proveedor.

La retransmisión opaca después del consentimiento separado fue
`[0, 0, 2, 3, 3, 3, 3, 3]` por POST. Pasaron Bind/Lower y Run
aislados, cierre de ambos Scientific Workers, cuatro casos LTI, Python,
Git, anexo acotado de README, diff y Review only según atribución.
Cada invitado cotejó directamente los cinco CSV contra P1-C con
igualdad byte a byte. Pasaron denegaciones de permisos, identidad,
argumentos, egreso y TLS, además de cancelación, revocación y limpieza.
IPv6 incluyó caída del broker con cero escrituras, y arrancó en español
con modo oscuro. Ambos invitados retiraron procesos, Jobs, filtros WFP,
broker y cuentas temporales, restauraron la política de ejecución y
dejaron inventario vacío. Los dos arranques recuperaron el error
transitorio `0x80070520` mediante el runner.

### Comandos, códigos y huellas

Los logs de `notes/agent-runs/2026-11-27` guardan la línea de comando
exacta y la salida de cada wrapper. Las filas con más de un comando
nombran un log por ejecución.

| Control | Código y log |
| --- | --- |
| Reproducción sobre Items RC1 con `run_tests.py --scope sandbox --paths tests/test_codex_jsonl_flow.py --timeout 90` | 1 esperado, `pytest_sandbox_tests_test_codex_jsonl_flow.py_205929.log`. |
| Regresión canónica `run_tests.py --scope sandbox`, 698 pruebas sobre RC2 | 0, `pytest_sandbox_tests_test_codex_jsonl_flow.py_tests_test_a1_authenticated_pilot.py_tests_test_a1_codex_offline_211900.log`. |
| Presión durante servicio de herramienta, diagnósticos y cliente, 46 pruebas | 0, `pytest_sandbox_tests_test_codex_jsonl_flow.py_tests_test_codex_agent.py_tests_test_siwc_turn_diagnostics.py_211824.log`. |
| Qt nativo, tres pruebas de Codex y catorce del agente Workspace | 0 y 0, `pytest_sandbox_tests_gui_test_workbench_codex_native.py_211317.log` y `pytest_sandbox_tests_gui_test_workbench_workspace_agent.py_212135.log`. Cotejo de Unicode y salto final con `QTextCursor` en `d1_jsonl_qt_exact_text_211935.log`, 0. |
| `env_check.py` con Python 3.12.16 de `om_env`, imports aislados y verificación histórica | 0, `d1_jsonl_rc2_environment_212025.log`, `d1_jsonl_rc2_origins_212024.log` y `d1_jsonl_predecessor_205720.log`. Ruff opcional no estaba instalado. |
| Constructor canónico `build_release_candidate.py --d1-only --candidate PyxCybSim-1.2.0-d1-jsonl-rc2 --repackage-from dist/candidates/PyxCybSim-1.2.0-d1-items-rc1 --overlay-policy packaging/p1_d1_jsonl_overlay.json` | 0, `d1_jsonl_rc2_build_211900.log`, con nueve pasos de salida 0 en `release-candidate.json`. El smoke D1 local base pasó en `release_PyxCybSim-1.2.0-d1-jsonl-rc2_d1_product_212512.log`. |
| RC1 JSONL preliminar y auditoría de ZIP RC2 | 1 en `d1_jsonl_build_211405.log` por revisión de fuente distinta. 0 en `d1_jsonl_rc2_archive_212557.log`. |
| Runner D1, `p1-c-run-guest.ps1 -Form D1` con ZIP RC2, runtime, esquema y TLS fijados | 0 y 0, `d1_jsonl_guest_v4_212613.log` y `d1_jsonl_guest_v6_212916.log`. |
| `audit_guest.py`, `audit_projections.py` y `compare_export.py` | 0 en `d1_jsonl_audit_v4_212915.log`, `d1_jsonl_{projection,export}_v4_212916.log` y `d1_jsonl_{audit,projection,export}_v6_213225.log`. |
| `wsb.exe list --raw` y consistencia documental | Inventario vacío con salida 0 en `d1_jsonl_inventory_213224.log`. Controles con `check_notes_lifecycle.py`, `manage_prompt_projection.py --check` y `git diff --check` en los logs `d1_jsonl_close_*`. |

Los recibos se conservan bajo
`notes/agent-runs/2026-11-27/p1-d1-jsonl-qualification`, en
`d1-jsonl-v4-42ad99cf/evidence` y `d1-jsonl-v6-49d03a74/evidence`.
Cada comparación de CSV registra las cinco huellas en su log de exportación.

| Artefacto | SHA-256 |
| --- | --- |
| `release-candidate.json` | `348293244f6bd6035fb372541ae0aaad6bd5e44965298f71d2677d0333d6c8aa` |
| `portable-manifest.json` | `af375eb1e2210863f4ea2931fc04ffd6527f8f6dc23ae9afe957cd56b25f6b47` |
| `same-window-runtime.jsonl`, IPv4 | `6ddc6fcd3ea9c4c41bf4f91c31e92db00bff8f0590670a4b5861af5a8e9165d4` |
| `same-window-runtime.jsonl`, IPv6 | `af51367859ecbdc785937cbea8879c297daa30e5d6fdd206919af412b5425ec0` |
| `codex-identity.log`, IPv4 | `7673ace1b0453e932b0449394b5083455339fcff439df9037fba2c619ae630cb` |
| `codex-identity.log`, IPv6 | `388ffaa30279db48d3bf01b98d4c404f7dbc8ec7285778129133eb0f8c3ad21b` |
| `final-inventory.json`, ambos invitados | `64f116c3d2cade5061c257494a24ce2951a9e551ec62f867b177fb4bbe250aca` |

La revisión independiente de solo lectura dio dictamen favorable al
flujo, la ejecución serial y la conciliación de terminales. Cotejó
ambos recibos instalados, la diferencia exacta del ZIP, las huellas
y la paridad científica P1-C. Modelo y esfuerzo de revisión heredados,
sin atestación efectiva.

El proveedor real y la retransmisión de sobres auténticos siguen
pendientes de confirmación. Bajo presión sostenida, un servicio de
herramienta de más de 100 s, incluido arranque y cierre, puede
agotar el plazo de transporte y producir un fallo explícito aunque
el comando científico siga dentro de su propio plazo. La prueba
instalada mide el recorrido acotado del par TwoCompDepot/LTI. La
[propuesta de un único turno](../design/codex_authenticated_product_integration_roadmap.md#propuesta-de-confirmación-autenticada-para-jsonl-rc2)
queda sometida a una nueva autorización. La fase offline consumió
cero OAuth y cero inferencia real.

## AA. Rehearsal de confirmación de JSONL RC2

**PASS de admisión en Rehearsal, 27-11-2026.** Un invitado Windows IPv4
cerró `d1-rehearsal-v4-5e732295` con `no_dispatch`. El runner y el
controlador devolvieron 0. El producto devolvió 1 por el cierre esperado
del diálogo de inicio de sesión, con `siwc_pilot_cancelled_or_timed_out`.
El adaptador de autenticación se mantuvo bloqueado, con la red externa
desactivada. Se observaron cero OAuth, credenciales del proveedor,
navegadores, reservas, turnos, POST y operaciones del catálogo. La
credencial efímera de Windows se limitó a la preparación de las
identidades locales. El aviso de inicio de sesión se cerró antes del
consentimiento interactivo de proyecto, edición y continuidad cifrada.

Se cotejaron el ZIP D1 portátil, los dos manifiestos, el árbol de 18000
archivos antes y después, los 11 insumos del invitado y las huellas de
los siete módulos cargados. El candidato se mantuvo en
`be712a525061a19a65a1c3db42d255d4ac90b938`, SHA-256
`c5276317fb385a19e3371eab42791f9ab7bbba46f93ac071b8bb0f740c1112b3`,
con Codex 0.167.1 y Responses v7. El portador D1 es el ZIP, con
lanzador nativo y prueba de apertura. Un instalador D2 queda fuera de
esta calificación. Se verificaron la copia externa nueva, Git limpio,
el modelo generado y el experimento TwoCompDepot/LTI. Los 34 pasos
del invitado fueron satisfactorios, incluida la provisión y retirada
de ACL, broker, guardas WFP y cuentas temporales. La autoridad pasó de
`pending` a `closed`, sin procesos de actor pendientes, con
política de ejecución restaurada e inventario vacío.

### Controles offline complementarios

Los recibos instalados IPv4 e IPv6 se reauditaron sin abrir nuevos
invitados. Conservan los ocho POST TLS sintéticos por familia,
contrapresión y agrupación según cada ensayo, terminales Responses,
Codex y Qt, paridad P1-C, Jobs, leases, cancelación, revocación,
broker/WFP y cierre del Scientific Worker. En un control nuevo de
loopback, Codex 0.167.1 recibió una respuesta de fixture con 960 deltas
SSE y una llamada retenida. La llamada solo produjo un efecto después
del terminal válido. Se extrajo un terminal Codex y se mantuvo el
texto literal. Con un terminal inválido se observaron cero efectos y
cero continuaciones.

Una prueba separada del transporte congelado conservó su ventana
real de 90 s más 10 s y saturó las 64 entradas, con un proceso hijo
de prueba por caso. A los 95 s entregó 90 avisos en orden y terminal
`completed`. A los 97 s procesó un `turn/interrupt`, su ACK y el
terminal `interrupted`. En 100,031 s registró
`stdio_backpressure_deadline` y suprimió el resultado de la
herramienta. Los tres procesos hijos se recogieron y los hilos de
transporte cerraron. Esta prueba usa un proceso sintético para aislar
el plazo real. El cierre de Scientific Workers y sus Jobs se acredita
por separado en los recibos instalados y en los controles de pérdida
de lease. Un callback científico válido que exceda la ventana bajo
presión puede agotar el transporte antes de completar.

La evidencia autenticada de Items RC1 mantiene su dictamen PARTIAL y
su cupo consumido. La reproducción del frame 65 caracteriza una cola
JSONL llena. La denegación histórica del campo de tipo objeto tiene
su propia evidencia. El proveedor, las comprobaciones de cuenta y los
sobres cifrados auténticos de JSONL RC2 siguen pendientes de Live.

| Control | Salida y log bajo `notes/agent-runs/2026-11-27` |
| --- | --- |
| `run-live-guest.ps1 -Mode Rehearsal` con ZIP, runtime y esquema fijados | 0, `d1_jsonl_rc2_rehearsal_214102.log`. |
| Procedencia y auditoría de recibos | 0, `d1_jsonl_rc2_rehearsal_frozen_214100.log` y `d1_jsonl_rc2_rehearsal_receipt_final_214718.log`. |
| Reauditoría de las campañas offline | 0, `d1_jsonl_rc2_rehearsal_ipv4_reuse_214650.log` y `d1_jsonl_rc2_rehearsal_ipv6_reuse_214650.log`. |
| `run_tests.py --scope sandbox`, transporte, Responses, retención y Windows | 0, 163 pruebas en `pytest_sandbox_tests_test_codex_jsonl_flow.py_tests_test_codex_siwc_native_wire.py_tests_test_codex_d1_recover_214214.log`. |
| Retención de herramientas con presión y callbacks con plazo real | 0, `d1_jsonl_rc2_retention_native_214508.log` y `d1_jsonl_rc2_callback_window_214214.log`. |
| `wsb.exe list --raw` posterior | 0, inventario vacío en `d1_jsonl_rc2_rehearsal_inventory_214610.log`. |

El primer lanzamiento del control de retención se detuvo en la carga
de módulos antes de iniciar Codex. El control ejecutado usó resolución
de módulos desde la raíz. El lector de recibos se ajustó al formato
UTF-16 y a las columnas de PowerShell. Estos ajustes del arnés no
generaron nuevos Rehearsal ni cambios de producto. El recibo de cupo
`budget-proof.json` tiene SHA-256
`e8d215f9df4e55815256a2168d978fa523010a93174af78effd6b16f2d85d11d`.
El de los insumos, `fingerprints.json`, tiene SHA-256
`e321d6738771471390bd01a59b433334150b7795c5a2d0508d4975e39249ed56`.
Ambos quedan en
`notes/agent-runs/2026-11-27/p1-d1-jsonl-rc2-confirmation/d1-rehearsal-v4-5e732295/evidence`.

## AB. Admisión Live de JSONL RC2 detenida antes del lanzamiento

**FAILED de admisión, 28-11-2026. Cupo consumido 0/1.** El autor
autorizó un único turno bajo las condiciones del roadmap. Se volvieron
a verificar el ZIP congelado, el runner y la huella de los insumos
del Rehearsal. El control previo adicional detectó una incompatibilidad
entre el recolector del arnés y su auditor final.

El producto emite `app-server-jsonl-flow`. El recolector
`live-identity.py` exporta solo los eventos enumerados en
`RECEIPT_FIELDS` y omite ese evento. El auditor `audit_live_final.py`
requiere sus contadores correlacionados para aceptar
`jsonl_terminal_complete`. Con este arnés, un cierre correcto del
producto tampoco generaría la evidencia exigida. El cotejo del texto
final del recolector también aplica `rstrip()` a ambos lados y por
tanto carece de evidencia sobre la igualdad del sufijo completo cuando
contiene espacios finales.

Se detuvo la fase antes de invocar `-Mode Live`. El control verificó
ausencia de `host-launch-witness.json` y de directorios de Live en la
campaña. El inventario de Windows Sandbox siguió vacío. Hubo cero
OAuth, reservas, `turn/start` y POST. El candidato y los insumos
sellados del Rehearsal se conservaron. Su PASS de admisión sin
despacho sigue registrado. D1 autenticado continúa pendiente.

| Control del 28-11-2026 | Salida y log bajo `notes/agent-runs/2026-11-28` |
| --- | --- |
| Auditoría del Rehearsal y de la identidad congelada | 0, `d1_jsonl_rc2_live_admission_004043.log`. |
| Comparación de emisor, recolector y auditor | 0, incompatibilidad reproducida en `d1_jsonl_rc2_live_receipt_gate_004136.log`. |
| `wsb.exe list --raw` al cierre | 0, inventario vacío en `d1_jsonl_rc2_live_preflight_inventory_004136.log`. |

La acción de cierre es corregir exclusivamente la proyección saneada
del arnés, verificarla con recibos sintéticos y ejecutar un Rehearsal
sin despacho con esos insumos. El ZIP y el código del candidato
permanecen congelados. La corrección requiere una fase aparte.

## AC. Rehearsal con el arnés de evidencia JSONL corregido

**PASS de admisión, 28-11-2026.** El único Rehearsal de esta fase fue
`d1-rehearsal-v4-4f460883`. Cerró con `no_dispatch` y cero OAuth,
reservas, turnos y POST. Se verificaron los 34 pasos de invitado, los
11 insumos, siete módulos cargados, la equivalencia del D1 y el
inventario final vacío. El aviso de inicio de sesión se cerró con la
red externa desactivada. El candidato, fuente y ZIP mantienen sus
huellas verificadas en AA. La copia del arnés anterior se conserva.

El recolector ahora proyecta `app-server-jsonl-flow` mediante una
lista de contadores enteros y categorías fijas de fallo. El auditor
exige una cadena única y ordenada desde aceptación hasta terminal
Codex, contadores JSONL y resultado Qt. Exige exactamente un terminal
decodificado, encolado en ambas etapas y extraído. El controlador
compara en memoria la respuesta Qt completa, desde la posición UTF-16
que separa el prompt de la respuesta, con los mensajes sellados.
Conserva espacios, tabulaciones y saltos finales en el cotejo.
El recibo conserva solo el modo de comparación y su resultado.

El control conjunto del recolector y auditor pasó 12 casos de cadena y
nueve casos de texto con Qt nativo en Windows. Los negativos incluyeron
terminal ausente, duplicado y fuera de orden, contadores erróneos o de
tipo booleano, campos privados y truncado de espacios y saltos.
El único insumo del invitado que difiere del Rehearsal de AA es
`live-identity.py`, con SHA-256
`6ef72d161f004a52caf89e808af930cd2bd97dc21ac21c5a57ba476745784cad`.
El auditor del host tiene SHA-256
`a4180458cadfb4207df19d82dd7dfeca59d6a90968050ece3727cc55cb53b0a4`.

| Control | Salida y log bajo `notes/agent-runs/2026-11-28` |
| --- | --- |
| `check_receipt_chain.py`, fixtures de recibo y Qt nativo | 0, `d1_jsonl_rc2_receipt_chain_004950.log`. |
| `run-live-guest.ps1 -Mode Rehearsal`, con el mismo ZIP, runtime y esquema fijados | 0, `d1_jsonl_rc2_corrected_rehearsal_005028.log`. El canal recuperó el error transitorio de Windows Sandbox durante el arranque del mismo invitado. |
| `audit_rehearsal.py` e inventario host con `wsb.exe list --raw` | 0, `d1_jsonl_rc2_corrected_receipt_005215.log` y `d1_jsonl_rc2_corrected_inventory_005214.log`. |

Los recibos quedan en
`notes/agent-runs/2026-11-28/p1-d1-jsonl-rc2-receipt-confirmation/d1-rehearsal-v4-4f460883/evidence`.
`budget-proof.json` tiene SHA-256
`1e5b94e9081324f837dad7bfdd64fb5824426de52e073acdee5e147b6867070d`
y `fingerprints.json` tiene SHA-256
`0a8eb91bdbe6e41a995e9f850554457a4d38045dc0d5d440e168aa414b1eb251`.
El Rehearsal acredita la admisión sin despacho. La exportación de los
terminales y el cotejo Qt se ejercitaron con fixtures. La prueba con el
proveedor real queda pendiente de autorización expresa.

## AD. Confirmación autenticada de JSONL RC2

**PASS autenticado, 28-11-2026. Cupo consumido 1/1.** El autor
autorizó el arnés corregido de AC y realizó SIWC y los consentimientos.
El único intento `d1-live-v4-dc9ba818` reservó y aceptó un
`turn/start` por la ruta supervisada. El host, el controlador y el
producto devolvieron 0. El resultado conserva el Rehearsal sin despacho
de AC y el bloqueo previo de AB con sus propios recibos.

Se ejecutó `PyxCybSim-1.2.0-d1-jsonl-rc2`, fuente
`be712a525061a19a65a1c3db42d255d4ac90b938`, ZIP SHA-256
`c5276317fb385a19e3371eab42791f9ab7bbba46f93ac071b8bb0f740c1112b3`,
con Codex 0.167.1, Responses v7 y el arnés corregido. Se cotejaron
los insumos del Rehearsal y la huella del runner antes del lanzamiento.
Se verificaron las identidades Windows, el catálogo de la cuenta,
la copia TwoCompDepot/LTI, el lease y los consentimientos de proyecto,
edición acotada y continuidad cifrada. Se observó `gpt-6.1-sol` en
los ocho terminales Responses y quedó acreditado el esfuerzo solicitado
`low`. El hilo fue efímero, con `review_posts=false`. Las ocho
decisiones POST fueron automáticas, con cero reintentos y cero
denegaciones.

Los ocho POST HTTP 200 usaron TLS verificado y acreditaron los
terminales Responses recibidos, admitidos y entregados. Las siete
llamadas autorizadas se proyectaron con v7. La octava respuesta
entregó `final_answer`. Se acreditaron `turn/completed`, el terminal
encolado una vez por etapa y extraído una vez, y el resultado
`completed` de Qt con coincidencia exacta de la respuesta completa.
El transporte registró 371 deltas de texto, 368 agrupaciones, picos de
8 y 18 entradas y 61761 bytes, con cero esperas del productor y sin
fallo de flujo. El callback más largo duró 4609 ms.

Se completaron las tres lecturas, Bind/Lower y Run aislados,
comprobaciones Python y Git y un único anexo de README. Cerraron
ambos Scientific Workers con SID acreditado. Se completaron los
cuatro casos LTI y los cinco CSV coincidieron byte a byte con P1-C.
El único cambio acreditado fue README, visible en diff y con `Review only`.
La copia científica de entrada conservó sus huellas. Se revocó el
consentimiento, se cerró sesión y se retiraron perfil efímero del
navegador, Jobs, WFP, broker y cuentas temporales. Se verificaron la
equivalencia final del D1, la política de ejecución restaurada y el
inventario Windows Sandbox vacío.

El consentimiento separado de continuidad cifrada quedó acreditado
con el control inicialmente desmarcado. En este turno el proveedor
emitió cero sobres cifrados, por lo que la retransmisión auténtica
consta como `not_exercised`. El PASS autenticado se ajusta al criterio
acordado para esa condición. La evidencia de retransmisión sintética
permanece en Z. La medición bajo presión sostenida cerca del límite
permanece en AA.

| Control | Salida y log bajo `notes/agent-runs/2026-11-28` |
| --- | --- |
| Admisión corregida y control del recolector con Qt | 0 y 0, `d1_jsonl_rc2_corrected_live_admission_010440.log` y `d1_jsonl_rc2_corrected_live_projection_010440.log`. |
| Único `run-live-guest.ps1 -Mode Live` para el candidato y runtime fijados | 0, `d1_jsonl_rc2_authenticated_010457.log`. El canal de Windows Sandbox recuperó el error transitorio de arranque en el mismo invitado, antes de SIWC. |
| `compare_export.py` contra P1-C | 0 y cinco huellas coincidentes, `d1_jsonl_rc2_authenticated_parity_011050.log`. |
| `audit_live_final.py --parity-ok` | 0, clasificación PASS, `d1_jsonl_rc2_authenticated_audit_011104.log`. |
| `wsb.exe list --raw` posterior | 0, inventario vacío en `d1_jsonl_rc2_authenticated_inventory_011048.log`. |

Recibos de la campaña
`notes/agent-runs/2026-11-28/p1-d1-jsonl-rc2-receipt-confirmation`
y del invitado `d1-live-v4-dc9ba818/evidence`.

| Recibo | SHA-256 |
| --- | --- |
| `host-launch-witness.json` | `0367bd1729059b6edf4b6a643f09a7f84d8d292eadf17029b152b15d1827c68f` |
| `budget-proof.json` | `0dfd1b8f7b6c90f91c4e37c2f9ddc7584d8fc88ece4ba3b539f0c344ba62ccc3` |
| `controller-terminal.json` | `cfcbd5e391436b26d74747c17c88c87a763374d4b300d81f0032a635679a3878` |
| `live-pilot-receipt.json` | `7e425670a8d4c86599d4ef4865d10911c9f638b421d0af29ce3b98e98f86c87a` |
| `live-controller-outcome.json` | `65474cffed9000a318a8529e8c05ffe3c9e7fa0709dbcd8814058cd59537cf6c` |
| `reasoning-observations.json` | `c003c668736ab9614d0b74b47dd8f617931a979b098f3572648027bd3b5909f4` |
| `fingerprints.json` | `dbd1e880665144854cee6a5b74840ac5fad3d0f2bf9cf14bee3011b22dfa2f61` |
| `final-inventory.json` | `90255a0b24d45da9c2280c4628d0e08d80902949213f5f5f76d7f282b678a6bb` |

La revisión independiente de solo lectura confirmó el PASS para
el turno observado. Recalculó la huella del ZIP, cotejó los 11 insumos
y el testigo de lanzamiento, verificó los cinco CSV contra P1-C y
correlacionó los terminales, el texto exacto y el cierre. Confirmó la
distinción entre esfuerzo solicitado y esfuerzo interno del proveedor,
y el estado `not_exercised` de retransmisión auténtica. El modelo y
el esfuerzo del revisor fueron heredados, sin atestación.

## AE. Cierre formal de P1 D1

**P1 D1 — DONE · AUTHOR APPROVED, 28-11-2026 (Europe/Madrid).**
El autor aceptó el PASS autenticado del único turno de AD y autorizó
el cierre documental. La baseline funcional de referencia para D1
es el portátil `PyxCybSim-1.2.0-d1-jsonl-rc2`, calificado para
TwoCompDepot/LTI, con la autoridad de proyecto y las fronteras Windows
del piloto.

| Identidad | Referencia verificada |
| --- | --- |
| Fuente del artefacto D1 | `be712a525061a19a65a1c3db42d255d4ac90b938`. Coincide en ambos manifiestos, los insumos y los recibos. |
| ZIP D1 congelado | `PyxCybSim-1.2.0-d1-jsonl-rc2-portable-win64.zip`, 204100954 bytes, SHA-256 `c5276317fb385a19e3371eab42791f9ab7bbba46f93ac071b8bb0f740c1112b3`. Ubicación `dist/candidates/PyxCybSim-1.2.0-d1-jsonl-rc2`. |
| Cierre de la ejecución | `1cfa0c603d6453a5d00e776d61e2da39979dcafe`. Contiene el dictamen AD y desciende de la fuente. El commit que incorpora AE registra la aceptación posterior. La diferencia Git desde la fuente hasta esos cierres es documental. |
| Runtime | Codex app-server oficial 0.167.1, esquema RPC v2, contrato Responses `d1-responses/codex-0.167.1/v7`. Se cotejaron el paquete del runtime, el binario, el esquema, el broker y los módulos instalados. |

Los nombres y huellas de los manifiestos se conservan en Z. El ZIP
y su manifiesto mantienen el dictamen original de construcción.
La aceptación de este documento corresponde al alcance funcional D1.

### Matriz final de evidencia

| Capa | Resultado acreditado | Recibo original o índice verificable |
| --- | --- | --- |
| Identidad e integridad estáticas | ZIP de 18000 archivos, origen Git, manifiestos, runtime, esquema y binarios fijados. Los 11 insumos coinciden por nombre, bytes y SHA-256 entre Rehearsal y Live. Los siete módulos cargados coinciden. | `release-candidate.json`, `portable-manifest.json`, `fingerprints.json`, `loaded-origins.json`, `codex-version.txt` y equivalencia instalada antes y después. [Calificación Z](#z-recuperación-offline-del-transporte-jsonl-de-codex) |
| Pruebas unitarias y regresión offline | Fallo histórico reproducido en el frame 65 al ocupar 64 plazas. RC2 pasó 698 regresiones. Orden de entrega, contrapresión, agrupamiento solo de deltas contiguos compatibles del mismo ítem y retención de herramientas hasta autorizar. | Logs de reproducción y regresión enumerados en [Z](#z-recuperación-offline-del-transporte-jsonl-de-codex). |
| Qt nativo offline | Diecisiete pruebas Qt nativas en Z. El arnés corregido pasó 12 casos de cadena y nueve de cotejo Qt, incluidos espacios y saltos finales y recibos ausentes, duplicados o desordenados. | `d1_jsonl_rc2_receipt_chain_004950.log`. [Validación AC](#ac-rehearsal-con-el-arnés-de-evidencia-jsonl-corregido) |
| Instalado offline IPv4 e IPv6 | Dos invitados con TLS sintético. Cada uno completó ocho POST y siete operaciones, las tres capas terminales, entrega exacta de un mensaje de 960 deltas SSE y 320 líneas, las cinco tablas P1-C y la limpieza. | `d1-jsonl-v4-42ad99cf/evidence` y `d1-jsonl-v6-49d03a74/evidence` bajo `notes/agent-runs/2026-11-27/p1-d1-jsonl-qualification`. [Validación Z](#z-recuperación-offline-del-transporte-jsonl-de-codex) |
| Rehearsal de admisión | `d1-rehearsal-v4-4f460883` cerró `no_dispatch`, con red externa desactivada y cero OAuth, reservas, turnos y POST. | `budget-proof.json`, `controller-terminal.json` y `final-inventory.json` de [AC](#ac-rehearsal-con-el-arnés-de-evidencia-jsonl-corregido). |
| Live, identidad y cuota | El autor completó SIWC y los consentimientos. La cuenta quedó vinculada al alcance del proyecto y habilitada por plan y catálogo, sin publicar un identificador personal. `gpt-6.1-sol` consta como modelo efectivo en ocho terminales. `low` consta como esfuerzo solicitado. Una reserva y un único `turn/start` aceptado, cupo 1/1, cero reintentos. | `host-launch-witness.json`, `attempt-intent.json`, `budget-proof.json`, `project-consent.json`, `live-model.json` y `live-pilot-receipt.json` de [AD](#ad-confirmación-autenticada-de-jsonl-rc2). |
| Live, protocolo y presentación | Ocho POST HTTP 200 por TLS, siete continuaciones correlacionadas al turno 1, terminales Responses admitidos y entregados, `turn/completed` consumido una vez y Qt `completed`. El cotejo exacto de la respuesta sellada con Workbench pasó en el POST 8. En el recorrido acreditado hubo cero denegaciones y cero avisos de reintento. | `live-pilot-receipt.json`, `controller-terminal.json`, `message-observations.json` y `live-controller-outcome.json` de [AD](#ad-confirmación-autenticada-de-jsonl-rc2). |
| Live, herramientas y proyecto | Tres lecturas, Bind/Lower, Run, Python y Git, y un anexo de README. El diff mostró el único cambio y permitió `Review only`. La copia de trabajo conservó las fuentes científicas. | `scoped-tool-operations.json`, `copy-baseline.json` y `live-controller-outcome.json`. [AD](#ad-confirmación-autenticada-de-jsonl-rc2) |
| Live, ciencia | Bind/Lower y Run por el Scientific Worker aislado. Cerraron los dos workers con SID acreditado. Se completaron IV y DEPOT a 30 y 100 mg. Los cinco CSV coinciden byte a byte con P1-C. | `scientific-worker-closures.json`, `live-export/dataset__doses__dose_events.csv` y los cinco cotejos de `d1_formal_parity_012222.log`. |
| Live, revocación y limpieza | Consentimiento revocado, cierre de sesión y retirada del perfil efímero, procesos, Jobs, broker, WFP y cuentas temporales. Política de ejecución restaurada, equivalencia final del D1 e inventario vacío. | `live-pilot-receipt.json`, `scientific-worker-closures.json`, `stages.jsonl`, `execution-policy-restored.txt`, `payload-equivalence-after.txt` y `final-inventory.json`. |
| Revisión independiente | La revisión de solo lectura en el hilo de confirmación cotejó testigo, ZIP, 11 insumos, terminales, texto, CSV y limpieza. Dictamen PASS para el turno observado y sin hallazgos materiales dentro del alcance. | Dictamen original de `revision_confirmacion` en el hilo del Live y [registro AD](#ad-confirmación-autenticada-de-jsonl-rc2). Modelo y esfuerzo del revisor sin atestación. |
| Propiedades sin ejercicio Live o fuera de alcance | La gobernanza del consentimiento cifrado sí se ejercitó. Los ocho sellados registraron cero sobres y cero reenvíos. La retransmisión con sobres tiene evidencia sintética. El esfuerzo interno del proveedor carece de atestación. | `project-consent.json`, `reasoning-observations.json`, `live-pilot-receipt.json` y controles de [Z](#z-recuperación-offline-del-transporte-jsonl-de-codex). |

Los recibos autenticados se conservan bajo
`notes/agent-runs/2026-11-28/p1-d1-jsonl-rc2-receipt-confirmation/d1-live-v4-dc9ba818/evidence`.
El testigo está en la raíz de la campaña. AD registra las huellas de
Live y AC las del Rehearsal. La auditoría formal comprobó 12 huellas
de recibos y manifiestos, los nueve recibos históricos de cupo,
los 11 insumos de cada invitado y los ordinales de los ocho POST.
Los archivos originales siguen como evidencia operativa.

### Límites aceptados y verificaciones de cierre

La campaña offline acredita el fallo del frame 65 y la corrección
con 64 plazas por etapa, hasta 8 MiB por etapa, contrapresión y
agrupamiento únicamente de deltas contiguos del mismo hilo, turno e
ítem. Los ensayos de agotamiento a aproximadamente 100 s y de
cancelación a 97 s fueron sintéticos. En Live, el callback máximo
fue de 4609 ms y el productor registró cero esperas. Un callback
científico prolongado bajo presión puede vencer el plazo de
transporte antes de su propio plazo de ejecución. Se conserva como
regresión la interrupción, el drenaje ordenado y el cierre sin
procesos huérfanos.
[Contrato JSONL](../architecture/codex_jsonl_transport.md)

Los rechazos históricos de campos de `function_call` y `message`
conservan causas y comprobaciones propias. El PASS cubre los formatos
Responses, el proveedor, el modelo y la copia observados. Quedan
fuera D2, Modelica/FMU real, otros modelos o experimentos, otros
proveedores, OpenCode, distribución pública y uso general en
producción. Las regresiones obligatorias constan en el
[roadmap cerrado](../design/codex_authenticated_product_integration_roadmap.md#p1-d1--done--author-approved).

| Comprobación ejecutada para el cierre | Código y evidencia bajo `notes/agent-runs/2026-11-28` |
| --- | --- |
| `env_check.py` en `om_env` y Python aislado `-I -B` para origen de imports y versiones | 0 y 0 en `d1_formal_env_012148.log` y `d1_formal_imports_012148.log`. Dependencias requeridas presentes. Ruff opcional ausente. |
| `audit_candidate.py` y `verify_frozen_source.py` contra Items RC1, overlay y fuente fijada | 0 y 0 en `d1_formal_archive_012222.log` y `d1_formal_source_012222.log`. ZIP, inventario, blobs de Git, broker, runtime y esquema verificados. |
| `audit_guest.py` sobre los dos recibos instalados y `compare_export.py` sobre el export Live | 0 en `d1_formal_ipv4_012222.log`, `d1_formal_ipv6_012222.log` y `d1_formal_parity_012222.log`. |
| `audit_live_final.py --parity-ok` y `verify_formal_closeout.py` | 0 y 0 en `d1_formal_live_012307.log` y `d1_formal_receipts_final_012522.log`. PASS reconstruido y huellas cotejadas. Las verificaciones preliminares dieron 1 en `d1_formal_receipts_012408.log` y `d1_formal_receipts_verified_012444.log`. Se ajustaron al contrato de los eventos autorizados y a la columna de brazo original del CSV. |
| `wsb.exe list --raw` | 0, inventario local vacío en `d1_formal_inventory_012222.log`. |
| `check_notes_lifecycle.py`, `manage_prompt_projection.py --check`, `verify_formal_closeout.py --links` y `git diff --check 1cfa0c6` | 0 en cada caso. Comandos exactos en `d1_formal_notes_012750.log`, `d1_formal_prompts_012751.log`, `d1_formal_links_012751.log` y `d1_formal_git_012751.log`. |

Las comprobaciones del cierre leyeron los archivos ya guardados.
El alcance documental excluyó nuevos ensayos funcionales y
científicos, instalaciones Windows, reconstrucción, OAuth, llamadas al
proveedor, publicación y promoción.
