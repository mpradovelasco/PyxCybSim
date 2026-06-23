# PyxCybSim y OpenModelica: trayectorias de entrada, tablas externas y wrappers Modelica

**Fecha:** 2026-06-23  
**Contexto:** nota técnica de consulta sobre cómo una trayectoria de entrada generada en PyxCybSim puede conectarse a un modelo OpenModelica/Modelica mediante tablas externas y wrappers explícitos.

---

## 1. Idea central

La idea principal es:

> PyxCybSim no pasa un objeto Python directamente a Modelica. PyxCybSim materializa una señal temporal $u(t)$ como una tabla externa que un bloque Modelica puede leer durante la simulación.

Por tanto, la cadena conceptual no es:

```text
Python callable -> OpenModelica
```

sino:

```text
regimen / trayectoria PyxCybSim
        ↓
representación compilada de entrada
        ↓
fichero de tabla externo
        ↓
CombiTimeTable en un wrapper Modelica
        ↓
modelo Modelica real
```

---

## 2. Qué representa la entrada en PyxCybSim

En PyxCybSim, una entrada puede proceder de:

1. eventos de dosis clásicos: bolo, infusión, repeticiones;
2. una función de entrada $u(t)$;
3. una trayectoria por tramos ya compilada;
4. combinaciones de entradas continuas y saltos de estado.

La representación interna útil para simulación separa, conceptualmente:

```text
pw_times
pw_values
state_jumps
```

donde:

```text
pw_times
```

son los tiempos de cambio de una entrada por tramos;

```text
pw_values
```

son los valores de $u(t)$ en cada tramo;

```text
state_jumps
```

son saltos instantáneos de estado, por ejemplo un bolo administrado como incremento exacto de un compartimento.

Esta separación es importante porque no todo lo que PyxCybSim entiende como “regimen” se puede expresar como una única tabla de entrada continua. Un bolo exacto, por ejemplo, no es estrictamente una señal continua regular $u(t)$, sino un salto de estado. Para Modelica habría que decidir si se representa como:

1. salto/evento Modelica;
2. infusión muy corta;
3. condición inicial modificada;
4. lógica específica del wrapper.

Para la discusión actual, el caso más directo es una entrada continua o piecewise-constant que se puede escribir como tabla.

---

## 3. Qué espera Modelica/OpenModelica

Modelica no conoce el objeto Python de PyxCybSim. Un modelo Modelica puede leer una tabla externa mediante:

```modelica
Modelica.Blocks.Sources.CombiTimeTable
```

Este bloque toma una tabla donde:

- la primera columna es el tiempo;
- las columnas siguientes son señales;
- el bloque produce una o varias salidas `y[:]`;
- las salidas se conectan a entradas del modelo real.

Ejemplo conceptual:

```text
time   u
0      10
1      20
2      20
```

Esto representa una señal tabulada $u(t)$.

---

## 4. Por qué el CSV `time,value` puede no ser suficiente

Un CSV como:

```csv
time,value
0,10
1,20
2,20
```

es cómodo para Python, pandas o inspección humana. Sin embargo, no es necesariamente el formato más robusto para `CombiTimeTable(tableOnFile=true)`.

Para Modelica suele ser preferible el formato textual de tabla con cabecera Modelica, por ejemplo:

```text
#1
double u_in(3,2)
0 10
1 20
2 20
```

Este formato tiene información que el CSV simple no contiene explícitamente:

- el identificador de versión/formato `#1`;
- el nombre de la tabla dentro del fichero;
- el tipo numérico;
- el número de filas y columnas.

Por eso conviene distinguir dos writers:

```text
writer CSV general de PyxCybSim
writer específico para Modelica/CombiTimeTable
```

El writer específico para Modelica no sustituye necesariamente al CSV general. Su función es serializar la entrada en el formato que el backend Modelica va a leer sin ambigüedad.

---

## 5. Qué significa `double u_in(3,2)`

La línea:

```text
double u_in(3,2)
```

no es Python. Es una declaración de matriz dentro de un fichero de tabla leído por Modelica.

Se descompone así:

```text
double
```

tipo numérico de la matriz: números reales de doble precisión.

```text
u_in
```

nombre interno de la tabla dentro del fichero. Este nombre debe coincidir con el parámetro `tableName` del bloque `CombiTimeTable`.

```text
(3,2)
```

dimensiones de la matriz: 3 filas y 2 columnas.

Por tanto:

```text
#1
double u_in(3,2)
0 10
1 20
2 20
```

declara la matriz:

```text
[ [0, 10],
  [1, 20],
  [2, 20] ]
```

donde la columna 1 es el tiempo y la columna 2 es la señal.

---

