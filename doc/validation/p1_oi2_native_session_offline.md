# P1 O-I2 · Sesión, cuenta y selección nativas

**DONE · AUTHOR APPROVED — 29-11-2026.** El autor aceptó el PASS
offline del cierre local `bb6fd18` para el alcance de este informe.
La aceptación comprende creación y reapertura nativas, persistencia,
comprobación de ámbitos, consultas de estado sin inferencia y
preservación de O-I1.

## Entrada y autoridad

El autor aceptó el [alcance offline de O-I1](p1_oi1_general_codex_offline.md)
sobre `2400f88` y autorizó exclusivamente O-I2 el 29-11-2026.
Se registró la decisión en `a16fd0a`. El worktree
`codex/authenticated-product-integration` estaba limpio al entrar y
`main` y `origin/main` apuntaban a `d44ac3d`. Se comprobó la
ascendencia de `2400f88`, `574c482`, `be712a5`, `8914391` y
`77a73fa`. Los módulos de cliente, conexión y diálogo resolvieron
desde el worktree en `om_env`.

## Contratos

- El cliente usa `account/read` con `refreshToken:false` y comprueba
  la configuración sintética antes de consultar cuenta o continuar.
  Proyecta tipo de cuenta y necesidad de autenticación. La ausencia de
  cuenta permite el proveedor sintético cuando el runtime acredita que
  éste no requiere una. Si se exige una cuenta o aparece una cuya
  identidad no puede comprobarse, rechaza la apertura, reapertura y
  despacho. No usa correo, alias ni tipo de cuenta como identidad.
- El catálogo de Codex mantiene selección explícita de modelo y
  esfuerzo. La consulta usa los cursores oficiales y conserva el
  plazo técnico de RPC. El modelo configurado y los modelos
  anunciados en el catálogo se distinguen. Los esfuerzos se toman
  de las opciones de cada modelo. Un valor explícito que deja de
  estar disponible se rechaza. El cuadro de estado distingue
  disponibilidad, proveedor, autenticación y configuración del hilo.
- `thread/start` crea, `thread/read` consulta sólo metadatos y
  `thread/resume` reabre por identificador con `excludeTurns:true`.
  Se comprueban la raíz, proveedor, estado del hilo y autoridad
  efectiva. Una consulta de estado no abre un turno ni envía
  historial al proveedor. Codex conserva su historial y añade el
  nuevo turno mediante su protocolo, sin reconstrucción cliente.
  El cierre por fallo conserva la referencia. El usuario puede
  iniciar otro hilo con la sesión normal sin reutilizar el anterior.
- La retención es optativa y reutiliza el enlace de Workbench a la
  conversación. El ámbito incluye identidad de raíz, runtime
  verificado, proveedor sintético y puerto configurado, ausencia
  de cuenta, sandbox y política de aprobación. El puerto efímero
  del relay no identifica al proveedor configurado. La retención
  añade un `CODEX_HOME` nativo separado bajo el estado de usuario,
  con configuración verificada y credenciales de Codex en modo
  efímero. En una sesión sin retención sigue usándose un home temporal.
  `codex_local_runtime.py` es la dependencia acotada de composición
  necesaria para recuperar el historial entre procesos.

La calificación usa el proveedor de prueba del launcher O-I1 y un
fixture de respuestas de cuenta para los estados incompatibles.
La autenticación nativa administrada por Codex y SIWC de PyxCybSim
siguen siendo vías separadas. Esta fase carece de operaciones de
login, refresh u OAuth autorizado. Conserva el comportamiento
de herramientas, aprobaciones y sandbox nativos de O-I1, así
como los contratos de A1, D1, D2-A, Assistant y ciencia.

## Validación

Los comandos se ejecutaron desde el worktree. Sus recibos están en
`notes/agent-runs/2026-11-29/`. Se usó
`conda run --no-capture-output -n om_env python`.

