# P1 D2-L · Reintentos nativos, uso e interrupción offline

**PASS técnico offline · 30-11-2026 · pendiente de aceptación del autor**.
La autorización de esta fase cubre pruebas y
distribución locales con fixtures. Presupuesto y ejecución de
autenticación real, OAuth e inferencia remota: cero. D2-L Live queda
sujeto a decisión independiente del autor. Se conservan las baselines
D1, D2-A, O-I1 a O-I4 y D2-R.

## Contratos implementados

| Área | Contrato |
| --- | --- |
| Reintentos | La entrada ordinaria usa los valores de Codex. Workbench puede configurar los reintentos para ventanas nuevas. La política finita deshabilita `features.unbounded_connection_retries` con un override del proceso y verifica `config/read`. Los defaults HTTP y de stream del proveedor `openai` siguen activos. La selección forma parte de la compatibilidad al reabrir un hilo. |
| Límite de la opción | Codex 0.167.1 protege las propiedades de `model_providers.openai`. Los dos máximos de reintentos pueden fijarse en cero en el proveedor sintético configurable. El selector explica la limitación de Codex-managed. Workbench no edita el perfil global ni reintenta un turno. Un resultado de herramienta puede producir una continuación del mismo turno. |
| Uso | El controlador único de app-server consume `account/rateLimits/updated` y solicita `account/rateLimits/read` solo con cuenta compatible. Al conectar se consulta, el detalle permite refrescar y el terminal solicita una consulta posterior. El sondeo se repite cada 180 s, la separación mínima entre consultas es 30 s, hay una solicitud en vuelo y el plazo técnico de lectura es 8 s. No se inicia inferencia. |
| Proyección | Cada ventana comunica `100 - usedPercent` cuando el valor es válido. Se muestran las ventanas por límite con reset, categorías, créditos, controles de gasto y hora de observación si constan. Se conserva el último estado identificado como previo cuando hay error o desconexión. Se vuelve a consultar ante avisos que no pueden atribuirse. Una cuenta ausente o cambiada deja la vista vacía mientras se verifica la nueva. El estado de uso es efímero. |
| Parada | El botón `Interrupt` envía `turn/interrupt` por stdio, con el hilo y turno activos. La interfaz muestra la solicitud y el estado oficial recibido. Si Codex ya finalizó al tramitar la petición, se conserva el terminal correlacionado. Se cierran aprobaciones pendientes y el trabajo científico en curso, se conservan resultados ya admitidos y el usuario puede enviar una instrucción explícita nueva en el hilo compatible. Se pide uso después del terminal cuando la conexión permanece activa. |
| Observabilidad | `turn/completed` de Codex aporta el estado oficial. Qt aporta texto final y el recibo local correlacionado. El trabajo admite cotejo de resultados, efectos, Monitor y limpieza. Codex-managed usa el proveedor nativo directamente. No se añadieron relay, sondas de POST, cuotas ni mecanismos de reanudación automática. |

La referencia es el esquema v2 generado por el binario oficial
0.167.1. Los recibos locales `p1-d2l-preflight/schema/v2/` contienen
`GetAccountRateLimitsResponse.json`,
`AccountRateLimitsUpdatedNotification.json` y
`NullableGetAccountRateLimitsParams.json`. La lectura distingue el
mapa `rateLimitsByLimitId` de la vista compatible `rateLimits`.
Los avisos parciales se fusionan con una lectura atribuible. El
estado de cuenta se vuelve a comprobar sin refresh después de un aviso
de cambio. Las consultas de fondo excluyen detalles de créditos de
reset y la consulta explícita los solicita.
El intervalo de 180 s evita consultas continuas durante ventanas
largas, mientras los avisos pueden actualizar la vista en tiempo real.

La política oficial dispone de cuatro reintentos de solicitud y cinco
de stream por defecto, además del tratamiento nativo habilitado para
pérdida de conexión. La revisión de la fuente oficial fijada comprobó
`config/src/config_toml.rs`, `model-provider-info/src/lib.rs`,
`features/src/lib.rs` y `responses_retry.rs`. La lectura instalada
de `finite` verifica el valor configurado en el perfil del ensayo.
No acredita políticas administradas de una cuenta real.

