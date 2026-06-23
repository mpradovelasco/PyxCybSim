# Comparacion del wrapper Direct OM para `biCmpPK`

Este documento resume el wrapper de conexion usado por el tutorial
`experiments/tutorial/direct_om_bicmpk_dose_override_demo.py` antes y despues
de corregir el fallo producido al intentar sobrescribir `desk.Dose.miV`.

El objetivo es documentar el caso para el libro: el notebook es solo una capa
fina de llamada y visualizacion; el contrato real se construye en el script
Python mediante `OMExternalCaseSpec` y se ejecuta a traves del backend Direct
OpenModelica.

## Diagnostico

La version fallida trataba `desk.Dose.miV` como si fuera un parametro
sobrescribible por OpenModelica:

```text
-override desk.Dose.miV=375
-override desk.Dose.miV=750
```

Sin embargo, en el modelo externo CybSim, `desk.Dose.miV` es un `input Real`
del bloque `CybSim.ModelBuilding.Operation.operatingInp`, no un parametro
modificable. El codigo generado por OpenModelica incluye la ecuacion:

```modelica
desk.Dose.miV = 5.0 * desk.Weight.oV
```

Y el log de OpenModelica para la version fallida indicaba:

```text
It is not possible to override the following quantity: desk.Dose.miV
It seems to be structural, final, protected or evaluated or has a non-constant binding.
```

Por tanto, los dos casos tenian entradas declarativas distintas en PyxCybSim,
pero OpenModelica no aplicaba esas asignaciones a la simulacion efectiva. El
resultado visual eran curvas superpuestas.

## Se uso un wrapper Modelica explicito?

No. En este caso no se uso ni se genero un wrapper Modelica explicito.

La palabra "wrapper" en este documento se refiere al wrapper de conexion del
lado Python: el codigo que construye `OMExternalCaseSpec`, lo baja a una
peticion Direct OM y finalmente llama a OpenModelica con `simulate(...)`.

El modelo simulado en ambas versiones es directamente:

```text
CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK
```

Es decir, el script no simula una clase intermedia como:

```text
SomeWrapper.biCmpPKDoseInput
```

ni carga un paquete Modelica especifico bajo `core/models_mo/wrappers/biCmpPK/`.
Tampoco modifica fuentes bajo `CybSim/`.

La version corregida sigue usando el modelo CybSim original. La correccion
consiste en cambiar el contrato de override desde un input no modificable
(`desk.Dose.miV`) a un parametro changeable del mismo bloque de operacion
(`desk.Dose.m`).

## Que es un wrapper Modelica en este contexto?

Un wrapper Modelica explicito es una clase Modelica adicional que instancia el
modelo externo real y declara como se conectan fuentes externas, tablas,
parametros auxiliares o adaptadores a sus conectores.

Un ejemplo conceptual seria:

```modelica
model biCmpPKDoseInputWrapper
  parameter String inputFileName;
  parameter String inputTableName = "dose_table";

  Modelica.Blocks.Sources.CombiTimeTable dose(
    tableOnFile = true,
    fileName = inputFileName,
    tableName = inputTableName
  );

  CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK model(
    desk.Dose.inFlow = true
  );
equation
  connect(dose.y[1], model.desk.Dose.si);
end biCmpPKDoseInputWrapper;
```

Este ejemplo ilustra la idea, no es una clase existente ni validada en el
repositorio. La clase wrapper pasaria a ser el `modelica_class` simulado por
OpenModelica. PyxCybSim no estaria asignando directamente `desk.Dose.miV` por
`-override`; estaria seleccionando ficheros/parametros del wrapper y el wrapper
conectaria una fuente Modelica al conector adecuado.

## Cuando se usa o se genera un wrapper Modelica?

En el contrato actual del repositorio hay que distinguir tres niveles:

1. Sin wrapper Modelica.

   Es el caso de `direct_om_bicmpk_dose_override_demo.py`. PyxCybSim simula una
   clase Modelica ya existente y usa `parameter_overrides` para pasar
   `simflags="-override ..."`. Esto solo sirve para parametros o start values
   que OpenModelica pueda modificar.

2. Wrapper Modelica explicito y versionado.

   Es el caso del smoke `direct_om_combitimetable_wrapper_demo.py`, que usa:

   ```text
   core/models_mo/wrappers/CombiTimeTableSmoke/package.mo
   CombiTimeTableSmoke.TableSignal
   ```

   Ese wrapper es fuente Modelica explicita, revisable y estable. No se genera
   automaticamente durante la ejecucion. El script prepara tablas
   `modelica_text`, construye overrides para parametros String del wrapper
   (`inputFileName`, `inputTableName`) y simula la clase wrapper.

