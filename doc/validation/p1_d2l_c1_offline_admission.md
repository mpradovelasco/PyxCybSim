# Puerta C1 · Admisión offline de D2-L

**C1 — AUTHOR APPROVED · 01-12-2026.** El autor aceptó el PASS técnico del
commit local `58076fa75dc28bc4df0e4f67336ddd5746274767`, la revisión
independiente favorable y los resultados de esta validación. La aceptación
cubre las comprobaciones nuevas de identidad, equivalencia del árbol
portátil, runtime y pruebas focales, además de los recibos instalados de
Rehearsal sin cuenta ni despacho y del ensayo sintético de recuperación.
La evidencia instalada se reutilizó y la selección focal conserva las
pruebas deseleccionadas. El código de salida de la sonda directa de
unittest sigue siendo evidencia de esa sonda. Queda por acreditar el
resultado de unittest dentro del turno autenticado. D2-L Live histórico
sigue **PARTIAL**.

C1 partió de `66118e4fbc678204f8def5dde1e7f43428489e30` con el worktree
limpio, rama `codex/authenticated-product-integration`, versión efectiva
1.2.0 y objetivo 1.3.0. El [Live histórico](p1_d2l_live.md) sigue
**PARTIAL**. C1 consumió cero OAuth, inferencia remota, resets reales y
turnos autenticados. Todo binario y fixture congelado se consultó en
lectura. C1 terminó sin cambios de producto, instalaciones ni builds.

## Identidades cotejadas en C1

| Medio | SHA-256 medido |
| --- | --- |
| Instalador D2 `PyxCybSim-1.2.0-p1-d2l-offline-rc2`, 143 729 434 bytes | `a2b866ad8dc6215922625555e15e6aeeccc8a3d6d38cbf76b290fd1bfba2b8cd` |
| D1 portátil de RC2 | `ad98694c84db2b0741e108777bc56e2e338a036ac0290642327d70f137db052c` |
| `portable-manifest.json` | `0a00ac58b14219065b22f72f1355a5b31e5f6747f6144134150dfe1cdf718832` |
| `release-candidate.json` | `d58d76ef3ad7c7154b6decf8a67f09b5535ad12066ba197f0b005ce83c5634b1` |
| `d2l-recovery-project.zip` | `4f9d2b69598607c3bf73f853d53cb969f4d7eec4b92358650c694060cb0d9f93` |
| Tarea corregida versionada y copia congelada | `71d2857e6a14884acf6636af65e0e843a8372142442ea2fe6ee139ecb5645441` |
| `codex-fixture.zip` fijado por el arnés | `c6833f72bc789b3623c26de6d0119fe7b866bc7afceff199b52953c6c2301bb9` |
| `codex.exe`, Codex oficial 0.167.1 | `c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3` |

El manifiesto liga RC2 con la fuente limpia
`726ab902b041d9bf09b1e22f47775a9411c7ca75`. La auditoría cotejó 18 004
rutas Windows únicas, 154 miembros del lock matemático y el overlay
histórico frente a D2-R. La verificación byte a byte comparó las 18 004
entradas del D1 con el árbol local de payload, sin diferencias,
faltantes ni extras. La equivalencia de un D2 instalado se apoya en
los recibos de aquel mismo instalador. No se volvió a instalar D2.