## Fuente y candidato

Rama `codex/authenticated-product-integration`, inicio limpio
`00ed89a64737e62c822c290553b1d90e1682878e`.
`main` y `origin/main` estaban en
`d44ac3d0c5211f6250ebac79bdbd7e444062b48f`.
`cf2203e` incorpora el servicio y UI, la composición y el overlay.
`726ab90` conserva el terminal ante la carrera con un interrupt rechazado
y evita solicitudes de uso durante el cierre. El origen de `core` y
Workbench se verifica en el worktree activo con `om_env`.

El delta de código se limita al cliente `_codex_stdio.py`, la sesión
`codex_agent.py`, `codex_managed.py` y la proyección nueva
`codex_usage.py` en `core/llm/`. En Workbench cambia la composición de
`app.py`, los servicios `codex_local_runtime.py` y `codex_connection.py`,
los controles de `assistant_workspace_agent.py`, el diálogo de
conexión y el nuevo indicador `widgets/codex_usage.py`.
Se añadieron fixtures de cuenta y uso y regresiones de protocolo y Qt.
Los motores, fuentes de simulación y paquetes nativos se cotejan por
identidad con el candidato base.

| Elemento | Identidad |
| --- | --- |
| Candidato | `PyxCybSim-1.2.0-p1-d2l-offline-rc2` |
| Fuente limpia | `726ab902b041d9bf09b1e22f47775a9411c7ca75` |
| Instalador D2, 143 729 434 bytes | `a2b866ad8dc6215922625555e15e6aeeccc8a3d6d38cbf76b290fd1bfba2b8cd` |
| Archivo D1, 204 347 460 bytes | `ad98694c84db2b0741e108777bc56e2e338a036ac0290642327d70f137db052c` |
| Fixture de actualización 1.1.99 | `a9f3806cedc71431ec443fb80f23b59e8bed6386ba566e9b4b688cf2b9461e88` |
| `portable-manifest.json` | `0a00ac58b14219065b22f72f1355a5b31e5f6747f6144134150dfe1cdf718832` |
| `release-candidate.json` | `d58d76ef3ad7c7154b6decf8a67f09b5535ad12066ba197f0b005ce83c5634b1` |
| Codex oficial `0.167.1` | `c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3` |

Los medios están en `dist/candidates/PyxCybSim-1.2.0-p1-d2l-offline-rc2/`.
La auditoría cotejó 18 004 rutas Windows únicas, los 154 miembros
matemáticos fijados y la identidad del D2-R congelado. Frente a ese
medio hubo 11 archivos cambiados, dos añadidos y cero retirados,
según [la política de overlay](../../packaging/p1_d2l_usage_overlay.json).
El ZIP de proyecto y el texto de tarea conservaron sus huellas.
El cotejo de los medios históricos D1, D2-A y O-I3 está en
`p1-d2l-usage/baseline-identities.json`, salida 0.

## Calificación offline