3. Preparacion de tablas de entrada.

   `core/models_mo/om_input_trajectories.py` puede preparar ficheros de tabla y
   construir overrides para parametros del wrapper mediante:

   ```python
   prepare_om_input_trajectory_files(...)
   build_om_input_trajectory_parameter_overrides(...)
   ```

   Pero esa capa no genera por si sola una nueva clase Modelica arbitraria. Solo
   prepara artefactos que un wrapper explicito debe declarar y consumir.

Por tanto, el contrato implementado hoy no es "PyxCybSim genera wrappers
Modelica para cualquier modelo". El contrato probado es mas estrecho:

- si se necesita alimentar una trayectoria externa, debe existir un wrapper
  Modelica explicito que declare los parametros de fichero/tabla y conecte la
  fuente al modelo;
- PyxCybSim puede preparar la tabla y pasar los nombres de fichero/tabla como
  overrides;
- la simulacion se hace sobre la clase wrapper, no sobre la clase original sin
  modificar.

## Por que hace falta un wrapper Modelica?

OpenModelica no convierte automaticamente una variable interna o un input local
en un parametro modificable por `-override`.

`-override` es adecuado para valores declarados como parametros o start values
modificables. En cambio, una entrada Modelica necesita una ecuacion que la
alimente:

- una constante;
- una fuente `Modelica.Blocks.Sources.*`;
- una tabla `CombiTimeTable`;
- una conexion desde otro componente;
- o una modificacion estructural explicita en una clase wrapper.

El wrapper Modelica es el lugar donde esa conexion se vuelve declarativa,
visible y revisable. Evita que PyxCybSim reescriba fuentes externos de forma
oculta o intente compensar en runtime una declaracion que OpenModelica no puede
sobrescribir.

## Habria resuelto el caso fallido sin cambiar la variable de conexion?

Depende de que se entienda por "cambiar la variable de conexion".

Un wrapper Modelica podria haber resuelto el problema si se hubiera creado un
wrapper especifico para `biCmpPK` que alimentara explicitamente la entrada de
dosis del bloque `desk.Dose`, por ejemplo mediante una fuente constante o una
`CombiTimeTable`. En ese escenario, el concepto cientifico seguiria siendo
"alimentar la dosis por la entrada de dosis", y el valor podria seguir
representando 375 frente a 750.

Pero eso no habria hecho valido el comando antiguo:

```text
-override desk.Dose.miV=375
```

`desk.Dose.miV` seguiria sin ser un parametro overridable de la clase original.
La solucion con wrapper cambiaria el contrato de ejecucion:

- se simularia una clase wrapper, no directamente `biCmpPK`;
- el wrapper declararia como se alimenta la senal de dosis;
- los overrides pasarian a parametros del wrapper, por ejemplo `inputFileName`,
  `inputTableName` o un parametro escalar propio del wrapper;
- el modelo original quedaria instanciado dentro del wrapper.

Eso podria ser correcto para una demostracion de trayectoria de entrada o de
conexion Modelica explicita. Para este tutorial concreto, que pretende ser un
smoke de override escalar Direct OM y no una prueba de consumo de trayectoria,
era una solucion mas invasiva que la necesaria.

La correccion aplicada conserva el camino directo:

```text
PyxCybSim case -> OMExternalCaseSpec -> simulate(biCmpPK, simflags="-override ...")
```

y cambia solo el simbolo sobrescrito para que apunte a un parametro changeable:

```text
desk.Dose.m
```

Asi se evita ocultar el fallo original y se mantiene clara la distincion:

- `desk.Dose.miV`: variable/input del modelo, documentada como contexto;
- `desk.Dose.m`: parametro del bloque de operacion, usado como override
  efectivo;
- wrapper Modelica explicito: no usado en este demo, necesario solo si se quiere
  conectar una fuente externa a una entrada del modelo.

## Wrapper fallido

La version fallida usaba una unica constante de override:

```python
MODEL_CLASS = "CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK"
DOSE_PARAMETER = "desk.Dose.miV"
REQUESTED_OUTPUT_VARIABLE = "central.c[chemicals.MD]"
LEGACY_OUTPUT_VARIABLE = "central.c[lvchems.MD]"
OUTPUT_ALIAS = "central_MD"
START_TIME = 0.0
STOP_TIME = 86400.0
NUMBER_OF_INTERVALS = 100
DOSE_CASES: tuple[tuple[str, float], ...] = (
    ("dose_5x75", 5.0 * 75.0),
    ("dose_10x75", 10.0 * 75.0),
)
```

