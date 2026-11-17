# L7-R4 · Calificación técnica final

## Alcance y decisiones

Estado a 17-11-2026: **L7-R4 — TECHNICAL QUALIFICATION COMPLETE / LEGAL REVIEW
PENDING / AUTHOR REVIEW PENDING**. Campaña iniciada el 16-11-2026 desde
`2f04fd165a360ca744f2a981c41fb11fdce28d92`, rama
`codex/l7-installed-product`. El `main` publicado comprobado conserva
`9186bb64c832d91c04bb79b18e7b70dc66c80660`. Se trabaja en el worktree
L7 existente. La [sección 42 del roadmap](../pyxcybsim_llm_v1_roadmap.md#42-l7-r4--calificación-técnica-final-2026-11-16)
registra la autorización y el límite de una fase.

El autor autorizó expresamente estas decisiones tras revisar sus consecuencias:

- Reconstruir MiniRacer/V8/ICU desde fuentes fijadas y correcciones aplicables,
  conservando la API y el renderer aislado. No se acepta por esa decisión la
  incertidumbre del DLL histórico como riesgo residual del candidato nuevo.
- Retirar los módulos Qt adicionales QML/Quick/Designer/Network/Xml y su
  clausura, conservando Core/Gui/Widgets/Svg/Test y las funciones del Workbench.
  Esas API adicionales dejan de estar disponibles en el Python del producto.
- Retirar `opengl32sw.dll`, fallback Mesa/LLVM opcional. La receta histórica
  menciona parches no identificados. El producto usa QtSvg sobre QImage,
  visor PDF raster, QGraphicsView estándar y Matplotlib Agg, sin dependencia
  propia OpenGL. El candidato pasó sin GPU en Windows Sandbox. Los
  programas OpenGL del usuario pueden necesitar su propio driver o fallback.

La metodología sigue siendo conservadora: fuentes, avisos oficiales, identidad
de componentes, pruebas funcionales ordinarias y evidencia existente. No se
ejecutan exploits, entradas diseñadas para activar vulnerabilidades, fuzzing,
pruebas de elevación o evasión de controles. Las primitivas de contención R2
se reutilizan cuando su código y condiciones relevantes conservan su identidad.
El corpus ordinario y el funcionamiento del candidato nuevo se califican aparte.

## Referencias congeladas

RC8 y su dossier v2 permanecen intactos. La verificación inicial salió 0 en
`l7_r4_reference_artifacts_093550.log`, dentro de
`notes/agent-runs/2026-11-16/`. La reconciliación anterior se conserva en la
[calificación R3](l7_r3_native_compliance.md).

| Objeto RC8 | SHA-256 |
| --- | --- |
| D1 `PyxCybSim-1.2.0-l7-rc8-portable-win64.zip` | `0cd6e012335ba164317d77e99a20b8d91f727f579670c5f1bf908b453bed782e` |
| D2 `PyxCybSim-1.2.0-l7-rc8-installer-win64.exe` | `c518bfdb589789c6b173aab9fc9b66ff997967aefd030d7ebf103f8f4d237c27` |
| `PyxCybSim-1.2.0-l7-rc8-source-compliance-v2.zip` | `9987c81f5034e7418395ec86e1c31cb5248763c00effdcb6858556b5d4221e10` |

El build RC8 procede de `b406ed87fc9d966a9b79a6abd2b1882f8c10b6ae`.
Su inventario cuenta 19.749 archivos de payload, 70 distribuciones, 857
archivos nativos y 288 avisos según las reglas del auditor canónico. El
dossier v2 contiene 108 materiales. Estos recuentos no describen RC9.

## Impacto de los cambios

| Cambio | Capa / autoridad | Consecuencia de calificación |
| --- | --- | --- |
| Backport del lector Zip64 de minizip | Builder y parche fuente registrado | Nuevas extensiones FMI/PyFMI; FMU conocida y ambos órdenes PyFMI/FMPy, nuevo inventario y candidato |
| Selección Qt | `packaging/build_portable.py`, rueda fijada y decisión del autor | Retirada coherente, imports PE y funciones Qt, Help, PDF y matemáticas; reemplazo LGPL actualizado |
| Retirada Mesa/LLVM | Selección del payload y decisión del autor | Excluye el fallback opcional y sus avisos propios; pruebas raster y del producto sin GPU, sin reconstruir componentes históricos innecesarios |
| V8/ICU reconstruidos | Fuentes, pins, receta y salidas fijadas | Nuevos binarios, pin del renderer, corpus y producto; preservar el mecanismo AppContainer |
| Clausura estática de lxml | Fuente del productor, bibliotecas estáticas y rueda 6.1.3 | Build/export, relink ordinario y aceptación final FMI/PDF/RAG aprobados |
| Aviso SuperLU_MT 4.0.1 | Licencia original del árbol incorporado por Assimulo | Nuevo aviso entregado; sin cambio de solver ni de su binario |
| Correspondencia y entrega de fuentes | Índices y dossier externo | Nueva revisión de cumplimiento; identidad y generación determinista verificadas por separado |
| Harness cloud y presupuesto | Herramientas de calificación y pruebas | Verificación instalada real y evidencia del coste; SDK opcional separado del payload base |

Los cambios entregados requieren **RC9**. No se modifica ni se renombra RC8.
La construcción final usa los insumos nativos fijados y ya ha terminado. No se
afirma igualdad byte a byte de dos compilaciones independientes del producto.

Se preservan `.modelspec`, `.experimentspec`, parsers, IR, lowering,
codegen, nombres y orden, unidades, matrices, eventos, solver, muestreo,
datasets, métricas y fronteras de runtimes externos. El cambio minizip actúa
sobre metadatos ZIP; añadir el aviso SuperLU no altera sus cálculos.
Assistant mantiene sus servicios compartidos, selección de contexto,
procedencia, consentimiento, revisiones, cancelación y propiedad de estado.

## Proveedores y límites de gasto

La autorización R4 permite hasta **0,25 USD** de gasto estimado máximo y
**12 peticiones facturables** acumuladas. El guard
`packaging/provider_qualification_budget.py` reserva antes de delegar al
transporte real, persiste el recibo con bloqueo de archivo y conserva la
reserva incluso ante errores o interrupciones. Las nuevas ejecuciones usan
el mismo ledger. Los límites no se reinician ni aumentan con otro proceso.

Las rutas previstas son OpenAI Responses con `gpt-6-luna` y embeddings con
`text-embedding-3-small`, mediante el SDK opcional 2.44.0 y HTTPX 0.28.1.
La comprobación de cuenta por el servicio real del producto ha confirmado
ambos modelos mediante GET `/v1/models`, HTTP 200, salida 0,
`l7_r4_provider_account_preflight_101126.log`. Usó una copia desechable
verificada de RC8 con cinco ruedas opcionales fijadas. No acredita llamadas
facturables ni calificación cloud final del candidato nuevo.

El harness usa estado sintético nuevo, revisiones nativas ligadas al cuerpo
exacto, consentimiento remoto explícito, sin caché ni reintentos. Solo se
permite evidencia sintética ORION y recursos de prompt entregados y revisados.
No se transmiten proyectos, PDFs privados, datos científicos del usuario ni
historial real. Las credenciales se resuelven por referencia en el proceso
de prueba y no se guardan en logs ni en el dossier. El coste observado por
tokens se registra como estimación, separado del techo reservado y de una
factura del proveedor no disponible.

## Materiales y decisiones separadas

La revisión recuperó registros oficiales de compilación Qt, recetas y
configuración efectiva. Los commits QtBase de integración y de release
tienen el mismo árbol fuente; no se inventa identidad de commit ni una
atestación de rueda final ausente. Para pandas, el DLL Microsoft renombrado
coincide byte a byte con su archivo de origen en el contenedor oficial Temurin
usado por el job. La matriz final conservará la diferencia entre igualdad
completa y equivalencia PE que excluye firma y checksum.

El mecanismo previsto conserva fuentes y materiales en un ZIP compañero
identificado con D1/D2, bajo control del distribuidor y con acceso equivalente
al de los binarios. La preparación local no acredita un servicio público de
descarga ni autoriza su publicación. Los materiales técnicos y las preguntas
de interpretación jurídica se registran por separado.

## Registro cronológico de construcción y correcciones

Las preparaciones, bloqueos y «pendientes» siguientes describen el instante
de cada incremento. Se conservan sus fallos y alcances; la sección final RC9
y el ledger L7 identifican el resultado actual, sin convertir un intermedio
en evidencia del producto definitivo.

### Reconstrucción e integración del runtime matemático

El build terminó con salida 0 en `math_native_036_ninja_121310.log`.
Los dos intentos anteriores de Ninja con salida 1 se conservan: requirieron
adaptar tres archivos C++ del frontend a las API vigentes, sin cambiar su
contrato ni su ABI C. No se desactivaron los errores de compilación.
El parche efectivo es `mini-racer-0.14.1-v8-15.7.patch`, SHA-256
`ec12801c96c6c099cc4f9e011052068d0bab0a1384abc269f1177f650d8bed07`.
Se conservan el parche intermedio y las transiciones de caché fallidas.

El export estable `dist/r4math` fija V8 15.7.112.43, revisión
`307108153d1e35e6e74528ee55f97b0cd59bf182`, e ICU 78.2, revisión
`c670d124c9b6aa92c0b492cf543808300e0e6103`. El manifiesto nativo tiene
SHA-256 `8c1b6ed49b39598cccc9804713543bf088bb54a8c88460a20883c5267aacf1ab`;
el lock revisado, `cf4b9d2b95788fcff012f871c46e3ccea8f172186626f7b3ebbbd6336bb3d8a4`.

| Archivo reconstruido | Bytes | SHA-256 |
| --- | ---: | --- |
| `mini_racer.dll` | 33.726.464 | `0200fafda0192af995cf03a1913fadd5f203d8649b73e627eabc63dbc670d607` |
| `icudtl.dat` | 10.824.576 | `e1ed8f674bb8449731b79cae956042da59f9ecbd37c8d3f86586a22b4836e5b2` |

Los 151 archivos acompañantes incluyen avisos, licencias y materiales de
fuente conservadores. El lock fija los 153 objetos. La revisión independiente
ha cotejado todos sus tamaños y hashes. La receta del build se conserva
separada de los añadidos de metadata del export: estos últimos identifican
los builtins compiler-rt realmente retenidos en el PDB sin recompilar el DLL.
No se afirma reproducibilidad binaria entre builds independientes.

El clon desechable autorizado `dist/r4env` usa el árbol Conda completo. Su
integración salió 0 en `l7_r4_clone_native_integration_122426.log`; los hashes
del motor del `om_env` compartido permanecieron intactos. Los imports de
`core` apuntan a este worktree y los del runtime al clon. La primera prueba
positiva, `l7_r4_mini_racer_positive_122452.log`, salió 1 antes de cargar la
DLL: el fixture exigía LF del tar frente a CRLF de la rueda. Se conservó el
fallo y se cotejaron los diez módulos con la rueda exacta antes de corregir
ese supuesto del harness; no se modifica el frontend instalado.

La repetición corregida salió 0 en
`l7_r4_mini_racer_positive_wheel_fixture_123229.log`, recibo
`l7-r4-mini-racer-positive-result-wheel-fixture.json`. Verificó la rueda,
RECORD y derivación LF→CRLF de los diez módulos, hashes nativos, Unicode
vacío/π/µ/astral, llamadas JS y callbacks Python. Los cuatro tests upstream
positivos también pasaron. Esta ejecución no acredita por sí sola D1/D2.

La focal canónica en el clon terminó con **149 passed, 1 deselected,
1 warning**, salida 0, 251,83 s pytest. Log:
`pytest_sandbox_tests_test_build_math_native.py_tests_test_l7_portable_resources.py_tests_test_release_candidat_122603.log`.
Incluye builder, overlay, extracción, corpus científico, matrices, geometría,
cancelación y restauración. El caso OS nativo deseleccionado conserva el
reuso explícito de R2; no es una nueva ejecución de ese experimento.

### Mantenimiento del CRT: corrección pendiente antes de congelar

El PDB identifica miembros estáticos de `libcmt` y `libvcruntime` 14.40.33807
en el DLL de referencia anterior. La [tabla oficial Microsoft](https://learn.microsoft.com/en-us/lifecycle/faq/visual-c-faq)
fija fin de soporte de la familia 14.40 el 13-01-2026. No se confirmó una
CVE concreta aplicable a esos miembros en el análisis acotado, pero la revisión
independiente considera material la limitación de mantenimiento. Instalar otro
redist del sistema no sustituye código estático del DLL.

Se seleccionó una adquisición aislada de la rama 14.44 con mantenimiento vigente,
conservando Clang, fuentes, ABI, `/MT` y el SDK seleccionado. `dist/r4math` y
su índice nativo de 555 materiales permanecen congelados como evidencia
intermedia. El output sucesor y su lock deben identificarse por separado; no
se reutilizarán sus hashes. RC9 sigue sin construir. El canal Microsoft devolvió
un catálogo cuyo tamaño/hash no coincide con el descriptor: esos bytes se
conservan rechazados y no se aceptan por su número de versión. No se relajan
verificaciones ni se instala software en el host para resolverlo.

### Adquisición Microsoft: evidencia y límites

El autor autorizó el bootstrapper oficial fijo con sus verificaciones,
permisos administrativos normales dentro del invitado y las operaciones
documentadas `--layout` y `--verify`. La autorización inicial fijaba un
presupuesto acumulado de 45 minutos y aproximadamente 6 GiB; cambiar de
target no lo reiniciaba. La ampliación posterior se registra a continuación.
No se instala Build Tools en el host ni se autoriza cambiar políticas,
certificados, proxy, firewall o ACL para conseguir los insumos.

Los intentos Sandbox conservan el retorno CLR `-532462766`, sin un catálogo
aceptado y sin ejecución de `verify`. Ese código por sí solo no identifica
la causa. La recogida privada posterior no exportó logs: su helper tenía una
colisión entre una función `H` y el alias PowerShell `h` de `Get-History`.
Se retiró la aprobación estática anterior; no se atribuye ese fallo a una
restricción OS acreditada ni se reejecutó el colector. Los errores de los
helpers de operación se mantienen separados de las regresiones del producto.

El autor usó después una VM Hyper-V y autorizó un adaptador temporal en el
`Default Switch` existente. Verificó 4.480.304 bytes, SHA-256
`310c13b8238876afb4e823a91112230ee2d2c5a45c431d4062af7aadedff9c4c`,
Authenticode `Valid` y firmante Microsoft Corporation. La copia se hizo por
el portapapeles de Enhanced Session. No se usó la ISO preparada: permanece
sin promover tras una incidencia de permisos de su helper, sin que esa
incidencia autorice otras vías para eludir el rechazo.

El bootstrapper fue observado activo a los 170 y 362 segundos. La consulta
de metadatos del destino devolvió `ItemNotFoundException`; no había una
ventana esperando respuesta. Se solicitó apagado normal antes del umbral
operativo y el autor confirmó la VM parada y el adaptador temporal retirado.
No hay exit code capturado, tamaño descargado acreditado ni insumos aceptados.
No se ejecutó `verify` en aquel intento y entonces la causa quedó **UNKNOWN**.
La inspección privada offline posterior no se presenta como un nuevo ensayo
de red, contención o producto. Un apagado normal es control operativo y no
una garantía de corte instantáneo; no se fuerza el cierre de aplicaciones.

Los recibos de este target se conservan en el directorio fechado como
`l7-r4-msvc-hyperv-manual-start.json` y
`l7-r4-msvc-hyperv-acquisition-stop.json`. Las fuentes PREP V2 siguen válidas
en su alcance. Ese intento no acreditó entradas para el adaptador ni los
binarios definitivos; su resultado permanece conservado.

### Adquisición posterior y transferencia: estado inicial sin admisión

La lectura estática de los dos logs copiados por el autor identificó fallos de
resolución de nombres y el token `0x80072ee7`, sin acreditar el exit code del
intento anterior. El recibo `l7-r4-msvc-hyperv-log-classification.json` conserva
hashes y categorías; los logs originales permanecen privados. Este diagnóstico
no acredita un bloqueo de seguridad ni autoriza eludir controles.

El autor autorizó después pruebas prudentes en la misma VM y su control por
Computer Use, retiró expresamente el límite global de tiempo y permitió la
descarga de datos en el host con transferencia al invitado si fuese necesaria.
Se mantienen watchdogs y timeouts por operación, el presupuesto aproximado de
6 GiB del área de adquisición, la prohibición de instalar en el host y los límites
de gasto/peticiones cloud. Computer Use quedó cedido a otro agente; esta
coordinación no usa su interfaz mientras esté cedida.

La inspección mostró dos adaptadores temporales conectados a `Default Switch`,
ambos con VLAN 2 activada. El autor desactivó la identificación VLAN sólo en el
segundo y conservó el primero. IPv4 y DHCP estaban habilitados; una única
renovación ordinaria de la concesión proporcionó dirección NAT y gateway.
El navegador cargó HTTPS de Microsoft normalmente. No se cambiaron DNS, proxy,
certificados, firewall, ACL ni políticas. La separación de integridad Windows
del Manager se respetó: el autor realizó sus acciones. La observación queda en
`l7-r4-hyperv-network-readiness.json`; retirar la red temporal sigue pendiente.

Tras repetir la verificación del mismo bootstrapper fijo, el autor ejecutó en
el invitado una única adquisición de `Microsoft.VisualStudio.Component.VC.Tools.x86.x64`
con `--layout`, `--lang en-US`, `--quiet` y `--wait`. El destino fue
`C:\PyxMSVC-R4\layout`; la propuesta posterior de tres componentes no se ejecutó.
Informó **LAYOUT_EXIT=0**, 294 segundos medidos en el mismo invitado, y después
**VERIFY_EXIT=0**, con cero procesos conocidos del proveedor. La consulta sin
`-Force` contó 180 archivos y 855.527.012 bytes. La hora del invitado difiere
de la del host; no se deduce duración cruzando ambos relojes. El recibo
`l7-r4-hyperv-vendor-success-copy-pending.json` conserva ese estado histórico.

El autor transfirió un ZIP y su extracción al host. La comparación offline
del contenido completo salió 0 en `l7_r4_hyperv_layout_transfer_verify_205945.log`,
5,266 segundos: **180 archivos y 855.527.012 bytes idénticos**. El ZIP tiene
831.528.277 bytes y SHA-256
`58cf40ed31ff16bf4300745287d16bb57bccd283e85884312ad2b9bb00e31db6`.
El inventario `l7-r4-hyperv-layout-transfer-inventory.json` tiene SHA-256
`50c52917cde97a0c9d4d096e2ed883d6536978809c4eb5f513f02d4c25bf793d`.
Son pruebas de transferencia; no de confianza del fabricante.

**El catálogo continúa rechazado.** `Catalog.json` recibido tiene 17.959.942
bytes y SHA-256 `d1d8109899558618035724949673f69f8c1b5704f542a2e76f31d87e425d5710`;
el descriptor fijo exige 30.447.538 bytes y
`da49c304df0fff4e75c20849171840a06840e845ce814104d709dfb5cd461668`.
`ChannelManifest.json` conserva los mismos bytes del canal fijo. No existe
evidencia de un descriptor distinto específico de BuildTools que resuelva
la discrepancia. Las salidas 0 del fabricante y la igualdad de la copia no
sustituyen esa comprobación ni permiten fijar el hash observado como aprobado.

La revisión independiente identificó una ruta documentada de atestación de
cada paquete OPC: firma y cobertura completa de partes mediante WindowsBase,
timestamp RFC3161 ligado a `SignatureValue`, y políticas explícitas de identidad,
cadena, tiempo y revocación del editor y TSA. En aquel punto todavía no había
un positivo criptográfico ni admisión de inputs 14.44. La revisión inicial
`l7-r4-opc-rfc3161-independent-design-review.md`, SHA-256
`f2e4153ba2126be864513c697a67cebc8d4e8396523a7879e233abae73c4042a`,
acreditaba la viabilidad del método. Los resultados posteriores se distinguen
a continuación; el catálogo discordante sigue rechazado.

### Autenticación OPC completa y admisión de los bytes de build

El verificador propio `tools/agent/verify_msvc_opc.cs`, con su wrapper Python,
comprobó los **26 contenedores VSIX**, sus **1.819 partes Contents** y los
**26 manifest.json firmados**. Sólo se compiló y ejecutó ese verificador
propio con .NET del OS; no se ejecutaron herramientas del proveedor. El lote
final salió **0 en 37,813 s**, sin timeout, en
`l7_r4_opc_26_package_policy_v3_223134.log`. La lectura independiente posterior
cotejó los 26 recibos, sus hashes y cada parte por URI OPC exacta, tamaño y
SHA-256 contra el plan. Se conserva `%20` en ambos lados de la comparación.

Los intentos anteriores permanecen identificados y no se convierten en PASS:

- La primera observación Headers usó `TIMESTAMP_TIME` (`0x200`): API TRUE
  coexistió con error de vigencia de la hoja. La política exigió también
  `dwError == 0` y rechazó ese resultado. Se corrigió el método conforme al
  contrato histórico documentado de .NET, sin ignorar errores de tiempo.
- El primer lote se detuvo en Dependencies por exigir además vigencia actual
  de su CA antigua. Era una restricción conservadora propia del helper, no
  una exigencia del autor ni del contrato general de firma histórica. Su
  BASE `0x800b0101` se conserva como observación. La corrección metodológica
  se registró y revisó antes de la siguiente ejecución.
- El segundo lote calificó 17 paquetes y se detuvo por `PathTooLongException`
  antes de verificar Base.Resources. Fue una limitación de ruta del harness,
  no una firma inválida. El tercer lote usa una copia fresca `input.vsix`,
  con CreateNew y tamaño/hash idénticos al original antes y después de leerla.
  No emplea prefijos especiales de ruta ni cambios de permisos.

El criterio efectivo exige la ruta **completa** válida a la fecha autenticada
del sello, BASE y EKU pertinentes; la misma raíz Microsoft externa confiable
a fecha actual; y revocación **actual de cada certificado no raíz**, ligada
al emisor DER consecutivo de esa ruta. La raíz es Microsoft Root CA2010,
identificada externamente en la publicación PKI Microsoft, no por el catálogo
rechazado. Se verifican identidad de editor/TSA, EKU exclusiva y crítica del
TSA, firma OPC, cobertura, relaciones y RFC3161 ligado a SignatureValue.
El OID de política TSA se registra como dato autenticado, sin inventar una
semántica de servicio ni coincidencia con una solicitud original ausente.
No se afirma comprobación separada de todos los algoritmos CMS. La base es
[VerificationTime](https://learn.microsoft.com/en-us/dotnet/api/system.security.cryptography.x509certificates.x509chainpolicy.verificationtime)
y [CertVerifyRevocation](https://learn.microsoft.com/en-us/windows/win32/api/wincrypt/nf-wincrypt-certverifyrevocation).
No hay ignore flags, instalación de certificados, cambio de trust store,
repin del catálogo, exclusión antimalware ni reproductores de vulnerabilidad.

| Evidencia fijada | SHA-256 |
| --- | --- |
| Plan de alcance observado | `4645461c7516dabf73faa5f5d9337978ebcf00b594f7ee1f2de467ac7a14c772` |
| Fuente C# ejecutada y congelada | `c8f247347e463337bc541020c22bc0bf36c7757a1b3e64e22b87fd6aafd7da64` |
| Wrapper ejecutado y congelado | `90152c6eb72cd135c69182bb3e7d29ea0498e52edbd962aa3710e68340a4a476` |
| `dist/r4opc3/BATCH.json` | `2e5273c90317d75a25f13e58f32ee1127dca54d3fcb31631d8c28ee1e91b39d9` |
| Revisión independiente POST | `5fbd2881a67baee48f1831332b5cbd19d23cec27af4376f50b021fab6e633f62` |
| `packaging/msvc_build_inputs.json` | `bd33b5f728bb794487b7986f5ee30abb606efbedf481715a6add5b090dda931e` |
| Revisión del manifiesto de inputs | `4d4e9b6f9e474a409484500905a654e61399daceec127a9bbcd518d4b1b601f3` |

El manifiesto fue derivado de esos recibos, las fuentes exactas congeladas y
una nueva lectura de los VSIX y miembros reales: salida 0, 6,282 s,
`l7_r4_msvc_input_manifest_proposal_223934.log`. Después de la revisión,
se promovieron sus bytes exactos y su pin en el provisionador común. Ese pin
**admite esa selección concreta de inputs**, sin depender de una etiqueta
VERIFIED en JSON. No concede derechos de redistribución ni acredita ejecución
de herramientas o artefactos nuevos. El selector físico es **14.44.35207**;
las versiones de servicing de sus contenedores son identidades distintas.

Los tres SDK NuGet fijados y Python fijado fueron rehasheados. Sus mapas
enumeran **6.939 archivos SDK** y **3.421 archivos Python**, separados de los
1.819 destinos VS; son inventarios de archivos, no builds ejecutados.

### Adaptadores aislados: validación focal y ejecución pendiente

La revisión de ambos builders detectó dos guardas incompletas y se corrigieron
antes de usarlos: lxml clona el Python base al caché de trabajo y conserva
`-I -B` explícitos en sus invocaciones; `-I` ignora variables como
`PYTHONDONTWRITEBYTECODE` y ésta sola no protegía la base. Los `.pyc` de trabajo
quedan en el clon. Ambos builders vuelven a validar el árbol completo mediante
el loader común antes de exportar; math lo hace también en export independiente
y comprueba su propia copia SDK antes/después del build.

La focal conjunta de los cinco módulos terminó con **153 passed, 1 warning**,
salida 0, QSettings intacto, log
`pytest_sandbox_tests_test_build_math_native.py_tests_test_build_lxml_native.py_tests_test_lxml_native_overlay._224916.log`.
El intento previo `_224824.log` conserva **1 failed, 152 passed**: el fixture
del inventario GN alcanzaba la guarda real de identidad SDK antes de su objeto
de prueba. Se separó ese acoplamiento del fixture sin debilitar la guarda.
Estas pruebas califican contratos de herramientas. La revisión final
`l7-r4-native-adapters-final-delta-review.md`, SHA-256
`d813c7fae60c91f989e4a0049e7b635d95847f5e2bf7254fe5f1cb487ca04034`,
cerró ambos hallazgos estáticamente y autorizó provisión de datos y calificación
ordinaria acotada. No atribuyó a esa lectura ejecución, ABI ni build exitosos.

Chromium CopyDlls conserva sus entradas OS declaradas de System32/SysWOW64
como dependencias de build con identidad y versión propias, separadas de las
bibliotecas estáticas MSVC 14.44. Una versión de origen OS, incluida una cadena
14.50, no identifica el futuro CRT estático ni garantiza mantenimiento del
output. Esas copias no se exportan como assets del overlay.

La provisión posterior **de datos** terminó con salida 0 en 184,734 s,
`l7_r4_msvc_qualified_provision_225204.log`, con tres assessments del watchdog
y sin timeout. Creó `dist/r4toolchain`: 12.179 archivos de inputs cotejados
(VS 1.819, SDK 6.939, Python 3.421), más su lock; 12.180 archivos y
2.128.611.288 bytes contando éste. El selector y los roles requeridos pasaron
sus comprobaciones de datos. `TOOLCHAIN-LOCK.json`, 2.101.351 bytes, tiene SHA-256
`53ea7b060326fcf371fed6c60d7795a57e2935792024748d93aef22f634d51ed`.
No se ejecutó por ese paso ningún exe del proveedor, venv ni compilador.

R4 permanece **EN EJECUCIÓN**: la calificación ordinaria real de las herramientas,
el rebuild V8/ICU V2, el par lxml, su fixture relink y RC9 siguen pendientes.
El export CRT 14.40 anterior
es intermedio. El acumulado facturable sigue en **0 peticiones / 0 USD**;
Computer Use continúa cedido y la retirada de NIC temporales sigue pendiente.

### Primeras ejecuciones del layout aislado: fallos conservados

Los intentos posteriores no son evidencia de compilación ni de ABI. El build
lxml V2 terminó con salida 2 en 290,625 s, log
`l7_r4_lxml_build_v2_230736.log`: pip recibió una ruta relativa de ruedas
desde el directorio de trabajo del caché. La corrección resuelve esa ruta
contra el repositorio antes de construir el argv; la focal posterior registra
56 passed, 1 warning, salida 0. Los 3.421 archivos del Python original se
conservaron; los cambios de bytecode pertenecían exclusivamente a su clon.

El intento lxml V3, log `l7_r4_lxml_build_v3_232243.log`, terminó con salida 2
en 183,734 s. Venv, ensurepip, ruedas e identidad del Python pasaron, pero
MSBuild terminó con MSB4019 antes de compilar: sus props auténticos importan
`Microsoft.VCRedistVersion.v143.default.props`, ausente del conjunto inicial.
El paquete retenido `Microsoft.VisualCpp.Servicing.Redist,version=14.44.35211`
contiene los cuatro metadatos necesarios, con selector Redist 14.44.35112,
distinto del selector del compilador. Su atestación incremental terminó con
salida 0 en `l7_r4_opc_redist_27_233419.log`; el recibo tiene SHA-256
`50daeaaaca4a2eb42c72bde3896457afca4b88dede0580ad44e0c34d2aa96dff`.
Son 25 comprobaciones satisfechas bajo el mismo contrato temporal y de
revocación del conjunto inicial. La revisión del paquete tiene SHA-256
`2a5938974df758bdac014b8e10d7e7f62dfff501e47cc19e392a1b828b93593a`.
La revisión del manifiesto sucesor tiene SHA-256
`0a935390e50e2764d535db747be6dac2b8b01c794169edbb49299392fd4cf642`.
Tras ellas se promovieron conjuntamente selección, manifiesto y pin en
`babc39796e595ef1a09fbe9d0b17af98b3240c80`: 27 paquetes, 1.823 Contents,
389.788 bytes, SHA-256
`e0be884f48642b54743973013c753d1c4ccb01dc9948864e354f8521d1eac053`.
Los 26 registros anteriores, SDK, Python y política se conservan exactamente;
el catálogo discrepante continúa rechazado. La focal posterior registra
49 passed, 1 warning, salida 0, QSettings intacto, log
`pytest_sandbox_tests_test_provision_msvc_layout.py_235227.log`.

La provisión ampliada salió 0 en 173,219 s,
`l7_r4_msvc_qualified_provision_v2_235337.log`, con dos assessments del watchdog.
El árbol nuevo `dist/r4toolchain-v2` contiene 12.183 inputs y 2.126.510.873
bytes, más un lock de 2.102.098 bytes, SHA-256
`3cc1be2dcf35aebdd7a7a96bd2668b2263abf2c8905ca25e3ff06fb770148ffd`.
La provisión de datos no ejecuta herramientas del proveedor. El lock anterior
se conserva como histórico y no representa el árbol ampliado. Los cachés
fallidos se conservan. La preparación lxml V4 registra 7.972 archivos,
salida 0 en 51,313 s, `l7_r4_lxml_source_prepare_v4_234438.log`, sin compilación;
su PREPARATION tiene SHA-256
`7e70f68baa4f69e03753835bd459c0959c3c5ca78c40b0de4f03bdf5c69ff85a`.

El intento lxml V4 posterior terminó con salida 2 en 190,985 s, sin timeout,
`l7_r4_lxml_build_v4_235928.log`. Sus pasos Python pasaron y CL llegó a
ejecutarse, pero faltaba `clui.dll` (C1510); FileTracker señaló además una
ruta común vacía. El guard posterior completo terminó 0 en 200 s,
`l7_r4_lxml_v4_preservation_001652.log`, ya bajo `2026-11-17`: los 12.183
inputs y los 3.421 archivos del Python original se conservaron; el clon sólo
tenía 161 bytecodes permitidos y el export seguía ausente. Recibo SHA-256
`d18e054f3929c8685cd2452bf36dc6340ac0dfb8522788becaad4be6c2a3b754`.

Los dos paquetes de recursos en-US se autenticaron una vez cada uno, con 25
controles satisfechos, y se revisaron antes de proponer su admisión. Las
revisiones de recursos y del delta concreto tienen SHA-256
`69f873b8c1ad29ea6cdef0d384e4dc85c91b6e21fc9d208134ed81ade625ce6a` y
`2385eeeebec9153546248955c230e95c9a1578f010bde8cf9dbbd8835587671a`.
El registro actual, promovido con el ajuste ENV en
`9ff44d933fdcbbfab52dfbb380bdde48ba98809e`, tiene **29 paquetes / 1.839
Contents**, 395.480 bytes, SHA-256
`03d9940b9a9093477a29200c15841bfd0b210e0b5652d4204003912341715b42`.
Conserva exactamente los 27 registros anteriores, SDK, Python y política.
La focal posterior del provisionador pasó con salida 0 y QSettings intacto
en `pytest_sandbox_tests_test_provision_msvc_layout.py_002952.log`.

La provisión nueva terminó 0 en 166,969 s,
`l7_r4_msvc_qualified_provision_v3_003215.log`: `dist/r4toolchain-v3` contiene
12.199 inputs / 2.128.347.057 bytes más el lock de 2.105.044 bytes, SHA-256
`2ea3298ea76f903855e0e1f4424ddf20f9e44c002673b20235f5ac3a73082168`.
Los árboles anteriores permanecen históricos. El ajuste de cuatro variables
del entorno conserva FileTracker y produjo **61 passed, 1 warning, salida 0**,
`pytest_sandbox_all_testpaths_002155.log`: es una focal LXML, no la suite
completa. El sondeo inocuo y la fuente oficial de FileTracker muestran el
uso de prefijos de comparación; las variables propias no redirigen todas las
API Known Folder ni aíslan el token Windows.

Las fuentes normales V5 y fixture V3 se prepararon sin compilación y se
reconciliaron byte a byte con sus predecesoras: 7.972 archivos cada una,
salida 0, recibo SHA-256
`397e417368f92583987882424e5ca9730b3dfa7143983a6ef00c6fd48a572255`.
Sus PREPARATION son `dbd3338f…54364c` y `80dc67b0…3d9467`. Sólo la fixture
contiene el marcador inocuo de GNU libiconv. Los intentos de compilación
definitivos conservan sus propios logs y criterios pendientes.

La preparación matemática V2 obtuvo y verificó los datos SDK y el checkout
depot fijado, pero terminó con salida 1 en
`l7_r4_math_v2_prepare_231722.log`. El wrapper anidado upstream intentaba
invocar PowerShell, ausente del PATH acotado. Su lectura posterior mostró una
operación sobre `Zone.Identifier` antes de esa llamada; en la copia de trabajo
se observó un flujo vacío de 2 bytes, sin snapshot previo que permita afirmar
su estado anterior. PowerShell no llegó a ejecutarse. Esa ruta quedó detenida:
no se añade PowerShell al PATH, no se repite el wrapper ni se altera el flujo
para restaurar o eliminar metadatos. La entrada CLI nativa CIPD posterior
conserva manifests y hooks; su revisión previa tiene SHA-256
`6065325b48e856ac369113bccf1728511a7f6c7deb2242df5a1d48337d3a7c0c`.
La focal registra 29 passed, 1 warning, salida 0 y QSettings intacto,
`pytest_sandbox_tests_test_build_math_native.py_235304.log`.
`7c620e26b53dcbfaec5b05a52eae0584d04b2c38` conserva el adaptador y sus pruebas;
el GO de revisión permite preparación/bootstrap/sync ordinarios y no acredita
su ejecución ni un build exitoso. El incidente y sus logs se conservan; no se presenta como un
rechazo de una política Windows ni como preparación completada.

La preparación V8 V3 posterior sí salió 0 en 367,703 s,
`l7_r4_math_v3_prepare_000144.log`, con seis assessments y desmontaje del
alias de trabajo satisfactorio. Completó SDK, depot, bootstrap nativo,
sincronización y frontend; no ejecutó GN/Ninja ni produjo el overlay final.
Para usar el lock ampliado de 29 paquetes se elige una caché V4 nueva:
conserva V3 y evita modificar a mano la configuración o sus junctions.

Los arneses canónicos y los snapshots operativos nuevos tampoco fuerzan
ExecutionPolicy. Se retiraron dos argumentos Bypass de los scripts canónicos,
con 13 passed, 1 warning, salida 0 y QSettings intacto en
`pytest_sandbox_tests_test_d2_installer_contract.py_235445.log`.
Las copias `l7-r4-functional-v2` y `l7-r4-provider-preflight-v2` conservan los
snapshots anteriores y separan fuentes/inputs públicos de resultados y estado.
Su preparación no ejecutó invitados, instaladores ni peticiones facturables;
la política efectiva de Windows debe respetarse también durante la ejecución.

### Regresión del clon y reparación del entorno

La ejecución canónica completa de la revisión `5989647fabe16df6f59f5f4bdaec5071f94a1c03`
terminó con **156 failed, 6.626 passed, 4 skipped, 37 deselected,
28 warnings**, salida 1, 1.807,73 s pytest / 1.935,703 s total. Log:
`pytest_sandbox_all_testpaths_123823.log`. Los seis assessments de vigilancia
registraron avance y QSettings permaneció intacto. No fue un timeout ni un PASS.

El clon había restaurado código y metadatos HTTPX 0.28.0 de Conda junto a los
metadatos pip 0.28.1. El entorno original efectivo usa 0.28.1. La comparación
completa de metadatos y las importaciones de las otras distribuciones duplicadas
identificaron esa única discrepancia. Las guardas de serialización/ruta
cualificada rechazaban correctamente la combinación no acreditada.

La reparación del clon restauró exclusivamente HTTPX 0.28.1 desde la rueda
ya fijada `d909fcccc110f8c7faf814ca82a9a4d816bc5a6dbfea25d6591d6985b8ba59ad`,
sin resolver dependencias y cotejando todos los archivos del paquete con el
original. `l7_r4_clone_httpx_restore_131105.log` salió 0 y acredita el entorno
compartido intacto. Los **156 nodos fallidos exactos** se repitieron mediante
el wrapper canónico: **156 passed, 1 warning**, salida 0, 32,93 s, log
`pytest_sandbox_all_testpaths_131235.log`; QSettings intacto. Esto confirma la
causa ambiental y no sustituye la regresión completa del runtime definitivo.

La calificación del candidato final, el dossier final, la regresión completa
y la revisión independiente siguen **PENDIENTES** en este registro de trabajo.
La [lista manual](l7_r1_manual_smoke.md) se actualizará con sus identidades
antes de solicitar la aceptación del autor. No se considera ejecutada por él.

### Correspondencia lxml y corrección pendiente

La revisión primaria ha identificado la rueda lxml 6.1.3 de RC8 por SHA-256
`3e9a00d1c2c30936f7add097c41afc5da6556c580909104aafd382cac92a855c`.
La cadena conservada enlaza el artifact exacto con el job de construcción y
las cuatro bibliotecas estáticas: libxml2, libxslt/libexslt, GNU libiconv y
zlib. La base libxml2 es `bb84678855e3407fc88180295c992f9c984e28e0`.
No se confunde GNU libiconv 1.17.1, LGPL-2.1-or-later, con win-iconv MIT.

Esa base precede las correcciones CVE-2026-86137, 86138, 86140, 86142,
86143 y 86144. La corrección 86141 resuelve una regresión introducida por
86137 y debe incluirse con ella. La ruta propia FMI usa XSD empaquetados;
esa restricción no elimina las API XMLSchema, DTD, XInclude y serialización
disponibles en el Python instalado. Para 86144 se identificó estáticamente
la omisión de flags del parser en el cargador de texto XInclude. No se
ejecutaron payloads de vulnerabilidad ni peticiones de prueba.

La acción técnica es conservar el frontend 6.1.3 y su clausura estática,
fijar una revisión corregida coherente de libxml2 y reconstruir. El relink
de GNU libiconv y las pruebas normales de XML/FMI siguen **PENDIENTES**;
recuperar fuentes no acredita por sí solo su reemplazabilidad práctica.
El suplemento de correspondencia tiene 48 materiales / 28.059.239 bytes,
índice `dist/l7-r4-lxml-correspondence/R4-lxml-material-index.json`, SHA-256
`00f7bc870f44a08b3347ba8c6ccf51ba7d30a26f31f53cf0a6d5ae5bcf35e2a2`.
Sus recetas, archivos y registros quedan separados de los índices congelados
anteriores. No son todavía el dossier del candidato final.

El builder incorpora una guarda de overlay para las dos extensiones. Verifica
el lock y manifiesto fijados, la rueda original y todos sus archivos instalados
salvo RECORD antes de escribir. Conserva los cinco helpers y el frontend de
base; sustituye archivos mediante `os.replace`, actualiza RECORD y registra
la procedencia propia. Cada sustitución es atómica; un fallo invalida staging,
sin afirmar una transacción conjunta de las dos extensiones. La guarda sólo
actúa al construir: no restringe un reemplazo compatible del receptor.

La focal canónica salió 0 con **23 passed, 1 warning**, 0,89 s pytest, log
`pytest_sandbox_tests_test_lxml_native_overlay.py_tests_test_l7_portable_resources.py_tests_test_release_candid_144528.log`.
Incluye integridad de base, par incompleto, hashes de extensiones/avisos,
hardlinks y RECORD, junto con recursos y extracción del candidato.
QSettings permaneció intacto. No acredita todavía las extensiones finales,
relink GNU libiconv ni la ejecución del producto.

La guarda se amplió después para exigir `qualification_fixture=false`
explícito: la variante inocua de relink no puede entrar en un candidato aunque
se le suministre un lock coincidente. La repetición afectada obtuvo **24 passed,
1 warning**, salida 0, 0,64 s pytest, log
`pytest_sandbox_tests_test_lxml_native_overlay.py_tests_test_l7_portable_resources.py_tests_test_release_candid_150346.log`;
QSettings intacto. Se conserva el recibo anterior de 23 casos.

La referencia de ABI se obtuvo del Python embebido RC8 con `-I -B` desde otro
directorio. `l7_r4_lxml_rc8_baseline_capi_145536.log` salió 0: 45 firmas C API
de etree, cero de objectify, 172 archivos de paquete cotejados, imports de cinco
helpers y XML válido. La revisión del helper añadió guardas explícitas del
fixture y casos ordinarios SAX/HTML; `l7_r4_lxml_baseline_helper_r2_150505.log`
también salió 0, con el script identificado por SHA-256 en su recibo. Estas
referencias se conservan separadas. No se alteraron los bytes de RC8 ni se
presentan como calificación del par nativo nuevo.

El preparador de fuentes y receta pasó con **7.972 archivos**, salida 0,
`l7_r4_lxml_source_prepare_canonical_view_151142.log`. La copia separada con
el parche inocuo pasó también, salida 0,
`l7_r4_lxml_fixture_source_prepare_151330.log`. No se ejecutaron compiladores
ni bibliotecas fuente. La focal del preparador obtuvo **21 passed, 1 warning**,
salida 0, `pytest_sandbox_tests_test_build_lxml_native.py_151206.log`, con
QSettings intacto. `l7_r4_lxml_build_blocked_receipt_151328.log` registra
salida 2 esperada: el build se detiene sin ejecutar herramientas nativas ante
la ausencia de un adaptador/inputs acreditados, incluso con un JSON que se
autodeclare verificado.

Se conservan dos preparaciones fallidas previas. Una confundía la vista textual
del conector con los bytes RAW del parche productor; la otra encontró finales
CRLF en tres proyectos Visual Studio frente al contexto LF del parche. Se
corrigió el preparador, registrando la derivación exacta en la copia de trabajo;
no se ignoraron contextos ni se cambiaron las fuentes científicas. La revisión
independiente `l7-r4-lxml-native-preparation-review.md` no encontró críticos
ni mayores pendientes en este incremento. Su visto bueno cubre **PREPARE**,
sin afirmar build, export, ABI del par nuevo ni relink ejecutados.

La focal conjunta del incremento obtuvo **45 passed, 1 warning**, salida 0,
0,90 s pytest / 2,266 s total:
`pytest_sandbox_tests_test_build_lxml_native.py_tests_test_lxml_native_overlay.py_tests_test_l7_portable_resour_152209.log`.
QSettings intacto. El check de ciclo documental salió 0 en
`l7_r4_prepared_documentation_check_152207.log`. La revisión primaria
adicional de libxslt/zlib ha identificado correcciones ausentes de sus
fuentes base; se está fijando la propuesta mínima antes de construir.
Los resultados anteriores califican el preparador y sus guardas, no esos
binarios ni un candidato sucesor. No se ejecutaron triggers de vulnerabilidad.

### Preparación de correcciones y cabecera lxml V2

La unidad de fuentes posterior se identifica en
[materiales nativos V2](l7_r4_native_materials.md#preparación-corregida-v2-de-libxsltzlib).
Incorpora cinco correcciones libxslt y el fix acotado de escritura zlib,
con pre/postimágenes verificadas y cabecera dependiente exacta. La cabecera
se entrega junto al par PYD; los cinco helpers y el resto del frontend
permanecen conservados. No se afirma ABI para clientes C que usen structs
internos RVT modificados.

La focal conjunta salió 0 con **59 passed, 1 warning**, 1,45 s pytest /
6,500 s total y QSettings intacto. Log:
`pytest_sandbox_tests_test_build_lxml_native.py_tests_test_lxml_native_overlay.py_tests_test_l7_portable_resour_192658.log`.
Comando en `om_env`, desde el worktree L7:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_build_lxml_native.py tests/test_lxml_native_overlay.py tests/test_l7_portable_resources.py tests/test_release_candidate.py --timeout 300 --maxfail 0
```

La preparación normal y la fixture V2 terminaron con 7.972 archivos y salida
0, logs `l7_r4_lxml_source_prepare_v2_184920.log` y
`l7_r4_lxml_fixture_source_prepare_v2_185120.log`. La guarda de build conserva
salida 2 esperada, `l7_r4_lxml_build_v2_blocked_receipt_185115.log`: no ejecuta
herramientas nativas sin inputs y adaptador acreditados. Las revisiones
independientes de PREP V2 y del overlay no encontraron críticos/mayores en
ese alcance. No equivalen a compilación, relink ni producto calificados.

El positivo ordinario añadió XSLT local con una variable result-tree y una
escritura gzip satisfactoria con XML válido en una carpeta temporal fuera
del producto. Los baselines de ambos órdenes XSLT salieron 0 en
`l7_r4_lxml_xslt_baseline_etree_191058.log` y
`l7_r4_lxml_xslt_baseline_objectify_191056.log`; el positivo ampliado gzip
salió 0 en `l7_r4_lxml_gzip_baseline_etree_193906.log`. Se ejecutaron con
`-I -B`, intérprete embebido RC8 y CWD externo, comparando sus archivos y C API
con la referencia original. No se indujeron fallos I/O ni vulnerabilidades.
Estos recibos validan el procedimiento sobre **RC8 original**; la unidad
reconstruida necesita recibos nuevos y una fixture separada de relink.

### Reutilización conservadora de la contención R2

La comparación estática con las fuentes de RC6 y RC8 salió 0 en
`l7_r4_containment_source_reuse_144720.log`. El lanzador Windows, staging
del runtime, validación SVG, transporte/rendering y bundle MathJax son
idénticos. `assistant_math.py` sólo cambia el pin V8 de 14.4.258.23 a
15.7.112.43. El recibo `l7-r4-containment-source-reuse.json` conserva los
hashes por archivo, SHA-256
`9280dda3c17739f29283cca7a55024e68cb41230f7e85bdceefc04e9be8f146c`.

Se conserva así la evidencia R2 de token sin capacidades, Job Object,
filesystem, procesos y red con su alcance original. No se repitieron probes.
El motor y sus dependencias sí cambian: la aceptación funcional positiva,
cancelación, fallback y comprobación de esos archivos desde el candidato
final siguen pendientes. Esa comparación de fuentes no se presenta como
una nueva prueba OS ni como un resultado instalado del binario sucesor.

### Comprobación de integridad de prompts durante la continuación

El comando canónico siguiente salió 0; `prompt_projection: PASS`, 1,266 s,
sin regenerar ni modificar los recursos:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label l7_r4_prompt_integrity_continuation --review-after 60 --hard-timeout 180 python tools/agent/manage_prompt_projection.py --check
```

El recibo es `l7_r4_prompt_integrity_continuation_213924.log`, en el directorio
fechado. Acredita la integridad de la proyección fuente actual; no su carga
instalada en RC9, todavía pendiente del artefacto y su intérprete embebido.

### Continuación verificada del 17-11-2026

Este registro es intermedio: **RC9 no está construido ni calificado**. Se
conservan los fallos y evidencias anteriores. Los recibos siguientes están en
`notes/agent-runs/2026-11-17/`, salvo indicación distinta.

El incremento lxml de `45db86caa1930f98b36614b0fa63f416d620c7f7`
fija `UCRTContentRoot` y `TargetUniversalCRTVersion` al SDK propio y deja
vacíos `DotNetSdk_IncludePath`, `DotNetSdk_LibraryPath_x64`, `NETFXKitsDir`
y `NETFXSDKDir`. Conserva tracking, /MD y las fuentes del productor; no
sobrescribe IncludePath/LibraryPath completos ni cambia controles Windows.
La focal canónica de `test_build_lxml_native.py` y
`test_lxml_native_overlay.py` obtuvo **62 passed, 1 warning, salida 0**,
1,16 s pytest / 3,765 s total, QSettings intacto:
`pytest_sandbox_all_testpaths_010312.log`. La revisión independiente del
delta tiene SHA-256
`7fcbe9f85022c5110f9ccb4a45e6e6eeccee237f076ebddc9a9b439cd15ae78b`.

La corrección responde al fallo **V5**, salida 2, 250,063 s,
`l7_r4_lxml_build_v5_003816.log`: C1083 para `stddef.h`, aunque el archivo
existía en el SDK calificado. La evaluación MSBuild sin targets confirmó
que UCRT se resolvía desde el registro del host. Las evaluaciones posteriores
acreditan **8/8 rutas de inclusión y 5/5 de bibliotecas** dentro de VS/SDK
propios. Se conserva el guard compuesto fallido por la ruta nominal HTML Help
Workshop; el target fijo es una biblioteca estática de tres fuentes C sin
tarea de ayuda. No se afirma aislamiento universal de PATH ni del token.
El recibo de disposición es `l7-r4-lxml-msbuild-property-disposition.json`,
SHA-256 `2a914fa16e18e165987c585abd62946558c009aff581dca433cbf668e5a52b5d`.

El build **V6** compiló libiconv y zlib, ambos con salida 0; el log
`lxml_native_libiconv_011922.log` identifica CL y LIB en el toolchain
14.44.35207 propio y conserva nueve warnings del productor. El paso siguiente
devolvió **salida 1** al iniciar CScript: «Loading your settings failed.
(Access is denied.)», sin salida del configurador. El builder terminó con
**salida 2**, 234,750 s, `l7_r4_lxml_build_v6_011532.log`; detalle en
`lxml_native_configure-libxml2_011927.log`. No se exportó un runtime.
La guarda posterior salió 0 en `l7_r4_lxml_v6_preservation_012535.log`:
12.199 archivos del toolchain y 3.421 del Python original intactos; el clon
sólo presenta 161 cambios de bytecode permitidos. Recibo SHA-256
`6a0909016328c67d9f129998de1b335dfb4b4640579c590e91c3a3e2e82b3827`.

La lectura acotada de `Enabled` en Settings de WSH encontró HKCU inaccesible
en el contexto restringido. La misma lectura gestionada pudo abrir las claves;
el valor estaba ausente en HKCU/HKLM, vistas 32/64. No hubo cambios de valores
o permisos; esto no acredita ausencia de todos los controles Windows. El
recibo gestionado tiene SHA-256
`d550d954a7108c9ac3436f0fdf66ee7ed3a51d66a803b7aaf1a1e7723e40a4da`,
log `l7_r4_wsh_managed_settings_readonly_012657.log`, salida 0. La revisión
automática rechazó después `cscript.exe //?` gestionado **antes de ejecutarlo**,
por la prohibición de reintentar con privilegios o rutas alternativas después
de un bloqueo. No se repitió ni se usó otro intérprete. La decisión específica
del autor sobre los dos configuradores fijados en contexto gestionado o un
target VM normal, conservando sus controles, permanece **PENDIENTE**;
`l7-r4-wsh-execution-decision.md` registra la propuesta, no una autorización.

La preparación **V7 normal**, sin compilación, salió 0 en
`l7_r4_lxml_source_prepare_v7_014057.log`: 7.972 archivos, PREPARATION
SHA-256 `57d02a858436520304964fda927c8e2a78e99c0e831316d5a2bcdfe8d2f1cdf9`.
La fixture V4 sigue separada y sin construir, PREPARATION SHA-256
`3871a03cb8cbbc24f89af8601f06fd556ab8a63592d7b6b546325a27acbd3f84`.
La inspección estática de los dos configuradores y sus argumentos sólo
identifica FSO y diez salidas dentro de la caché; no llamadas directas a
registro, red u otros programas. No elimina la inicialización Windows del
propio host. Recibo `l7-r4-lxml-v7-static-configurator-scope.json`, SHA-256
`1e18a2bf926c657889426a68621a6d58161e6b11f2bfdf3d86f60096f171fa95`.

En Math V4, Ninja completó **2.448/2.448 pasos, salida 0**, en
`math_native_016_ninja_005135.log`. La exportación se detuvo por procedencia
PDB no resuelta de miembros MSVC bajo el alias `o:\vs-adapter`; los tres
miembros mostrados son ejemplos del diagnóstico, no el total. El wrapper
conserva **salida 1**, `l7_r4_math_v4_build_004910.log`, 3.795,609 s.
La reconciliación posterior identificó 79 módulos de tres archivos MSVC ya
declarados; 73 tienen contribuciones finales positivas. La corrección estrecha
del prefijo VC/Tools se registró en `834782f9598d9568794c79d1cc1a5820d68d0743`,
con 37 pruebas focales y salida 0. El export de metadatos separado terminó
**0**, 65,094 s, `l7_r4_math_v4_metadata_export_020207.log`, preservando
los bytes compilados. Su cotejo salió 0 en
`l7_r4_math_v4_export_correspondence_020621.log`: 153 archivos registrados,
incluidos 151 materiales de avisos; recibo SHA-256
`7c7ef5801b52ed3fe441c6d602d804d8740fed02ab7aa8260f180ebe5677f44f`.
Las identidades completas quedan en la
[correspondencia V4](l7_r4_native_materials.md#build-v4-con-insumos-msvc-1444).

La revisión independiente del PDB/PE y consumidores cerró CVE-2026-85091
como **N/A_BINARY_MECHANISM_ABSENT**, sólo para DLL `c8b6cd87…` y su PDB:
el mecanismo gzip no está retenido ni exportado. La fuente zlib sigue sin
el fix; no se generaliza esa disposición. Acta SHA-256
`f08644048e38ffd4cdd2e7bf66796f2ceb6e475ac163ce857402469bbd9605d7`.
No hubo triggers ni ejecución de DLL para esa revisión.

La propuesta del lock se registra para calificación y el overlay se aplicó
únicamente al clon desechable, salida 0,
`l7_r4_clone_native_v4_integration_020913.log`; recibo SHA-256
`30ce4d7a60c1eb1b9bfde218e70031dca9ce146ad78d25b1b799cf1c76dbb8c9`.
El renderer del entorno compartido y los módulos Python del frontend del
clon quedaron intactos. Integración y export no sustituyen las pruebas del
renderer ni la aceptación del producto final.

La focal posterior en `dist/r4env` terminó **0**, con **176 passed,
1 deselected, 1 warning**, 222,48 s pytest / 227,047 s total,
QSettings intacto. Logs `l7_r4_clone_math_v4_focused_021030.log` y
`pytest_sandbox_tests_test_build_math_native.py_tests_test_l7_portable_resources.py_tests_test_release_candidat_021030.log`.
Ejecutó el wrapper canónico con build math, recursos, release, renderizado
científico y matrices; el único caso OS deseleccionado conserva la evidencia
R2 y no se repitió. El warning es deprecación del plugin dash. Fuente
`834782f…` con el lock revisado SHA-256
`1e6ad9145196ff2d127242d7ef990a9df0984852cbe6a7fee0701d2a7bba0628`
todavía pendiente de su commit durante esa ejecución; no se presenta como
árbol limpio ni regresión completa del candidato. Comando:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label l7_r4_clone_math_v4_focused --review-after 60 --hard-timeout 2100 --expected-max-duration 600 dist/r4env/python.exe notes/agent-runs/2026-11-16/l7-r4-clone-regression.py focused
```

El suplemento **operacional SOURCE v4-r2** contiene 81 materiales,
6.741.588 bytes; índice SHA-256
`9543c67bbb67a485c989130273a574b60f96bd6f813b17f707e0b5b90e788943`.
Su restauración de 75 archivos salió 0 en
`l7_r4_operational_evidence_v4_r2_restore_005218.log`. No es el dossier
final, un paquete de compiladores ni una autorización de redistribución.
En ese punto seguían pendientes lxml y su relink, regresión completa final,
D1/D2 RC9, pruebas instaladas, dossier y aceptación del autor. La aceptación
instalada Math V4 también seguía pendiente.

### Calificación de componente lxml tras la decisión del autor

El autor eligió los dos configuradores gestionados. El recibo
`l7-r4-wsh-author-decision-approved.md` conserva su decisión concreta y el
alcance; no se reintentó la ayuda rechazada ni se cambiaron controles Windows.
El build V7 terminó **0**, 209,563 s,
`l7_r4_lxml_build_v7_083856.log`, con once pasos satisfactorios. La fixture
separada terminó **0**, `l7_r4_lxml_relink_fixture_v4_build_084406.log`.
Las identidades, fuente/inputs y licencias están en la
[correspondencia ejecutada](l7_r4_native_materials.md#lxml-v7-construcción-y-relink-de-componentes-ejecutados).

El par normal pasó ambos órdenes de carga y comparación C API con el wheel
original. La sustitución del receptor se reprodujo con `wheel unpack/pack`,
staging y reemplazo completo de los dos directorios en copias desechables.
El marcador se llamó realmente en ambos PYD desde Python embebido; también
pasaron funciones XML/XSLT/gzip y FMI real en ambos órdenes. Esto califica
componentes en el host de desarrollo, no RC9 ni host limpio. Se conservan
el fallo inicial del driver por capitalización del entorno y el fallo de
ruta larga de Assimulo; las correcciones se limitaron al driver y a una copia
nueva corta. No cambian los parámetros científicos ni los binarios por ello.

La focal canónica de lxml, recursos, release, compliance/licencias, prompts y
Help terminó **217 passed, 1 warning, salida 0**, QSettings intacto,
`pytest_sandbox_tests_test_build_lxml_native.py_tests_test_lxml_native_overlay.py_tests_test_l7_portable_resour_092903.log`.
No se suma a la focal Math de 176 por solapamiento. Las revisiones independientes
de export y función no encontraron nuevos críticos/mayores; sus límites
excluyen PASS instalado o jurídico. Regresión completa, D1/D2 RC9, proveedores
embebidos reales y dossier final siguen pendientes.

### RC9 construido y regresión completa final

La regresión completa de la fuente limpia
`6df098059d2f2d2fdc2871e97f0d18db7f1b30d5`, en el clon autorizado
`dist/r4env`, terminó **salida 0: 6.953 passed, 4 skipped, 37 deselected,
28 warnings**. Pytest: 1.675,12 s; runner interior: 1.802,828 s; exterior:
1.803,344 s. No hubo timeout y QSettings quedó intacto. Logs del 17 de
noviembre: `l7_r4_final_full_sandbox_094646.log` y
`pytest_sandbox_all_testpaths_094647.log`. Comando exterior:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label l7_r4_final_full_sandbox --review-after 60 --hard-timeout 7560 --expected-max-duration 3600 dist/r4env/python.exe notes/agent-runs/2026-11-16/l7-r4-clone-regression.py full
```

El driver invoca el wrapper canónico `run_tests.py --scope sandbox`, con
timeout 7.200 s y cero límite de fallos. Las 36 deselecciones lentas propias
del scope se conservan. El caso OS adicional
`test_native_worker_memory_limit_and_input_egress` reutiliza R2 por la
metodología conservadora; no se cuenta como ejecutado en R4. Las omisiones
son el módulo real LOCAL sin endpoints explícitos, dos comprobaciones del
checkout opcional CybSim y un caso de dock con prerrequisitos de plataforma Qt
nativa y espacio de pantalla. El log no imprime cuál de sus dos condiciones
de skip se tomó; no se atribuye específicamente a geometría. No se convierten
en PASS ni sustituyen la aceptación instalada.

El constructor canónico terminó **salida 0**, 553,203 s, con fuente limpia
`6df0980`, lock de ruedas RC8, Math V4, lxml V7 y origen científico del clon
autorizado. Log `l7_r4_rc9_build_102246.log`, del 17 de noviembre. RC8 no se
modificó. No hubo resolución de dependencias en el instalador. Los hashes
fijan una construcción; no prueban igualdad de dos builds independientes.

| Artefacto RC9 | Bytes | SHA-256 |
| --- | ---: | --- |
| `PyxCybSim-1.2.0-l7-rc9-portable-win64.zip` | 203.595.986 | `82d98a686d821bc5b3b4a90f0e93fdb04d236d81c5a45059836e2304e8343140` |
| `PyxCybSim-1.2.0-l7-rc9-installer-win64.exe` | 143.536.046 | `c28faa236287603e46d46f86940ed378e441c98f4ccf2ee71a20751106369a83` |
| Fixture 1.1.99, sólo calificación | 143.536.035 | `39b34e2d0a519cdd6fbc3c3e512316fa31665d621eb09cf375d4c07ac4042764` |

Los recibos están en `dist/candidates/PyxCybSim-1.2.0-l7-rc9/`.
La entrada D2 extraída del ZIP coincide en los **17.963 archivos** D1,
también después del smoke embebido. Ese smoke tiene **PASS**, plataforma
Windows nativa y cero operaciones inesperadas. El auditor registra **70
distribuciones, 656 archivos nativos, 449 avisos/licencias y cero incidencias
de inventario**. Ni el smoke del host ni la equivalencia de entrada equivalen
a instalación en host limpio.

La calificación funcional posterior en Windows Sandbox terminó como se
registra abajo. Su primer
intento salió 1 antes de abrir el invitado: el `PSModulePath` heredado de
PowerShell 7 ocultaba `Get-FileHash` de Windows PowerShell 5.1. Se fijaron
únicamente las rutas estándar en el entorno del hijo, sin cambiar políticas,
registro ni archivos Windows. El diagnóstico corregido salió 0; se conserva
un KeyError inicial del helper, corregido antes de ejecutar un hijo. Logs
`l7_r4_rc9_functional_103241.log`,
`l7_r4_winps_environment_diagnosis_103335.log`,
`l7_r4_winps_native_modules_103433.log` y
`l7_r4_winps_native_modules_r2_103513.log`.
La sesión posterior terminó con salida 124 tras 1.800 s sin ejecutar el
script: el invitado tenía política efectiva Restricted. Se conservan el
log `l7_r4_rc9_functional_native_modules_103533.log` y la carpeta inicial.
No se contaron casos aprobados en ese intento.

### Aceptación instalada definitiva: 27 funcionales y 14 de transición

El autor autorizó configurar normalmente el invitado desechable y fijó
personalmente LocalMachine a RemoteSigned. Todas las otras scopes quedaron
Undefined. `normal-policy.json` conserva el estado. El harness posterior
usa PowerShell normal `-NoProfile -File`, sin Bypass, override Process,
elevación adicional ni cambios de política del host/GPO. Las sesiones nuevas
verifican identidad WDAG y precondiciones antes de provisionar esa política
normal autorizada; la revisión independiente del bootstrap fue favorable.
El producto no necesita esa política: es un prerrequisito del harness.

| Evidencia instalada RC9 | Resultado / salida | Log del 17-11-2026 |
| --- | --- | --- |
| Función D1/D2, Windows Sandbox sin red y sin GPU | **27/27, 0**, 253,094 s | `l7_r4_rc9_functional_author_provisioned_110808.log` |
| Transición RC8→RC9 y SDK opcional offline | **14/14, 0**, 120,172 s | `l7_r4_rc9_transition_sdk_r3_112837.log` |
| FMI en ambos órdenes con Python D1 | **PASS, 0**, 15,531 s | `l7_r4_rc9_fmi_both_orders_112124.log` |

El primer conjunto está en
`notes/agent-runs/2026-11-17/l7-r4-rc9-functional-author-provisioned/`;
el segundo, en `l7-r4-rc9-transition-sdk/` de la misma fecha. Cada directorio
conserva comandos, reports, `exit-codes.json` y recibos de identidad. Los
procesos de producto usan el intérprete entregado y sus módulos, sin checkout,
Conda ni Python de desarrollo. Se comprueban Workbench, Assistant, perfiles,
personas, contexto/previews, fake-provider, consentimiento/rechazo, cancelación,
C3/RAG/PDF, Help y Python/IPython. La GUI nativa pasó Light/Dark, dock/layout
y escalas 100/125; no se atribuye a un smoke manual del autor.

El D2 instalado coincide en **17.963 archivos** con D1. Sólo `unins000.dat`
y `unins000.exe` son extras propios del instalador admitidos por el verificador.
Start Menu, CWD alternativo, arranque offline y cierre pasan. La migración
histórica user schema 2→3 se reconstruyó de la implementación versionada
`710bcd580cb93794e0705d5001d97353383e60ff`; project schema 2, backup y perfiles
se conservan. El informe `d2-ordinary-historical-schema2-migration.json`
no se sustituye por el fixture 1.1.99 del mismo payload.

La transición usa RC8 exacto: rechaza de forma segura la actualización directa
con layout incompatible; después desinstala RC8 conservando estado/proyecto e
instala RC9 limpio. Cinco inventarios de estado tienen los mismos hashes.
El fixture 1.1.99 califica separadamente una actualización compatible RC9.
Desinstalación, eliminación de archivos propios y conservación de datos
sintéticos de usuario/proyecto pasan; ninguna instalación normal del autor
se usó como fixture. No se promete rollback automático.

Dos arranques previos del driver de transición salieron 1 por un cliente
Sandbox aún activo: el autor encontró su diálogo de cierre y lo cerró
normalmente. Se conservan `_112214.log`, `_112405.log` y los diagnósticos
`l7_r4_native_host_sandbox_diagnosis_112507.log` /
`l7_r4_native_host_sandbox_liveness_112618.log`. No se relajó la guarda ni se
terminó ese cliente a la fuerza.

Comandos de los dos conjuntos definitivos:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label l7_r4_rc9_functional_author_provisioned --review-after 60 --hard-timeout 1950 --expected-max-duration 900 python notes/agent-runs/2026-11-17/l7-r4-run-author-provisioned-sandbox.py
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label l7_r4_rc9_transition_sdk_r3 --review-after 60 --hard-timeout 2100 --expected-max-duration 900 python notes/agent-runs/2026-11-17/l7-r4-run-native-host.py transition -Candidate dist/candidates/PyxCybSim-1.2.0-l7-rc9 -Output notes/agent-runs/2026-11-17/l7-r4-rc9-transition-sdk -Mode transition-sdk -TimeoutSeconds 1800
```

### Matriz de seguridad y reutilización final

La siguiente disposición se limita a los avisos investigados y al inventario
exacto RC9. Los registros primarios, fuentes/fixes, hashes, flags y límites
están en [materiales nativos](l7_r4_native_materials.md) y en los materiales
del dossier. No implica ausencia de vulnerabilidades futuras ni aceptación
de riesgo material por el agente.

| Componente / aviso investigado | Disposición del candidato y evidencia |
| --- | --- |
| CPython 3.12.16: CVE-2026-115557 / 114583 | **FIXED AND VERIFIED** en base corregida, identidad embebida y suite completa; se conserva la cadena fuente de CPython. |
| Expat 2.10.0: CVE-2026-113351 / 115506 / 117610 / 118370 | **FIXED AND VERIFIED**: fuentes corregidas, módulos CPython y clausura FMI/PyFMI identificados; FMI ordinario real. |
| Qt 6.11.3, Network CVE-2026-116337 y QDom CVE-2026-15037 | **NOT APPLICABLE — EVIDENCED** para RC9: se retiran módulos y clausura dependiente, ausentes del ZIP y del cierre PE. No se justifica por falta de llamada intencional. |
| QtSvg/Qt retenido | Ruedas oficiales fijadas; 36 PE seleccionados sin dependencias Qt ausentes; avisos previos 6210/8168/105923/95620 ya corregidos en la base. Corpus y GUI nativa final pasan. El alcance de cada aviso no se amplía a todas las API Qt. |
| Mesa/LLVM opcional | **NOT APPLICABLE — EVIDENCED**: DLL retirada por decisión del autor; Qt raster y producto sin GPU aprobados. No se inventan sus parches históricos. |
| minizip/FMI | **FIXED AND VERIFIED**: backport lector Zip64 de `4c94e39f`/`31881fd2`, 15 extensiones PyFMI y DLL FMI cotejados; FMU conocida, ambos motores y órdenes. Sin cambio científico. |
| MiniRacer/V8 15.7.112.43 | **FIXED AND VERIFIED** para las 36 pistas CVE revisadas: revisión fijada `30710815…`, 43 commits/84 blobs, build Math V4 y corpus final. No se reutiliza la procedencia incompleta del DLL RC8. |
| ICU 78.2 / Rust ICU4X | Selección efectiva `c670d124…` con fixes CharString/NumberFormat/usearchFCD; 45 paquetes Rust identificados. GHSA-7fx9-626j-vqph corregido en zerovec .11.8/derive .11.6; GHSA-3jjw-63vg-v3hh fuera del grafo, por evidencia estática. |
| zlib CVE-2026-85091 dentro de Math | **NOT APPLICABLE — EVIDENCED** únicamente para el DLL V4: mecanismo vulnerable ausente del enlace/consumidores comprobados con PE/PDB. Fuente sin parche; no se declara zlib globalmente corregido. |
| lxml/libxml2: CVE-2026-86137, CVE-2026-86138, CVE-2026-86140, CVE-2026-86142, CVE-2026-86143, CVE-2026-86144 y regresión CVE-2026-86141 | **FIXED AND VERIFIED** en revisión `c8797dc3…`, par V7 reconstruido, funciones ordinarias y FMI ambos órdenes. La cadena nominal 2.11.9 no describe por sí sola sus backports. |
| libxslt: CVE-2025-10911 y CVE-2026-9947/11196/87636/125350 | **FIXED AND VERIFIED** mediante unidad fuente/parche explícitos y cabecera exacta entregada; pruebas XSLT normales. |
| zlib 1.3.2 de lxml, CVE-2026-85091 | **FIXED AND VERIFIED**, fix `df84af25…` incorporado. Cinco bugs funcionales gzread de upstream 1.4 siguen documentados; la revisión no identificó en ellos un fix adicional de seguridad aplicable. No se promete semántica completa de entradas gzip truncadas. |
| PDFium 8149 / ICU a0ea9343… | **CORRESPONDENCIA TÉCNICA ACEPTADA**: rueda/DLL ligados al job oficial, checkout derivado del historial, V8/XFA/Skia/partition allocator OFF, fuentes DEPS y avisos. El SHA de checkout no está atestado criptográficamente y el listado C/C++ no prueba todos los headers/ASM/RSP. Revisión independiente acepta esos límites; PDF/RAG instalados pasan. |
| pypdf 7.1.0 / MathJax 4.1.3 / STIX Two | Se conservan versiones y recursos identificados, avisos y fuentes; flujo PDF y corpus offline aprobados. Un pin no se presenta como garantía de seguridad. |
| OpenSSL 3.5.9 | Los avisos examinados de QUIC/AES-GCM-SIV/CMS no afectan a las rutas TLS soportadas calificadas; no se certifica cada API nativa general. Servicing permanece sujeto al procedimiento mantenido. |
| Microsoft CRT/UCRT | 35 copias discretas cotejadas por hash/origen RC8; Math V4 usa CRT estático 14.44 autenticado, separado de esos DLL. Soporte/procedencia técnica completados; derecho de redistribución pendiente de interpretación. |

Las primitivas AppContainer/Job Object conservan la identidad de fuente R2;
recibo de reuso `9280dda3c17739f29283cca7a55024e68cb41230f7e85bdceefc04e9be8f146c`.
Se reutilizan sus negativas de filesystem/procesos/red/WFP; **no** se repiten
experimentos ni se infiere aislamiento de una Sandbox sin red. La nueva DLL
se calificó con positivos ordinarios, cancelación, fallback literal, corpus,
transporte Qt y cierre. La contención fail-closed no se sustituye por un Job
Object aislado ni por una ruta unrestricted.

Qt reutiliza su reemplazo RC6 en dos copias distintas y las 584 identidades
retenidas, más nuevos positivos RC9. Recibo `l7-r4-rc9-qt-reuse-v2.json`, SHA
`e66377876af2fc9227d72d30d8c913d19e53efd071ec3ea3aa391beec599ccd2`,
salida 0, `l7_r4_rc9_qt_reuse_v2_122420.log`. No se afirma un reemplazo RC9
recién ejecutado ni restauración bidireccional de una instalación RC6.
App/core, backend LOCAL y SDK HTTP mantienen bytes; los 599 miembros de
`python312.zip` son idénticos aunque cambie metadata ZIP, y 41 módulos GUI
de servicios coinciden. Los recibos `l7-r4-rc9-artifact-reconciliation.json`
y `l7-r4-rc9-stdlib-correspondence.json` delimitan el reuso. No se repitieron
llamadas pagadas ni tests destructivos ya válidos por conveniencia.

### Proveedores reales desde D1 y D2

Los SDK opcionales no forman parte del payload base: su ausencia y error
explícito pasan, y se instalan sólo cinco ruedas fijadas en productos
desechables. Los reports verifican versión/origen 2.44.0 y HTTPX 0.28.1,
perfil, referencia de credencial, revisión exacta, consentimiento y rutas.

| Ruta seleccionada | Estado / evidencia real |
| --- | --- |
| LOCAL generación | **SUPPORTED AND QUALIFIED**, reuso RC8 Phi4/Ollama por igualdad del backend, runtime, modelo y contrato; no se atribuye una llamada nueva RC9. |
| LOCAL embeddings | **SUPPORTED AND QUALIFIED**, Nomic/Ollama reales en D1 y en D2 loopback del invitado; sin cloud fallback. |
| CLOUD generación | **SUPPORTED AND QUALIFIED**, Responses `gpt-6-luna`, D1 y D2 embebidos, HTTP 200. |
| CLOUD embeddings | **SUPPORTED AND QUALIFIED**, `text-embedding-3-small`, D1 y D2 embebidos, HTTP 200. |
| HYBRID end-to-end | **SUPPORTED AND QUALIFIED**, embedding local separado de generación cloud, pregunta/RAG/procedencia reales D1 y D2. |

D1: `dist/r4p9/evidence/d1-rc9-final.json`, salida 0, 34,313 s,
`l7_r4_rc9_d1_provider_real_104634.log`; cinco POST remotos. Antes pasaron
preflight y SDK offline (12 transportes sintéticos, cero red real).
D2: `notes/agent-runs/2026-11-16/l7-r4-provider-final/Exchange/Sessions/rc9-final-guest-local/d2-provider.json`,
salida 0, 117,172 s, `l7_r4_rc9_d2_guest_local_real_121523.log`; tres POST.
El intento anterior D2 salió 1 con **cero POST**: el producto rechazó
correctamente HTTP fuera de loopback. Log `l7_r4_rc9_d2_provider_real_113421.log`.
No se debilitó TLS, configuró proxy de evasión ni repitió esa ruta.

La decisión posterior del autor permitió Ollama 0.40.7 CPU/Nomic existentes
dentro del invitado: 38 archivos / 344.356.158 bytes verificados, sin descargas,
modelos adicionales ni claves del host. Endpoint `127.0.0.1:19431`, cloud OFF.
El runtime de ensayo no se incorpora a D1/D2 ni SOURCE. Su salida 1 refleja
terminación controlada del supervisor **después** del provider exit 0, no un
fallo espontáneo. La credencial remota existente estuvo temporalmente en
actor/supervisor y su hijo de prueba, no en Ollama; no se guarda en el dossier.
La clave CNG del envelope de comunicación sí fue efímera. Los informes
`guest-local-runtime.json` y `guest-exit.json` conservan el alcance exacto.

Ledger único `notes/agent-runs/2026-11-16/l7-r4-provider-final/Exchange/campaign-ledger.json`:
**8/12 POST remotos, todos HTTP 200; máximo reservado 0,03906785 USD; estimación por
uso 0,00058531 USD**, sin factura disponible. Techo de campaña 0,25 USD sin
reiniciar saldos. Tarifas oficiales estándar comprobadas el 17-11-2026:
[generación](https://developers.openai.com/api/docs/models/gpt-6-luna),
[embedding](https://developers.openai.com/api/docs/models/text-embedding-3-small).
Sólo datos sintéticos ORION y prompts instalados revisados; ningún proyecto,
PDF privado, secreto o dataset real transmitido. No se necesitan más llamadas.

### Dossier final, fuentes y revisión de redistribución

Entrega local en `dist/l7-r4-rc9-redistribution-evidence/`:

| Archivo | Bytes | SHA-256 |
| --- | ---: | --- |
| `PyxCybSim-1.2.0-l7-rc9-source-compliance-v2.zip` | 1.706.026.556 | `f949c88653b15f7ebbffe92dc168ce50a73e2730f9f723761cfadca56f93c51f` |
| `PyxCybSim-1.2.0-l7-rc9-source-compliance-v2-repro-check.zip` | 1.706.026.556 | `f949c88653b15f7ebbffe92dc168ce50a73e2730f9f723761cfadca56f93c51f` |

**2.174 materiales, 2.177 miembros ZIP**, sin paths duplicados; cada material
rehasheado contra su índice. Incluye LICENSE propia, notices efectivos D1,
cuatro copias exactas de los textos LGPL GNU, fuentes, modificaciones, recetas,
relink ejecutado, MSVC y correspondencia de las 35 DLL. El informe de alcance
registra cuatro contenedores binarios históricos excluidos y el wheel original
lxml retenido **sólo como input binario del relink**, nunca como runtime
corregido. El dossier contiene logs con paths históricos; no se promete que
todo su contenido sea fuente ni anonimizado. No incluye SDK/compiladores,
runtime/modelos Ollama ni credenciales.

El builder canónico se ejecutó dos veces con salida 0, 16,281 s y 8,032 s;
logs `l7_r4_rc9_source_v2_build_1_123535.log` y
`l7_r4_rc9_source_v2_build_2_123631.log`. Comando para cada nombre nuevo:

```powershell
conda run --no-capture-output -n om_env python tools/agent/build_release_compliance.py --candidate-dir dist/candidates/PyxCybSim-1.2.0-l7-rc9 --materials dist/l7-r4-rc9-source-preparation-v2/materials --recipe dist/l7-r4-rc9-source-preparation-v2/materials-recipe.json --out <nombre-ZIP-nuevo>
```

Preparación v2: salida 0/14,766 s, `l7_r4_rc9_source_v2_prepare_123423.log`.
Verificación: salida 0/3,515 s, `l7_r4_rc9_source_v2_verify_r2_123919.log`,
comando monitorizado `python notes/agent-runs/2026-11-17/l7-r4-rc9-source-v2-verify.py`.
Se conservan SOURCE v1 y su repetición exacta. El primer verificador v2 salió
1 por comparar el registro con el campo `scope` añadido por el ensamblador;
la corrección exige los campos originales **y** el scope previsto. No cambió
ningún ZIP ni se omitió un material. Otros errores de helpers de lectura
PowerShell se conservaron; no ejecutaron cambios ni verificaciones de producto.

**TECHNICAL LICENSING MATERIALS COMPLETE / LEGAL INTERPRETATION PENDING**.
Las seis [preguntas jurídicas exactas](l7_r4_native_materials.md#entrega-de-fuentes-mantenimiento-y-preguntas-jurídicas)
siguen reservadas a un revisor cualificado: título Microsoft del distribuidor,
copias Qt firmadas, DLL Microsoft renombrada Temurin/pandas, términos al
receptor, suficiencia del mecanismo LGPL y derechos CRT/UCRT estáticos propios.
La entrega propuesta es ZIP compañero bajo control del distribuidor, con
acceso equivalente/offline; no existe aún publicación ni servicio de descarga
autorizado. La preparación técnica no concede derechos de redistribución.

### Cierre, mantenimiento y aceptación del autor

Se aplica el [procedimiento de servicing](../operations/release_candidate_windows.md#mantenimiento-de-los-componentes-distribuidos):
revisión antes de cada release/alerta, mensual del stack y semanal mientras
haya una corrección abierta; ante corrupción de memoria o ejecución de código
alcanzable se frena publicación y se evalúa fix/rebuild. No existe monitor
automático validado ni promesa de ausencia futura de vulnerabilidades.

Prompts y Help aceptados se conservaron y cargaron en las UI D1/D2.
Fuente autoral `31af5560b987f74aba4cde91bc50bfbb36088577`, proyección `l5-1`,
11 familias, JSON/pin
`9233b45276903f6af8a4b3028a5772e1f741d27c1f1e1adf62fb8a9e99bc8139`.
No requieren `.github`, Git o directorio del desarrollador. README y recursos
entregados son los del build 6df0980. Los cambios posteriores de cierre sólo
afectan documentación externa y evidencia, por lo que no requieren RC10.
El procedimiento mantenido sigue `--report → diff revisado → --update
[--acknowledge SHA256] → --check → tests → commit`, seguido del orquestador
D1/D2 y sus gates; no se cambia contenido científico por empaquetado.

La VM de adquisición `PyxCybSim-D2-P1` quedó **Off y sin sus dos adaptadores
temporales**, según confirmación del autor del 17-11-2026. Recibo
`l7-r4-qualification-target-cleanup.json`, clase AUTHOR_REPORTED_NORMAL_UI_CLEANUP.
No se afirma observación automatizada de Hyper-V. Computer Use permanece
libre para el otro agente. No se modificó el Default Switch del host.

La revisión independiente final GPT-6 Astra, esfuerzo máximo disponible
`ultra`, terminó favorable: **cero críticos y cero mayores nuevos
demostrados**. Acta `notes/agent-runs/2026-11-17/l7-r4-rc9-final-independent-review.md`,
18.131 bytes, SHA-256
`a8e35af437aca70c7e314c3b837ce6d2ed845f79abff492bef3e290c684d8774`.
Leyó fuentes, diffs, ZIP, recibos y docs; no ejecutó el producto ni emite
certificación jurídica o aceptación del autor. Se corrigieron sus precisiones
de selección SOURCE, alcance del reemplazo Qt, credencial temporal y privacidad.

Comprobaciones canónicas finales, todas **salida 0**, bajo los logs del
17-11-2026 y con `run_monitored.py --review-after 60 --hard-timeout 180`:

| Comando interior | Log / resultado |
| --- | --- |
| `python tools/agent/manage_prompt_projection.py --check` | `l7_r4_final_prompt_check_124621.log`, PASS, 1,000 s |
| `python tools/agent/check_notes_lifecycle.py` | `l7_r4_final_notes_lifecycle_124619.log`, PASS, 1,016 s |
| `git ls-remote origin refs/heads/main` | `l7_r4_final_main_remote_124620.log`, 2,015 s, main `9186bb64c832d91c04bb79b18e7b70dc66c80660` |
| `git diff --check` | `l7_r4_final_diff_check_124619.log`, PASS |
| `python notes/agent-runs/2026-11-17/l7-r4-final-doc-check.py` | `l7_r4_final_doc_static_r2_125250.log`, siete docs externas, dieciséis nombres exactos y diecisiete enlaces nuevos válidos |

El primer checker documental salió 1 por descartar indebidamente la primera
fila del ledger; el parser se corrigió y se conservó el intento, sin cambiar
criterios. Una lectura Windows PowerShell final registra **GUARD_COUNT=0**,
salida 0/0,500 s, `l7_r4_final_guest_liveness_124905.log`: ningún cliente
Sandbox residual observado. Los reportes finales y commits se conservan en
la misma carpeta operacional; no se añaden binarios ni paths locales a la
autoridad de construcción. Las notas se retienen como evidencia; los hechos
duraderos se promueven a estos documentos. No hay trabajo de libro.

El
[ledger L7 completo](l7_windows_release_qualification.md#ledger-exacto-de-la-sección-11-para-r4)
mantiene separados los PASS técnicos, la interpretación jurídica, la
aceptación manual y publicación. El
[checklist manual RC9](l7_r1_manual_smoke.md) continúa **PENDIENTE**: operar la
VM o asistir al harness no constituye aceptación manual del producto.
No se concede `LLM CODE-READINESS — TECHNICAL PASS` colectivo mientras la
puerta normativa de interpretación jurídica siga pendiente; R4 permite
cerrar la ingeniería sin sustituir esa decisión.

Resultado: **L7-R4 — TECHNICAL QUALIFICATION COMPLETE / LEGAL REVIEW PENDING /
AUTHOR REVIEW PENDING**. Recomendación: revisar jurídicamente el dossier y
realizar el smoke manual RC9 antes de aceptar el candidato exacto; cualquier
publicación requiere una autorización posterior expresa. Se detiene R4.

**LLM CODE-READINESS — AUTHOR APPROVAL PENDING**.

**AGENTIC A1/A2/A3/A4 — NOT STARTED**.

**BOOK PHASE 10 — NOT STARTED**.

`RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED`.
Sin publicación, push, merge, tags o distribución pública autorizados.