## 6. Quién lee `double u_in(3,2)`

Lo lee el bloque Modelica `CombiTimeTable`, no PyxCybSim directamente.

Ejemplo conceptual:

```modelica
Modelica.Blocks.Sources.CombiTimeTable input_table(
    tableOnFile = true,
    fileName = inputFileName,
    tableName = "u_in",
    columns = {2}
);
```

El bloque hace lo siguiente:

1. abre el fichero indicado por `fileName`;
2. busca una tabla llamada `u_in`;
3. lee la matriz declarada en la cabecera;
4. usa la primera columna como tiempo;
5. usa la columna 2 como señal;
6. expone esa señal como `input_table.y[1]`.

Después el wrapper conecta:

```modelica
input_table.y[1]
```

a una entrada del modelo real.

---

## 7. Por qué hace falta un wrapper Modelica explícito

Normalmente no conviene modificar el modelo Modelica original. El modelo original puede ser un modelo científico complejo dentro de la librería CybSim, por ejemplo:

```text
CybSim.UseCases.Papers.PBPK.frmRyu2022.fullMod
```

Ese modelo debe permanecer como fuente científica. La conexión con PyxCybSim se hace en una capa externa.

Un wrapper Modelica explícito permite:

1. instanciar el modelo real;
2. instanciar uno o varios bloques `CombiTimeTable`;
3. conectar las salidas de las tablas a las entradas del modelo;
4. parametrizar `fileName` y `tableName`;
5. ejecutar muchos casos sin editar el modelo original.

Ejemplo esquemático:

```modelica
model WrappedFullModel
  parameter String inputFileName = "NoName";
  parameter String inputTableName = "u_in";

  CybSim.UseCases.Papers.PBPK.frmRyu2022.fullMod model;

  Modelica.Blocks.Sources.CombiTimeTable u_table(
    tableOnFile = true,
    fileName = inputFileName,
    tableName = inputTableName,
    columns = {2},
    smoothness = Modelica.Blocks.Types.Smoothness.ConstantSegments);

equation
  connect(u_table.y[1], model.u_in);
end WrappedFullModel;
```

Este wrapper no cambia la semántica del modelo original. Solo define cómo se alimenta con señales externas.

---

## 8. Papel de `fileName` y `tableName`

El wrapper puede declarar:

```modelica
parameter String inputFileName;
parameter String inputTableName;
```

y pasarlos desde OpenModelica mediante overrides de simulación.

Ejemplo conceptual:

```text
case_0001:
  inputFileName = ".../case_0001/inputs.txt"
  inputTableName = "u_in"

case_0002:
  inputFileName = ".../case_0002/inputs.txt"
  inputTableName = "u_in"
```

Esto evita regenerar el wrapper para cada caso. El wrapper es el mismo; lo que cambia es el fichero externo que contiene la trayectoria.

---

## 9. Por qué puede haber varios ficheros

En un estudio batch hay muchos casos:

```text
case_0001
case_0002
case_0003
...
```

Cada caso puede tener:

- parámetros distintos;
- condiciones iniciales distintas;
- trayectorias de entrada distintas;
- tiempos de administración distintos;
- escalados de dosis distintos.

Por eso, lo más robusto suele ser tener una carpeta por caso:

```text
artifacts/modelica_inputs/
  case_0001/
    inputs.txt
  case_0002/
    inputs.txt
  case_0003/
    inputs.txt
```

El wrapper puede ser común a todos los casos, pero los ficheros de entrada son específicos de cada caso.

---

## 10. Alternativas para organizar las tablas externas

### 10.1 Un fichero por caso y por señal

Ejemplo:

```text
case_0001/u_c.txt
case_0001/u_dep.txt
```

Contenido de `u_c.txt`:

```text
#1
double u_c(3,2)
0 10
1 20
2 20
```

Contenido de `u_dep.txt`:

```text
#1
double u_dep(3,2)
0 0
1 5
2 0
```

Ventajas:

- muy explícito;
- cada señal está separada;
- fácil de depurar.

Inconvenientes:

- muchos ficheros;
- más rutas que pasar al wrapper;
- más probabilidad de errores de sincronización.

---

### 10.2 Un fichero por caso con varias tablas

Ejemplo:

```text
#1
double u_c(3,2)
0 10
1 20
2 20

double u_dep(3,2)
0 0
1 5
2 0
```

Aquí el mismo fichero contiene dos tablas: `u_c` y `u_dep`.

Ventajas:

- menos ficheros;
- cada tabla conserva nombre propio;
- varias señales pueden compartir carpeta de caso.

Inconvenientes:

- requiere varios bloques `CombiTimeTable` si se leen como tablas separadas;
- hay que asegurar que cada `tableName` sea único.

