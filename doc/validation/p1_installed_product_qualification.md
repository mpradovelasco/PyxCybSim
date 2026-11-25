# P1-C · Calificación instalada del perfil ordinario

Campaña del 25-11-2026 en Windows sobre el worktree existente
`codex/authenticated-product-integration`. El HEAD de entrada
`389ecb69caae9f66567a77fabb0f29f4dcc6afad` estaba limpio y descendía
de `d44ac3d0c5211f6250ebac79bdbd7e444062b48f` y del código calificado
en P1-A, `c35a77467ef0ccfadd8ff50849d4017a57b5f38d`. Reconciliamos
P1-A PASS sintético, P1-B PASS offline, P1 workspace RC3 y la
aceptación de F4R RC7 con autenticación real y tarea sintética
acotada. Cero inferencias remotas nuevas y
cero transmisiones de proyectos privados durante la campaña.
[Roadmap](../design/codex_authenticated_product_integration_roadmap.md).

Se inspeccionaron `AGENTS.md`, `.github/copilot-instructions.md`,
`doc/guia_operativa_agentes_pyxcybsim.md`,
`doc/documentation_lifecycle.md`,
`.github/prompts/action-execute-roadmap-phases.prompt.md`,
el roadmap y `doc/operations/release_candidate_windows.md`.
La revisión técnica comprobó también el launcher, los servicios de
SIWC, NTFS, WFP y ciencia, el código fuente del broker, el instalador
Inno, los wrappers del candidato y los arneses previos de P1-A y RC3.

## A. D1 · Resultado y evidencia

D1 RC3 se verificó y extrajo fuera del checkout. Abrió y cerró
una ventana nativa Qt por el lanzador ordinario, antes de configurar
Codex. El invitado Windows 10.0.26100 registró la cuenta estándar,
ausencia de Python o Conda del sistema y orígenes de `core`, Workbench,
Scientific Worker e intérprete dentro del payload. Antes y después
del uso se cotejó el árbol completo con el ZIP.

Para el ensayo provisionado, el arnés llamó
`installed_fixture_binding` del Workbench instalado con la política
sintética por proyecto, el broker y las identidades del invitado.
La entrada comprobó el intérprete embebido y el origen de
`core` y Workbench antes de crear el binding de la ventana.

En `p1c-D1-v4-fc89074b`, File › Open Project vinculó la raíz externa
E y Edit as Working Copy creó la raíz I fuera de la instalación.
En ambos casos se comprobó consentimiento nuevo, lectura de `AGENTS.md`
por MXC, proyección de tres prompts instalados en el primer POST,
edición del experimento, editor, árbol, diff, cancelación y reapertura.
E verificó Git por la ruta exacta, sustitución del índice con ID nuevo,
Undo byte a byte y preservación de una edición concurrente. I comprobó
la inspección de ambos maestros, Review only y los hashes originales
del par y del módulo distribuido. Ambos casos ejecutaron Bind/Lower
y Run con el SID científico y exportaron desde Monitor fuera del
payload. Los cuatro resultados LTI, las tablas de observaciones y
dosis y AUC, Cmax y Tmax coincidieron exactamente con el maestro.
`p1c_rc3_d1_ipv4_213452.log` devolvió 0.

En `p1c-D1-v6-d62bf1fb` se movió físicamente el árbol extraído,
se comprobó la ausencia de la ruta original y se repitieron E/I
con el binario de Python, Workbench y worker de la nueva ubicación.
El ensayo de IPv6 verificó el cierre del stream ante caída del
broker y la reapertura del editor local. El wrapper y los controles
de limpieza devolvieron 0. `p1c_rc3_d1_ipv6_relocated_213828.log`.
**Puerta B · PASS de D1 RC3.**

## B. D2 · Resultado y evidencia

D2 se compiló desde la extracción verificada del D1 RC3. La primera
prueba ejecutó el fixture de P1 workspace RC3 1.1.99 y el upgrade,
ambos con salida 0. La comprobación de retención recibió una lista
anidada al envolver el resultado JSON en Windows PowerShell. El
arnés se corrigió para comparar las seis fuentes individualmente y
registrar las huellas de ambos lados. Este intento se conserva en
`p1c_rc3_d2_ipv4_upgrade_214137.log`.

