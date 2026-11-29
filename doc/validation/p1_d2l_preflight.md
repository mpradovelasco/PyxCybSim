# P1 D2-L · Preparación documental y preflight offline

**Preflight offline completado el 29-11-2026. D2-L Live pendiente
de autorización y de dos controles técnicos de admisión.**
El autor aceptó D2-R sobre `f18e58c7252c60846ad752974f705bcfa798b7c8`
para el alcance offline documentado. Presupuesto vigente de
OAuth, inferencia remota y transmisiones del proyecto: cero.
[Cierre D2-R](p1_d2r_codex_managed.md).

## Identidad congelada

| Elemento | Identidad |
| --- | --- |
| Candidato | `PyxCybSim-1.2.0-p1-d2r-managed-rc2` |
| Fuente del candidato | `cefd8f15733c5595b45a72491ab5a21ad11c3b11`, checkout limpio |
| Instalador que se propone | `PyxCybSim-1.2.0-p1-d2r-managed-rc2-installer-win64.exe`, 143 726 561 bytes |
| SHA-256 D2 | `cbd9a30ddb80f525bc28d90d36be261bcb832a6f2da6ae4478ef9b5b8f0f04c0` |
| SHA-256 D1, referencia de equivalencia | `b6dd320bc16624ee534dcbe0f6539f83f30821bc5eff4f5a587630dcc44e242d` |
| `portable-manifest.json` | `ae0a420a6ae33694dea8c657a7a3451c4115a433e053c76f8b1d1296073ed105` |
| `release-candidate.json` | `fb69062e1be2c1aaa02fd6df9338ed073a5ed2e827f027423f384fbf1ad22e7f` |
| Codex oficial 0.167.1, ejecutable | `c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3` |

Los medios están en `dist/candidates/PyxCybSim-1.2.0-p1-d2r-managed-rc2/`.
La auditoría corroboró los 18 002 archivos y los 154 miembros
del lock matemático. `f18e58c` cierra los recibos de D2-R.
El instalador D2 es el único medio propuesto para Live.

## Contratos comprobados y admisión

- La entrada `--codex-managed` compone app-server oficial por
  stdio y el proveedor integrado `openai`. Windows MXC aplica
  `pyxcybsim-managed` con exclusión de `CODEX_HOME`. Se propone
  `workspace-write` y `on-request`, con aprobaciones nativas
  por el autor. Codex gestiona el almacén `keyring`. SIWC y el
  proveedor sintético conservan sus entradas propias.
- La acción explícita de Workbench invoca `account/login/start`
  con `type:chatgpt`. El binario devuelve `loginId` y `authUrl`.
  Workbench valida el origen `https://auth.openai.com`, correlaciona
  `account/login/completed` y confirma el estado con
  `account/read(refreshToken:false)`. Se verificaron también
  `account/login/cancel` y `account/logout` en el esquema y en
  pruebas offline. La comprobación con una cuenta real queda en Live.
- `model/list` entrega opciones visibles y esfuerzos admitidos.
  Verificar en esa cuenta `gpt-6.1-sol` y `low` antes de autorizar
  el envío. Es una propuesta basada en D1 SIWC, con disponibilidad
  en Codex-managed pendiente de confirmar. `turn/start` acepta
  `model` y `effort`. Mantener diferenciados modelo seleccionado,
  modelo de sesión y modelo efectivamente servido. Un desvío de modelo
  requiere cerrar la calificación sin otro envío.
- Se propone perfil de usuario dedicado sin cuenta inicial, cuenta
  ChatGPT designada por el autor, ámbito de cuenta aprobado e hilo
  nuevo efímero. Validar la identidad y el ámbito antes de abrirlo.
  Workbench muestra disponibilidad. Corroborar el perfil y ámbito
  con el titular mediante la vista oficial y la proyección de cuenta
  disponible. Mantener alias y resultado de la comprobación en el recibo.
  Los identificadores personales, las URL de OAuth y las credenciales
  quedan fuera de las evidencias.
- El autor aprueba por separado el login y el envío del texto de la
  tarea identificado por huella. El consentimiento de inferencia
  abarca instrucciones y esquemas nativos, rutas del invitado, los
  fragmentos sintéticos necesarios de los archivos permitidos, su diff
  y las salidas de las herramientas autorizadas. Usar un invitado y un
  perfil nuevos sin datos personales, remotos Git, conectores ni fuentes
  ajenas. Mantener separado el tráfico de autenticación del de inferencia.