---

### 10.3 Un fichero por caso con una tabla multicolumna

Ejemplo:

```text
#1
double u_inputs(3,3)
0 10 0
1 20 5
2 20 0
```

Interpretación:

```text
columna 1 = time
columna 2 = u_c
columna 3 = u_dep
```

El wrapper puede declarar:

```modelica
Modelica.Blocks.Sources.CombiTimeTable u_table(
    tableOnFile = true,
    fileName = inputFileName,
    tableName = "u_inputs",
    columns = {2, 3});
```

Entonces:

```modelica
u_table.y[1] = u_c
u_table.y[2] = u_dep
```

Ventajas:

- un solo fichero por caso;
- una sola tabla;
- una sola base temporal común;
- buen encaje para entradas vectoriales $u(t)$.

Inconvenientes:

- todas las señales deben estar representadas sobre una malla temporal común;
- si cada señal tiene discontinuidades distintas, hay que construir la unión de todos los tiempos de cambio.

Esta suele ser la opción más recomendable para PyxCybSim cuando las entradas pertenecen al mismo modelo y al mismo caso.

---

## 11. Interpolación y discontinuidades

Una cuestión crítica es cómo se interpreta la tabla entre dos puntos.

Para reproducir una entrada piecewise-constant generada por PyxCybSim, debe evitarse que Modelica interpole linealmente si la semántica real es de orden cero.

Hay dos estrategias:

### Estrategia A: usar `ConstantSegments`

En el wrapper:

```modelica
smoothness = Modelica.Blocks.Types.Smoothness.ConstantSegments
```

Esto indica que la señal debe tratarse como constante por tramos.

### Estrategia B: duplicar puntos alrededor de discontinuidades

Para una señal que cambia de 10 a 20 en `t = 1`, se puede escribir:

```text
0.0 10
1.0 10
1.0 20
2.0 20
```

Esta estrategia es más explícita, pero puede ser delicada por tiempos repetidos y tolerancias del solver.

Para PyxCybSim, la estrategia preferible suele ser:

```text
CombiTimeTable con smoothness = ConstantSegments
```

junto con una tabla construida a partir de los tiempos de cambio de `CompiledInputs`.

---

## 12. Relación con bolos y saltos de estado

No todos los eventos de PyxCybSim se deben convertir directamente en `CombiTimeTable`.

Un bolo representado como salto de estado:

```text
A_c(t0+) = A_c(t0-) + D
```

no es exactamente una entrada continua ordinaria. Si se quiere trasladar a Modelica, hay varias opciones:

1. convertir el bolo en una infusión muy corta;
2. introducir una ecuación/evento en el wrapper;
3. modificar condiciones iniciales si el bolo ocurre en `t = 0`;
4. soportar explícitamente eventos de salto en una futura capa Modelica.

La conversión a infusión corta puede ser útil para ejecución práctica, pero cambia la semántica exacta. Debe estar declarada, no escondida.

---

## 13. Cadena completa recomendada

La cadena conceptual completa sería:

```text
PyxCybSim regimen / trajectory
        ↓
CompiledInputs
  pw_times, pw_values, state_jumps
        ↓
Modelica input writer
  case_0001/inputs.txt
        ↓
Wrapper Modelica
  CombiTimeTable(
      tableOnFile = true,
      fileName = inputFileName,
      tableName = inputTableName
  )
        ↓
OpenModelica simulation
        ↓
result .mat / dataframe / ExternalSimulationOutcome
        ↓
PyxCybSim datasets / metrics
```

La regla de separación es:

- PyxCybSim define el estudio, las entradas y la orquestación.
- Modelica ejecuta el modelo físico/científico.
- El wrapper adapta el mundo de tablas externas al modelo Modelica.
- Los resultados vuelven a PyxCybSim como trayectorias y metadatos.

---

## 14. Qué artefactos hay en esta integración

| Artefacto | Propietario | Función | Cambia por caso |
|---|---|---|---|
| Modelo Modelica original `.mo` | CybSim / usuario | Modelo científico | No |
| Wrapper Modelica `.mo` | PyxCybSim o plantilla manual | Adaptar entradas externas al modelo | Normalmente no |
| Tabla externa `.txt` / `.mat` | PyxCybSim | Materializar $u(t)$ | Sí |
| Parámetros `fileName` / `tableName` | PyxCybSim/OpenModelica | Seleccionar tabla para el caso | Sí |
| Resultado `.mat` / tabla de salida | OpenModelica | Resultado de simulación | Sí |
| Outcome PyxCybSim | PyxCybSim | Resultado normalizado para datasets/métricas | Sí |

---

## 15. Sobre dónde se guarda el wrapper