Las cuatro entradas del ZIP corregido coinciden con el manifiesto y
las huellas del [preflight original](p1_d2l_preflight.md#proyecto-y-tarea-congelados).
La regresión confirmó que la única sustitución en la tarea congelada
es la invocación de unittest. El comando usa el Python embebido desde
la raíz del proyecto:

```powershell
& 'C:/D2L/Product/python/python.exe' -B -m unittest discover -s . -p test_pilot.py -v
```

Los seis miembros del ZIP de Codex coinciden con los binarios y
auxiliares de la distribución WinGet local, incluidos el command
runner, el auxiliar de sandbox, code-mode host, exec server y rg.
`codex-package.json` indica 0.167.1. El primer cotejo dio código 1 al
buscar una copia opcional de code-mode host en `codex-resources`. La
copia plana sí está presente con la identidad fijada. El control
exitoso distingue miembros obligatorios, layout opcional y el
`offline-runtime.zip` auxiliar del arnés, que es un medio distinto.
Se cotejó el esquema v2 local de cuenta, catálogo y turno. La respuesta
de cuenta concuerda con la huella del preflight. Se reutilizó la
ejecución histórica de `codex-cli 0.167.1` y la generación del esquema
desde un perfil vacío, porque los binarios coinciden. C1 no lanzó
Codex ni regeneró el esquema.

## Perfil y evidencia offline

| Control | Evidencia histórica reutilizada y alcance |
| --- | --- |
| D2 de usuario estándar | `installed-audit.json` verificó origen embebido, 18 004 archivos, las seis herramientas científicas y cuenta inicialmente ausente. El perfil fue `pyxcybsim-managed`, proveedor integrado `openai`, reintentos `native`. El contrato de arranque fue stdio, MXC con exclusión de `CODEX_HOME`, keyring de Codex, `workspace-write`, `on-request` y revisión acotada a `README.md`. El proyecto sintético tenía Git limpio y sin remotos. |
| Rehearsal instalado | En el carril estándar con reintentos `finite`, la cuenta exigía autenticación y se bloquearon login, logout y uso. Solo se registraron `initialize`, `config/read` y `account/read` por stdio. El código de producto fue 0. La recuperación con la tarea corregida acreditó por separado cuenta ausente y Rehearsal sin despacho. `finite` en el carril estándar no describe los reintentos del histórico Live. |
| Tarea corregida con proveedor de loopback | Cinco solicitudes locales, todos los subcontroles en 0. Solo se editó `README.md` y se verificó su SHA esperado. Un control directo con Python embebido devolvió 0 con el comando corregido y 1 con el histórico. Dentro del turno sintético se observaron «Ran 1 test» y «OK», el Git diff esperado, Bind/Lower sobre la misma fuente sin diagnósticos, texto final y terminal `completed`. La revisión Qt solo incluyó README. Los demás archivos conservaron sus huellas. |
| Limpieza | La comprobación del instalado y el turno sintético se hicieron en el invitado de la recuperación histórica. Los inventarios finales de los carriles estándar y recuperación quedaron vacíos. C1 no abrió un nuevo invitado ni procesos de producto. |

La comprobación nueva de los recibos validó esos campos y sus
identidades. La pasada focal de C1 acreditó determinismo del fixture,
cuenta ausente, `account/read(refreshToken:false)`, bloqueo en el límite
RPC de login, refresh, catálogo, uso y `turn/start`, y selección y
validación de modelo/esfuerzo con catálogo simulado separado. Se
reutilizó la pasada instalada de recuperación porque coinciden candidato,
runtime e insumos. El recibo sintético no serializa un código de proceso
por cada comando del turno. El 0 de unittest pertenece a la sonda directa.
El catálogo sintético no acredita la disponibilidad actual de una cuenta
ni el modelo efectivo de inferencia.

## Recibos de C1

Los comandos exactos, parámetros y salidas se conservan bajo
`notes/agent-runs/2026-12-01/c1-d2l-offline-admission/`. Entre los
archivos inspeccionados figuran los [informes Live](p1_d2l_live.md),
[Rehearsal](p1_d2l_usage_interrupt.md) y [preflight](p1_d2l_preflight.md),
el arnés histórico de auditoría RC2, el fixture de recuperación, el
verificador de equivalencia y los contratos de runtime y Rehearsal.

| Comprobación | Código y resultado |
| --- | --- |
| `conda run --no-capture-output -n om_env python tools/agent/env_check.py` y sonda `python -I -c` de imports | 0 ambos, `env.log` e `imports.log`. Python 3.12.16, PySide6 6.11.3 y Core y Workbench procedentes del worktree. Ruff opcional ausente. |
| `Get-FileHash -Algorithm SHA256` y lectura sin extracción con `ZipFile.OpenRead` | 0, `identities.log` y `runtime-authoritative.log`. Cotejo inicial del layout opcional conservado en `runtime.log`, código 1. |
| Auditoría histórica `audit_candidate.py` de RC2 en `om_env` | 0, `candidate-audit.log`. |
| `run_monitored.py` y `packaging/verify_payload_equivalence.py` con D1 congelado y árbol local | 0, `payload.log` e hijo `c1_rc2_payload_004208.log`. Una revisión del watchdog antes de que el proceso emitiera salida. Terminación ordinaria. |
| `run_tests.py --scope sandbox --paths` con fixture de recuperación, Codex-managed, catálogo y conexión Qt | 0, `fixture-tests-final.log`. Seis pruebas pasaron y 63 quedaron deseleccionadas por el filtro. Cero omitidas entre las seleccionadas, guard QSettings intacto. La invocación previa con `-- -k` dio 2 antes de ejecutar pytest porque Conda consumió el separador. Se conservó en `fixture-tests.log`. |
| `Get-Content -Raw` y `ConvertFrom-Json` sobre recibos de Rehearsal, seguridad, efectos y limpieza | 0, `receipts.log`. Los controles históricos constan en `d2-managed-rehearsal.json`, `installed-audit.json`, `rc2-recovery-2/d2l-recovery.json` y sus inventarios finales. |
| `conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py` y `git diff --check` | 0 ambos, `documentation.log`. |

**Revisión independiente favorable.** Corroboró por lectura identidades
del medio, runtime completo y esquema, los oráculos y los límites de los
recibos históricos. Identificó la diferencia entre el código del sondeo
directo y la evidencia del comando en turno, y el requisito pendiente
de captura para el futuro Live. El revisor no ejecutó producto ni
pruebas y mantuvo cero autenticación.

## Expediente propuesto para decisión posterior sobre C2

- **Identidad y admisión.** RC2, runtime, proyecto y tarea exactos de
  la tabla. Propuesta de `openai` integrado, `gpt-6.1-sol`, esfuerzo
  `low` y reintentos `native`, que fueron la selección histórica.
  Confirmar con el titular una cuenta designada por alias y verificar
  cuenta, ámbito y `model/list` antes de enviar, sin iniciar turno.
  Condición de parada si falta la cuenta o la selección exacta.
- **Consentimiento y presupuesto propuestos.** Si el autor autoriza
  C2, decidir por separado el login personal y el despacho de la tarea
  por huella. Delimitar las instrucciones, esquemas, rutas del fixture,
  salidas y diff sintéticos enviados, las aprobaciones nativas y un
  hilo nuevo efímero. Propuesta de un inicio de sesión interactivo, un
  `turn/start`, cero reenvíos por el operador y cero resets. Como
  límite de turno para decisión del autor, se proponen 15 minutos
  hasta solicitar interrupción y pasar al cierre controlado. Las
  continuaciones y los reintentos nativos se registran por separado
  del inicio de turno. Ante error, denegación, desvío o pérdida de
  correlación, conservar lo observado, cerrar y limpiar sin otro turno.
- **Evidencia necesaria.** Correlacionar IDs y terminal oficial con
  `Local turn receipt`, final de Qt y efectos. Capturar código y salida
  de Python y Git, README esperado, Bind/Lower y SHA de su fuente,
  modelo solicitado, de sesión y efectivo cuando conste, uso por
  ventana cuando se publique, logout, ausencia posterior de cuenta y
  limpieza del entorno. El porcentaje de uso no basta para calcular
  costo. El terminal de app-server no acredita recibos HTTPS separados.
  Definir y verificar antes del despacho un medio local aprobado que
  conserve `commandExecution.exitCode` y la correlación. El esquema
  ofrece ese campo y la tarjeta de RC2 no lo exporta. Excluir credenciales
  y datos personales de los recibos.

La disponibilidad real de cuenta y catálogo, el modelo efectivo, la
captura por comando y la ejecución autenticada de la tarea corregida
siguen pendientes. El PASS de C1 acredita la admisión offline dentro
de su alcance. La aceptación de C1 queda registrada arriba. La
[propuesta de C2](../design/assistant_agentic_roadmap_p0.md#próximo-prompt-propuesto--c2-repetición-autenticada-de-d2-l-live)
requiere autorización expresa para su preparación y decisiones separadas
para la cuenta y el despacho.

## Cobertura de los candidatos finales 1.3.0

F debe calificar los candidatos exactos D1 reubicado y D2 por usuario
estándar con equivalencia de payload, runtime, perfil y permisos,
Rehearsal, herramientas y ciencia sintéticas, estado y limpieza. D2
incluye la transición desde un 1.2.0 genuino. Estas comprobaciones
mantienen separado el expediente de RC2. Si se pretende acreditar
Codex-managed autenticado en 1.3.0, se recomienda al menos un ensayo
focal autorizado sobre el D2 final. La extensión de la evidencia a D1
requiere equivalencia comprobada de código, runtime, perfil, estado y
recorridos propios de D1. Una diferencia material exige decidir si se
autoriza cobertura autenticada adicional. El antecedente SIWC de D1
corresponde a una ruta distinta.
