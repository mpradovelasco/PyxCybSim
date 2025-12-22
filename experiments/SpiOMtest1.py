# %%
from OMPython import OMCSessionZMQ
import os
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
import sys

# Unidades (estilo CybSim) con pint
from ownSetting.units import ureg

# ----------------------------
# Root del proyecto (robusto)
# ----------------------------
# Si el proyecto está instalado (pip install -e .), no necesitas tocar sys.path.
# Si ejecutas este script "suelto", aseguramos que la raíz esté en sys.path.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Ruta a CybSim
CybSim_ROOT = Path(r"C:/DESARROLLOYDATOS/Areas/ProyectosNoFinanciados/CybSim/lib/CybSim").resolve()

# Carpeta de salida
output_dir = PROJECT_ROOT / "experiments" / "sim_output"
os.makedirs(output_dir, exist_ok=True)
print(f"Folder created: {output_dir}")

omc = OMCSessionZMQ()

# Cargar el paquete completo
archivo = (CybSim_ROOT / 'package.mo').resolve().as_posix()
omc.sendExpression(f'loadFile("{archivo}")')

# Verificar que se cargó
print(omc.sendExpression("getClassNames()"))

# %%
# Cambiar directorio de trabajo de OpenModelica
output_dir_OM = (output_dir).resolve().as_posix()
omc.sendExpression(f'cd("{output_dir_OM}")')

# Simular un modelo dentro del paquete
omc.sendExpression("simulate(CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK)")

# Plot desde OM
omc.sendExpression("plot(central.c[lvchems.MD])")
# 
print("Current folder:",os.getcwd())
# %%

# Extraer datos de una variable
time = omc.sendExpression('val(time, 0:1:3600)')
c = omc.sendExpression('val(central.c[lvchems.MD], 0:1:3600)')


plt.plot(time, c)
plt.xlabel("Tiempo (s)")
plt.ylabel("c")
plt.title("Evolución de c")
plt.grid(True)
plt.show()

# %% 
# Ejecución de código externo sin import como módulo

# Ruta a archivo
archivo = PROJECT_ROOT / "genScripts" / "example.py"

# Equivalente a %run -i
exec(open(archivo).read())
print(floatExample)  # confirmo que almacena variables del script

# %%
# Ejecución de código externo sin import como módulo

# Ruta a archivo
archivo = PROJECT_ROOT / "genScripts" / "example.py"

# Para aislar variables, pero aquí hay que capturar la salida si se necesita
import subprocess
subprocess.run(["python",archivo]) # no tiene salida a terminal
result = subprocess.run(["python",archivo],
                        capture_output=True,
                        text=True)
print (result.stdout)
print(floatExample) # la variable la almacena cualquiera de las dos llamadas

# %%
# Ejecución de código externo sin import como módulo

# Ruta a archivo
archivo = PROJECT_ROOT / "genScripts" / "example.py"

# Devuelve las variables como diccionario
import runpy
globals_dict = runpy.run_path(archivo)
print(globals_dict["floatExample"])

# %% 
# Limpiar espacio de trabajo 
# Si se llama clean_space(True) limpia todo excepto builtins y esta función

# limpieza.py
def clean_space(full=False):
    """
    Limpia el espacio de trabajo de forma segura.
    
    Parámetros:
    - full=False: Borra solo variables de datos (no funciones, clases, módulos)
    - full=True:  Borra TODO excepto variables críticas de sistema
    """
    # Variables que SIEMPRE se protegen (Spyder, IPython, Python)
    protected_always = {
        '__name__', '__file__', '__doc__', '__package__',
        '__loader__', '__spec__', '__builtins__',
        '__spyder_builtins__',  # ← ¡CRÍTICO PARA SPYDER!
        'In', 'Out', '_', '__', '___', 'exit', 'quit',
        'get_ipython', 'clean_space'  # ← Mantiene la función
    }

    # Si full=True, solo protege lo esencial
    if full:
        protected = protected_always.copy()
    else:
        # Si full=False, protege también funciones, clases, módulos
        protected = protected_always | {
            name for name in globals()
            if callable(globals()[name]) or isinstance(globals()[name], (type, type(globals())))
        }

    # Borra todo lo que no esté protegido
    for name in list(globals().keys()):
        if name not in protected:
            del globals()[name]

    modo = "COMPLETO" if full else "SELECTIVO (solo datos)"
    print(f"Espacio de trabajo limpio → MODO {modo}")

# Uso
clean_space(True)