Con los fuentes disponibles en el bundle actual no puedo afirmar que exista ya un contrato implementado y estable para guardar wrappers `.mo` generados automáticamente.

Lo que sí aparece en los fuentes disponibles es la capa `core/models_mo`, centrada todavía en FMU/exportación y herramientas de inspección. En esa capa, los FMUs se ubican bajo:

```text
models_mo/models/
```

y, para exportación FMU, aparece como destino por defecto:

```text
models_mo/models/fmu
```

o, en la organización más reciente del paquete, conceptualmente:

```text
core/models_mo/models/fmu
```

según cómo se resuelva la raíz del proyecto en la versión concreta.

Para wrappers `.mo`, mi recomendación de contrato sería distinguir dos tipos de artefacto:

### 15.1 Wrappers fuente, versionables

Wrappers escritos o mantenidos como plantillas estables:

```text
core/models_mo/wrappers/
  wrapped_fullMod_combitimetable.mo
  wrapped_<model>_<interface>.mo
```

Ventajas:

- versionables en Git;
- revisables;
- apropiados cuando el wrapper es parte del contrato estable de integración.

### 15.2 Wrappers generados por ejecución, no necesariamente versionables

Wrappers creados automáticamente para una corrida o estudio concreto:

```text
artifacts/modelica_wrappers/
  <study_id>/
    Wrapped_<model>_<hash>.mo
```

o bien:

```text
artifacts/modelica_runs/
  case_0001/
    wrapper.mo
    inputs.txt
    result.mat
```

Ventajas:

- máxima trazabilidad por ejecución;
- no ensucia el árbol fuente;
- permite que cada caso tenga wrapper/input/result autocontenidos.

### 15.3 Recomendación práctica

Para PyxCybSim, propondría este criterio:

```text
core/models_mo/wrappers/
```

para wrappers genéricos, revisables y estables;

```text
artifacts/modelica_runs/<study_or_case>/
```

para wrappers materializados automáticamente durante una ejecución.

Esto mantiene la separación entre:

- código fuente reutilizable;
- artefactos derivados;
- datos específicos de simulación.

---

## 16. Recomendación concreta de diseño

La recomendación más limpia para el diseño actual es:

1. Representar las entradas PyxCybSim como `CompiledInputs`.
2. Escribir un writer específico para Modelica/CombiTimeTable.
3. Preferir un fichero por caso con una tabla multicolumna cuando las entradas compartan tiempo.
4. Usar `smoothness = ConstantSegments` para entradas piecewise-constant.
5. Pasar `fileName` y `tableName` por override.
6. Mantener el modelo Modelica original sin modificar.
7. Usar un wrapper Modelica explícito como adaptador.
8. Guardar wrappers fuente estables bajo `core/models_mo/wrappers/`.
9. Guardar wrappers generados y tablas de caso bajo `artifacts/modelica_runs/`.

---

## 17. Ejemplo mínimo completo

### Fichero de entrada

```text
#1
double u_inputs(3,3)
0 10 0
1 20 5
2 20 0
```

### Wrapper conceptual

```modelica
model WrappedModelWithInputs
  parameter String inputFileName = "inputs.txt";
  parameter String inputTableName = "u_inputs";

  MyLibrary.MyModel model;

  Modelica.Blocks.Sources.CombiTimeTable u_table(
    tableOnFile = true,
    fileName = inputFileName,
    tableName = inputTableName,
    columns = {2, 3},
    smoothness = Modelica.Blocks.Types.Smoothness.ConstantSegments);

equation
  connect(u_table.y[1], model.u_c);
  connect(u_table.y[2], model.u_dep);
end WrappedModelWithInputs;
```

### Ejecución conceptual

```text
simulate(
  WrappedModelWithInputs,
  override = {
    inputFileName = ".../case_0001/inputs.txt",
    inputTableName = "u_inputs"
  }
)
```

---

## 18. Resumen final

La frase:

```text
PyxCybSim trajectory object
    -> tabla externa por caso
    -> wrapper Modelica explícito
    -> CombiTimeTable(tableOnFile=true)
    -> parámetro fileName/tableName pasado por -override
    -> señal conectada por el wrapper al modelo
```

significa:

> PyxCybSim calcula o compila una señal de entrada $u(t)$, la escribe a disco como una tabla que Modelica puede leer, ejecuta un wrapper que contiene `CombiTimeTable`, selecciona la tabla concreta mediante parámetros de simulación y conecta la salida del bloque de tabla a la entrada del modelo Modelica real.

El objeto primario en PyxCybSim es la trayectoria. El objeto primario para Modelica es la tabla. El wrapper es el adaptador explícito entre ambos mundos.
