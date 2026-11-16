# L7-R4 · Calificación técnica final

## Alcance y decisiones

Campaña **EN EJECUCIÓN**, iniciada el 16-11-2026 desde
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
  propia OpenGL. Se comprobará el candidato sin GPU en el invitado. Los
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
| Aviso SuperLU_MT 4.0.1 | Licencia original del árbol incorporado por Assimulo | Nuevo aviso entregado; sin cambio de solver ni de su binario |
| Correspondencia y entrega de fuentes | Índices y dossier externo | Nueva revisión de cumplimiento; identidad y generación determinista verificadas por separado |
| Harness cloud y presupuesto | Herramientas de calificación y pruebas | Verificación instalada real y evidencia del coste; SDK opcional separado del payload base |

Los cambios entregados requieren **RC9**. No se modifica ni se renombra RC8.
La construcción final espera a que los insumos nativos estén fijados. No se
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

## Reconstrucción e integración del runtime matemático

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

La calificación del candidato final, el dossier final, la regresión completa
y la revisión independiente siguen **PENDIENTES** en este registro de trabajo.
La [lista manual](l7_r1_manual_smoke.md) se actualizará con sus identidades
antes de solicitar la aceptación del autor. No se considera ejecutada por él.

**LLM CODE-READINESS — AUTHOR APPROVAL PENDING**.

**AGENTIC A1/A2/A3/A4 — NOT STARTED**.

**BOOK PHASE 10 — NOT STARTED**.

`RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED`.
Sin publicación, push, merge, tags o distribución pública autorizados.
