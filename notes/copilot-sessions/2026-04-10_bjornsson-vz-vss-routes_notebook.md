Fecha: 2026-04-10  
Tema: bjornsson lti vss-vz rutas  
Objetivo: cerrar iteracion del notebook de estudio poblacional (healthy/OUD) para comparar Vss estructural (core) vs Vz aparente (extended absorbido) y extender a variantes SL, Q1W y Q4W.

Estado actual:
- Hecho:
  - Capa/modelo: `BjornssonBPNLTI` (LTI en coordenadas de cantidad) validado con realizaciones `core` y `extended`.
  - Capa/sim: smoke check nominal 24 h ejecutado (core + extended) sin errores.
  - Capa/study: sweeps jerarquico `root -> cohort -> MonteCarlo(subject)` con 2 cohortes y 100 sujetos por cohorte, total 200 casos.
  - Capa/metrics: calculo de `Vss` desde `core` y `Vz` desde pendiente terminal de `Cp(t)` en `extended`; tabla y graficas por cohorte.
  - Sensibilidad Vz: barrido de ventana terminal (0.60, 0.70, 0.75, 0.80, 0.85) agregado y ejecutado; resultados persistidos.
  - Variantes de ruta: Q1W y Q4W implementadas con la misma arquitectura sweeps; ejecucion completa sin fallos.
  - Estado de ejecucion: todas las celdas de codigo ejecutadas en orden (1..11), sin `FailedCase` en SL/Q1W/Q4W.
- Pendiente:
  - Revisar plausibilidad cientifica del gran incremento de `Vz` en Q1W y especialmente Q4W frente a SL (interpretacion terminal/absorcion).
  - Añadir resumen percentilar (P5/P50/P95) por `route x cohort` para reporte final.
- Problemas:
  - No hay errores computacionales en la corrida actual.
  - Riesgo de interpretacion: `Vz` es dependiente del perfil absorbido y de la politica de ventana terminal; no debe leerse como volumen estructural.

Contexto:
- Notebook:
  - `experiments/VdStudy/Vdis_BjiornssonFullPrel.ipynb`
- Archivos:
  - `pkmetrics/models_py/models/bjornssonLTI.py`
  - `pkmetrics/scenarios/sweeps.py`
  - `pkmetrics/scenarios/runners.py`
  - `pkmetrics/scenarios/engines/simulation_manager.py`
  - `pkmetrics/metrics/ltimetrics.py`
  - `.github/prompts/model-bjornsson-lti.prompt.md`
  - `.github/prompts/flow-sweeps.prompt.md`
  - `.github/prompts/copilot-brief-bjornsson-popstudy-notebook.md`

Restricciones:
- Unidades: mantener tiempo en `h`, cantidad en `mg`, volumen en `L`, flujo en `mg/h`; no reinterpretar unidades.
- Arquitectura: separar estructura del modelo (modulo) de administracion y poblacion (notebook/sweeps); no mover logica de covariables al modulo.
- Solver: conservar `SimSpec` y politica ZOH usada (`exact_pwconst` con `u_change_times`, `dt_base`, `max_step`) para reproducibilidad.
- Minimal diff: en la proxima iteracion, agregar solo celdas necesarias para reporte final (sin reescribir secciones previas).

Notas:
- Supuesto fijado: `Vss` se reporta como metrica estructural de `core`; `Vz` se estima desde `Cp(t)` terminal de `extended` (route-dependent).
- Validacion de integridad: 200/200 sujetos por ruta, 100 por cohorte, overrides soportados unicamente (`CL`, `Vc`, `Q3`, `V3`), trayectorias finitas, parametros positivos.
- Proximo paso minimo ejecutable: agregar una celda de resumen percentilar por `route x cohort` y una celda de export a CSV del resumen final.
