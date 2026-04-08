

# Ayuda uso de notebooks en VS Code con Copilot



Los **prompt files** se invocan como **slash commands** (`/...`), mientras que `@...` se usa para **chat participants** como `@workspace`. Además, las instrucciones de `.github/copilot-instructions.md` se aplican automáticamente en el workspace, y los prompt files se invocan manualmente. También puedes escribir `/` en el chat para ver la lista de prompts y skills disponibles. [Visual Studio Code+3Visual Studio Code+3Visual Studio Code+3](https://code.visualstudio.com/docs/copilot/customization/prompt-files?utm_source=chatgpt.com)

Regla práctica
--------------

Usa normalmente esta combinación:

*   **1 prompt de modelo** cuando el notebook esté claramente centrado en Straube
*   **1 prompt de workflow**
*   **0 o 1 overlay**
*   **0 o 1 action prompt** si quieres controlar la iteración

Secuencia típica:

```
/model-straube-lti
/flow-sim-lti
/action-start
```

y luego:

```
/action-extend
```

1\. Notebook inicial StraubeLTI desde modelo/sistema
----------------------------------------------------

```
/model-straube-lti
/flow-model-lti
/action-start

Create starter cells to define the linear Straube model, build the realized system, and run a first baseline simulation.
```

Úsalo cuando quieras trabajar cerca de `LinModel` / `LinSystem`.

2\. Notebook inicial StraubeNL desde modelo/sistema
---------------------------------------------------

```
/model-straube-nl
/flow-model-nl
/action-start

Create starter cells to define the nonlinear Straube model, build the realized system, and run a first baseline simulation.
```

3\. Notebook basado en `simulation_manager` lineal
--------------------------------------------------

```
/model-straube-lti
/flow-sim-lti
/action-start

Create starter cells for a linear experiment using simulation_manager, with explicit simulation settings and a compact first plot.
```

Úsalo cuando el centro del trabajo sea la capa de ejecución, no la construcción manual del sistema.

4\. Notebook basado en `simulation_manager` no lineal
-----------------------------------------------------

```
/model-straube-nl
/flow-sim-nl
/action-start

Create starter cells for a nonlinear experiment using the simulation manager workflow, preserving current project conventions.
```

5\. Híbrido / split
-------------------

```
/flow-sim-hybrid
/action-start

Create starter cells for a hybrid Straube experiment using the hybrid simulation workflow.
```

Aquí no hace falta fijar modelo si el notebook ya deja claro el caso híbrido.

6\. Varios puntos de operación
------------------------------

```
/model-straube-lti
/flow-sim-lti
/overlay-op
/action-extend

Extend the current notebook with several operating points and a compact comparison of responses.
```

El overlay solo orienta la forma del experimento; la capa la sigue fijando `flow-sim-lti`.

7\. Barrido jerárquico de bajo nivel
------------------------------------

```
/flow-sweeps
/overlay-hierarchy
/action-start

Create starter cells to define a hierarchical sweep structure with clear separation between case definition and execution.
```

Úsalo cuando quieras trabajar con `sweeps` y `runners`, no con la Study API.

8\. Cohortes, sujetos, terapias, dose events y datasets
-------------------------------------------------------

```
/flow-datasets
/overlay-hierarchy
/action-start

Create starter cells for an experiment with multiple cohorts, subjects, and therapies, including dose events, simulation, and dataset-oriented outputs.
```

Este es el flujo natural para experimentos poblacionales estructurados con salida tabular.

9\. Estudio declarativo de alto nivel
-------------------------------------

```
/flow-study
/overlay-hierarchy
/action-start

Create starter cells for a declarative high-level study with multiple cohorts, subjects, and therapies.
```

Úsalo cuando quieras que la estructura experimental viva en la capa de estudio, no en código de bajo nivel.

10\. Preparación de dataset para PKNCA
--------------------------------------

```
/flow-pknca
/action-start

Create starter cells to prepare a PKMetrics dataset suitable for later PKNCA use, with explicit assumptions and no unnecessary refactoring.
```

11\. Métricas LTI
-----------------

```
/model-straube-lti
/flow-metrics-lti
/action-start

Create starter cells to compute baseline LTI metrics from the current system and organize the results clearly.
```

12\. Añadir solo resultados y presentación
------------------------------------------

```
/overlay-results
/action-extend

Extend the current notebook with compact result presentation cells: summary tables, concise plots, and short interpretive markdown.
```

Muy útil al final, cuando no quieres tocar la estructura principal.

13\. Ampliar un notebook ya empezado
------------------------------------

```
/action-extend

Extend the current notebook consistently with the previous cells. Reuse imports, naming, and assumptions already present.
```

Este será probablemente el que más uses.

14\. Refactorizar una sección concreta del notebook
---------------------------------------------------

```
/action-refactor-section

Refactor only the simulation setup section to make it clearer and more reusable, without changing behavior.
```

15\. Revisar un notebook que falla computacionalmente
-----------------------------------------------------

```
/review-failing-nb

Review the full notebook, identify the first causal failure path, and propose the smallest coherent fix.
```

Este workflow está pensado para revisar **todo el notebook**, aunque haya varias capas implicadas.

16\. Revisar un notebook que corre pero “no cuadra” científicamente
-------------------------------------------------------------------

```
/review-domain-nb

Review the full notebook for physiological-pharmacokinetic plausibility. Use the attached behavior note as expert guidance.
```

Aquí es donde tiene más sentido que tú adjuntes tu documento de comportamiento o directrices.

Tres hábitos que te van a ahorrar tiempo
----------------------------------------

Primero, pide casi siempre **starter cells** antes de pedir un notebook completo.  
Segundo, para crecer por iteraciones, usa `action-start` una vez y luego `action-extend`.  
Tercero, cuando el problema cruza varias capas, **no fuerces** `flow-model-*` o `flow-sim-*`; usa directamente `review-failing-nb` o `review-domain-nb`.