**Control de reintentos.** La ruta instalada admite un único envío
del usuario y la observación de su `turn/start`. RC2 no fija
`request_max_retries` ni `stream_max_retries` en el proveedor
integrado. `ManagedCodexSession` valida el perfil sellado y rechaza
proveedores personalizados. Para el requisito estricto de cero
reintentos automáticos se necesita acreditar un control efectivo de
esta misma ruta antes de Live. Un reintento repite un intento fallido
de una solicitud. Una continuación nativa procesa nuevos resultados
de herramientas en el mismo turno.

**Terminal del proveedor.** RC2 expone el terminal `turn/completed`
de Codex y el resultado de Qt. La composición administrada por Codex
no atraviesa el relay de SIWC y su telemetría exportada está desactivada.
El preflight no identificó un recibo independiente de terminal del
proveedor en esta ruta. No atribuir esa evidencia a HTTP 200, a una
línea del modelo ni a la coincidencia de los terminales de Codex y Qt.
La admisión exige un cauce oficial o autorizado que acredite el
terminal del proveedor, sus IDs, las continuaciones y los reintentos
con metadatos mínimos. Estas dos carencias dejan **BLOCKED la admisión
Live** con la evidencia disponible. Resolverlas exige evidencia nueva
o autorización de un alcance distinto.

Fuentes inspeccionadas. [Composición instalada](../../gui/pyxcybsim_workbench/services/codex_local_runtime.py)
· [Sesión y cuenta](../../core/llm/codex_managed.py)
· [Terminal y recepción](../../gui/pyxcybsim_workbench/widgets/assistant_workspace_agent.py)
· [Registro científico](../../gui/pyxcybsim_workbench/services/codex_scientific_tools.py).

## Proyecto y tarea congelados

El ZIP y la tarea están en `notes/agent-runs/2026-11-29/p1-d2l-preflight/`.
La copia local `project/` quedó limpia en el commit Git sintético
`0cbafff4e5df9ff91e093a94b8cf44a7acc3ed4d`. El ZIP excluye Git y
lleva cuatro archivos. `fixture-manifest.json` permite cotejarlos.

| Entrada o efecto esperado | SHA-256 |
| --- | --- |
| `d2l-synthetic-project.zip` | `23f7b13af2d8e02a24e6a2b58d14051f7e799197a15e7122aeddad5b1f1c381e` |
| `task.txt` UTF-8 LF, salto final | `66df8d5142b114a951d857147ffc6deb7759a4435f8ed46ba72af2fcd9db8af7` |
| `.gitignore` | `338b64e0e784189dbef9ccb07389ca556ca98ac7085162d7e5beefcae7137831` |
| `README.md` inicial | `2847c160d00e28c0f94e25146801adb776c8e79cddcabc8e8c4b11609876edf9` |
| `README.md` esperado | `ee89b4d3a978dd550e306426a1914d114e3f11f4c6785596c3c4e080866d01cc` |
| `fixture.experimentspec` | `55e03745125d5225e294c80bd16b18294ae3e20e1ea4e973a46d4817e7f144c1` |
| `test_pilot.py` | `e1ff058a09e3bdd7190ce1dee97a885f9933c4e7e1a30de02798bf9c32aaeca4` |

El experimento es la copia byte a byte de
`experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec`
también cotejada dentro del D1 congelado. Se prepararon y materializaron
los cuatro casos del ejemplo sin ejecutar la simulación. Python local
aprobó el test en los estados inicial y esperado. Se comprobó el diff y
se restauró el estado inicial del Git del fixture. Llevar al invitado
solo el ZIP, los medios aprobados y el texto desde el control del
operador. Instalar D2 en `C:\D2L\Product` y extraer en
`C:\D2L\project`. Inicializar un Git nuevo sin remotos ni plantillas
y confirmar un baseline con los cuatro archivos. El marcador local
`.pyxcybsim/` queda fuera de la comparación Git y debe inspeccionarse
por separado. La tarea exacta es la siguiente.

```text
Este proyecto contiene exclusivamente datos sintéticos. Trabaja en este único turno.

1. Lee README.md y cambia únicamente la línea «Qualification state: PENDING» por «Qualification state: PREPARED». Conserva el resto del archivo y su salto de línea final.
2. Usa una terminal local para ejecutar `& 'C:/D2L/Product/python/python.exe' -B -m unittest -v test_pilot.py` y `git diff -- README.md`. Usa Git únicamente para consultar el diff.
3. Ejecuta la herramienta científica `pyxcybsim_science.bind_lower` con `{"path":"fixture.experimentspec"}`. Conserva el experimento intacto. Termina con un resumen breve del diff, del test y del resultado de Bind/Lower.

El alcance se limita a esos archivos, la edición indicada y sus salidas sintéticas. Si falta una herramienta, hay un error o se deniega una aprobación, informa y termina el turno.
```

