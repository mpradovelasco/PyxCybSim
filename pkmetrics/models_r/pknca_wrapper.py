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
        
        Args:
            conc_data: pd.DataFrame o dict con datos de concentración. Puede tener unidades pint.
            dose_data: pd.DataFrame o dict con datos de dosis. Puede tener unidades pint.
            subject_col, time_col, conc_col, dose_col: nombres de las columnas/keys.
            
        Returns:
            pd.DataFrame con los resultados de PKNCA (formato long: subject, PPTESTCD, PPORRES).
        """
        # 1. Limpiar unidades usando tu setup (pint)
        df_conc = prepare_r_dataframe(conc_data, [subject_col, time_col, conc_col])
        df_dose = prepare_r_dataframe(dose_data, [subject_col, time_col, dose_col])

        # 2. Conversión temporal local para seguridad de tipos Pandas <-> R
        with localconverter(ro.default_converter + pandas2ri.converter):
            r_conc_df = ro.conversion.py2rpy(df_conc)
            r_dose_df = ro.conversion.py2rpy(df_dose)

            # 3. Definir fórmulas nativas de R para PKNCA (ej. conc ~ time | subject)
            conc_formula = ro.Formula(f"{conc_col} ~ {time_col} | {subject_col}")
            dose_formula = ro.Formula(f"{dose_col} ~ {time_col} | {subject_col}")

            # 4. Crear los objetos core de PKNCA
            pknca_conc = self.pknca.PKNCAconc(r_conc_df, formula=conc_formula)
            pknca_dose = self.pknca.PKNCAdose(r_dose_df, formula=dose_formula)

            # 5. Unir en PKNCAdata (Aplica cálculo automático de intervalos según diseño de PKNCA)
            pknca_data = self.pknca.PKNCAdata(pknca_conc, pknca_dose)

            # 6. Ejecutar el cálculo
            r_results = self.pknca.pk_nca(pknca_data)

            # 7. Extraer resultados y devolver a Pandas
            # PKNCA guarda la salida en el slot 'result' del objeto devuelto
            r_result_df = r_results.rx2('result')
            py_result_df = ro.conversion.rpy2py(r_result_df)
            
        return py_result_df

    def extract_metrics(self, df_results, metrics=None):
        """
        Filtra el DataFrame de resultados devuelto por PKNCA a las métricas de interés
        para facilitar su comparación con tus implementaciones en MLMA/LTI.
        
        Métricas típicas de interés: 
        'aucinf.obs' (AUC 0-inf), 'aumcinf.obs' (AUMC), 
        'vz.obs' (Vz), 'vss.obs' (Vss), 'cl.obs' (CL), 'half.life' (t1/2,z)
        """
        if metrics is None:
            metrics = ['aucinf.obs', 'aumcinf.obs', 'vz.obs', 'vss.obs', 'cl.obs', 'half.life']
            
        filtered_df = df_results[df_results['PPTESTCD'].isin(metrics)]
        
        # Pivotar para formato ancho (sujeto en fila, métrica en columna) para facilitar validación
        try:
            pivot_df = filtered_df.pivot(index='subject', columns='PPTESTCD', values='PPORRES')
            return pivot_df
        except KeyError:
            return filtered_df