El wrapper de conexion construia los casos externos asi:

```python
def build_cases(
    *,
    cybsim_package: Path,
    stop_time: float = STOP_TIME,
    number_of_intervals: int = NUMBER_OF_INTERVALS,
    output_variable: str = REQUESTED_OUTPUT_VARIABLE,
    requested_output_available: bool = True,
) -> tuple[OMExternalCaseSpec, ...]:
    """Build the two explicit direct OM scalar override cases."""

    variable = OMVariableRequest(
        name=output_variable,
        alias=OUTPUT_ALIAS,
        role="output",
        required=True,
        unit_source="unknown",
        provenance={
            "requested_name": REQUESTED_OUTPUT_VARIABLE,
            "actual_name": output_variable,
            "legacy_name": LEGACY_OUTPUT_VARIABLE,
            "requested_output_available": requested_output_available,
        },
    )
    return tuple(
        OMExternalCaseSpec(
            case_id=case_id,
            modelica_class=MODEL_CLASS,
            variables=(variable,),
            start_time=START_TIME,
            stop_time=stop_time,
            number_of_intervals=number_of_intervals,
            time_unit="s",
            parameter_overrides={DOSE_PARAMETER: dose_value},
            cybsim_package=cybsim_package,
            load_cybsim=True,
            require_class_exists=True,
            query_variable_metadata=False,
            use_modelica_default_units=True,
            label=case_id,
            metadata={
                "demo": "direct_om_bicmpk_dose_override_demo",
                "classification": DEMO_CLASSIFICATION,
                "dose_parameter": DOSE_PARAMETER,
                "dose_value": dose_value,
                "requested_output_variable": REQUESTED_OUTPUT_VARIABLE,
                "output_variable": output_variable,
                "legacy_output_variable": LEGACY_OUTPUT_VARIABLE,
                "requested_output_available": requested_output_available,
            },
            provenance={
                "phase": "External Layer vNext Phase 2R",
                "classification": DEMO_CLASSIFICATION,
                "scalar_override": True,
                "input_trajectory_consumption": False,
                "table_file_consumption": False,
                "modelica_source_modified": False,
            },
        )
        for case_id, dose_value in DOSE_CASES
    )
```

El problema esta en esta linea:

```python
parameter_overrides={DOSE_PARAMETER: dose_value}
```

porque `DOSE_PARAMETER` apuntaba a `desk.Dose.miV`, que no era un parametro
changeable para OpenModelica.

## Wrapper corregido

La version actual separa la variable de entrada del parametro que se
sobrescribe:

```python
MODEL_CLASS = "CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK"
DOSE_INPUT_VARIABLE = "desk.Dose.miV"
DOSE_OVERRIDE_PARAMETER = "desk.Dose.m"
REQUESTED_OUTPUT_VARIABLE = "central.c[chemicals.MD]"
LEGACY_OUTPUT_VARIABLE = "central.c[lvchems.MD]"
OUTPUT_ALIAS = "central_MD"
START_TIME = 0.0
STOP_TIME = 86400.0
NUMBER_OF_INTERVALS = 100
DOSE_CASES: tuple[tuple[str, float, float], ...] = (
    ("dose_5x75", 5.0 * 75.0, 1.0),
    ("dose_10x75", 10.0 * 75.0, 0.5),
)
```

El contrato cientifico sigue siendo comparar dosis efectivas `5*75` y
`10*75`. La diferencia es que se usa `desk.Dose.m`, un parametro modificable
del bloque `operatingInp`. Con la configuracion unitaria por defecto del bloque,
`desk.Dose.m` escala la salida efectiva de la operacion como `miV / m`. Por eso:

```text
dose_5x75:  desk.Dose.m = 1.0  -> dosis efectiva 375
dose_10x75: desk.Dose.m = 0.5  -> dosis efectiva 750
```

El wrapper de conexion actual construye los casos externos asi:

