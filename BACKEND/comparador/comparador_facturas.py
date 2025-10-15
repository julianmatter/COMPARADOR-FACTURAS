# Archivo: BACKEND/comparador/comparador_facturas.py

#* IMPORTACIONES DE BIBLIOTECAS
#** Bibliotecas de Python:
import pandas as pd
from colorama import Fore
#** Bibliotecas Propias:
#**** Utilidades:
from BACKEND.utils.util_exceptions import safe_call


#* Clase "ComparadorDataFramesFacturas":
class ComparadorDataFramesFacturas:
    """
    Clase encargada de comparar los DataFrames procesados de AFIP y AQUA.
    Permite detectar coincidencias y diferencias entre ambos sistemas.
    """
    #** Metodo Constructor de la Clase:
    def __init__(self, df_afip: pd.DataFrame, df_aqua: pd.DataFrame):
        #*** Data Frame AFIP:
        self.df_afip = df_afip
        #*** DataFrame AQUA:
        self.df_aqua = df_aqua

    #* MÉTODOS PÚBLICOS
    #** Metodo apra comparar registros de los DataFrames:
    def comparar(self) -> dict:
        """
        Compara los registros de AFIP y AQUA y devuelve tres DataFrames:
        1- comparacion       → AFIP vs AQUA (merge LEFT) con diferencias numéricas.
        2- faltantes_afip    → facturas de AFIP no encontradas en AQUA.
        3- faltantes_aqua    → facturas de AQUA no encontradas en AFIP.
        """
        print(Fore.BLUE + f">>> Ejecutando comparacion de facturas..." + Fore.RESET)
        #*** Claves de emparejamiento (sin 'Total')
        claves = ["Numero", "Tipo", "Fecha", "CUIT"]
        #*** Validar columnas requeridas
        for col in claves:
            if col not in self.df_afip.columns or col not in self.df_aqua.columns:
                raise ValueError(Fore.RED + f"Falta la columna '{col}' en uno de los DataFrames." + Fore.RESET)
        #*** Normalizar DataFrames
        df_afip = self.df_afip.copy()
        df_aqua = self.df_aqua.copy()
        for col in claves:
            df_afip[col] = df_afip[col].astype(str).str.strip()
            df_aqua[col] = df_aqua[col].astype(str).str.strip()
        #*** 1- COMPARACIÓN PRINCIPAL (AFIP BASE)
        df_comparacion = self._generar_df_comparacion(df_afip, df_aqua, claves)
        #*** 2- FALTANTES EN AQUA (AFIP sin match)
        df_faltantes_aqua = self._obtener_faltantes_aqua(df_comparacion)
        #*** 3- FALTANTES EN AFIP (AQUA sin match)
        df_faltantes_afip = self._obtener_faltantes_afip(df_afip, df_aqua, claves)
        #*** 4- GENERAR RESUMEN:
        df_resumen = self._generar_df_resumen(df_afip, df_aqua, df_comparacion, df_faltantes_aqua, df_faltantes_afip)
        #*** Devolver resultados encapsulados
        return {
            "comparacion": df_comparacion,
            "faltantes_aqua": df_faltantes_aqua,
            "faltantes_afip": df_faltantes_afip,
            "resumen": df_resumen
        }
    
    #** Método 1: Generar comparación principal
    def _generar_df_comparacion(self, df_afip: pd.DataFrame, df_aqua: pd.DataFrame, claves: list) -> pd.DataFrame:
        """
        Realiza un merge LEFT (AFIP base) y calcula las diferencias numéricas
        entre los campos 'Total' y 'Total IVA' de ambos sistemas.
        """
        df_merged = pd.merge(
            df_afip.add_suffix("_AFIP"),
            df_aqua.add_suffix("_AQUA"),
            left_on=[f"{c}_AFIP" for c in claves],
            right_on=[f"{c}_AQUA" for c in claves],
            how="left"
        )
        #*** Calcular diferencias numéricas
        for col_base in ["Total IVA", "Total"]:
            col_afip = f"{col_base}_AFIP"
            col_aqua = f"{col_base}_AQUA"
            col_dif = f"Dif_{col_base.replace(' ', '_')}"
            if col_afip in df_merged.columns and col_aqua in df_merged.columns:
                df_merged[col_dif] = (
                    pd.to_numeric(df_merged[col_afip], errors="coerce").fillna(0)
                    - pd.to_numeric(df_merged[col_aqua], errors="coerce").fillna(0)
                ).round(2)
            else:
                print(Fore.LIGHTBLACK_EX + f"(No se pudo calcular diferencia para {col_base})" + Fore.RESET)
        #*** Devolver DataFrame combinado
        return df_merged

    #** Método 2: Obtener faltantes en AQUA (registros de AFIP sin match)
    def _obtener_faltantes_aqua(self, df_comparacion: pd.DataFrame) -> pd.DataFrame:
        """
        Filtra las facturas del AFIP que no encontraron coincidencia en AQUA.
        Conserva únicamente las columnas de AFIP y elimina las vacías del merge.
        """
        if "Fecha_AQUA" not in df_comparacion.columns:
            print(Fore.RED + "No se puede obtener faltantes en AQUA: columna 'Fecha_AQUA' inexistente." + Fore.RESET)
            return pd.DataFrame()
        #*** Filtrar faltantes
        df_faltantes = df_comparacion[df_comparacion["Fecha_AQUA"].isna()].copy().reset_index(drop=True)
        #*** Mantener solo columnas AFIP
        columnas_afip = [c for c in df_faltantes.columns if c.endswith("_AFIP")]
        df_faltantes = df_faltantes[columnas_afip].copy()
        #*** Devolver DataFrame:
        return df_faltantes

    #** Método 3: Obtener faltantes en AFIP (registros de AQUA sin match)
    def _obtener_faltantes_afip(self, df_afip: pd.DataFrame, df_aqua: pd.DataFrame, claves: list) -> pd.DataFrame:
        """
        Realiza un merge RIGHT (AQUA base) y filtra las facturas que no están en AFIP.
        Conserva únicamente las columnas de AQUA y elimina las vacías del merge.
        """
        df_right = pd.merge(
            df_afip.add_suffix("_AFIP"),
            df_aqua.add_suffix("_AQUA"),
            left_on=[f"{c}_AFIP" for c in claves],
            right_on=[f"{c}_AQUA" for c in claves],
            how="right",
        )
        #*** Filtrar faltantes (sin match en AFIP)
        df_faltantes = df_right[df_right["Fecha_AFIP"].isna()].copy().reset_index(drop=True)
        #*** Mantener solo columnas AQUA
        columnas_aqua = [c for c in df_faltantes.columns if c.endswith("_AQUA")]
        df_faltantes = df_faltantes[columnas_aqua].copy()
        #*** Devolver DataFrame:
        return df_faltantes

    #** Método 4: Generar DataFrame resumen general
    def _generar_df_resumen(self, df_afip, df_aqua, df_comparacion, df_faltantes_aqua, df_faltantes_afip) -> pd.DataFrame:
        """
        Genera un DataFrame resumen con información general de la comparación:
        - Totales de AFIP y AQUA
        - Cantidad de coincidencias
        - Faltantes en AFIP / AQUA
        - Porcentajes relativos
        """
        total_afip = len(df_afip)
        total_aqua = len(df_aqua)
        faltantes_aqua = len(df_faltantes_aqua)
        faltantes_afip = len(df_faltantes_afip)
        coincidencias = total_afip - faltantes_aqua  # ya que la base es AFIP
        #*** Crear DataFrame resumen
        data = {
            "Concepto": [
                "Total facturas AFIP",
                "Total facturas AQUA",
                "Coincidencias",
                "Faltantes en AQUA",
                "Faltantes en AFIP",
            ],
            "Valor": [
                total_afip,
                total_aqua,
                coincidencias,
                faltantes_aqua,
                faltantes_afip,
            ]
        }
        df_resumen = pd.DataFrame(data)
        #*** Devolver DataFrame resumen
        return df_resumen