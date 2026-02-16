# %% Celda para autoreload
# Importante aplicar esto si estamos modificando módulos en desarrollo, para forzar a Python a actualizar
# Cargo extensión de IPython que permite recargar módulos cuando cambian en disco
%load_ext autoreload 
# Modo automático. Antes de ejecutar cada celda comprueba si los módulos han cambiado
%autoreload 2 

# %% Cabecera script Python 

from OMPython import OMCSessionZMQ
import os
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
import sys

# Unidades (estilo CybSim) con pint
from pkmetrics.ownsetting.units import ureg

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
archivo = (PROJECT_ROOT / "genScripts" / "example.py").resolve()

# Equivalente a %run -i
exec(open(archivo).read())
print(floatExample)  # confirmo que almacena variables del script

# %%
# Ejecución de código externo sin import como módulo

# Ruta a archivo
archivo = (PROJECT_ROOT / "genScripts" / "example.py").resolve()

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
archivo = (PROJECT_ROOT / "genScripts" / "example.py").resolve()

# Devuelve las variables como diccionario
import runpy
globals_dict = runpy.run_path(archivo)
print(globals_dict["floatExample"])

# %% 
from pkmetrics.modules_py import clean_space, detect_frontend
# Limpiar datos

detect_frontend()
clean_space(full=False)

#%%
from pkmetrics.modules_py import clean_space, detect_frontend
# Limpiar datos más funciones / clases / módulos 

detect_frontend()
clean_space(full=True) 