```python
def build_cases(
    *,
    cybsim_package: Path,
    stop_time: float = STOP_TIME,
    number_of_intervals: int = NUMBER_OF_INTERVALS,
    output_variable: str = REQUESTED_OUTPUT_VARIABLE,
    requested_output_available: bool = True,
) -> tuple[OMExternalCaseSpec, ...]:
    """Build the two explicit direct OM scalar override cases."""

    variable = OMVariableRequest(
        name=output_variable,
        alias=OUTPUT_ALIAS,
        role="output",
        required=True,
        unit_source="unknown",
        provenance={
            "requested_name": REQUESTED_OUTPUT_VARIABLE,
            "actual_name": output_variable,
            "legacy_name": LEGACY_OUTPUT_VARIABLE,
            "requested_output_available": requested_output_available,
        },
    )
    return tuple(
        OMExternalCaseSpec(
            case_id=case_id,
            modelica_class=MODEL_CLASS,
            variables=(variable,),
            start_time=START_TIME,
            stop_time=stop_time,
            number_of_intervals=number_of_intervals,
            time_unit="s",
            parameter_overrides={DOSE_OVERRIDE_PARAMETER: override_value},
            cybsim_package=cybsim_package,
            load_cybsim=True,
            require_class_exists=True,
            query_variable_metadata=False,
            use_modelica_default_units=True,
            label=case_id,
            metadata={
                "demo": "direct_om_bicmpk_dose_override_demo",
                "classification": DEMO_CLASSIFICATION,
                "dose_input_variable": DOSE_INPUT_VARIABLE,
                "dose_override_parameter": DOSE_OVERRIDE_PARAMETER,
                "dose_value": dose_value,
                "dose_override_value": override_value,
                "requested_output_variable": REQUESTED_OUTPUT_VARIABLE,
                "output_variable": output_variable,
                "legacy_output_variable": LEGACY_OUTPUT_VARIABLE,
                "requested_output_available": requested_output_available,
            },
            provenance={
                "phase": "External Layer vNext Phase 2R",
                "classification": DEMO_CLASSIFICATION,
                "scalar_override": True,
                "scalar_override_target": DOSE_OVERRIDE_PARAMETER,
                "dose_input_variable": DOSE_INPUT_VARIABLE,
                "input_trajectory_consumption": False,
                "table_file_consumption": False,
                "modelica_source_modified": False,
            },
        )
        for case_id, dose_value, override_value in DOSE_CASES
    )
```

La linea causal queda corregida:

```python
parameter_overrides={DOSE_OVERRIDE_PARAMETER: override_value}
```

## Comandos OpenModelica esperados

La version corregida genera comandos Direct OM con overrides distintos y
aplicables:

```text
simulate(
    CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK,
    startTime=0,
    stopTime=86400,
    numberOfIntervals=100,
    fileNamePrefix="0001_dose_5x75",
    simflags="-override desk.Dose.m=1"
)
```

```text
simulate(
    CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK,
    startTime=0,
    stopTime=86400,
    numberOfIntervals=100,
    fileNamePrefix="0002_dose_10x75",
    simflags="-override desk.Dose.m=0.5"
)
```

Cada caso conserva tambien un directorio y un fichero de resultados separado:

```text
om_work/0001_dose_5x75/0001_dose_5x75_res.mat
om_work/0002_dose_10x75/0002_dose_10x75_res.mat
```

## Resultado numerico observado

Tras la correccion, las trayectorias ya no son identicas antes de graficar:

```text
output_variable=central.c[lvchems.MD]
same_time_grid=true
max_abs_difference=0.0184759620786

dose_5x75:
  override=desk.Dose.m=1
  max=0.0184759557261
  final=0.00139006686372

dose_10x75:
  override=desk.Dose.m=0.5
  max=0.0369519178047
  final=0.00278011376259
```

`central.c[lvchems.MD]` se usa como salida de diagnostico porque el nombre
solicitado originalmente, `central.c[chemicals.MD]`, no esta disponible en
esta variante del modelo OpenModelica.

## Leccion para el libro

La capa externa debe distinguir siempre entre:

- variable de entrada del modelo externo;
- parametro modificable por `-override`;
- parametro calculado o protegido;
- trayectoria de entrada gestionada por tabla o conector.

Un wrapper Direct OM puede construir correctamente un `parameter_overrides`,
pero eso no garantiza que OpenModelica pueda aplicar el override. La evidencia
minima que debe guardarse en ejemplos de este tipo es:

- nombre externo que se intenta sobrescribir;
- comando `simulate(...)` generado;
- log de OpenModelica;
- fichero de resultados por caso;
- comparacion numerica de trayectorias antes de graficar.

En este caso, la solucion no fue cambiar el notebook ni alterar el modelo
Modelica, sino corregir el contrato del wrapper: `desk.Dose.miV` queda como
variable de entrada documentada, y `desk.Dose.m` es el parametro externo
efectivamente sobrescrito.
