# Terminales inteligentes IA



# AI Shell en PKMetrics: guía completa de uso en PowerShell

Este documento describe el uso avanzado de los comandos de `ai-shell` dentro del proyecto PKMetrics.

El objetivo es proporcionar una **capa de inteligencia en terminal** para:

- debugging de simulaciones
- análisis de errores (Python, OpenModelica, FMU)
- inspección de modelos y código
- automatización de tareas en PowerShell

---

# 1. Arquitectura de uso

En PKMetrics se recomienda separar claramente:

## VS Code + Copilot
- generación de código
- notebooks
- refactorización

## PowerShell + ai-shell
- ejecución
- debugging
- análisis de errores
- operaciones sobre el repo

---

# 2. Comandos disponibles

| Comando     | Uso principal |
|------------|-------------|
| `ask`       | consulta general |
| `explain`   | análisis de errores |
| `ai-status` | diagnóstico del entorno |
| `ask-file`  | análisis de código |
| `ask-last`  | análisis del último comando |
| `ask-cmd`   | generación de comandos |

---

## 2.1 Comando base: `ask`

Consulta general al modelo.

```powershell
ask "what does this function do?"
````

### Uso en PKMetrics

*   dudas sobre modelos
*   preguntas de diseño
*   ayuda rápida en scripting

* * *

## 2.2 `explain` → debugging de errores
====================================

El comando más importante para ejecución.

Ejemplos
--------

```
python run_sim.py 2>&1 | explain
```

```
Get-Content logs\simulation.log | explain
```

```
explain "OpenModelica failed to build FMU"
```

Qué devuelve
------------

*   causa probable
*   pasos de diagnóstico
*   solución sugerida

Casos típicos en PKMetrics
--------------------------

### 🔹 OpenModelica / FMU

```
Get-Content sim_output\om_log.txt | explain
```

### 🔹 Python (PBPK / modelos)

```
pytest 2>&1 | explain
```

### 🔹 errores numéricos

*   divergencia
*   NaN
*   overflow

* * *

## 2.3 `ai-status` → diagnóstico del entorno
=========================================

```
ai-status
```

Muestra
-------

*   backend activo (`mock` / `aider`)
*   modelo (`AIDER_MODEL`)
*   API keys detectadas
*   ruta del repo
*   disponibilidad de `aider`

Uso típico
----------

*   onboarding de usuarios
*   debugging de configuración
*   verificación de entorno

* * *

## 2.4 `ask-file` → análisis de código
===================================

Permite analizar un fichero completo.

Ejemplos
--------

```
ask-file .\models_py\linmodels.py "Explain this model"
```

```
ask-file .\scenarios\runners.py "Describe execution flow"
```

Uso en PKMetrics
----------------

### 🔹 modelos

```
ask-file .\models_py\linmodels.py "Explain system structure"
```

### 🔹 simulación

```
ask-file .\scenarios\engines\simulation_manager.py "Explain solver design"
```

### 🔹 métricas

```
ask-file .\metrics\moments.py "Explain MRT computation"
```

Limitación
----------

*   máximo ~200 KB
*   para ficheros grandes → usar fragmentos o Copilot

* * *

## 2.5 `ask-last` → análisis del último comando
============================================

```
pytest
ask-last
```

Qué analiza
-----------

*   último comando
*   código de salida
*   último error

Uso típico
----------

*   debugging rápido
*   análisis sin copiar logs

Ejemplo en PKMetrics
--------------------

```
python run_sim.py
ask-last
```

* * *

## 2.6 `ask-cmd` → generación de comandos
======================================

```
ask-cmd "find all FMU files and list sizes"
```

Uso en PKMetrics
----------------

### 🔹 datos

```
ask-cmd "list all .mat files in data folder"
```

### 🔹 outputs

```
ask-cmd "find largest files in sim_output"
```

### 🔹 notebooks

```
ask-cmd "list notebooks modified this week"
```

* * *

# 3. Flujos de trabajo recomendados
==================================

## 3.1 Debugging de simulación
---------------------------

```
python run_sim.py 2>&1 | explain
```

o:

```
python run_sim.py
ask-last
```

* * *

## 3.2 Análisis de modelo
----------------------

```
ask-file .\models_py\linmodels.py "Explain assumptions"
```

* * *

## 3.3 Revisión de resultados
--------------------------

```
Get-Content logs\output.log | explain
```

* * *

## 3.4 Operaciones sobre el repo
-----------------------------

```
ask-cmd "find all FMU files"
```

* * *

## 3.5 Buenas prácticas
=====================

✔️ Usar `.aiderignore`
----------------------

Excluir:

```
*.mat
*.fmu
*.h5
sim_output/
data/
```

* * *

✔️ Usar pipes con `explain`
---------------------------

```
command 2>&1 | explain
```

* * *

✔️ Mantener separación de responsabilidades
-------------------------------------------

*   Copilot → código
*   ai-shell → ejecución

* * *

✔️ Evitar contexto excesivo
---------------------------

*   no pasar ficheros grandes
*   usar preguntas concretas

* * *

# 4. Integración en el proyecto
===============================

Scripts en:

```
ai-shell/bin/
```

Funciones en perfil PowerShell.

* * *

# 5. Ejemplo completo real
==========================

```
# Ejecutar simulación
python run_sim.py 2>&1 | tee out.log

# Analizar error
Get-Content out.log | explain

# Revisar modelo
ask-file .\models_py\linmodels.py "Check correctness"

# Ver estado entorno
ai-status

# Buscar archivos relevantes
ask-cmd "find all simulation outputs"
```

* * *

# 6. Conclusión

El sistema `ai-shell` convierte la terminal en una:

🧠 capa inteligente de ejecución
--------------------------------
especialmente útil en:

*   workflows científicos
*   simulación farmacocinética
*   modelos complejos

Complementa perfectamente:

*   VS Code
*   Copilot
*   notebooks


# 7. Evolución futura (opcional)
================================

Posibles extensiones:

*   integración con outputs de PKMetrics
*   análisis automático de datasets
*   comandos específicos PBPK
*   validación de resultados fisiológicos





