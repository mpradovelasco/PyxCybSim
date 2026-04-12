Objetivo: Ajustar el calculo de Vztrue para seleccionar la rama activa mas lenta en casos con multiples ramas activas en flip-flop, y confirmar coherencia en SL, Q1W y Q4W.

Hecho:
- Se modifico la funcion `estimate_vz_true_ltimetrics` en el notebook de estudio para:
  - evaluar solo ramas activas (fraccion > 0),
  - detectar flip-flop por rama con `detect_flipflop_matrix`,
  - elegir la rama flip-flop activa con menor `ka` (mas lenta),
  - calcular `Vztrue` con `Vz_flipflop_matrix(..., depot_idx=...)` para esa rama,
  - mantener `Vz_no_flipflop_matrix` cuando no hay flip-flop.
- Se reejecutaron las celdas de preparacion, estudio principal y rutas (SL, Q1W, Q4W) sin errores.
- Validacion cuantitativa:
  - `Vztrue` y `Vztrue_over_Vss` quedaron sin NaN en `df` y en todas las rutas (`sl`, `q1w`, `q4w`).
  - `summary_routes` mostro medianas finitas y coherentes para `Vztrue` por ruta/cohorte.

Pendiente:
- Ningun ajuste tecnico pendiente para esta peticion.
- Opcional: si se desea, agregar una nota metodologica corta en markdown explicando por que en multi-rama flip-flop se selecciona la rama activa mas lenta.

Archivos:
- experiments/VdStudy/Vdis_BjiornssonFullPrel.ipynb
- notes/copilot-sessions/2026-04-10_bjornsson-vz-vss-routes_notebook.md

Restricciones:
- Minimal diff (solo cambio puntual de logica en la funcion de Vztrue).
- Preservar API y flujo del notebook.
- Preservar unidades y comportamiento numerico de Vss/Vz existentes; solo corregir criterio de seleccion de rama para Vztrue en multi-rama flip-flop.
