# Archivo: BACKEND\analisis\analizador_resumen_facturas.py

#* IMPORTACIONES DE BIBLIOTECAS
#** Bibliotecas de Python:
from colorama import Fore
import pandas as pd
#** Bibliotecas Propias:
#**** Utilidades:
from BACKEND.utils.util_exceptions import safe_call


#* Clase "AnalizadorResumenFacturas":
class AnalizadorResumenFacturas:
    """
    Analiza los resultados de la comparación de facturas.
    Devuelve un resumen con las métricas del proceso.
    """
    #* Método Constructor de la Clase:
    def __init__(self):
        """
        Recibe el DataFrame base de AQUA (necesario para buscar posibles coincidencias).
        """
        pass
    
    
    #* MÉTODOS PÚBLICOS:
    #** Metodo para Generar Resumen de Métricas de la Comparación de Facturas:
    def generar_resumen(
        self,
        df_afip: pd.DataFrame,
        df_aqua: pd.DataFrame,
        df_join: pd.DataFrame,
        df_sobrantes: pd.DataFrame = None,
        ) -> dict:
        """
        Genera resúmenes para la pestaña 'resumen' del Excel.
        Por ahora incluye métricas generales. En el futuro se sumarán métricas
        de errores (tipo/fecha/total, etc.).
        """
        df_sobrantes = df_sobrantes if df_sobrantes is not None else pd.DataFrame()
        #*** Calcular Metricas Resumen:
        #**** Resumen General:
        df_generales = self._procesar_metricas_generales(
            df_afip=df_afip,
            df_aqua=df_aqua,
            df_join=df_join,
            df_sobrantes=df_sobrantes,
        )
        #**** Resumen Errores:
        df_errores = self._procesar_metricas_errores(
            df_join=df_join,
        )
        #*** Devolver Metricas Resumen:
        return {
            "generales": df_generales,
            "errores": df_errores,
        }
    
    
    #* METODOS PRIVADOS:
    #** Procesar Metricas Generales:
    def _procesar_metricas_generales(
        self,
        df_afip: pd.DataFrame,
        df_aqua: pd.DataFrame,
        df_join: pd.DataFrame,
        df_sobrantes: pd.DataFrame,
        ) -> pd.DataFrame:
        """
        Calcula métricas generales:
        - Cantidad facturas AFIP
        - Cantidad facturas AQUA
        - Cantidad sobrantes AQUA
        - Cantidad faltantes en AQUA (AFIP sin match)
        """
        # Columna ancla para identificar match AQUA dentro del join
        col_match_aqua = None
        for c in ("Numero_AQUA", "CAE_AQUA", "Total_AQUA", "Importe Total_AQUA"):
            if c in df_join.columns:
                col_match_aqua = c
                break
        if col_match_aqua is None:
            raise KeyError(
                "No se encontró una columna AQUA en df_join para detectar faltantes "
                "(se esperaba algo como 'Numero_AQUA' o 'Total_AQUA')."
            )
        cant_faltantes_aqua = int(df_join[col_match_aqua].isna().sum())
        return pd.DataFrame({
            "Metrica": [
                "Cantidad de facturas en AFIP",
                "Cantidad de facturas en AQUA",
                "Cantidad de facturas sobrantes de AQUA",
                "Cantidad de facturas faltantes en AQUA",
            ],
            "Valor": [
                int(len(df_afip)),
                int(len(df_aqua)),
                int(len(df_sobrantes)),
                cant_faltantes_aqua,
            ],
        })

    #** Procesar Metricas Errores:
    def _procesar_metricas_errores(self, df_join: pd.DataFrame) -> pd.DataFrame:
        """
        Resume errores en facturas matcheadas (AFIP vs AQUA) por:
        - Tipo
        - Fecha
        - Total
        """
        # Validación mínima de columnas esperadas
        required_cols = [
            "Numero_AQUA",
            "Tipo_AFIP", "Tipo_AQUA",
            "Fecha_AFIP", "Fecha_AQUA",
            "Total_AFIP", "Total_AQUA",
        ]
        missing = [c for c in required_cols if c not in df_join.columns]
        if missing:
            raise KeyError(f"Faltan columnas en df_join para calcular errores: {missing}")
        # Sólo filas con match (si Numero_AQUA existe, consideramos que matcheó)
        df_m = df_join.loc[df_join["Numero_AQUA"].notna()].copy()
        # Conteos de diferencias
        err_tipo = int((df_m["Tipo_AFIP"] != df_m["Tipo_AQUA"]).sum())
        err_fecha = int((df_m["Fecha_AFIP"] != df_m["Fecha_AQUA"]).sum())
        err_total = int((df_m["Total_AFIP"] != df_m["Total_AQUA"]).sum())
        return pd.DataFrame({
            "Tipo_error": ["Tipos", "Fechas", "Importes", "Total Errores"],
            "Cantidad": [err_tipo, err_fecha, err_total, err_tipo + err_fecha + err_total],
        })
    
    
    #* METODOS AUXILIARES:
    
    
    #* METODOS AUXILIARES DE APOYO (HELPERS)