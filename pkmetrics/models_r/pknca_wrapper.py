import pandas as pd
import rpy2.robjects as ro
from rpy2.robjects import pandas2ri
from rpy2.robjects.conversion import localconverter

from .core import REngine
from .utils import prepare_r_dataframe

class PKNCAWrapper:
    """
    Wrapper para ejecutar el análisis no compartimental (NCA) usando el paquete PKNCA de R.
    """
    def __init__(self):
        self.engine = REngine()
        self.pknca = self.engine.get_pknca()

    def calculate(self, conc_data, dose_data, 
                  subject_col='subject', time_col='time', 
                  conc_col='conc', dose_col='dose'):
        """
        Ejecuta el pipeline estándar de PKNCA.
        """
        # 1. Limpiar unidades usando tu setup (pint)
        df_conc = prepare_r_dataframe(conc_data, [subject_col, time_col, conc_col])
        df_dose = prepare_r_dataframe(dose_data, [subject_col, time_col, dose_col])

        # 2. FRONTERA DE ENTRADA: Convertimos de Pandas a R temporalmente
        with localconverter(ro.default_converter + pandas2ri.converter):
            r_conc_df = ro.conversion.py2rpy(df_conc)
            r_dose_df = ro.conversion.py2rpy(df_dose)

        # --- A PARTIR DE AQUÍ TRABAJAMOS CON OBJETOS PUROS DE R ---
        
        # 3. Definir fórmulas nativas de R
        conc_formula = ro.Formula(f"{conc_col} ~ {time_col} | {subject_col}")
        dose_formula = ro.Formula(f"{dose_col} ~ {time_col} | {subject_col}")

        # 4. Crear los objetos core de PKNCA pasando la fórmula como segundo argumento posicional
        pknca_conc = self.pknca.PKNCAconc(r_conc_df, conc_formula)
        pknca_dose = self.pknca.PKNCAdose(r_dose_df, dose_formula)

        # 5. Unir en PKNCAdata
        pknca_data = self.pknca.PKNCAdata(pknca_conc, pknca_dose)

        # 6. Ejecutar el cálculo (pk.nca)
        r_results = self.pknca.pk_nca(pknca_data)

        # 7. Extraer la tabla de resultados finales de la ranura 'result'
        r_result_df = r_results.rx2('result')
        
        # --- FIN DEL TRABAJO CON R PURO ---

        # 8. FRONTERA DE SALIDA: Convertimos la tabla de resultados de vuelta a Pandas
        with localconverter(ro.default_converter + pandas2ri.converter):
            py_result_df = ro.conversion.rpy2py(r_result_df)
            
        return py_result_df

    def extract_metrics(self, df_results, metrics=None):
        """
        Filtra el DataFrame de resultados devuelto por PKNCA a las métricas de interés.
        """
        if metrics is None:
            metrics = ['aucinf.obs', 'aumcinf.obs', 'vz.obs', 'vss.obs', 'cl.obs', 'half.life']
            
        filtered_df = df_results[df_results['PPTESTCD'].isin(metrics)]
        
        try:
            pivot_df = filtered_df.pivot(index='subject', columns='PPTESTCD', values='PPORRES')
            return pivot_df
        except KeyError:
            return filtered_df