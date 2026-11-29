# P1 · Recuperación del render matemático en desarrollo

**DONE · AUTHOR APPROVED.** El autor aceptó la recuperación local
registrada en `470263d` y `80b8fa1`. Las esperas de suites Qt
solapadas quedan como incidencia diferenciada del arnés.

## Alcance y procedencia

El autor aceptó P1 O-I4 sobre `7762fa8` y mantuvo abierta la
calificación positiva del render matemático en desarrollo.
La aceptación y la autorización focal constan en `470263d`.
La rama de trabajo es `codex/authenticated-product-integration`.
La inspección cubrió el renderizador de Assistant, la preparación
del runtime, el lanzador Windows, el lock nativo, el empaquetador y
los controles positivos y negativos. El código y el bundle de
render eran idénticos en `e356dcd` y `7762fa8`.
[Informe aprobado de O-I4](p1_oi4_native_scientific_tools.md).

Los recibos originales `*results.py_te_175803.log` y
`*scientific_rendering.py_180155.log` del 29-11-2026 se conservaron.
El primero observó fallback literal y `math_renderer_unavailable`.
El segundo arrancó el proceso real y falló al exigir una imagen de
control, antes de la aserción separada sobre el límite del Job.

## Reproducción y causa

Las dos revisiones usaron la misma instalación de `om_env`, Python
3.12.16, QtSvg 6.11.3 y el mismo filtro de pytest. Se verificaron los
orígenes del paquete con `env_check.py`. Para la comparación se creó
un worktree temporal separado en `e356dcd` y se vinculó el editable
mediante el wrapper canónico, con dependencias sin cambios y acceso
a índices deshabilitado. Se restauró el vínculo al worktree activo.
Se conservaron y cotejaron los recibos del checkout temporal antes
de retirarlo. Ambos ensayos devolvieron 1 con los mismos cuatro casos.

Una sonda temporal ejecutó código sintético mediante el lanzador
de producción. Solo registró etapas, tipos, rutas relativas al
staging, versiones, huellas, estado y presencia de una imagen. La
prueba del host empleó `typeset` y el protocolo real de respuesta.
La protección por DACL, la preparación, la comprobación del proceso
AppContainer/Job y la respuesta del hijo dieron 0 en ambas revisiones.
El hijo ejecutó su Python privado, importó MiniRacer 0.14.1 desde
su staging y cargó QtSvg con `Tiny12FeaturesOnly`. Las huellas de
MathJax gzip y del bundle descomprimido fueron
`59be6dce3f379a0d0c7878a83fd812f7c0dc565ebfb45d1db20718feb34b0150`
y `0bfa3b3f08a931c6af0eb4a5d4239352846aa15d87a590d976b058e7fd28d98f`.
V8 se inicializó y evaluó el bundle. La primera condición que falló
fue la identidad de V8 dentro de `mathjax_layout`.

`om_env` tenía la rueda upstream de MiniRacer 0.14.1, cuyo
`mini_racer.dll` informa V8 **14.4.258.23**. El Worker copió
ese DLL y su ICU. El renderer exige V8 **15.7.112.43**,
fijado con ICU 78.2 por el lock nativo. La versión del frontend
Python es 0.14.1 en ambas composiciones. El fallo es una
divergencia de preparación del entorno. La comparación con
`e356dcd` descarta que apareciera con la integración O-I4.
[Procedencia de la rueda original](l7_r3_rendering_provenance.md)
· [Reconstrucción V8/ICU fijada](l7_r4_native_materials.md)
· [Lock del runtime](../../packaging/math_native_runtime.json).

## Reparación del entorno

Se extrajo a un directorio privado la composición Math fijada
que conserva el ZIP D1 JSONL RC2, abierto en modo lectura y con
SHA-256 `c5276317fb385a19e3371eab42791f9ab7bbba46f93ac071b8bb0f740c1112b3`.
Se cotejaron los diez archivos Python del frontend byte a byte.
El empaquetador canónico verificó el manifiesto nativo, el lock,
los dos artefactos y el conjunto de avisos. Después aplicó el
overlay a `om_env/Lib/site-packages` usando su sustitución
atómica de archivos y actualización de `RECORD`. El backup previo
conserva el DLL, ICU y `RECORD` y su inventario bajo las evidencias
locales de esta incidencia. Se verificaron las 154 entradas del
overlay instalado. Una reinstalación de la rueda upstream volvería
a suministrar sus binarios originales. Para recuperar el entorno,
aplicar el export revisado mediante la misma función de empaquetado
y repetir el control del Worker.