| Prueba | Resultado y recibo |
| --- | --- |
| `tools/agent/env_check.py` | 0, `p1_oi2_env_123727.log`. |
| Focal inicial de protocolo y Qt | 0, 55 PASS, `pytest_sandbox_tests_test_codex_agent.py_tests_gui_test_workbench_codex_connection.py_tests_gui_test_workbench_123729.log`. |
| Regresiones ampliadas de Codex, transporte, D1, calificación sintética instalada, Assistant y Scientific Worker | 0, 297 PASS, `pytest_sandbox_tests_test_codex_agent.py_tests_test_codex_jsonl_flow.py_tests_test_a1_codex_offline_transport._123904.log`. |
| Focal final de protocolo y Qt | 0, 58 PASS, `pytest_sandbox_tests_test_codex_agent.py_tests_gui_test_workbench_codex_connection.py_tests_gui_test_workbench_124109.log`. |
| Reapertura nativa con Codex 0.167.1 | 0, `pytest_sandbox_tests_gui_test_workbench_codex_native.py_123730.log` y `pytest_sandbox_tests_gui_test_workbench_codex_native.py_124109.log`. Un caso seleccionado en cada ensayo. |
| Suite nativa, `PYXCYBSIM_OI1_LONG=1` | 0, 6 PASS, `pytest_sandbox_tests_gui_test_workbench_codex_native.py_123903.log`. El turno de regresión O-I1 duró 218,98 s, con 21 POST, 20 resultados de herramientas y 44 ítems. |
| `tools/agent/check_notes_lifecycle.py` | 0, `p1_oi2_lifecycle_124418.log`. |
| Huellas SHA-256 y `git diff --check` | 0. El ZIP D1 y el instalador D2-A conservan `c5276317fb385a19e3371eab42791f9ab7bbba46f93ac071b8bb0f740c1112b3` y `749c312003dff0ccd5c8611fd07f920d158dd376d4af3e08fe94bf7d5dddaa9e`, respectivamente. |

Comandos de prueba dentro de `om_env`:

```powershell
python tools/agent/run_tests.py --scope sandbox --paths tests/test_codex_agent.py tests/gui/test_workbench_codex_connection.py tests/gui/test_workbench_workspace_agent.py --timeout 420
python tools/agent/run_tests.py --scope sandbox --paths tests/test_codex_agent.py tests/test_codex_jsonl_flow.py tests/test_a1_codex_offline_transport.py tests/test_codex_d1_recovery.py tests/test_installed_provider_qualification.py tests/test_installed_llm_acceptance.py tests/gui/test_workbench_codex_connection.py tests/gui/test_workbench_workspace_agent.py tests/gui/test_workbench_scientific_worker.py tests/gui/test_workbench_llm_execution.py --timeout 480
python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_codex_native.py --timeout 230 -- -k native_saved
python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_codex_native.py --timeout 480
```

La prueba nativa usó `PYXCYBSIM_A1_CODEX_EXE` con la huella
verificada de Codex 0.167.1. El proveedor local recibió dos POST.
Las consultas de estado no produjeron ningún POST. El segundo turno
tuvo el mismo identificador de hilo y recibió el contexto nativo
original tras el reinicio del Job. Codex mantuvo el modelo
`gpt-6.1-sol` y el esfuerzo `low` sin repetir los parámetros en
el segundo `turn/start`. El fichero de proyecto se conservó.

Los fixtures negativos probaron ausencia de cuenta requerida,
identidad sin verificar, cambio de cuenta durante la comprobación,
proveedor incompatible, hilo activo o en error, catálogo fallido
y esfuerzo no disponible. Los estados proyectados omiten respuestas
brutas, tokens, alias, contenido del historial y diagnósticos privados.

## Revisión y continuidad

La revisión independiente fue favorable para el alcance Windows MXC
sintético. Verificó el aislamiento entre ámbitos, la validación previa
a la reapertura y el recibo del reinicio. Se cerró el hallazgo de
presentación distinguiendo el modelo inicial del launcher de los
valores heredados del hilo. Se conservan ambas vías de autenticación
como decisiones explícitas, con su calificación real fuera de esta fase.
