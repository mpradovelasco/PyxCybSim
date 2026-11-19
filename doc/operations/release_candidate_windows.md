# Preparar y calificar candidatos Windows de PyxCybSim

Ejecuta el flujo de desarrollo desde la raíz de un checkout limpio y
confirmado, con el entorno de construcción `om_env` de 64 bits y el
compilador Inno Setup disponible. Instala Visual Studio 2022 Build Tools
con MSVC v143 x64, Windows SDK y CMake disponible en PATH. El constructor
usa esas herramientas para compilar los módulos XML de CPython y el
conjunto FMI Library/PyFMI con Expat actualizado. Comprueba el origen de importación cuando
cambies de worktree. El usuario del producto abre Workbench con el lanzador
del portátil o desde el menú Inicio después de instalarlo. Ambos incluyen
su propio Python. Consulta la
[arquitectura de distribución](../pyxcybsim_workbench_operational_layer.md#8-route-forms)
y los [prerrequisitos de Inno Setup](../../README.md#3-inno-setup-compiler-for-the-windows-installer).

## Cambiar prompts

Los archivos registrados bajo `.github/` son la fuente de autoría.
`core/llm/prompt_manifest.py` declara la selección, las familias y las
huellas de fuente. El catálogo instalado usa `prompt_projection.json`
y `_prompt_projection_pin.py`. Usa este procedimiento en lugar de editar
los derivados.

1. Ejecuta `conda run --no-capture-output -n om_env python tools/agent/manage_prompt_projection.py --report`.
   Revisa las huellas y el diff de los cuerpos.
2. Ejecuta `--update` si los cuerpos coinciden. Para cambios de contenido,
   ejecuta `--update --acknowledge SHA256` con el valor de **Review SHA256**
   del informe revisado. Si vuelves a editar, genera otro informe.
3. Ejecuta `--check` y la regresión focal. Revisa el diff y confirma los
   cambios de fuentes, receta y derivados en el mismo commit.

```powershell
conda run --no-capture-output -n om_env python tools/agent/manage_prompt_projection.py --check
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_prompts.py tests/test_manage_prompt_projection.py --timeout 1800
git diff --check
```

Consulta la
[guía de proyección de prompts instalados](../guia_operativa_agentes_pyxcybsim.md#81-mantener-la-proyección-de-prompts-instalados)
para revisar una nueva familia, una revisión de fuente o una actualización
interrumpida.

## Construir el candidato

Selecciona un nombre explícito y libre para cada ejecución. El nombre del
candidato identifica sus artefactos. La versión de aplicación procede de la
declaración del proyecto.

```powershell
conda run --no-capture-output -n om_env python tools/agent/build_release_candidate.py --candidate "<nombre-nuevo>" --math-native "<export-matematico-aceptado>" --lxml-native "<export-lxml-aceptado>" --iscc "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
```

El directorio `--math-native` debe contener el export nativo revisado que
coincide con `packaging/math_native_runtime.json`. Ese lock versionado fija
V8/ICU, el hash de `BUILD-PROVENANCE.json`, los dos objetos nativos y sus
avisos. Es distinto de `--runtime-lock`, que repite la selección de ruedas.
`--lxml-native` selecciona el par etree/objectify, sus avisos y manifiesto,
según `packaging/lxml_native_runtime.json`. El builder exige una instalación
idéntica a la rueda base revisada antes de sustituir el par y actualizar
RECORD; conserva los cinco helpers upstream. Los fixtures de relink quedan
excluidos de candidatos incluso con un lock coincidente. Consulte
[`REPLACING-LXML.md`](../../REPLACING-LXML.md) para el mecanismo de sustitución.

En R4, `dist/r4math` conserva la referencia intermedia y `dist/r4math-v4`
contiene el sucesor con MSVC 14.44, export y focales del clon satisfactorios.
El lock registrado identifica V4; su aceptación instalada sigue pendiente.
El export normal lxml `dist/r4lxml-v2` y su lock también están revisados:
compilación, carga/C API y relink inocuo separado tienen evidencia de componente.
El autor autorizó los dos configuradores WSH fijados en contexto gestionado;
se ejecutaron sin cambiar controles Windows. **La aceptación instalada y el
candidato RC9 siguen pendientes.** Construirlo usa ambos exports explícitos,
sin reconstruir esos nativos por un cambio limitado a prompts.
La [calificación R4](../validation/l7_r4_release_qualification.md)
mantiene los estados y recibos, sin atribuir al candidato nuevo pruebas RC8.

El orquestador comprueba la revisión y la proyección, prepara el portátil,
ejecuta las comprobaciones focales disponibles, congela un ZIP con su
inventario y lo verifica. Extrae el archivo congelado a un árbol nuevo y
usa ese árbol para compilar D2 con Inno Setup. El instalador copia el
payload local. La instalación prescinde de Conda, de la descarga de
modelos y de la resolución de dependencias.
Durante la compilación, el orquestador asigna una letra libre a la
entrada para evitar límites de rutas de Inno. Retira la asignación al
terminar y escribe la salida con su ruta real.

La primera construcción puede necesitar acceso a los repositorios de
descarga de insumos. Para repetir la selección de ruedas de un candidato,
añade `--runtime-lock <ruta-a-wheels/runtime-wheels.json>` y conserva
la instalación Conda de construcción que consta en la procedencia.
El constructor comprueba fuentes y herramientas Cython fijadas para el
build FMI, conserva los archivos Python y datos del paquete revisado y
registra los hashes de las extensiones sustituidas. Repite la matriz
PyFMI/FMPy si cambias la fuente, el compilador o las dependencias nativas.

Conserva juntos el ZIP, el instalador, SHA-256, `shipped-dependencies.json`,
la procedencia y el informe de calificación en `dist/candidates/<candidato>/`.
Los logs de desarrollo quedan en `notes/agent-runs/YYYY-MM-DD/`. Si una
comprobación devuelve un código distinto de cero, consulta el informe y
conserva los artefactos ya emitidos con su estado. Si cambian la fuente o
los insumos, crea un candidato nuevo. Una huella identifica los bytes
congelados. Las verificaciones de origen, proyección determinista y
equivalencia del payload son independientes de la reproducibilidad binaria
de dos compilaciones completas.

### Preparar o reutilizar el runtime matemático

Para una reconstrucción autorizada de V8/ICU, usa el builder mantenido desde
`om_env`, con caché y salida nuevos. Primero prepara el layout aislado con
`tools/agent/provision_msvc_layout.py` y conserva su `TOOLCHAIN-LOCK.json`
revisado y SHA-256. El builder comprueba el árbol completo, el manifiesto
registrado y los recibos; no admite un JSON autodeclarado como verificado ni
descubre otra instalación VS para sustituirlo. Consulta la
[correspondencia de inputs](../validation/l7_r4_native_materials.md#manifiesto-ampliado-de-msvc)
y conserva sus materiales de entrega SOURCE.

Proporciona también el cliente CIPD nativo exacto mediante
`--cipd-client-source`. Se comprueban su identidad fijada y la ausencia de
Zone.Identifier; no se elimina esa marca ni se ejecuta el bootstrap histórico
que la modifica. El build conserva los hooks y registra las tres entradas
derivadas, sus pre/postimágenes y el diff. Los insumos son de desarrollo,
ajenos al runtime del producto. Sustituye todos los marcadores del ejemplo:

```powershell
conda run --no-capture-output -n om_env python tools/agent/build_math_native.py --phase build --cache "<cache-nueva>" --out "<export-nuevo>" --jobs 2 --toolchain-lock "<TOOLCHAIN-LOCK.json>" --toolchain-lock-sha256 "<SHA256-revisado>" --cipd-client-source "<cliente-CIPD-exacto.exe>"
```

Si la compilación ya terminó y sólo falta el export, `--phase export` puede
recuperar ese resultado hacia una salida todavía inexistente, conservando
los mismos argumentos de caché, lock y cliente. No sobrescribe
un export previo. Conserva `BUILD-PROVENANCE.json`, fuentes, modificaciones,
órdenes, toolchain, recibos de enlace y avisos; sus comprobaciones identifican
los insumos usados. Una compilación no equivale a calificación instalada ni
demuestra reproducibilidad binaria entre builds independientes.

Revisa `<export-nuevo>/RUNTIME-LOCK-PROPOSAL.json` contra el export y la evidencia
de aceptación antes de promover su contenido a
`packaging/math_native_runtime.json`. Comprueba versiones/pins, cambios de
adaptación del frontend, hashes de DLL/datos, miembros estáticos retenidos y
clausura de avisos. El export automático sólo se completa si todas sus guardas
pasan. Si la receta del export difiere de la que compiló, conserva ambos hashes
y el snapshot `BUILD-RECIPE-<SHA256>.py`; no atribuyas el build a la receta
posterior. Confirma el lock revisado junto a las fuentes/recetas y
documentación que lo describen. Generar una propuesta no la acepta ni
autoriza publicación. El portátil verifica la coincidencia antes de copiar
los archivos y conserva la procedencia en `NATIVE-BUILD.json` y el recibo
`math_native_rebuild` del payload.

Una actualización limitada a prompts puede reutilizar el export aceptado
sin volver a compilar V8/ICU, si conserva el lock, todos los archivos
verificados y su aplicabilidad de mantenimiento. Usa `--math-native <export-aceptado>`
explícitamente. La nueva revisión de PyxCybSim y el nuevo candidato no cambian
el origen de ese build nativo: conserva sus recibos originales y registra su
reutilización. No lo describas como una nueva compilación ni como el binario
original de la rueda MiniRacer. Cualquier cambio de pins, frontend, parche,
toolchain o avisos exige una nueva propuesta revisada y un candidato nuevo.

## Calificar antes de distribuir

### Reempaquetado documental sin recompilar dependencias

Cuando la campaña autorice sólo documentos/presentación, usa una base D1
congelada y una allowlist revisada por ruta. Esta vía construye únicamente el
wheel propio de PyxCybSim, conserva los paquetes ajenos y sus binarios y
mantiene RECORD coherente. Cada diferencia fuera de la lista, alta/baja o
cambio nativo rechaza el candidato. No es una vía para actualizar bibliotecas.
RC10 usa la política concreta `packaging/rc10_compliance_overlay.json`:

```powershell
conda run --no-capture-output -n om_env python tools/agent/build_release_candidate.py --candidate PyxCybSim-1.2.0-l7-rc10 --iscc "C:/Users/usuario/AppData/Local/Programs/Inno Setup 6/ISCC.exe" --repackage-from dist/candidates/PyxCybSim-1.2.0-l7-rc9 --overlay-policy packaging/rc10_compliance_overlay.json --upgrade-fixture-version 1.1.99
```

El nombre debe estar libre. La ruta ISCC es un ejemplo del host de calificación,
no un requisito del usuario instalado; selecciona el compilador real. Se
mantienen commits limpios, extracción verificada, freezer, inventario y D2 de
ese D1. El recibo `wheels/documentary-repackaging.json` fija el delta completo.
El constructor copia literalmente los avisos D1 a `installer-notices.txt`,
fuera del payload, y pasa `/DThirdPartyNoticesFile` a Inno. `InfoBeforeFile`
presenta ese texto antes de seleccionar el destino, separado de la licencia
BSD. Una compilación Inno manual también debe proporcionar ese parámetro.
No se cambian AppId, ownership, upgrade, estado ni desinstalación.

El SOURCE sucesor se prepara desde el SOURCE RC9 verificado, incorporando las
fuentes de presentación y los avisos realmente congelados del candidato:

```powershell
conda run --no-capture-output -n om_env python tools/agent/prepare_repackaged_compliance.py --candidate-dir dist/candidates/PyxCybSim-1.2.0-l7-rc10 --base-source dist/l7-r4-rc9-redistribution-evidence/PyxCybSim-1.2.0-l7-rc9-source-compliance-v2.zip --out dist/l7-lc-rc10-source-materials-v4 --post-build-revision HEAD
conda run --no-capture-output -n om_env python tools/agent/build_release_compliance.py --candidate-dir dist/candidates/PyxCybSim-1.2.0-l7-rc10 --materials dist/l7-lc-rc10-source-materials-v4/materials --recipe dist/l7-lc-rc10-source-materials-v4/materials-recipe.json --master-index dist/l7-lc-rc10-source-materials-v4/MANIFEST.md --out dist/PyxCybSim-1.2.0-l7-rc10-source-compliance-v4.zip
```

La receta preserva los recibos de build nativo RC9 y separa sus identidades de
las del reempaquetado. El parámetro opcional `--post-build-revision` resuelve
HEAD a un SHA explícito descendiente de la fuente del candidato: sólo admite
los exportadores documentales/test concretos y registros externos `doc/`.
Rechaza cambios de GUI, core, datos nativos, avisos entregados o dictamen
original; conserva las versiones anteriores en `historical/rc10-build-source/`.
Así una corrección de exportación no requiere alterar los binarios congelados.
Para RC10 construido en `94e45e4`, esta opción es obligatoria: la corrección
del exportador y su fixture de receta auténtica son posteriores al build.
La preparación exacta del SOURCE RC10 v4 fija la revisión posterior
`f2c258ad66d2313ce9e5d2fd60bbd387039716ae`; usa ese SHA en lugar de HEAD
si quieres reconstruir su recibo exacto, siempre hacia paths nuevos.
`generate_source_master_index.py` valida todos los
paths declarados antes de escribir MANIFEST; el builder entrega el índice en
la raíz y registra su tamaño/hash en source-index.json. Genera otra copia
SOURCE bajo un nombre nuevo y compara hashes/inventarios antes de aceptarla.
El cierre de calificación, la revisión final y el recibo del hash del propio
SOURCE se entregan por separado; no se insertan dentro del ZIP que identifican.
El dossier contiene el dictamen y el registro de las condiciones, sin emitir
por sí mismo una autorización jurídica o de publicación nueva.
El expediente jurídico recibido y la calificación LC son documentos separados
de la aprobación manual del autor y de cualquier permiso de publicación.

Conserva las huellas de ambos archivos al trasladarlos al host limpio de
Windows. Usa una cuenta o VM desechable, un directorio de instalación de
pruebas y un proyecto sintético fuera de él. Registra la versión del sistema,
el estado de Python/Conda, el directorio de inicio y los resultados
efectivamente observados.

1. Extrae D1 y arranca desde el lanzador. Comprueba recursos del catálogo,
   ayuda, Assistant y sus interfaces nativas con el intérprete suministrado.
   Usa el proveedor falso determinista y registra la ruta, procedencia,
   revisión previa, rechazo remoto y cancelación.
2. Instala D2 en ese mismo tipo de entorno y verifica el árbol instalado
   contra el ZIP original con `packaging/verify_payload_equivalence.py`.
   Registra por separado las excepciones documentadas para archivos del
   instalador o regenerables. Repite las comprobaciones en el Workbench
   instalado. Incluye inicio desde el menú Inicio y desde otro directorio.
3. Crea estado sintético de usuario y proyecto antes de actualizar. Compara
   su estado tras la actualización y desinstalación. Comprueba la retirada
   de los archivos del producto y la persistencia del estado y de los datos de
   los proyectos. Comprueba la eliminación explícita por ámbito por separado.
   El instalador admite actualización sobre una instalación registrada con
   el mismo contrato de desinstalación y una lista de archivos compatible.
   Si detecta un instalador antiguo o adiciones ajenas al nuevo payload,
   detiene la actualización. Antes de ejecutar el desinstalador antiguo,
   conserva cualquier adición que exista dentro de su directorio.
   Cuando cambie la lista de archivos del payload, repite el ciclo con
   el instalador predecesor exacto. Comprueba que un rechazo conserva
   el producto y su estado, y califica la instalación limpia posterior
   con los mismos datos desechables.
4. Registra los casos GUI nativos con los temas Light/Dark, ventanas
   acopladas/flotantes y escalas de escritorio del criterio de aceptación.
   Navega a **Help → Workbench Help → Assistant → Usar el Assistant** en
   los dos productos y verifica sus enlaces.
5. Completa la matriz de proveedores reales, el análisis de licencias y
   avisos del contenido exacto, la revisión de la procedencia de los
   binarios nativos y las pruebas de sustitución LGPL. Registra los
   bloqueos de revisión o de disponibilidad en la puerta correspondiente.
   Los envíos de pago o a servicios cloud requieren autorización expresa
   del alcance y datos a transmitir.

El harness de producto se ejecuta con el Python entregado desde otro
directorio. Usa una ruta nueva para cada informe y repite el comando
cambiando la raíz portátil por la raíz instalada.

```powershell
& "C:\l7-test\portable\python\python.exe" -I -B "C:\l7-test\tools\installed_llm_acceptance.py" --report "C:\l7-test\reports\d1-installed.json"
```

Para automatizar el recorrido en Windows Sandbox sin red, construye con
`--upgrade-fixture-version 1.1.99` y usa
`packaging/windows_sandbox_acceptance.ps1` con los tres archivos y sus
SHA-256 de `release-candidate.json`, y un directorio de informes nuevo.
El fixture solo cambia la versión del instalador y permite probar una
actualización compatible del mismo payload y la conservación del estado.

El harness PowerShell necesita un target cuya configuración normal permita
ejecutar sus scripts revisados. Comprueba la política efectiva y sus scopes
antes de arrancarlo. Si el invitado lo rechaza, conserva ese intento como
bloqueado: no añadas Bypass, Unrestricted ni overrides de proceso. En R4 el
autor eligió provisionar LocalMachine RemoteSigned sólo dentro de Windows
Sandbox desechable; los guards de identidad/estado y su recibo se revisaron
por separado. Esto no es una configuración requerida por PyxCybSim ni una
autorización genérica para modificar host, GPO o controles de otro target.
La metodología conservadora permite reutilizar las negativas de contención
ya calificadas si se prueba la identidad de su implementación y se repiten
los positivos afectados. No repitas experimentos OS por rutina.

Para calificar el renderer usa `-RendererSecurity`. El arnés crea
una cuenta estándar desechable dentro de Windows Sandbox y comprueba
el token real, las ACL, los procesos hijos, la limpieza y el corpus
a 96 y 120 DPI. El registro de Windows se lee desde el invitado.
Para la negativa de red ejecuta por separado el arnés con
`-RendererSecurity -RendererControlAddress <IPv4-privada-del-host>`.
Usa un enlace privado controlado entre host e invitado. El arnés
arranca un listener temporal del lado de construcción y conserva
el control positivo y el filtro WFP que bloqueó el socket del worker.
Comprueba que el proceso ordinario del invitado alcanza el listener
antes de usar el resultado para atribuir el bloqueo a AppContainer.
Windows Sandbox sin red y un timeout aislado aportan evidencia
de alcance distinto.
[Calificación nativa R2](../validation/l7_r2_native_qualification.md).

### Preparar el dossier de redistribución

Reúne materiales de fuente, recetas, avisos y comprobantes técnicos en
un directorio de preparación fuera del candidato congelado. Revisa cada
archivo antes de incluirlo. El índice JSON usa `candidate` y `artifacts`
del recibo de construcción, con los registros de D1 y D2. Su objeto
`files` enumera rutas relativas explícitas y los campos `bytes` y
`sha256` de cada material. Conserva también su origen y función en
el índice. Registra los componentes cuya correspondencia sigue abierta.
Si se entregan scripts propios con el paquete de fuentes, incluye su
`LICENSE` BSD íntegro y comprueba que coincide con el candidato.
Revisa la autosuficiencia del dossier antes de proponer su entrega
independiente. Una corrección posterior usa otro nombre de paquete
y conserva los recibos y bytes de la versión anterior.

```powershell
conda run --no-capture-output -n om_env python tools/agent/build_release_compliance.py --candidate-dir <candidato> --materials <materiales> --recipe <indice.json> --out <dossier.zip>
```

El comprobador verifica las huellas de D1, D2 y los materiales. Contrasta
cada miembro del ZIP D1 con su manifiesto y verifica el inventario
nativo, los avisos y los metadatos de distribución dentro del ZIP. Conserva la
identidad del inventario local y genera una vista sin rutas del host de
construcción. Guarda el SHA-256 del ZIP del dossier junto con la calificación.
La disponibilidad para receptores, los derechos de cada origen y la
aprobación del candidato se deciden por separado. Los
[materiales nativos R4](../validation/l7_r4_native_materials.md) mantienen las
fuentes, correspondencia, mecanismo de entrega y preguntas jurídicas; la
[calificación R4](../validation/l7_r4_release_qualification.md) identifica los
resultados del candidato. Los recibos
[R3](../validation/l7_r3_native_compliance.md) conservan su alcance histórico.

La selección de materiales también identifica los insumos binarios que una
receta de reconstrucción del receptor necesite. SOURCE v2 RC9 excluye cuatro
ZIP históricos de bibliotecas y conserva un wheel lxml upstream como input
explícito para preservar frontend/helpers: sus PYD originales deben
sustituirse por el par corregido, header y avisos antes de usar la rueda
derivada. No lo presentes como runtime calificado ni etiquetes el dossier
entero «sólo fuentes». Conserva selección, papel, origen y hashes de cada
input, junto al rehash final. El [registro R4](../validation/l7_r4_release_qualification.md#dossier-final-fuentes-y-revisión-de-redistribución)
identifica ambos ZIP reproducibles y sus límites. Ninguna modificación de
evidencia externa justifica cambiar bytes de D1/D2 congelados.

### Mantenimiento de los componentes distribuidos

El mantenedor del release conserva, por candidato, inventario de rutas/hashes,
lock nativo aceptado, fuentes, parches, recetas, avisos y dossier compañero.
Revisa avisos oficiales antes de una publicación y cuando llegue una alerta
material; mientras haya una corrección abierta, contrasta al menos
semanalmente los nuevos builds del proveedor y registra su aplicabilidad.
Mientras se mantenga una distribución disponible, revisa mensualmente las
fuentes primarias de CPython/OpenSSL, Qt, V8/Chrome, ICU, RustSec, PDFium y
los parsers nativos del inventario. Este procedimiento asigna una tarea al
mantenedor; no existe por ello un monitor automático validado.
Para CRT/UCRT estático, actualizar un redist del sistema no actualiza los
miembros del DLL: conserva su procedencia y reconstruye cuando corresponda.

Un aviso de ejecución de código o corrupción de memoria alcanzable desde
entradas admitidas requiere frenar una nueva publicación y adjudicar su
aplicabilidad, corrección y revalidación con el autor. Conserva el aviso,
fuente/fix, versiones y hashes afectados y el motivo de cualquier no
aplicabilidad. No reproduzcas exploits para justificar esa decisión.

Si cambia un componente, prepara otra salida y otro candidato; revisa su
propuesta/lock, actualiza materiales y avisos y repite las comprobaciones
afectadas de renderer, interfaces nativas, sustitución LGPL e instalación.
No traslades al candidato nuevo los resultados de otro hash. Si se reutiliza
un componente sin cambios, conserva su recibo y documenta el alcance de la
reutilización y la revisión de mantenimiento.

La entrega preparada usa un ZIP fuente/compliance compañero de D1/D2, con
identidad y hashes, acceso equivalente sin cargo adicional por las fuentes y
copia incluida en entregas offline. Guarda las fuentes bajo control del
distribuidor. Antes de publicar, comprueba su disponibilidad para receptores.
Las preguntas `LEGAL INTERPRETATION PENDING` permanecen explícitas; no impiden
completar los materiales de ingeniería ni autorizan a publicar. El autor
decide la promoción y publicación del candidato concreto.

Los comandos automatizados y la revisión interna preparan candidatos
locales. La aprobación y publicación de binarios requieren una decisión
expresa del autor. Consulta la
[matriz y las puertas exactas de L7](../pyxcybsim_llm_v1_roadmap.md#11-validation-strategy-and-exact-llm-code-readiness-gate),
la [auditoría de distribución](../pyxcybsim_licensing_and_distribution.md)
y las [puertas del renderizador](../validation/assistant_ux2_m_r_mathjax_integration.md#l7-binary-distribution-gates).

### Overlay acotada de diagnóstico y evidencia LLM

RC11 conserva su recibo propio sobre RC10; RC13 es el sucesor de mantenimiento
autorizado tras detectar evidencia LLM vencida en la regresión RC11. No
reutilices el checksum de una salida anterior para un árbol modificado.
La política versionada RC13 permite sólo ambos registros core, la ayuda
de razonamiento en GUI, su servicio de presentación, RECORD y BUILD-PROVENANCE
sobre el D1 RC11 exacto. Ayuda de perfiles, avisos y todos los binarios nativos
permanecen iguales a RC11. No hay compilación nativa.

Desde el worktree limpio, con ISCC previamente verificado:

```powershell
conda run --no-capture-output -n om_env python tools/agent/build_release_candidate.py --candidate PyxCybSim-1.2.0-l7-rc13 --iscc '<ruta ISCC.exe>' --repackage-from dist/candidates/PyxCybSim-1.2.0-l7-rc11 --overlay-policy packaging/rc13_calendar_policy_overlay.json
conda run --no-capture-output -n om_env python tools/agent/prepare_repackaged_compliance.py --candidate-dir dist/candidates/PyxCybSim-1.2.0-l7-rc13 --base-source dist/PyxCybSim-1.2.0-l7-rc11-source-compliance-v1.zip --out dist/l7-rc13-source-materials-v2 --post-build-revision HEAD
conda run --no-capture-output -n om_env python tools/agent/build_release_compliance.py --candidate-dir dist/candidates/PyxCybSim-1.2.0-l7-rc13 --materials dist/l7-rc13-source-materials-v2/materials --recipe dist/l7-rc13-source-materials-v2/materials-recipe.json --master-index dist/l7-rc13-source-materials-v2/MANIFEST.md --out dist/PyxCybSim-1.2.0-l7-rc13-source-compliance-v1.zip
```

Usa run_monitored para las órdenes largas según el contrato watchdog, con
logs duraderos y destinos nuevos. El builder congela D1 y crea D2 sólo de su
extracción verificada. Conserva las tres huellas, delta, RECORD e inventario;
SOURCE debe corresponder al mismo commit y payload. Una repetición SOURCE
usa otro nombre y acredita sólo esa generación determinista.

La [revisión de evidencia](../validation/l7_llm_evidence_renewal.md) documenta
fuentes oficiales, versiones SDK, plazo y límites. El calendario no bloquea
capacidades ni invalida preparaciones/cachés; las fechas indican mantenimiento.
La aceptación compara fechas futuras sin mocks del SDK. Antes de publicar,
confirma revisión documental, regresión completa,
aceptación instalada y decisión del autor. Una fecha recomendada no se convierte
en un bloqueo funcional; un cambio técnico necesita evidencia actualizada. Publicación sigue separada.