| Componente privado del Worker | Anterior | Recuperado |
| --- | --- | --- |
| `mini_racer.dll` | `9a63534671beffc351e025b8a53b4cfd95c172841b1b8b1cc99b40c9dc706b37` | `c8b6cd878bd62b23e6601192f7ed30a5aa383a347381a3d38e50864c9da7189f` |
| `icudtl.dat` | `1cf67874b5a87a8363a86fb3f81e3cbbed54d389062dab8fb52308d5cf8c8612` | `e1ed8f674bb8449731b79cae956042da59f9ecbd37c8d3f86586a22b4836e5b2` |
| V8 observado | 14.4.258.23 | 15.7.112.43 |
| Respuesta del host | texto literal, `math_renderer_unavailable` | imagen, diagnóstico nulo |

La corrección se aplicó en `om_env` y preservó el renderer, sus
controles, los pines, las fuentes científicas y los artefactos aceptados.
La sonda posterior verificó la misma DACL, AppContainer, Job,
imports de staging y huellas MathJax. El Worker produjo SVG y el
host recibió imagen con salida 0.

## Comandos y recibos

Los recibos se conservan en `notes/agent-runs/2026-11-29/`.
Los de comparación están bajo `p1-math/baseline-e356dcd/`.
Se usó el prefijo `conda run --no-capture-output -n om_env python`.

| Control | Código y recibo |
| --- | --- |
| Entorno de partida y entorno de comparación | 0 y 0, `p1_math_head_env_184034.log` y `p1_math_baseline_env_184301.log`. |
| Vínculo editable offline | 0 en el checkout de comparación y al restaurar el activo, `install_editable_184244.log` y `install_editable_184410.log`. |
| Reproducción en `7762fa8` y `e356dcd` | 1 y 1, cuatro fallos por ensayo, `pytest_sandbox_tests_gui_test_assistant_scientific_rendering.py_184045.log` y `pytest_sandbox_tests_gui_test_assistant_scientific_rendering.py_184306.log`. |
| Sonda antes en `e356dcd` y `7762fa8` | 1 y 1. El proceso hijo y el transporte dieron 0, y el probe reportó falta de imagen, `p1_math_baseline_probe_184403.log` y `p1_math_head_probe_184432.log`. |
| Verificación y aplicación del overlay | 0 y 0, `p1_math_overlay_verify_184639.log` y `p1_math_overlay_apply_184659.log`. |
| Sonda del Worker posterior | 0, `p1_math_recovered_probe_184703.log`. |
| Entorno final y orígenes de importación | 0, `p1_math_recovered_env_185325.log`. |
| Regresiones de empaquetado, Codex y ciencia | 0, 378 aprobadas, `pytest_sandbox_tests_test_build_math_native.py_tests_test_release_candidate.py_tests_test_documentary_repackag_184918.log`. |
| Corpus, regresiones Qt y chat | 1, 180 aprobadas y dos esperas agotadas, `pytest_sandbox_tests_gui_test_assistant_scientific_rendering.py_tests_gui_test_assistant_matrix_rendering.py_t_184745.log`. |
| Presentación Qt nativa, DPR 1,25 | 1, 18 aprobadas y tres esperas agotadas, `pytest_sandbox_tests_gui_test_assistant_scientific_transcript.py_tests_gui_test_assistant_progressive_renderin_185149.log`. |
| Repetición en serie de paginación Qt offscreen | 0, tres aprobadas, `pytest_sandbox_tests_gui_test_assistant_progressive_rendering.py_185553.log`. |
| Repetición en serie de paginación Qt nativa | 0, tres aprobadas, `pytest_sandbox_tests_gui_test_assistant_progressive_rendering.py_185713.log`. |
| Regresión sintética O-I4 | 0, `pytest_sandbox_tests_gui_test_workbench_codex_science.py_185856.log`. |
| Ciclo documental y `git diff --check` | 0 y 0, `p1_math_lifecycle_185940.log`. |

Se conservan dos intentos de preparación con salida 1. En
`install_editable_184142.log`, pip intentó crear un entorno de
build que no disponía de sus dependencias offline. Se repitió
el mismo wrapper con `PIP_NO_INDEX=1` y
`PIP_NO_BUILD_ISOLATION=false`, usando el backend presente.
En `p1_math_overlay_verify_184558.log`, la extracción inicial
omitió el nombre del directorio raíz dentro del ZIP.
Se corrigió la ruta antes de cualquier escritura en `om_env`.

