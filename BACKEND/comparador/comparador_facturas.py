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
    Compara DataFrames de AFIP (tabla verdad) vs AQUA.
    Match por: CUIT + Numero.
    Devuelve:
        1) join (LEFT: AFIP base)
        2) sobrantes_aqua (AQUA que no aparece en AFIP)
    """
    #** Metodo Constructor de la Clase:
    def __init__(self, df_afip: pd.DataFrame, df_aqua: pd.DataFrame):
        #*** DataFrames Bases:
        #**** Data Frame AFIP:
        self.df_afip = df_afip
        #**** DataFrame AQUA:
        self.df_aqua = df_aqua

    
    #* MÉTODOS PÚBLICOS
    #** Metodo para comparar registros de los DataFrames:
    def comparar(self) -> dict:
        """
        Ejecuta la comparación por CUIT + Numero.
        """
        print(Fore.BLUE + ">>> Ejecutando comparacion de facturas..." + Fore.RESET)
        #*** Claves de emparejamiento:
        claves = ["CUIT", "Numero"]
        #*** Validar columnas requeridas:
        self._validar_columnas(self.df_afip, self.df_aqua, claves)
        #*** Normalizar DataFrames:
        afip = self._normalizar_claves(self.df_afip.copy())
        aqua = self._normalizar_claves(self.df_aqua.copy())
        #**** 1) JOIN (LEFT) -> AFIP base:
        df_join = self._generar_join_left(afip, aqua, claves)
        #**** 2) SOBRANTES AQUA -> registros en AQUA sin match en AFIP:
        df_sobrantes_aqua = self._obtener_sobrantes_aqua(afip, aqua, claves)
        #*** Post-procesamientos:
        df_join = self._postprocesar_join(df_join)
        df_sobrantes_aqua = self._postprocesar_sobrantes_aqua(df_sobrantes_aqua)
        #*** Devolver resultados:
        return {
            "join": df_join,
            "sobrantes_aqua": df_sobrantes_aqua,
        }
        

    
    #* METODOS PRIVADOS:
    #** Metodo para validar columnas de los dataframes:
    @safe_call()
    def _validar_columnas(self, df_afip: pd.DataFrame, df_aqua: pd.DataFrame, claves: list):
        """
        Valida que existan las columnas clave en ambos DataFrames.
        """
        for c in claves:
            if c not in df_afip.columns:
                raise ValueError(f"Falta la columna '{c}' en DF AFIP.")
            if c not in df_aqua.columns:
                raise ValueError(f"Falta la columna '{c}' en DF AQUA.")

    #** Metodo para normalizar claves:
    @safe_call()
    def _normalizar_claves(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normaliza CUIT y Numero (texto) para asegurar match consistente.
        Numero esperado: 'PPPP-NNNNNNNN'
        """
        #*** CUIT: solo dígitos
        df["CUIT"] = (
            df["CUIT"]
            .astype(str)
            .str.replace("-", "", regex=False)
            .str.replace(" ", "", regex=False)
            .str.strip()
        )
        #*** Numero: TEXTO (conservar guión), limpiar espacios
        df["Numero"] = (
            df["Numero"]
            .astype(str)
            .str.strip()
        )
        return df

    #** Metodo para generar el join LEFT (AFIP base):
    @safe_call()
    def _generar_join_left(self, afip: pd.DataFrame, aqua: pd.DataFrame, claves: list) -> pd.DataFrame:
        """
        Genera el DataFrame resultante del LEFT JOIN (AFIP base).
        """
        df_join = pd.merge(
            afip.add_suffix("_AFIP"),
            aqua.add_suffix("_AQUA"),
            left_on=[f"{c}_AFIP" for c in claves],
            right_on=[f"{c}_AQUA" for c in claves],
            how="left",
            indicator=True,  # _merge: both | left_only
        )
        return df_join

    #** Metodo para obtener sobrantes de AQUA (no están en AFIP):
    @safe_call()
    def _obtener_sobrantes_aqua(self, afip: pd.DataFrame, aqua: pd.DataFrame, claves: list) -> pd.DataFrame:
        """
        Devuelve las filas de AQUA cuyo (CUIT, Numero) no existe en AFIP.
        """
        keys_afip = pd.MultiIndex.from_frame(afip[claves].astype(str))
        keys_aqua = pd.MultiIndex.from_frame(aqua[claves].astype(str))
        df_sobrantes = aqua[~keys_aqua.isin(keys_afip)].copy().reset_index(drop=True)
        return df_sobrantes

    
    #* METODOS AUXILIARES:
    #** Post-proceso del join:
    @safe_call()
    def _postprocesar_join(self, df_join: pd.DataFrame) -> pd.DataFrame:
        """
        Prepara el DF del LEFT JOIN para exportación.
        Deja columnas AFIP y AQUA relevantes en el orden requerido.
        """
        #*** Columnas objetivo:
        columnas_export = [
            #**** Columnas de AFIP:
            "Numero_AFIP",
            "Tipo_AFIP",
            "Fecha_AFIP",
            "Denominación Emisor_AFIP",
            "Neto_AFIP",
            "Total IVA_AFIP",
            "Total_AFIP",
            #**** Columnas de AQUA:
            "Numero_AQUA",
            "Tipo_AQUA",
            "Fecha_AQUA",
            "Proveedor_AQUA",
            "Neto_AQUA",
            "Total IVA_AQUA",
            "Total_AQUA",
        ]
        #*** Validar existencia:
        for col in columnas_export:
            if col not in df_join.columns:
                df_join[col] = pd.NA
        #*** Recortar y ordenar:
        df_out = df_join[columnas_export].copy()
        #*** Devolver DF listo para Excel:
        return df_out

    #** Post-proceso de sobrantes AQUA:
    @safe_call()
    def _postprocesar_sobrantes_aqua(self, df_sobrantes_aqua: pd.DataFrame) -> pd.DataFrame:
        """
        Prepara el DF de sobrantes AQUA para exportación.
        """
        columnas_export = [
            "CUIT",
            "Numero",
            "Tipo",
            "Fecha",
            "Proveedor",
            "Neto",
            "Total IVA",
            "Total",
            "Observaciones",
        ]
        for col in columnas_export:
            if col not in df_sobrantes_aqua.columns:
                df_sobrantes_aqua[col] = pd.NA
        return df_sobrantes_aqua[columnas_export].copy()
