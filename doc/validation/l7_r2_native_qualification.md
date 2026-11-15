# L7-R2 · Contención nativa y calificación Windows

## Decisión técnica inicial

| Punto | Decisión y verificación |
|---|---|
| A · Proceso existente | RC4 abre CPython con `-I -B` y el token de Workbench. El Job se instala dentro de Python. Conservar el protocolo JSON/PNG, el plazo, la cancelación, el TeX literal y las verificaciones SVG, MathJax y V8. |
| B · Prototipo R1 | Los ensayos v2–v4 verificaron el SID de AppContainer, el Job antes de reanudar CPython, negativas Win32 y renderizado en una copia. LPAC falló en la inicialización. Los timeouts de red de R1 solo prueban alcance diferencial. |
| C · Frontera mínima | AppContainer sin capacidades y SID efímero por lanzamiento. El padre solo hereda tres handles explícitos, crea el proceso suspendido en un Job propio y comprueba token y Job antes de reanudar. La copia privada de recursos explícitos tiene DACL protegida y acceso de lectura/ejecución para el SID. El área escribible del contenedor queda fuera de importaciones. Un error de preparación entrega TeX literal. Distinguir las ACL de Windows para todos los AppContainers de los permisos específicos del renderer. Para evidencia de red se exige control positivo y atribución al filtro de Windows. |
| D · Binarios | Qt Quick y Qt Network requieren revisar avisos y correcciones por ruta. Probar la actualización del par Qt/PySide6/Shiboken y PDF sin cambiar el cierre científico. CPython 3.12.16 tiene fuente oficial y retiene la ABI 3.12. El host dispone de MSVC/SDK para evaluar el empaquetado embebible oficial. V8/ICU y PDFium requieren verificar procedencia nativa con las huellas de las ruedas. |
| E · Fuentes y avisos | Preparar archivos de fuente versionados, recetas, parches y textos correspondientes, conservar las sustituciones Qt discretas y cotejar los DLL Microsoft por origen y huella. |
| F · Interpretación | Verificar los términos que cubren al distribuidor para cada origen de UCRT/VC y el mecanismo de entrega de fuente LGPL. Conservar `LEGAL REVIEW REQUIRED` si las condiciones del titular o de la redistribución concreta siguen abiertas. |
| G · Reuso | RC4 permanece inmutable. La evidencia científica, UX y de proveedores conserva su alcance si se cotejan las identidades relevantes. La equivalencia y la matriz de producto deben repetirse para las nuevas huellas. |
| H · Reconstrucción | El lanzador y las actualizaciones cambian el producto. Construir un candidato nuevo solo después de acotar y probar los cambios, por la ruta D1 verificado → D2. |