| Capa | Resultado y recibo |
| --- | --- |
| Cuenta, JSONL, Qt de conexión, cancelación y packaging | 118 pruebas aprobadas, salida 0 y QSettings intacto. `pytest_sandbox_tests_test_codex_usage.py_tests_test_codex_managed.py_tests_test_codex_agent.py_tests_test_code_234955.log`. |
| Codex 0.167.1, Qt nativa, Worker, Monitor y render matemático | 120 pruebas aprobadas, salida 0 y QSettings intacto. Cuatro casos LTI, cinco CSV iguales a P1-C y un caso TMDD. `pytest_sandbox_tests_gui_test_workbench_codex_native.py_tests_gui_test_workbench_codex_science.py_tests_gui_te_235043.log`. |
| Construcción | Build RC2 y cotejo de archivos, salida 0. `p1_d2l_usage_build_rc2_234955.log` y `p1_d2l_usage_candidate_audit_235957.log`. El chequeo preliminar Inno `/?` devolvió 1 con el banner esperado, tal como registra el builder. |
| Windows D1 y D2. Instalación, renderer, permisos y Rehearsal | 41 controles con salida 0. D1 reubicado y D2 instalado mostraron cuenta ausente y política finita configurada, bloquearon login/logout y uso en Rehearsal, y validaron por separado un indicador con datos sintéticos. Se cotejaron opciones de instalación, renderer y limpieza. `p1_d2l_usage_standard_235937.log` y `p1-d2l-usage/d2l-usage-standard/`. |
| Windows D1 y D2. Herramientas y ciencia de loopback | Salida 0. Continuidad tras reubicación, upgrade y reinstalación. Turno de 239,88 s con 212,03 s de espera de una aprobación nativa, 20 resultados de herramientas y terminal `completed`. Un turno separado del fixture se interrumpió. Consola, Python, Git, pruebas, edición y revisión con permisos nativos. Cuatro casos LTI, cinco CSV idénticos a P1-C, TMDD y Worker cancelado. Preferencias, hilos y proyectos conservados tras desinstalar. `2026-11-30/p1_d2l_usage_synthetic_000557.log` y `p1-d2l-usage/d2l-usage-synthetic/native-synthetic/`. |
| Entorno e imports | `env_check.py` 0, imports 0 desde el worktree. `p1_d2l_usage_env_final_235910.log` y `p1_d2l_usage_origins_235915.log`. |
| Cierre documental | `check_notes_lifecycle.py` 0 en `2026-11-30/p1_d2l_usage_lifecycle_001702.log`. `git diff --check`, contrato del prompt y cotejo del texto congelado 0. |