La repetición en `p1c-D2-v4-cc6d4352` registró el fixture 1.1.99 y
RC3 1.2.0 en HKCU bajo una cuenta estándar. El fixture procedía de
P1 workspace RC3 y tenía SHA-256
`36a0f4f17106038b65a66aa402682d2f80864b5e7a738a6ea52c1daa5af53394`.
`upgrade-before.json` y `upgrade-after.json` acreditan el mismo
SHA-256 en cada una de las seis declaraciones y módulos generados
de dos proyectos del predecesor. D2 arrancó con el Python incluido
y Qt nativo antes de provisionar Codex. El verificador cotejó los
17 992 archivos del ZIP D1 antes y después del uso y registró
`unins000.dat` y `unins000.exe` como únicas adiciones de Inno.
La imagen del broker procedía del D2 instalado.

E/I completaron la matriz propia de D2, incluido el consentimiento,
la edición, las herramientas y la reapertura. El worker resolvió
cada módulo editable, ejecutó Bind/Lower y Run y exportó los cuatro
resultados LTI con paridad exacta. La comprobación posterior de los
maestros y el payload devolvió 0. La actualización con un archivo
ajeno obtuvo el código 7 esperado. El desinstalador retiró el
registro y todos los archivos del producto. Conservó el archivo
ajeno, las fuentes externas, ambas generaciones de copias editables
y el estado sintético de usuario. `p1c_rc3_d2_ipv4_retention_214416.log`
devolvió 0.

La primera instalación limpia IPv6 completó la apertura de Inicio
y E/I. La verificación de procesos por PID recibió `WinError 5`
al intentar abrir un proceso al final de la prueba. El wrapper
devolvió 1 en `p1c_rc3_d2_ipv6_clean_214834.log`. Cambiamos el
arnés para conservar duplicados con sólo `SYNCHRONIZE` de los
handles originales y comprobar el estado de esos mismos objetos.

La repetición en `p1c-D2-v6-78a932fe` instaló por usuario en un
invitado limpio, abrió el acceso de Inicio como Workbench estándar
y registró Qt y el Python del D2 antes de provisionar Codex.
E/I repitieron la edición, Bind/Lower, Run y los resultados. El
broker interrumpió el stream activo al caer. Workbench volvió a
abrir el editor local. Los handles originales confirmaron 34
salidas de actores. El instalador volvió a rechazar el archivo
ajeno y el desinstalador preservó ese archivo y las fuentes E/I.
El inventario de invitados quedó vacío. El wrapper
`p1c_rc3_d2_ipv6_process_handles_215509.log` devolvió 0.
**Puerta C · PASS de D2 RC3.**

## C. Seguridad integrada y riesgos residuales

Windows Sandbox se inició con red externa y redirecciones de
dispositivos deshabilitadas. Usó entradas verificadas de solo lectura
y un directorio de evidencias separado. La provisión inicial empleó
el administrador integrado del invitado para crear tres cuentas
estándar temporales, copiar el broker del producto a ProgramData,
registrar el servicio manual de SYSTEM y aplicar WFP al SID.
El procedimiento de pruebas configuró `RemoteSigned` en
`LocalMachine` del invitado y registró la restauración de la política.
Workbench recibió las credenciales sintéticas mediante un pipe
restringido a su SID. La imagen del servicio se verificó antes de
arrancar y la cuenta estándar recibió denegación de escritura.
El uso ordinario posterior transcurrió con cuentas estándar
separadas. Los recibos consignan los SID completos bajo
`S-1-5-21-2047949552-857980807-821054962`, con RID `1000` para
Workbench, `1001` para Codex y `1002` para Scientific Worker.

Ambos formatos acreditaron identidades, stdio, token de consulta
sin duplicación, rechazo del PID ajeno al handle y denegación de
los accesos ensayados a credenciales, procesos, hilos, IPC y
canarios. Se comprobaron los grants de proyecto y dependencias,
la denegación de nuevas aperturas tras revocar y el rechazo de
una dependencia con enlace duro y una raíz junction. La salida
86 del host sintético dejó un journal que se recuperó en la
admisión siguiente, incluida una hoja desplazada por ID y la
preservación de su ACE previa.

En cada formato, la ruta autorizada por relay y la concesión
independiente a MXC alcanzaron su destino de loopback. Los
destinos no concedidos registraron `10013` en IPv4, IPv6 e IPv4
mapeado. También se verificaron la familia, el puerto y la
imagen efectiva concedidos, la denegación por el canal de
herramientas, la caída del broker durante un stream,
cancelación y descarte tardío, y el consentimiento nuevo al
cambiar de proyecto. Los recibos `stages.jsonl` registran salida
de Workbench y actores, retirada de reglas WFP dinámicas y
estáticas, del servicio y de las cuentas temporales. Cada
`final-inventory.json` registra cero invitados.
**Etapa D · PASS en ambos formatos.**

