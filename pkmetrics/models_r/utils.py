import pandas as pd
import numpy as np
from pkmetrics.ownSetting.units import strip_units_array

def prepare_r_dataframe(data, required_cols):
    """
    Prepara un DataFrame de Pandas limpio de unidades pint, 
    listo para ser transferido a R vía rpy2.
    
    Args:
        data: pd.DataFrame o dict con las columnas/keys requeridas.
        required_cols: lista de strings con los nombres de las variables.
        
    Returns:
        pd.DataFrame con valores numéricos puros (magnitudes).
    """
    clean_dict = {}
    
    for col in required_cols:
        if isinstance(data, pd.DataFrame):
            if col not in data.columns:
                raise ValueError(f"Falta la columna requerida en el DataFrame: {col}")
            val = data[col].values
        elif isinstance(data, dict):
            if col not in data:
                raise ValueError(f"Falta la llave requerida en el diccionario: {col}")
            val = data[col]
        else:
            raise TypeError("Los datos deben ser un pandas DataFrame o un diccionario.")
        
        # Utilizamos tu función centralizada para quitar unidades y forzar array numérico
        clean_dict[col] = strip_units_array(val)
        
    df_clean = pd.DataFrame(clean_dict)
    
    # Eliminar posibles NaNs o Infs en tiempo y concentración/dosis si es necesario
    # (PKNCA prefiere datos limpios o maneja NAs nativamente, pero en Python es mejor sanear)
    df_clean = df_clean.replace([np.inf, -np.inf], np.nan).dropna(subset=required_cols)
    
    return df_clean