Véanse [prototipo R1](l7_r1_renderer_containment.md), [auditoría R1](l7_r1_native_redistribution.md),
[AppContainer de Windows](https://learn.microsoft.com/en-us/windows/win32/secauthz/implementing-an-appcontainer)
y [atributos de proceso](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-updateprocthreadattribute).

## Integración del proceso matemático

`assistant_rendering.typeset()` mantiene el presupuesto de 15 s, el
límite de 64 expresiones y la validación de la respuesta antes de mostrar
PNG. En Windows delega el arranque a `assistant_math_windows.py`.
Cada lote crea un SID efímero sin capacidades y un directorio nuevo
en LocalAppData sobre un volumen local fijo con ACL persistente.
El directorio se crea con una DACL protegida. Solo el usuario del
broker y SYSTEM tienen control completo. El SID dedicado recibe
lectura y ejecución. Antes de iniciar el proceso se comprueban la
DACL, los permisos descendientes y la ausencia de reparse points y
hardlinks en la copia. Los recursos originales se abren en lectura
sin compartir escritura o borrado durante su copia.

`assistant_math_runtime.py` prepara el cierre explícito de Python,
MathJax/STIX Two, MiniRacer/ICU y QtCore/QtGui/QtSvg/Shiboken. D1 y D2
copian el ZIP estándar del intérprete entregado. Desarrollo prepara el
ZIP a partir de la biblioteca estándar del intérprete activo. El
`._pth` privado excluye los hooks de `site` y cualquier ruta de proyecto,
instalación global o directorio de trabajo alternativo. Las rutas de
biblioteca del worker carecen de espacios escribibles por el SID
restringido. Las DLL sustituibles se copian de la instalación actual
al siguiente arranque, con el mismo control de permisos.

El broker restringe stdin/stdout/stderr a tres handles explícitos y
usa el Job asignado durante `CreateProcessW` con un máximo de un proceso,
512 MiB y `KILL_ON_JOB_CLOSE`. El hijo arranca suspendido. El padre
comprueba SID, AppContainer, cero capacidades, integridad baja, ausencia
de elevación y el Job efectivo antes de reanudarlo. Un arranque
rechazado no llega a ejecutar código del hijo. Un plazo vencido,
cancelación o error produce TeX literal con el diagnóstico correspondiente.
El broker recoge el proceso y retira el directorio y el perfil
efímeros en las salidas controladas. Una terminación abrupta del
broker cierra el Job por el sistema. La limpieza de entradas
temporales ante pérdida abrupta del host queda fuera de la garantía
de salida controlada.

La frontera protege los datos de proyecto y perfil con ACL normales
de usuario. Los recursos que Windows u otras aplicaciones concedan
explícitamente a `ALL_APPLICATION_PACKAGES` siguen accesibles según
sus ACL. El modelo supone un broker y una instalación legítimos. Un
proceso ya ejecutado con los permisos del usuario del broker puede
modificar esa instalación. Véase
[aislamiento de AppContainer](https://learn.microsoft.com/en-us/windows/win32/secauthz/appcontainer-isolation).

## Identidad y trazabilidad

La rama local `codex/l7-installed-product` empezó limpia en
`ad34e76a0cd620248b79a6d4f8e1d2bf06c30abc`. Se consultó
`git ls-remote --exit-code origin refs/heads/main`, salida 0, que
devolvió `9186bb64c832d91c04bb79b18e7b70dc66c80660`. Se verificaron
las dos huellas de RC4 y se conservó su fuente
`d7b78e6cf1980a2235e6d37d7c65837faf4bf4d6` y su matriz R1. Los
binarios RC4 permanecen intactos.

El primer intento RC5 detenía el constructor cuando se iniciaba el
renderer con un entorno sin `USERPROFILE`. No se congeló un ZIP ni se
creó un instalador de RC5. El arreglo consulta `FOLDERID_Profile` con
la API de Windows y conserva el entorno reducido del worker. Véase el
recibo `release_PyxCybSim-1.2.0-l7-rc5_d1_build_202718.log`.

RC6 se construyó desde el árbol limpio
`224312803c02b3e432b9766700a3c6b23b5162f2`, con Python de `om_env` e
Inno Setup 6. El directorio local es
`dist/candidates/PyxCybSim-1.2.0-l7-rc6/`. El
`release-candidate.json` registra los comandos, logs y resultados del
orquestador. La huella del lock de ruedas es
`77b0be62a7b285d4440d81ea60838a580482f562b4bb3242419dbb83ec3000de`.

| Archivo local | SHA-256 |
| --- | --- |
| `PyxCybSim-1.2.0-l7-rc6-portable-win64.zip` | `fa72d27e4dee18fdc0c442db58390bb41118f4b635e1dc1b1823115980ef3407` |
| `PyxCybSim-1.2.0-l7-rc6-installer-win64.exe` | `717db1698aae45dd14f1d70ca1f4eff23c087c5f88ecffe6a9de08085234dcd3` |
| `PyxCybSim-1.2.0-l7-rc6-upgrade-fixture-win64.exe` | `69e93487f57f71d2451cebfb5960e6abf4e8ede7afad7f46f754c4d79b6f8e5b` |

Las tres huellas identifican los archivos que se comprobaron. El
fixture tiene número 1.1.99 y sirve para ensayar el upgrade en invitado.
El código de estado histórico procede de la revisión L1 indicada en
la [calificación R1](l7_windows_release_qualification.md).

El orquestador recibió `--candidate PyxCybSim-1.2.0-l7-rc6`,
`--iscc <ISCC.exe>`, `--cache dist/l7-r2-cpython`,
`--runtime-lock dist/l7-r2-runtime-lock/runtime-wheels.json` y
`--upgrade-fixture-version 1.1.99`. El comando base fue
`conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label l7_r2_rc6_build --review-after 300 --hard-timeout 5400 -- python tools/agent/build_release_candidate.py`.
Salió 0 en `l7_r2_rc6_build_203118.log`. D2 se compiló desde la
extracción del ZIP D1 congelado y verificado, con 19.793 archivos
iguales y cero extras en la entrada de Inno. Recibo
`release_PyxCybSim-1.2.0-l7-rc6_d2_input_equivalence_204249.log`, salida 0.
Esto fija la procedencia y la igualdad de payload. La identidad de
dos builds independientes no se ha ensayado.

El intérprete de D1 abrió los recursos empaquetados en
`installed_llm_acceptance.py`, salida 0 y `d1-product.json`. El
catálogo es `l5-1`, la fuente aceptada
`31af5560b987f74aba4cde91bc50bfbb36088577` y la proyección SHA-256
`9233b45276903f6af8a4b3028a5772e1f741d27c1f1e1adf62fb8a9e99bc8139`.
El comprobador canónico salió 0. El informe de
[redistribución nativa](l7_r2_native_redistribution.md) identifica el
inventario, los componentes sustituidos y las obligaciones abiertas.

## Producto y contención en Windows

Los informes identifican los binarios, el comando y los códigos de
salida asociados. Los recibos de ejecución residen en
`notes/agent-runs/2026-11-15/`. Cada invitado de Windows 11 Enterprise
build 26100 usó una cuenta estándar desechable. El caso de instalación
se ejecutó en el invitado.

Con Windows Sandbox sin red se registraron **40 resultados con salida 0**
en `l7-r2-rc6-standard-offline/exit-codes.json`. El comando pasó el caso
completo mediante `packaging/windows_sandbox_acceptance.ps1`
con `-RendererSecurity`, el D1, el D2 y el fixture 1.1.99 y sus respectivas
huellas. Se extendió la copia operativa del arnés con los ensayos
de fallos y migración. La copia, los hashes de los scripts y el comando
del conductor se conservan en ese directorio. La ejecución monitorizada
`l7_r2_rc6_standard_offline_204427.log` salió 0 y duró 466 s.

- **Igualdad de instalación.** El caso `d2-installed-equivalence` salió 0.
  Están presentes los 19.793 archivos aceptados, con los mismos bytes.
  Las únicas adiciones permitidas son `unins000.exe` y `unins000.dat`.
- **Workbench y Assistant.** La matriz incluye arranque de portátil y
  de instalado, otro directorio, menú Inicio, menú de Ayuda, prompts,
  rechazos ante modificación o ausencia de recursos, perfil/persona,
  pregunta al proveedor determinista, consentimiento/rechazo, cancelación,
  C3/RAG/PDF, Python e IPython nativos y tema Light/Dark a 100 % y 125 %.
  El arnés aplica el factor de Qt al proceso de la ventana nativa y
  verifica sus relaciones de píxel 1,0 y 1,25. La
  [revisión manual del autor](l7_r1_manual_smoke.md) queda pendiente.
- **Estado.** Upgrade compatible desde el fixture 1.1.99, rechazo de
  dos condiciones de propiedad ajena, preservación y borrado por ámbito,
  desinstalación y protección de archivos ajenos. Los casos
  `d2-installed-historical-schema2` y
  `d2-uninstall-preserved-historical-state` salieron 0. El Python de D2
  instalado migró USER 2→3 y conservó PROJECT en esquema 2 con la
  entrada sintética de L1 `710bcd580cb93794e0705d5001d97353383e60ff`.
  Se comprobó copia, retención atómica ante fallo, reintento, rollback,
  exportación sin secretos y preservación después de desinstalar.
  La transición de estado se parte de fuente histórica. El fixture
  1.1.99 se usa para la transición del instalador compatible.
- **Pruebas Win32.** Los informes `d1-renderer-security.json` y
  `d2-renderer-security.json` verifican token sin elevación, AppContainer
  con integridad baja, SID efímero, cero capacidades y Job. En ambos
  artefactos `CreateFileW` devuelve 5 al leer, escribir y crear en
  perfil y proyecto sintéticos. La lectura permitida devuelve 0 y su
  modificación devuelve 5. El proceso normal de control permite esas
  operaciones. El Job rechaza la creación de hijos con error 1816.
  Se pudo escribir en el Temp del contenedor. Tras salir se borró la
  copia privada y la búsqueda de perfil devolvió `0x80070002`.
- **Loopback.** El control sin contención conectó en TCP IPv4.
  El puerto efímero del worker se corresponde con el bloqueo explícito
  del filtro WFP `AppContainer Loopback` del receptor. El socket
  notificó timeout y la atribución procede del evento del filtro.
- **Red privada fuera del invitado.** Segundo invitado con listener
  privado controlado en el host, D1 y D2 recién instalados o extraídos,
  ocho resultados con salida 0. El control ordinario de cada caso
  conectó al mismo destino. Los dos workers devolvieron Winsock 10013.
  Windows registró WFP 69046, `UWP Default Outbound Block Rule`, salida
  TCP IPv4 sin loopback, correlacionada por PID, SID, puertos y tiempo.
  Véanse los JSON y XML de `l7-r2-rc6-standard-wfp-python/`, la
  confirmación del listener `l7-r2-wfp-host-listener.log` y el
  recibo `l7_r2_rc6_standard_wfp_python_205602.log`, salida 0.
  Se conserva el intento anterior, `l7_r2_rc6_standard_wfp_205222.log`,
  salida 1 porque el control ordinario no alcanzó el primer listener.
  El segundo recorrido usa una copia operativa fijada por hash y
  un listener local en Python. Se ensayó TCP IPv4. Las políticas del
  firewall del host se mantuvieron durante los dos intentos.
- **Canvas y fallos.** Se obtuvieron 22 imágenes válidas en cada
  combinación de 96 DPI/Light y 120 DPI/Dark por producto. Se verificó
  el fallback literal por inicialización y se forzaron crash, IPC no
  válido, cancelación y timeout con el mismo proceso contenido. Cada
  proceso terminó y se retiró la copia privada. Una petición sana
  posterior reconstruyó un PNG. Los detalles están en los dos
  `*-renderer-faults.json` y en los casos de cierre de Workbench.
  La matriz de corpus usa 10 puntos. Un ensayo diagnóstico en desarrollo
  a 120 DPI y 12 puntos alcanzó el límite después de 18 de 22 imágenes.
  Se conserva el presupuesto del worker y el fallback literal.

En desarrollo, el intérprete `om_env` y una cuenta estándar pasaron la
prueba nativa `l7_r2_renderer_standard_user_202538.log`, salida 0, y la
secuencia de fallos `l7_r2_renderer_fault_driver_dev_203238.log`, salida 0.
Las pruebas de fallos antes de crear el proceso y de memoria del worker
están en `pytest_sandbox_tests_gui_test_assistant_scientific_rendering.py_202546.log`
(5 casos, salida 0). Los dos casos de avance y retroceso con MathJax
nativo pasaron en
`pytest_sandbox_tests_gui_test_assistant_progressive_rendering.py_202523.log`.

Se ejecutó también
`conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --maxfail 0 --timeout 900 --capture --paths tests/test_llm_prompts.py tests/test_manage_prompt_projection.py tests/test_license_audit_tool.py tests/test_release_candidate.py tests/test_d2_installer_contract.py tests/test_installed_llm_acceptance.py`.
Resultado focal de fuente, 122 casos y salida 0, en
`pytest_sandbox_tests_test_llm_prompts.py_tests_test_manage_prompt_projection.py_tests_test_license_audit_tool._205023.log`.

## Regresión canónica

Comando `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --maxfail 0 --timeout 7200 --capture`.
Python 3.12.16 y pytest 9.2.0, con los pools BLAS/OMP de la prueba
limitados a un hilo y
`PYTEST_ADDOPTS=-ra --durations=30 -o faulthandler_timeout=90`.
Se mantiene el selector `sandbox and not slow` del wrapper.

| Ejecución | Resultado |
| --- | --- |
| Primera suite R2, `pytest_sandbox_all_testpaths_203330.log` | Salida 1. 6.740 aprobadas, 1 fallo, 4 omitidas y 36 deseleccionadas. La variante de rueda inversa llegó al plazo de producción y registró `math_timeout` en vez de `math_display_deferred` durante el build concurrente. Los dos casos focales sin build paralelo pasaron previamente sin cambiar el límite ni las aserciones. |
| Repetición completa, `pytest_sandbox_all_testpaths_211017.log` | Salidas 0 de pytest y del wrapper. 6.741 aprobadas, 0 fallos, 4 omitidas, 36 deseleccionadas y 28 avisos. Pytest 1.876,74 s, monitor 2.076,39 s, seis revisiones y QSettings intacto. Mismas fuentes `2243128`, aserciones y plazo. Se separó la ejecución del build, los invitados y el servidor local. |

Las cuatro omisiones registradas en los dos barridos corresponden a
la prueba de proveedor real dedicada, un caso que exige docking
Windows y dos casos que requieren una copia de CybSim. La ruta LOCAL
se repitió por separado sobre D1 RC6. El invitado ejercitó el Workbench
nativo. Las 36 deselecciones corresponden al selector canónico.

## Proveedores y reutilización

`l7_rc4_rc6_provider_equivalence_203551.log`, salida 0, coteja ambos
ZIP por huella. Confirma que la única diferencia de fuente del
paquete de LLM es el lector aislado de PDF, que 46 archivos de LLM son
iguales y que las seis ruedas de transporte fijadas conservan sus 133
archivos instalados.
`l7_r2_provider_dev_runtime_203239.log` registra el intérprete de
desarrollo, OpenAI SDK 2.44.0 y OpenSSL 3.6.5 usados para evaluar
la aplicabilidad del recibo anterior.

**LOCAL, repetida en D1 RC6.** El recibo
`l7_rc6_local_real_pwsh_210148.log`, salida 0, incluye preflight y
origen instalado. CPython 3.12.16, OpenSSL 3.5.9 y HTTPX 0.28.1
usaron un Ollama 0.40.7 preexistente en loopback y sin reenvío cloud.
`nomic-embed-text:latest` produjo embeddings de documento y pregunta
de 768 dimensiones. `phi4:latest` respondió con el dato sintético
esperado y una cita verificable. El perfil, los digests, las
latencias y el uso están en el recibo. Se detuvo el servidor
desechable después del ensayo. Los modelos permanecen externos a D1/D2.

La evidencia real CLOUD (generación y embeddings) e HYBRID conserva
validez para el backend común y el SDK opcional probados en desarrollo.
El SDK no forma parte del payload. El CPython entregado es ahora
3.12.16 con OpenSSL 3.5.9. Esa evidencia histórica no atribuye una
transacción cloud a ese nuevo runtime. R2 realizó cero llamadas de
pago o cloud. La aceptación fake de los dos productos se repitió.

### Alcance de reuso de RC4 y R1

| Evidencia previa | Aplicabilidad y comprobación R2 |
| --- | --- |
| RC4 D1/D2, 19.778 archivos | Referencia histórica por SHA-256. RC6 cambia el payload, vuelve a verificar el ZIP exacto y compara los 19.793 archivos de D2 instalado. |
| RC4 prompts, Ayuda, científico y Assistant | Se preservan fuente y proyección del catálogo, Ayuda, DSL, solvers y datos. Se repitieron apertura de recursos, Ayuda, C3/RAG/PDF, consentimiento y uso de los clientes instalados con los nuevos binarios. |
| RC4 selección real LOCAL/CLOUD/HYBRID | Se cotejaron código, SDK y transporte. La evidencia cloud conserva el alcance de desarrollo. El runtime embebido cambió. |
| R1 AppContainer y Job prototipo | Informa el diseño. Se repitió el control positivo y la atribución WFP sobre el lanzamiento del producto exacto. |
| R1 reemplazo Qt y auditoría del ZIP | RC6 tiene otro Qt y otros binarios. Se recalculó inventario y se comprobó reemplazo de Qt con el mismo broker e intérprete RC6. |
| R1 estado histórico desde L1 | Se reutilizó el fixture trazable. Se repitió la migración con D2 RC6 instalado y se verificó su estado después de desinstalar. |
| R1 suite amplia, 6.721 aprobadas | Sirve como referencia de regresión. R2 vuelve a ejecutar la suite completa sobre fuentes R2 y las dependencias de prueba identificadas. |

## Revisión independiente

GPT-6 Astra, esfuerzo máximo, revisó el lanzador, las ACL, el confinamiento
antes del arranque, `FOLDERID_Profile`, pypdf 7, los dos artefactos,
la matriz del invitado y los XML WFP con sus huellas. No detectó un
defecto crítico ni mayor nuevo en la implementación de contención.
Ratificó que los hallazgos mayores de cualificación nativa y de
redistribución impiden liberar RC6. A partir de la revisión se separaron
los pendientes técnicos de los jurídicos y se registró el alcance de
CVE-2026-15037 sobre QtXml. La revisión de cloud conserva la identidad
y límites del SDK opcional. La aprobación manual del autor sigue
pendiente.