En RC1, el Scientific Worker recibió `WinError 5` al preparar un
lease sobre un proyecto cuyo índice Git había reemplazado MXC.
La inspección del runtime embebido confirmó que `mkdtemp`
crea una ACE heredable de control total relativa a `OWNER RIGHTS`.
RC2 crea sólo las copias nuevas con SID explícito de Workbench,
conserva el acceso de SYSTEM y administradores y limita
`OWNER RIGHTS` a `READ_CONTROL`. La comprobación previa al journal
rechaza la herencia incompatible de las ACE `ALLOW` simples en las
raíces y directorios inventariados. La decisión evita modificar ACL
de copias previas al instalar o al abrir archivos localmente.
[Semántica de Owner Rights en Windows](https://learn.microsoft.com/en-us/windows-server/identity/ad-ds/manage/understand-security-identifiers).

RC2 conservó lectura y mantenimiento del índice para Workbench y
completó ciencia en E. Su cierre descubrió `WinError 87` al buscar
una identidad de archivo retirada. RC3 distingue ese caso confirmado
en NTFS con un ID vivo de control y una segunda apertura de derechos
cero. Los objetos movidos recuperables siguen identificándose por
volumen e ID. Los errores de acceso y las respuestas ambiguas
conservan el journal pendiente. La sonda local
`p1c_ntfs_fileid_diagnostic_212246.log` devolvió 0. En ambos
formatos RC3, tras revocar, los dos SID alternos recibieron
denegación de `READ_DATA` y `WRITE_DAC` sobre el índice sustituido.
[OpenFileById](https://learn.microsoft.com/windows/win32/api/winbase/nf-winbase-openfilebyid).

El modelo ordinario comprende las lecturas ambientales del SID
estándar y el escritorio compartido, incluidos pantalla y
portapapeles. Los controles acreditan los recursos y derechos
medidos. El runtime fijado conserva los avisos sobre globs recursivos
de denegación.

## D. Modelos, experimentos y herramientas

La referencia cuantitativa es el estudio `two_comp_depot` con
`01_lti_fixed_dose_datasets.experimentspec`. Sus cuatro resultados
corresponden a IV/DEPOT y 30/100 mg. Se usan las declaraciones y
servicios existentes de unidades, estados, observables, dosis,
malla, ejecución, dataset y métricas. El cotejo final de las
ocho exportaciones E/I de los cuatro invitados obtuvo 40
CSV idénticos a la referencia LTI. Cada export conservó 56
filas de observación y cuatro filas para dosis y para cada
métrica. `p1c_rc3_cross_format_results_215910.log` devolvió 0.

Los controles de PowerShell, Python y Git corrieron bajo MXC.
Git usó la ruta explícita del ejecutable del runtime opcional.
El PATH acotado del actor conserva Windows y PowerShell. Los
recibos registran además el aviso `cannot spawn git` junto a
las pruebas positivas con ruta explícita.

La regresión focal verificó `simple_tmdd_hybrid` y la ejecución
de `03_dynamic_nonlinear_baseline` en `om_env`. Ambos formatos
acreditaron validación y binding del par no lineal bajo MXC y un
tutorial con runner FMU inyectado. Los dos tutoriales canónicos
pasaron en modo fake-first. El alcance FMU es simulado.
OpenModelica, FMU y R/PKNCA nativos quedaron fuera de esta ejecución.

## E. Revisión independiente y regresiones

Se completaron revisiones independientes de solo lectura de seguridad
y privacidad, compatibilidad Codex/MXC, Workbench y UX, ejecución
científica y distribución. El overlay exige la política versionada y la regeneración
del inventario D2. La entrada comprueba el origen de Workbench, el de
`core` y el del intérprete. El arnés usa la imagen del broker obtenida
del producto, comprueba el documento Qt activo y limita la limpieza a
las cuentas sintéticas creadas. La revisión de la corrección de NTFS
delimitó su alcance a las ACE `ALLOW` simples heredables.

La revisión independiente de `b4e41a5` no encontró un bloqueo
material en la regla de recuperación de IDs NTFS. Revisó también
la equivalencia, el inventario D2, los artefactos E/I y las seis
huellas del predecesor tras actualizar. El cotejo científico
independiente recalculó seis manifiestos y 30 CSV de los invitados
D1 IPv4, D1 IPv6 y D2 actualizado. Las tablas correspondientes
coincidieron byte a byte y los tres maestros coincidieron con el ZIP D1.
La comprobación operativa final añadió diez CSV de D2 limpio
y el recibo nativo de apertura desde Inicio.

En la preparación de RC1, una expresión del filtro de entradas
rechazó el nombre de `guest.ps1`. El filtro de limpieza recibió
una lista de cuentas vacía e intentó detener un proceso ajeno en
el invitado. Windows denegó la operación. Se corrigieron ambos
filtros y se verificó la limpieza en la matriz final.

Los recibos se conservan bajo `notes/agent-runs/2026-11-25/` en el
worktree. Las cabeceras registran directorio, intérprete y argumentos
exactos. El último bloque de cada log registra su código de salida.

| Validación | Resultado y recibo |
| --- | --- |
| `env_check.py` e imports efectivos con `python -I -B` | 0 ambos. `p1c_rc2_environment_210243.log` y `p1c_rc2_import_origins_210243.log`. Python 3.12.16 en `om_env` y orígenes en el worktree. `ruff` opcional ausente. |
| `run_tests.py` de overlay, distribución, proyección y SIWC | 68 aprobadas, 0 sobre RC1. `pytest_sandbox_tests_test_documentary_repackaging.py_tests_test_release_compliance.py_tests_test_manage_prompt_201935.log`. |
| `run_tests.py` de ejemplos, modelos, worker y Workbench | 103 aprobadas, 1 deseleccionada, 0 sobre RC1. `pytest_sandbox_tests_test_experimentspec_tutorial_examples.py_tests_test_model_spec_consolidation_contract.py__203400.log`. El intento amplio devolvió 1 con 82 aprobadas y la comprobación de `book/chapters/10_modelica_integration.tex`, ausente en el worktree. `pytest_sandbox_tests_test_experimentspec_tutorial_examples.py_tests_test_model_spec_codegen_hybrid_contract.py_201529.log`. |
| `run_tests.py` acotado a copia editable, frontera local, worker, overlay y SIWC | 47 aprobadas, 0 con la corrección de RC2, incluida la DACL heredada. `pytest_sandbox_tests_gui_test_workbench_installed_example.py_tests_gui_test_workbench_project_code_boundary.py_205856.log`. |
| Regresión focal final de empaquetado, relay, SIWC, Workbench y ciencia | 178 aprobadas, 1 deseleccionada, 0 sobre `b4e41a5`. `pytest_sandbox_tests_test_documentary_repackaging.py_tests_test_release_compliance.py_tests_test_manage_prompt_212835.log`. |
| `run_tests.py` de fronteras Windows con `-k acl_` | 5 aprobadas, 5 deseleccionadas, 0. `pytest_sandbox_tests_test_codex_windows_boundaries.py_212713.log`. |
| `run_external_tutorials.py --mode fake-first` | 2 aprobadas, 0. `external_tutorials_fake-first_summary_201508.json`. |
| `run_tests.py --scope sandbox --maxfail 0 --timeout 300 --paths tests/gui/test_workbench_llm_chat.py` | 32 aprobadas y los cinco fallos históricos de render matemático, salida 1. `pytest_sandbox_tests_gui_test_workbench_llm_chat.py_204105.log`. |

`RDX3-RESULT-PROVENANCE-01` conserva su expediente separado en la
[calificación integrada RDX3](rdx3_s4_integrated_qualification.md).

## F. Candidatos, huellas, logs y Git

**Puerta A · PASS.** El constructor canónico devolvió 0 para RC1
en `e42fe844ab25faeff48df7090b221762fbcc3f77`, para RC2 en `da066b76f26fce7f8f1703f1b3baf8c0c8f78a85` y para
RC3 en `b4e41a5bba4ee7eb63c56cd2940bdb749597d1ca`. Sus logs son
`p1c_integrated_rc1_build_202113.log`, `p1c_integrated_rc2_build_210056.log`
y `p1c_integrated_rc3_build_212800.log`. La proyección de prompt-files,
la congelación, la sonda con Python embebido, el inventario, Inno y
los cotejos de equivalencia devolvieron 0. `ISCC /?` devolvió 1 con
la cabecera reconocida. El compilador de D2 usó una extracción del D1
de su misma revisión, verificada antes y después de compilar.

| Artefacto `PyxCybSim-1.2.0-p1-integrated-rc3` | Bytes | SHA-256 |
| --- | ---: | --- |
| D1 `-portable-win64.zip` | 204226392 | `1b840062ac3cc460b5a369c78caa5f312b2f626daf0f883e6cac108925a15847` |
| D2 `-installer-win64.exe` | 143674119 | `daa3362bad5cdb2a0bfbc017fcbe896c637ebfaa6d538c10c8e905b91aebdc85` |
| Fixture D2 `-upgrade-fixture-win64.exe`, 1.1.99 del mismo payload | 143674142 | `6d521b87e117658c3f5919d69a5594e22658caca2b43709000e14b765f655f47` |

Los manifiestos `release-candidate.json`, `portable-manifest.json`
y `shipped-dependencies.json` están en `dist/candidates/` bajo
cada identificador. RC3 contiene 17 992 miembros y conserva los
656 nativos de P1 workspace RC3. La única adición nativa es el
broker v4 de 211 968 bytes, SHA-256
`ad13c83dece4e21e578374f1194664d27c244de25b4cf13fc94c6eb019a48b27`,
del blob de fuente `c1f6c0ce8e71751fe6021ea11689fbf324e03989`.
Codex 0.167.1 conservó el SHA-256 del ejecutable
`c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3`
y el del esquema v2
`b1e5d17224b9d9732b5976012438ba78e2cf7e418b67f8f8a5f5cffe301b875d`.
El runtime opcional se transfirió con SHA-256
`ce8d8fc5db59062fdba65ec8a894c84afa5846d4a38a7528f3a07829eaf703a3`.

El cotejo de bytes de RC3, RC2, RC1, P1 workspace RC1–RC3, A1 RC1,
F4R RC7 y el D1 L7 RC13 devolvió 0 en
`p1c_rc3_artifact_hash_audit_213556.log`. La copia local de entrada
L7 RC13 carece del instalador histórico. Su manifiesto conserva su
huella. RC1 documenta el fallo de autoridad sobre el índice y
RC2 conserva el diagnóstico del journal al cerrar.

Los cambios de producto abarcan el punto de entrada Workbench, las
fronteras Windows, la copia editable y el empaquetado. Afectan
`app.py` y los servicios
`codex_siwc.py`, `codex_windows_scope.py`, `codex_windows_grants.py`,
`credential_host_windows.py` e `installed_example_service.py` del
Workbench. El empaquetado usa `packaging/p1_integrated_overlay.json`
y cambios en `tools/agent/build_release_candidate.py` y
`tools/agent/repackage_portable.py`. La regresión añadió casos en
`tests/test_documentary_repackaging.py` y
`tests/gui/test_workbench_installed_example.py` y
`tests/test_codex_windows_boundaries.py`. Los scripts de
campaña quedan como evidencia operativa. Cada intento de invitado
conserva una copia verificada de su arnés y un inventario de hashes
bajo `input/`, y recibos bajo `evidence/`.

Para reproducir una ejecución, conserva los archivos de entrada
con sus huellas y usa la línea `COMMAND=` del log final del formato
y familia elegidos desde el worktree. El arnés
`notes/agent-runs/2026-11-25/p1-c-run-guest.ps1` dispone un invitado
nuevo por intento. Su configuración selecciona reubicación en D1
IPv6, actualización en D2 IPv4 e instalación limpia en D2 IPv6.
El cotejo final usa `p1-c-cross-format-audit.ps1` con los cuatro
recibos de resultados.

## G. Decisión P1-C

**P1-C PASS técnico instalado.** Las puertas A, B y C y los
controles integrados de la etapa D quedan acreditados en
`PyxCybSim-1.2.0-p1-integrated-rc3`. El resultado corresponde al
perfil ordinario provisionado y a Codex oficial con proveedor
sintético de loopback. La aceptación del autor queda pendiente.
Se ejecutó una sola fase. El piloto autenticado privado tiene
su prompt separado en el roadmap y requiere confirmación y
autorización específica del autor. La admisión autenticada
histórica de F4R y la admisión ordinaria sintética de RC3 tienen
composiciones independientes. RC3 rechaza combinar
`InstalledSiwcRuntime` con el logon alterno. El piloto registra
esa dependencia de preparación y verificación offline antes
del turno. El uso general de proyectos privados sigue
deshabilitado. Los candidatos y commits quedan locales.
