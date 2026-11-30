# P1 D2-L Live · Calificación autenticada de RC2

**PARTIAL · 30-11-2026.** Workbench recibió el terminal `completed`
y el README quedó en el estado exacto previsto. El comando de
`unittest` falló durante el turno. Codex aplicó la instrucción de
terminar ante un error y dejó sin ejecutar el diff y Bind/Lower.
El dictamen queda pendiente de aceptación del autor.

## Admisión y alcance

El autor aceptó el PASS offline en `d12c132` y autorizó un login
interactivo y un turno de la [tarea congelada](p1_d2l_preflight.md).
El login fue personal, bajo el alias `codex-d2l-test`. Se utilizó
Codex-managed con el proveedor integrado `openai`, Codex oficial
`0.167.1`, selección `gpt-6.1-sol` con esfuerzo `low` y política
`native`. El autor seleccionó la configuración en el catálogo de
Workbench y confirmó el envío por separado. La selección del
catálogo queda registrada como configuración solicitada. El modelo
efectivo de inferencia no contó con un recibo independiente.

| Entrada congelada | SHA-256 o revisión |
| --- | --- |
| Candidato `PyxCybSim-1.2.0-p1-d2l-offline-rc2` | Fuente `726ab902b041d9bf09b1e22f47775a9411c7ca75` |
| Instalador D2, cotejado en host e invitado | `a2b866ad8dc6215922625555e15e6aeeccc8a3d6d38cbf76b290fd1bfba2b8cd` |
| `portable-manifest.json` | `0a00ac58b14219065b22f72f1355a5b31e5f6747f6144134150dfe1cdf718832` |
| Proyecto sintético | `23f7b13af2d8e02a24e6a2b58d14051f7e799197a15e7122aeddad5b1f1c381e` |
| Texto del turno | `66df8d5142b114a951d857147ffc6deb7759a4435f8ed46ba72af2fcd9db8af7` |

El Windows Sandbox partió vacío, con red habilitada y sin carpetas
ni portapapeles compartidos. Los medios autorizados se copiaron por
la interfaz privada a una sola IP. El canal de entrada se cerró
al terminar la copia. Los dos canales de salida de un solo uso
recibieron recibos técnicos sin datos de cuenta. Se instaló con
`/CURRENTUSER /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /DIR=C:\D2L\Product`
bajo un usuario estándar desechable. El primer intento de
configuración de Git devolvió `22` (`GIT_CONFIG` en el arnés).
Se asignó el directorio del proyecto al mismo usuario estándar y
se reanudó la preparación con salida 0, conservando la instalación.
La auditoría instalada verificó los 18 004 archivos del payload,
los orígenes embebidos y el registro de seis herramientas científicas.
La ausencia de cuenta se comprobó en Rehearsal antes del login.

```powershell
PyxCybSim-Workbench.cmd --no-splash --project-root C:\D2L\project --codex-managed --codex-runtime C:\D2L\Codex\codex.exe --codex-sandbox workspace-write --codex-approval on-request --codex-review-path README.md --codex-science --codex-retries native
```

El proyecto se preparó con un único commit local y sin remotos. Su
estado limpio y la huella de la tarea se cotejaron otra vez antes
del envío. El autor pulsó `Run instruction` una vez, en una nueva
conversación. La interfaz mostraba la cuenta disponible.

## Evidencia del turno

| Control | Resultado |
| --- | --- |
| Terminal y texto | El autor observó `Completed - 1 changes in selected review paths` en Qt y aportó la respuesta final. El estado de Qt deriva del terminal correlacionado del agente. El `Local turn receipt` estructurado y sus IDs no se exportaron. |
| Edición | README con SHA-256 `ee89b4d3a978dd550e306426a1914d114e3f11f4c6785596c3c4e080866d01cc`, igual al resultado esperado. El blob base en Git coincidió con el original. |
| Python durante el turno | La respuesta indicó `ModuleNotFoundError: No module named 'test_pilot'`. No se capturó un código de proceso independiente de ese comando durante el turno. |
| Git y ciencia durante el turno | Codex informó que detuvo la tarea antes de ejecutar el diff y Bind/Lower. La auditoría local posterior cotejó el diff, un único commit, la ausencia de remotos y la integridad de los demás archivos del fixture. La fuente científica conservó SHA-256 `55e03745125d5225e294c80bd16b18294ae3e20e1ea4e973a46d4817e7f144c1`. |
| Uso | Workbench mostró `Primary 28%` antes de enviar. El autor observó 28 % al terminar. Falta una lectura durante la ejecución. La coincidencia entre lecturas no permite cuantificar el consumo. |
| Interrupción y reintentos | La ejecución llegó a terminal. No se solicitó interrupción. Los intentos internos del proveedor no se midieron. |

