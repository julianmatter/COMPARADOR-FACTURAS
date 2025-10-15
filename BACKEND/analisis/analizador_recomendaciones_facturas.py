# Archivo: BACKEND\analisis\analizador_recomendaciones_facturas.py

#* IMPORTACIONES DE BIBLIOTECAS
#** Bibliotecas de Python:
from colorama import Fore
import pandas as pd
#** Bibliotecas Propias:
#**** Utilidades:
from BACKEND.utils.util_exceptions import safe_call


#* Clase "AnalizadorRecomendacionesFacturas":
class AnalizadorRecomendacionesFacturas:
    """
    Analiza las discrepancias detectadas por el comparador y
    recomienda acciones de corrección o verificación.
    """
    #* Método Constructor de la Clase:
    def __init__(self):
        """
        Recibe el DataFrame base de AQUA (necesario para buscar posibles coincidencias).
        """
        pass
    
    #* MÉTODOS PÚBLICOS:
    #** Metodo para analizar diferencias de montos:
    def analizar_diferencias_montos(self, df_comparacion: pd.DataFrame) -> pd.DataFrame:
        """
        Analiza las diferencias entre montos AFIP y AQUA.
        Agrega una columna 'Recomendacion' con las siguientes etiquetas:
        - 'Revisar montos' si hay diferencia en Total o Total IVA.
        - 'Montos correctos' si coinciden.
        - 'No se encontró registro AQUA' si no existe coincidencia.
        """
        print(Fore.CYAN + ">>> Iniciando análisis de diferencia de montos en facturas..." + Fore.RESET)
        df = df_comparacion.copy()
        df["Recomendacion"] = "Montos correctos"
        #*** Caso 1: registros sin coincidencia en AQUA
        df.loc[df["Fecha_AQUA"].isna(), "Recomendacion"] = "No se encontró registro AQUA"
        #*** Caso 2: registros con diferencias en montos
        condiciones_dif = (
            (df["Dif_Total"].fillna(0) != 0) |
            (df["Dif_Total_IVA"].fillna(0) != 0)
        )
        # Solo aplica a registros que tienen coincidencia en AQUA
        df.loc[condiciones_dif & df["Fecha_AQUA"].notna(), "Recomendacion"] = "Revisar montos"
        #*** Devolver Data Frame Analizado en Montos:
        return df

    #** Metodo para analizar faltantes en AQUA:
    def analizar_faltantes_aqua(self, df_faltantes_aqua: pd.DataFrame, df_faltantes_afip: pd.DataFrame) -> pd.DataFrame:
        """
        Analiza las facturas que están en AFIP pero no en AQUA,
        buscando coincidencias cercanas por CUIT, número y fecha.
        Evalúa similitud entre los números y las fechas para sugerir correcciones.
        """
        print(Fore.CYAN + ">>> Iniciando análisis de facturas faltantes en AQUA..." + Fore.RESET)
        #*** Preparar y normalizar datos
        df, aqua = self._preparar_datos(df_faltantes_aqua, df_faltantes_afip)
        #*** Agrupar AQUA por CUIT
        grupos_aqua = self._agrupar_por_cuit(aqua)
        #*** Iterar facturas de AFIP y buscar mejores candidatos
        for i, row in df.iterrows():
            cuit = str(row.get("CUIT_AFIP", "")).replace("-", "").strip()
            num_afip = str(row.get("Numero_AFIP", "")).strip()
            fecha_afip = row.get("Fecha_AFIP", pd.NaT)
            candidatos = grupos_aqua.get(cuit)
            if candidatos is None or candidatos.empty:
                continue
            mejor = self.__buscar_mejor_candidato(num_afip, fecha_afip, candidatos)
            if mejor:
                mejor_candidato, sim_num, sim_fecha, score = mejor
                df.at[i, "Similitud_Numero"] = round(sim_num, 1)
                df.at[i, "Similitud_Fecha"] = round(sim_fecha, 1)
                df.at[i, "Score_Combinado"] = round(score, 1)
                df.at[i, "Numero_Candidato_AQUA"] = mejor_candidato["Numero_AQUA"]
                df.at[i, "Fecha_Candidato_AQUA"] = mejor_candidato["Fecha_AQUA"]
                df.at[i, "Total_Candidato_AQUA"] = mejor_candidato.get("Total_AQUA", None)
                df.at[i, "Recomendación"] = "Corregir (posible match)" if score >= 80 else "Cargar factura (no encontrada)"
        #*** Formatear fechas para exportación
        df = self._formatear_fechas(df)
        #*** Devolver Data Frame Analizado en Faltantes:
        return df

    #* METODOS PRIVADOS:
    #** Metodo para preparar datos:
    def _preparar_datos(self, df_afip: pd.DataFrame, df_aqua: pd.DataFrame):
        """
        Normaliza columnas, inicializa campos y convierte fechas.
        """
        df = df_afip.copy()
        aqua = df_aqua.copy()
        #*** Inicializar columnas
        df["Recomendación"] = "Cargar factura (no encontrada)"
        df["Similitud_Numero"] = None
        df["Similitud_Fecha"] = None
        df["Score_Combinado"] = None
        df["Numero_Candidato_AQUA"] = None
        df["Fecha_Candidato_AQUA"] = None
        df["Total_Candidato_AQUA"] = None
        #*** Normalizar CUIT y Número
        df["CUIT_AFIP"] = df["CUIT_AFIP"].astype(str).str.replace("-", "").str.strip()
        df["Numero_AFIP"] = df["Numero_AFIP"].astype(str).str.strip()
        aqua["CUIT_AQUA"] = aqua["CUIT_AQUA"].astype(str).str.replace("-", "").str.strip()
        aqua["Numero_AQUA"] = aqua["Numero_AQUA"].astype(str).str.strip()
        #*** Convertir fechas
        df["Fecha_AFIP"] = pd.to_datetime(df["Fecha_AFIP"], format="%d/%m/%Y", errors="coerce", dayfirst=True)
        aqua["Fecha_AQUA"] = pd.to_datetime(aqua["Fecha_AQUA"], format="%d/%m/%Y", errors="coerce", dayfirst=True)
        #*** Devolver DataFrames preparados
        return df, aqua
    
    #** Metodo para agrupar facturas de AQUA por CUIT:
    def _agrupar_por_cuit(self, df_aqua: pd.DataFrame) -> dict:
        """
        Crea un diccionario de facturas de AQUA agrupadas por CUIT.
        """
        return {
            str(key[0]): sub.reset_index(drop=True)
            for key, sub in df_aqua.groupby(["CUIT_AQUA"], dropna=False)
        }
    
    #** Metodo para formatear fechas:
    def _formatear_fechas(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Convierte columnas de fecha a formato dd/mm/yyyy sin hora.
        """
        if "Fecha_AFIP" in df.columns:
            df["Fecha_AFIP"] = df["Fecha_AFIP"].dt.strftime("%d/%m/%Y")
        if "Fecha_Candidato_AQUA" in df.columns:
            df["Fecha_Candidato_AQUA"] = df["Fecha_Candidato_AQUA"].apply(
                lambda x: x.strftime("%d/%m/%Y") if pd.notna(x) else None
            )
        return df

    #* METODOS AUXILIARES:
    #** Metodo Auxiliar para buscar mejor candidato:
    def __buscar_mejor_candidato(self, num_afip: str, fecha_afip: pd.Timestamp, candidatos: pd.DataFrame):
        """
        Evalúa todos los candidatos y devuelve el de mejor score.
        """
        mejor_score = 0
        mejor_candidato = None
        mejor_sim_num = 0
        mejor_sim_fecha = 0
        for _, cand in candidatos.iterrows():
            num_cand = str(cand.get("Numero_AQUA", "")).strip()
            fecha_cand = cand.get("Fecha_AQUA", pd.NaT)
            sim_num, sim_fecha, score = self.__evaluar_candidato(num_afip, fecha_afip, num_cand, fecha_cand)
            if score > mejor_score:
                mejor_score = score
                mejor_candidato = cand.copy()
                mejor_sim_num = sim_num
                mejor_sim_fecha = sim_fecha
        if mejor_candidato is not None:
            return mejor_candidato, mejor_sim_num, mejor_sim_fecha, mejor_score
        return None
    
    #** Metodo auxiliar para evaluar un candidato:
    def __evaluar_candidato(self, num_afip: str, fecha_afip: pd.Timestamp, num_cand: str, fecha_cand: pd.Timestamp):
        """
        Calcula similitud de número y fecha, y retorna un score combinado.
        """
        from rapidfuzz import fuzz
        sim_num = fuzz.ratio(num_afip, num_cand)
        if pd.notna(fecha_afip) and pd.notna(fecha_cand):
            dif_dias = abs((fecha_afip - fecha_cand).days)
            sim_fecha = max(0, 100 - (dif_dias * 10))
        else:
            sim_fecha = 0
        score = (sim_num + sim_fecha) / 2
        return sim_num, sim_fecha, score
