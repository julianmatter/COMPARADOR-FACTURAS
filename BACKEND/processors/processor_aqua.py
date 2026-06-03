# Archivo: BACKEND/processors/processor_aqua.py

#* IMPORTACIONES DE BIBLIOTECAS
#** Bibliotecas de Python:
import pandas as pd
from colorama import Fore
#** Bibliotecas Propias:
#**** Utilidades:
from BACKEND.utils.util_exceptions import safe_call

#* Clase "ProcessorAQUA":
class ProcessorAQUA:
    """
    Procesador del archivo de facturas del sistema interno AQUA.
    Se encarga de leer y devolver el DataFrame original.
    """
    #** Metodo Constructor de la Clase:
    def __init__(self, ruta_archivo: str):
        self.ruta = ruta_archivo

    #* METODOS PUBLICOS GENERALES:
    #* Metodo para procesar excel de facturas AQUA
    def procesar(self) -> pd.DataFrame:
        """
        Pipeline de procesamiento del archivo AQUA.
        1. Leer Excel.
        2. Filtrar columnas.
        (A futuro: normalizar, renombrar, etc.)
        """
        print(Fore.YELLOW + f">>> Procesando archivo AQUA: {self.ruta}" + Fore.RESET)
        #*** Leer DataFrame:
        df = pd.read_excel(self.ruta)
        #*** Procesar Data Frame
        #**** Filtrar Columnas Iniciales:
        df = self._filtrar_columnas_iniciales(df)
        #**** Procesar Fecha:
        df = self._procesar_fecha(df)
        #**** Procesar Comprobante:
        df = self._procesar_comprobante(df)
        #**** Procesar CUIT:
        df = self._procesar_cuit(df)
        #**** Procesar Importe Neto:
        self._procesar_neto(df)
        #**** Procesar Importe IVA:
        df = self._procesar_iva(df)
        #**** Procesar Importe:
        df = self._procesar_importe(df)
        #**** Eliminar Columnas No-Necesarias:
        df = self._eliminar_columnas(df)
        #**** Renombrar Columnas
        df = self._renombrar_columnas(df)
        #**** Ordenacion Final:
        df = self._ordenar_df(df)
        #*** Devolver DataFrame:
        return df

    
    #* METODOS PRIVADOS:
    #** Metodo para filtrar columnas iniciales:
    def _filtrar_columnas_iniciales(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Selecciona únicamente las columnas relevantes del archivo AQUA.
        Si alguna columna falta, muestra advertencia y continúa con las disponibles.
        """
        columnas_deseadas = [
            "Fecha",
            "Comprobante",
            "Proveedor",
            "CUIT",
            "Gravado 10.5%",
            "Gravado 21%",
            "Gravado 27%",
            "IVA 10.5%",
            "IVA 21%",
            "IVA 27%",
            "Total",
        ]
        #*** Normalizar encabezados (eliminar espacios)
        df.columns = [col.strip() for col in df.columns]
        #*** Detectar columnas presentes y faltantes
        columnas_existentes = [c for c in columnas_deseadas if c in df.columns]
        faltantes = [c for c in columnas_deseadas if c not in df.columns]
        if faltantes:
            print(Fore.RED + f"Columnas faltantes en archivo AQUA: {faltantes}" + Fore.RESET)
        #*** Filtrar DataFrame
        df_filtrado = df[columnas_existentes].copy()
        #*** Devolver DataFrame:
        return df_filtrado
    
    #** Metodo para procesar fecha:
    def _procesar_fecha(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normaliza el formato de la columna 'Fecha':
        - Convierte a datetime (acepta múltiples formatos).
        - Elimina la hora.
        - Convierte a texto con formato 'DD/MM/YYYY' para unificar con AFIP.
        """
        if "Fecha" not in df.columns:
            print(Fore.RED + "No existe la columna 'Fecha' en el DataFrame AQUA." + Fore.RESET)
            return df
        #*** Convertir a datetime (intenta interpretar distintos formatos)
        df["Fecha"] = pd.to_datetime(df["Fecha"], errors="coerce", dayfirst=True)
        #*** Eliminar hora y formatear como texto DD/MM/YYYY
        df["Fecha"] = df["Fecha"].dt.strftime("%d/%m/%Y")
        #*** Devolver DataFrame Procesado:
        return df
    
    #** Metodo para procesar campo Comprobante:
    def _procesar_comprobante(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Procesa el campo 'Comprobante' separando:
        - Tipo (ej: 'Fact A' -> 'FA')
        - Número (últimos 8 dígitos)
        """
        if "Comprobante" not in df.columns:
            print(Fore.RED + "No existe la columna 'Comprobante' en el DataFrame AQUA." + Fore.RESET)
            return df
        #*** Asegurar tipo string y eliminar espacios
        df["Comprobante"] = df["Comprobante"].astype(str).str.strip()
        #*** Procesar Tipo y Número
        df["Tipo"] = df["Comprobante"].apply(self.__procesar_tipo_factura)
        df["Numero"] = df["Comprobante"].apply(self.__procesar_numero_factura)
        #*** Devolver DataFrame Procesado:
        return df
    
    #** Metodo para procesar campo CUIT:
    def _procesar_cuit(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normaliza la columna 'CUIT':
        - Elimina guiones.
        - Asegura tipo string.
        """
        if "CUIT" not in df.columns:
            print(Fore.RED + "No existe la columna 'CUIT' en el DataFrame AQUA." + Fore.RESET)
            return df
        #*** Convertir a string y eliminar guiones
        df["CUIT"] = df["CUIT"].astype(str).str.replace("-", "", regex=False).str.strip()
        #*** Devolver DataFrame Procesado:
        return df

    #** Metodo para procesar campos gravados:
    def _procesar_neto(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calcula el campo 'Neto' como la suma de las columnas
        'Gravado 10.5%', 'Gravado 21%' y 'Gravado 27%'.
        Si alguna columna no existe o tiene valores vacíos, se reemplaza por 0.0.
        """
        columnas_gravado = ["Gravado 10.5%", "Gravado 21%", "Gravado 27%"]
        #*** Inicializar las columnas faltantes con 0.0
        for col in columnas_gravado:
            if col not in df.columns:
                print(Fore.LIGHTBLACK_EX + f"(No se encontró la columna '{col}', se completará con 0.0)" + Fore.RESET)
                df[col] = 0.0
            else:
                df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
        #*** Calcular Neto
        df["Neto"] = df["Gravado 10.5%"] + df["Gravado 21%"] + df["Gravado 27%"]
        df["Neto"] = df["Neto"].abs()
        #*** Devolver Data Frame Procesado:
        return df
    
    #** Metodo para procesar campos de IVA:
    def _procesar_iva(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calcula el campo 'Total IVA' como la suma de las columnas
        'IVA 10.5%', 'IVA 21%' e 'IVA 27%'.
        Si alguna columna no existe o tiene valores vacíos, se reemplaza por 0.0.
        """
        columnas_iva = ["IVA 10.5%", "IVA 21%", "IVA 27%"]
        #*** Inicializar las columnas faltantes con 0.0
        for col in columnas_iva:
            if col not in df.columns:
                print(Fore.LIGHTBLACK_EX + f"(No se encontró la columna '{col}', se completará con 0.0)" + Fore.RESET)
                df[col] = 0.0
            else:
                df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
        #*** Calcular Total IVA
        df["Total IVA"] = df["IVA 10.5%"] + df["IVA 21%"] + df["IVA 27%"]
        df["Total IVA"] = df["Total IVA"].abs()
        #*** Devolver Data Frame Procesado:
        return df
    
    #** Metodo para procesar campo Importe (Total):
    def _procesar_importe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normaliza el campo 'Total' para que sea comparable con AFIP.
        - Convierte a numérico.
        - Aplica valor absoluto (evita diferencias de signo entre sistemas).
        """
        if "Total" not in df.columns:
            print(Fore.RED + "No existe la columna 'Total' en el DataFrame AQUA." + Fore.RESET)
            return df
        #*** Convertir a numérico
        df["Total"] = pd.to_numeric(df["Total"], errors="coerce").fillna(0)
        #*** Aplicar valor absoluto
        df["Total"] = df["Total"].abs()
        #*** Devolver DataFrame Procesado:
        return df
    
    #** Metodo para eliminar columnas:
    def _eliminar_columnas(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Elimina las columnas que ya no son necesarias después del procesamiento.
        Columnas eliminadas: 'Comprobante'.
        Si alguna no existe, se ignora sin error.
        """
        columnas_a_eliminar = ["Comprobante", "IVA 10.5%", "IVA 21%", "IVA 27%", "Gravado 10.5%", "Gravado 21%", "Gravado 27%"]
        #*** Determinar cuáles existen realmente
        existentes = [c for c in columnas_a_eliminar if c in df.columns]
        faltantes = [c for c in columnas_a_eliminar if c not in df.columns]
        #*** Eliminar las existentes
        df = df.drop(columns=existentes, errors="ignore")
        #*** Devolver DataFrame Procesado:
        return df
    
    #** Metodo para renombrar columnas:
    def _renombrar_columnas(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Renombra columnas según convención interna.
        (Actualmente sin cambios definidos.)
        """
        columnas_renombrar = {
            # "AntiguoNombre": "NuevoNombre"
        }
        existentes = {k: v for k, v in columnas_renombrar.items() if k in df.columns}
        faltantes = [k for k in columnas_renombrar.keys() if k not in df.columns]
        df = df.rename(columns=existentes)
        if existentes:
            print(Fore.YELLOW + f"🔤 Columnas renombradas: {existentes}" + Fore.RESET)
        if faltantes:
            print(Fore.LIGHTBLACK_EX + f"(No se encontraron para renombrar: {faltantes})" + Fore.RESET)
        return df
    
    #** Metodo para ordenar data frame:
    def _ordenar_df(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Orquesta la ordenación general del DataFrame:
        - Ordena los registros (filas) según el tipo de comprobante.
        - Ordena las columnas según el orden lógico interno.
        """
        #*** Ordenar Registros:
        df = self.__ordenar_registros(df)
        #*** Ordenar Columnas:
        df = self.__ordenar_columnas(df)
        #*** Devolver DataFrame:
        return df
    
    #* METODOS AUXILIARES:
    #** Metodo auxiliar para procesar Tipo:
    def __procesar_tipo_factura(self, comprobante: str) -> str:
        """
        Extrae los primeros 6 caracteres del comprobante y los transforma
        según el mapeo establecido. Si no coincide, mantiene el valor original.
        """
        #*** Extraer primeros 6 caracteres
        prefijo = comprobante[:6].strip() if isinstance(comprobante, str) else ""
        #*** Mapeo de tipos
        mapa_tipos = {
            "Fact A": "FA",
            "Fact C": "FC",
            "Cred A": "NCA",
            "Cred C": "NCC",
            "Deb A": "NDA",
        }
        #*** Retornar el valor mapeado o el original
        return mapa_tipos.get(prefijo, prefijo)

    #** Metodo auxiliar para procesar Numero_Factura (PPPP-NNNNNNNN):
    def __procesar_numero_factura(self, comprobante: str):
        """
        Devuelve el Numero_Factura como TEXTO en formato:
        'PPPP-NNNNNNNN' a partir de los dígitos del comprobante.
        Ej:
        'Fact A 000300013837' -> '0003-00013837'
        'Fact A 27-31067'     -> '0027-00031067'  (si viniera sucio)
        """
        if not isinstance(comprobante, str):
            return pd.NA
        solo_numeros = "".join(c for c in comprobante if c.isdigit())
        if not solo_numeros:
            return pd.NA
        # Tomamos PV+NRO: 12 dígitos (4 + 8)
        ultimos_12 = solo_numeros[-12:] if len(solo_numeros) >= 12 else solo_numeros.zfill(12)
        pv = ultimos_12[:4].zfill(4)
        nro = ultimos_12[4:].zfill(8)
        return f"{pv}-{nro}"
    
    #** Metodo auxiliar: ordenar registros
    def __ordenar_registros(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Ordena las filas del DataFrame según las siguientes condiciones:
        1 -Proveedor (A → Z)
        2 -Numero (menor → mayor)
        3 -Total (mayor → menor)
        Si alguna columna no existe, se ignora en el ordenamiento.
        """
        #*** Validar columnas disponibles
        columnas_existentes = df.columns.tolist()
        claves_orden = []
        if "Proveedor" in columnas_existentes:
            claves_orden.append("Proveedor")
        if "Numero" in columnas_existentes:
            claves_orden.append("Numero")
        if "Total" in columnas_existentes:
            claves_orden.append("Total")
        #*** Determinar sentidos de orden (True=ascendente / False=descendente)
        orden_ascendente = []
        for c in claves_orden:
            if c in ["Proveedor", "Numero"]:
                orden_ascendente.append(True)
            elif c == "Total":
                orden_ascendente.append(False)
        if not claves_orden:
            print(Fore.LIGHTBLACK_EX + "No hay columnas válidas para ordenar registros. Se mantiene el orden original." + Fore.RESET)
            return df
        #*** Ordenar DataFrame
        df = df.sort_values(by=claves_orden, ascending=orden_ascendente, na_position="last")
        df = df.reset_index(drop=True)
        #*** Devolver DataFrame Ordenado:
        return df
    
    #** Metodo auxiliar: ordenar columnas
    def __ordenar_columnas(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Ordena las columnas del DataFrame según el orden lógico interno.
        Las columnas no incluidas se agregan al final sin modificar su orden.
        """
        #*** Definir orden sugerido general
        orden_columnas = [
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
        #*** Detectar columnas existentes
        columnas_existentes = [c for c in orden_columnas if c in df.columns]
        columnas_restantes = [c for c in df.columns if c not in columnas_existentes]
        #*** Reordenar DataFrame
        df = df[columnas_existentes + columnas_restantes]
        #*** Devolver DataFrame Ordenado:
        return df