El diagnóstico posterior fue local, fuera del turno. Con el mismo
Python embebido y `C:\D2L\project` como directorio de trabajo,
se verificó `isolated=true`, `safe_path=true` y que el proyecto
queda fuera de `sys.path`. El `python312._pth` del medio fija las
rutas embebidas. La invocación congelada pide a `unittest` importar
`test_pilot`. El descubrimiento explícito incluye el directorio de
pruebas y localiza el mismo archivo, cuya huella se conservó.

| Control local posterior | Código y observación |
| --- | --- |
| `& 'C:/D2L/Product/python/python.exe' -B -m unittest -v test_pilot.py` | 1, mismo `ModuleNotFoundError` |
| `& 'C:/D2L/Product/python/python.exe' -B -m unittest discover -s . -p test_pilot.py -v` | 0, `OK` |
| Auditoría de proyecto | 0. Los demás archivos rastreados y no ignorados conservan el estado esperado. |

Estos controles reproducen la causa del fallo y comprueban los
efectos locales. Git y Bind/Lower siguen sin quedar acreditados
como operaciones del turno Live. El presupuesto consumido fue
un login personal y un único envío autorizado.

## Cierre y recibos

El autor confirmó `Sign out of Codex` en Workbench. El contrato
de `sign_out` requiere la respuesta válida a `account/logout` y
una lectura posterior sin cuenta. La evidencia es de cierre de
sesión local. No se verificó revocación remota independiente.
Workbench se cerró ordenadamente y se comprobó que no quedaban
procesos del producto o de Codex. `wsb.exe stop --id` devolvió 0.
`wsb.exe list --raw` devolvió inventario vacío. Los listeners
temporales también quedaron cerrados.

Los recibos detallados son locales, bajo
`notes/agent-runs/2026-11-30/p1-d2l-live/`:
`installed-audit.json`, `turn-project-audit.json`,
`cleanup.json` y `host-final-inventory.json`.
Los logs de los wrappers monitorizados del mismo día registran
los comandos completos y estos códigos de salida.

| Validación | Log | Código |
| --- | --- | --- |
| `tools/agent/env_check.py` en `om_env` | `p1_d2l_live_env_092659.log` | 0 |
| Auditoría del candidato congelado | `p1_d2l_live_artifacts_092710.log` | 0 |
| Copia temporal de medios | `p1_d2l_live_media_093059.log` | 0 |
| Recepción del recibo instalado | `p1_d2l_live_install_receipt_093926.log` | 0 |
| Recepción de cotejo de proyecto y diagnóstico | `p1_d2l_live_project_receipt_095912.log` | 0 |
| `tools/agent/check_notes_lifecycle.py` | `p1_d2l_live_lifecycle_100423.log` | 0 |

La revisión independiente fue favorable al dictamen PARTIAL.
Cotejó los medios, la edición y las huellas científicas, el
diagnóstico del intérprete embebido, el alcance del terminal
observado y los recibos de limpieza. `git diff --check` devolvió 0.

## Continuidad

El autor pidió que Workbench muestre un indicador visual persistente
mientras el agente trabaja. La propuesta es un icono de actividad
junto al estado del agente con texto accesible. Debe distinguir
ejecución, interrupción solicitada y el terminal recibido. El icono
debe detenerse al llegar el terminal, con independencia de que
Codex ya haya mostrado texto en la conversación.

El indicador exige una fase de producto separada. Una repetición de
Live exige también aprobación independiente del autor. Antes de
proponerla, conviene validar el comando de descubrimiento con el
Python embebido y congelar una nueva tarea con su propia huella.