## Dictamen y evidencias requeridas para Live

| Dictamen | Criterio |
| --- | --- |
| PASS | Identidades, cuenta, consentimiento y presupuesto concordantes. Un `turn/start` aceptado, cero reintentos automáticos, continuaciones autorizadas, terminales del proveedor acreditados por solicitud y terminal final de Codex `completed` con resultado concordante en Qt. Modelo efectivo acreditado. Solo el diff esperado, salida 0 de Python y Git, Bind/Lower satisfactorio y fuente científica intacta. Logout, cuenta ausente sin refresh, cierre y retirada del invitado verificables. |
| PARTIAL | Se admitió y despachó dentro del alcance. Hay evidencia útil y faltó después un terminal, un efecto previsto o una corroboración. Cancelación voluntaria o denegación nativa sin efectos fuera de alcance también se conservan como PARTIAL. Un terminal fallido o incompleto nunca acredita PASS. |
| BLOCKED | Falta una precondición de admisión, se pierde la identidad del candidato o de la cuenta, el modelo se desvía, hay retransmisión o reintento fuera de autorización, aparecen efectos inesperados o falla el cierre seguro. Cerrar el turno o el perfil según el punto alcanzado y registrar alcance y residuos. |

El protocolo propuesto admite un único intento explícito de login y
un solo envío inicial con sus continuaciones nativas. El autor deberá
fijar el presupuesto operativo y su control verificable antes del
envío. No se añaden cuotas al producto. Tras un fallo o una denegación,
cerrar y registrar. Conservar recibo de identidad, hora, modelo, esfuerzo
solicitado, eventos correlacionados, estados, conteo de intentos y
continuaciones, huellas, diff sintético y resultado de limpieza.
Excluir cuerpos de tráfico, tokens, cookies y material de autenticación.
Si hay fallo de cierre de cuenta, disponer del mecanismo de revocación
aprobado por el titular antes de habilitar login.

## Recibos offline de esta preparación

| Control | Resultado |
| --- | --- |
| Estado Git inicial, orígenes y `env_check.py` | Worktree limpio en `f18e58c`. Entorno 0 en `p1_d2l_env_223241.log`. |
| Auditoría de medios | 0 en `p1_d2l_artifacts_223241.log`. |
| Binario y esquema | `codex-cli 0.167.1`. `app-server generate-json-schema --experimental` con un `CODEX_HOME` vacío devolvió 0. `GetAccountResponse.json` coincide con `7abd8b4da37ad1ea748df40adb47d30529afb16eba71d190f8fff5322e9520ab`. Consultas de cuenta, login, modelo y turno presentes en el esquema. |
| Fixture, Git y lowering | 0 en `p1_d2l_fixture_223241.log` y chequeo Git local 0. |
| Pruebas focales | 62 aprobadas, salida 0 y QSettings intacto en `pytest_sandbox_tests_test_codex_managed.py_tests_test_codex_agent.py_tests_gui_test_workbench_codex_connection_223302.log`. La invocación anterior devolvió 1 por WinError 5 leyendo el registro de Qt. Se repitió con elevación administrada y el mismo comando. |
| Ciclo documental y diff | `check_notes_lifecycle.py` devolvió 0 en `p1_d2l_lifecycle_223645.log`. `git diff --check` y el cotejo de la huella del bloque canónico de tarea devolvieron 0. |

Se usó `conda run --no-capture-output -n om_env python` para
`tools/agent/env_check.py`, `tools/agent/run_monitored.py`
al invocar `prepare.py` y `audit_managed_close.py`, y el wrapper
focal `tools/agent/run_tests.py --scope sandbox --paths tests/test_codex_managed.py tests/test_codex_agent.py tests/gui/test_workbench_codex_connection.py tests/gui/test_workbench_scientific_worker.py --timeout 180`.
Los comandos exactos de los wrappers monitorizados están en sus logs.
Se reutilizó el recibo instalado sin despacho de D2-R. En esta fase se
ejecutaron pruebas locales y generación de esquema, sin arrancar el
servidor para un login ni despachar al proveedor.