```powershell
python tools/agent/install_editable.py --no-deps
python tools/agent/run_monitored.py --label p1_math_head_env --review-after 45 --hard-timeout 120 -- python tools/agent/env_check.py
python tools/agent/run_tests.py --scope sandbox --maxfail 0 --paths tests/gui/test_assistant_scientific_rendering.py --timeout 120 -- -- -k 'test_baseline_scientific_scalars_render or test_native_worker_memory_limit_and_input_egress'
python tools/agent/run_monitored.py --label p1_math_head_probe --review-after 45 --hard-timeout 100 -- python notes/agent-runs/2026-11-29/p1-math/diagnose_renderer.py
python tools/agent/run_monitored.py --label p1_math_overlay_verify --review-after 45 --hard-timeout 120 -- python notes/agent-runs/2026-11-29/p1-math/restore_development_runtime.py verify dist/candidates/PyxCybSim-1.2.0-d1-jsonl-rc2/PyxCybSim-1.2.0-d1-jsonl-rc2-portable-win64.zip
python tools/agent/run_monitored.py --label p1_math_overlay_apply --review-after 45 --hard-timeout 120 -- python notes/agent-runs/2026-11-29/p1-math/restore_development_runtime.py apply dist/candidates/PyxCybSim-1.2.0-d1-jsonl-rc2/PyxCybSim-1.2.0-d1-jsonl-rc2-portable-win64.zip
python tools/agent/run_monitored.py --label p1_math_recovered_probe --review-after 45 --hard-timeout 100 -- python notes/agent-runs/2026-11-29/p1-math/diagnose_renderer.py
python tools/agent/run_tests.py --scope sandbox --maxfail 0 --paths tests/gui/test_assistant_scientific_rendering.py tests/gui/test_assistant_matrix_rendering.py tests/gui/test_assistant_scientific_transcript.py tests/gui/test_assistant_progressive_rendering.py tests/gui/test_workbench_llm_chat.py --timeout 960
python tools/agent/run_tests.py --scope sandbox --paths tests/test_build_math_native.py tests/test_release_candidate.py tests/test_documentary_repackaging.py tests/test_codex_agent.py tests/test_codex_jsonl_flow.py tests/test_codex_d1_recovery.py tests/test_experiment_spec_execution.py tests/test_experiment_spec_nonlinear_hybrid.py --timeout 240
python tools/agent/run_tests.py --scope sandbox --maxfail 0 --paths tests/gui/test_assistant_scientific_transcript.py tests/gui/test_assistant_progressive_rendering.py --timeout 280
python tools/agent/run_tests.py --scope sandbox --maxfail 0 --paths tests/gui/test_assistant_progressive_rendering.py --timeout 150 -- -- -k 'test_resident_image_limit_pages_forward_and_reverse or test_pending_edge_waits_for_admitted_math_range'
python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_codex_science.py --timeout 170
```

El carril Qt nativo establece `QT_QPA_PLATFORM=windows`
y `PYXCYBSIM_S3_QT_PLATFORM=windows`. El control de O-I4
usa el ejecutable oficial 0.167.1 y `PYXCYBSIM_OI4_P1C_REFERENCE`
con la referencia original del 25-11-2026. Los wrappers
aislaron los ajustes Qt y conservaron el antes y después.

El corpus verificó el render real de escalares, matrices, vectores y
expresiones compuestas. El control de aislamiento admitió 4 KiB
de memoria, denegó 512 MiB + 4 KiB y verificó la protección de entrada
y egress. Pasaron los negativos de preparación DACL, recurso ausente,
cancelación, comandos prohibidos y fallback. Los carriles de UI
conservaron el replay completo de 33 fórmulas. En las ejecuciones que
coincidieron temporalmente, los fallos de navegación progresiva se
produjeron en la espera de preparación del transcript, antes de la
aserción de paginación o del control de borde. Se preservaron ambas
salidas 1.

En procesos separados y en serie, las tres pruebas de paginación y
borde dieron 0 por carril. Ambas repeticiones emplearon el mismo
código, overlay y presupuestos de espera. El resultado acredita esa
cobertura en ejecución serial y conserva el límite observado al
solapar suites Qt.

La regresión O-I4 completó el turno mixto de 15 POST, los cuatro
casos LTI, el caso no lineal, la cancelación del Worker y la
selección estática bajo `untrusted`. Los cinco CSV coincidieron
byte a byte con P1-C. La exportación se conserva bajo
`p1-math/oi4-regression-export/`. OAuth e inferencia remota
registraron consumo cero.

## Dictamen y revisión

La revisión independiente confirmó la relación causal, el pin
V8/ICU, el cotejo separado de las 154 entradas instaladas y su
`RECORD`, el respaldo previo y la paridad binaria de los CSV.
El PASS cubre render positivo, controles de aislamiento y Qt
en el entorno de desarrollo recuperado. Quedan registradas las
esperas agotadas al solapar suites Qt y su repetición serial.
El resultado se limita a los ensayos y el `om_env` calificados.

Las huellas de los artefactos aceptados D1, D2-A y O-I3 se
verificaron al cierre. El cambio versionado consta del informe,
el enlace desde O-I4 y el estado del roadmap. D2-R y D2-L
mantienen su autorización independiente.