Los wrappers focales se invocan con
`conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths`.
La primera lista es `tests/test_codex_usage.py tests/test_codex_managed.py tests/test_codex_agent.py tests/test_codex_jsonl_flow.py tests/gui/test_workbench_codex_connection.py tests/test_release_candidate.py tests/test_documentary_repackaging.py tests/test_d2_installer_contract.py --timeout 260`.
La segunda es `tests/gui/test_workbench_codex_native.py tests/gui/test_workbench_codex_science.py tests/gui/test_workbench_scientific_worker.py tests/gui/test_assistant_scientific_rendering.py --timeout 730`.
Los recibos de ejecución están en `notes/agent-runs/`. El arnés
desechable se conserva en `2026-11-29/p1-d2l-usage/` y usa el
launcher canónico con entradas inmutables y evidencia local.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label p1_d2l_usage_build_rc2 --review-after 60 --hard-timeout 1800 -- python tools/agent/build_release_candidate.py --candidate PyxCybSim-1.2.0-p1-d2l-offline-rc2 --repackage-from dist/candidates/PyxCybSim-1.2.0-p1-d2r-managed-rc2 --overlay-policy packaging/p1_d2l_usage_overlay.json --iscc 'C:/Users/usuario/AppData/Local/Programs/Inno Setup 6/ISCC.exe' --upgrade-fixture-version 1.1.99
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label p1_d2l_usage_candidate_audit --review-after 30 --hard-timeout 300 -- python notes/agent-runs/2026-11-29/p1-d2l-usage/audit_candidate.py dist/candidates/PyxCybSim-1.2.0-p1-d2l-offline-rc2
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label p1_d2l_usage_standard --review-after 60 --hard-timeout 1330 -- pwsh.exe -NoLogo -NoProfile -NonInteractive -File notes/agent-runs/2026-11-29/p1-d2l-usage/run-lane.ps1 -Candidate dist/candidates/PyxCybSim-1.2.0-p1-d2l-offline-rc2 -Lane standard -ReceiptName d2l-usage-standard -TimeoutSeconds 1100
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label p1_d2l_usage_synthetic --review-after 60 --hard-timeout 1330 -- pwsh.exe -NoLogo -NoProfile -NonInteractive -File notes/agent-runs/2026-11-29/p1-d2l-usage/run-lane.ps1 -Candidate dist/candidates/PyxCybSim-1.2.0-p1-d2l-offline-rc2 -Lane synthetic -ReceiptName d2l-usage-synthetic -TimeoutSeconds 1100
```

La suite nativa inyecta HTTP 503 y un stream truncado en loopback.
Los defaults se recuperan en el mismo turno. El proveedor local con
ambos límites en cero termina en fallo sin repetición. La matriz
mantiene separados reintento, continuación y otra instrucción
del usuario. Los fixtures de uso cubren consulta manual, periódica,
aviso parcial, múltiples ventanas, datos ausentes, cuenta cambiada,
error y desconexión. Rehearsal bloquea también el RPC de uso.

Ambos invitados usaron usuario estándar y red externa deshabilitada.
Los dos archivos `host-final-inventory.json` registran inventario
vacío. Los POST del carril sintético son tráfico de loopback y sus
conteos son evidencia del fixture. Rehearsal registró solo
`initialize`, `config/read` y `account/read` sin renovación.
Este cierre no consumió autenticación ni inferencia remota.

Se conservan las invocaciones rechazadas por sintaxis del wrapper
al intentar seleccionar un nodo individual (salida 2). La prueba
de la carrera tuvo una salida 1 por un mock de métricas incompleto
(`234819.log`) y pasó con el fixture corregido. RC1 terminó con
salida 1 durante `d1_build` porque cambió la fuente al atender
la revisión (`p1_d2l_usage_build_234532.log`). Esa ejecución
queda fuera de la calificación instalada.

## Revisión y límites

La revisión independiente confirmó la separación de Codex-managed
y SIWC, las fronteras de Rehearsal, el controlador único de RPC,
la visibilidad acotada del uso y la correlación de Monitor.
Detectó avisos iniciales perdidos, datos previos al reconectar
sin cuenta, una decisión negativa incorrecta tras cancelar, la
carrera con un terminal oficial y una lectura posible durante el
cierre. Se corrigieron y se repitieron las pruebas focales.
La revisión y sus comprobaciones están en
`notes/agent-runs/2026-11-29/p1-d2l-usage/independent-review.md`.

El porcentaje real, los créditos reales, la política administrada
de cuenta, el login, el catálogo de una cuenta real y la inferencia
quedan para Live. La cancelación no implica que una operación ya
enviada se revierta ni que el proveedor actualice el uso al momento.
Las pruebas instaladas sintéticas y Rehearsal conservan recibos
separados. Ninguno acredita terminales HTTPS de Responses remoto.

## Criterios de D2-L Live para autorización separada

| Dictamen | Criterio |
| --- | --- |
| PASS | Candidato y consentimiento exactos. Cuenta, proveedor, modelo y esfuerzo aprobados. Un `turn/start` del usuario y continuaciones/reintentos nativos dentro de la política acordada. Terminal oficial `completed`, resultado y texto final íntegros en Qt. Diff esperado, resultados de Python y Git, Bind/Lower con procedencia, fuente científica intacta y ninguna operación pendiente. Logout o revocación aprobada, cuenta ausente y limpieza. Uso únicamente cuando esté disponible. |
| PARTIAL | Despacho autorizado con evidencia útil y un efecto, texto final o terminal incompleto o fallido. Incluye denegación o interrupción voluntaria con efectos dentro del alcance, terminal y cierre documentados cuando se reciban. Mantener el recibo sin otro envío. |
| BLOCKED | Falta una condición de admisión o autorización, divergen candidato, cuenta, proveedor o modelo aprobado, hay un envío o efecto fuera de alcance, se compromete la integridad o queda una exposición o limpieza de seguridad sin resolver. Detener la ejecución en el punto alcanzado. |

El [prompt ejecutable de Live](../design/codex_authenticated_product_integration_roadmap.md#prompt-ejecutable-para-p1-d2-l-live)
y el [fixture congelado](p1_d2l_preflight.md#proyecto-y-tarea-congelados)
quedan pendientes de aprobación.
