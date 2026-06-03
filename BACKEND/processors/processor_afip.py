# Archivo: BACKEND/processors/processor_afip.py

#* IMPORTACIONES DE BIBLIOTECAS
#** Bibliotecas de Python:
import pandas as pd
from colorama import Fore
#** Bibliotecas Propias:
#**** Utilidades:
from BACKEND.utils.util_exceptions import safe_call

#* Clase "ProcessorAFIP":
class ProcessorAFIP:
    """
    Procesador del archivo de facturas de AFIP.
    Se encarga de leer y devolver el DataFrame original.
    """
    #** Metodo Constructor de la Clase:
    def __init__(self, ruta_archivo: str):
        self.ruta = ruta_archivo

    #* METODOS PUBLICOS GENERALES:
    #** Metodo para procesar excel de facturas (AFIP)
    def procesar(self) -> pd.DataFrame:
        """
        Pipeline de procesamiento del archivo AFIP.
        1. Leer Excel.
        2. Filtrar columnas.
        3. Procesar campos clave.
        4. Procesar tipo de factura.
        5. Eliminar columnas no necesarias.
        6. Renombrar columnas.
        7. Ordenar columnas finales.
        """
        print(Fore.YELLOW + f">>> Procesando archivo AFIP: {self.ruta}" + Fore.RESET)
        #*** Leer DataFrame:
        df = pd.read_excel(self.ruta)
        #*** Procesar Data Frame:
        #**** Filtrado Inicial de Columnas
        df = self._filtrar_columnas_iniciales(df)
        #**** Procesar Numero Factura:
        df = self._procesar_numero_factura(df)
        #**** Procesar NetO.
        df = self._procesar_neto(df)
        #**** Procesar Total IVA:
        df = self._procesar_total_iva(df)
        #**** Procesar Total:
        df = self._procesar_total(df)
        #**** Procesar Tipo de Factura:
        df = self._procesar_tipo_factura(df)
        #**** Eliminar Columnas No-Necesarias:
        df = self._eliminar_columnas(df)
        #**** Renombrar Columnas
        df = self._renombrar_columnas(df)
        #**** Ordenacion Final:
        df = self._ordenar_df(df)
        print(df.columns)
        #*** Devolver DataFrame:
        return df
    
    #* METODOS PRIVADOS:
    #** Metodo para filtrar columnas iniciales:
    def _filtrar_columnas_iniciales(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Selecciona únicamente las columnas relevantes del archivo AFIP.
        Si alguna columna falta, muestra advertencia y continúa con las disponibles.
        """
        columnas_deseadas = [
            "Fecha",
            "Tipo",
            "Denominación Emisor",
            "Punto de Venta",
            "Número Hasta",
            "Tipo Cambio",
            "Moneda",
            "Neto Gravado Total",
            "Total IVA",
            "Imp. Total",
            "Tipo Doc. Emisor",
            "Nro. Doc. Emisor",
        ]
        #*** Normalizar encabezados del Excel
        df.columns = [col.strip() for col in df.columns]
        #*** Verificar qué columnas existen realmente
        columnas_existentes = [c for c in columnas_deseadas if c in df.columns]
        faltantes = [c for c in columnas_deseadas if c not in df.columns]
        if faltantes:
            print(Fore.RED + f"Columnas faltantes en archivo AFIP: {faltantes}" + Fore.RESET)
        #*** Filtrar DataFrame
        df_filtrado = df[columnas_existentes].copy()
        return df_filtrado
    
    #** Método para procesar el número de factura:
    def _procesar_numero_factura(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Construye el ID de factura AFIP como TEXTO:
        'PPPP-NNNNNNNN' a partir de:
        - 'Punto de Venta'
        - 'Número Hasta'
        """
        cols_req = ["Punto de Venta", "Número Hasta"]
        for col in cols_req:
            if col not in df.columns:
                print(Fore.RED + f"No existe la columna '{col}' en el DataFrame AFIP." + Fore.RESET)
                return df
        #*** Normalizar Punto de Venta
        df["Punto de Venta"] = (
            df["Punto de Venta"]
            .astype(str)
            .str.replace(r"\D", "", regex=True)
            .str.zfill(4)
        )
        #*** Normalizar Número de factura
        df["Número Hasta"] = (
            df["Número Hasta"]
            .astype(str)
            .str.replace(r"\D", "", regex=True)
            .str.zfill(8)
        )
        #*** Construir ID de Factura (texto)
        df["Numero_Factura"] = df["Punto de Venta"] + "-" + df["Número Hasta"]
        return df
    
    #** Metodo para procesar el Neto:
    def _procesar_neto(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calcula el monto de 'Neto' en pesos, aplicando el tipo de cambio correspondiente.
        Usa como origen la columna AFIP 'Neto Gravado Total'.
        """
        if "Neto Gravado Total" not in df.columns:
            print(Fore.RED + "No existe la columna 'Neto Gravado Total' en el DataFrame AFIP. Se creará con valor 0.0." + Fore.RESET)
            df["Neto Gravado Total"] = 0.0
        if "Tipo Cambio" not in df.columns:
            print(Fore.LIGHTBLACK_EX + "(No existe la columna 'Tipo Cambio'; se asume valor 1.)" + Fore.RESET)
            df["Tipo Cambio"] = 1
        df["Neto Gravado Total"] = pd.to_numeric(df["Neto Gravado Total"], errors="coerce").fillna(0.0)
        df["Tipo Cambio"] = pd.to_numeric(df["Tipo Cambio"], errors="coerce").fillna(1.0)
        df["Neto"] = df["Neto Gravado Total"] * df["Tipo Cambio"]
        return df
    
    #** Metodo para procesar el Total del IVA:
    def _procesar_total_iva(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calcula el monto de 'Total IVA' en pesos, aplicando el tipo de cambio correspondiente.
        Si 'Tipo Cambio' no existe o está vacío, asume valor 1.
        Si 'Total IVA' no existe, se crea con 0.0 para mantener la estructura.
        """
        #*** Verificar columna 'Total IVA'
        if "Total IVA" not in df.columns:
            print(Fore.RED + "No existe la columna 'Total IVA' en el DataFrame AFIP. Se creará con valor 0.0." + Fore.RESET)
            df["Total IVA"] = 0.0
        #*** Verificar columna 'Tipo Cambio'
        if "Tipo Cambio" not in df.columns:
            print(Fore.LIGHTBLACK_EX + "(No existe la columna 'Tipo Cambio'; se asume valor 1.)" + Fore.RESET)
            df["Tipo Cambio"] = 1
        #*** Convertir a numérico
        df["Total IVA"] = pd.to_numeric(df["Total IVA"], errors="coerce").fillna(0.0)
        df["Tipo Cambio"] = pd.to_numeric(df["Tipo Cambio"], errors="coerce").fillna(1.0)
        #*** Calcular IVA en pesos
        df["Total IVA"] = df["Total IVA"] * df["Tipo Cambio"]
        #*** Devolver DataFrame Procesado:
        return df
    
    #** Método para calcular el total en pesos:
    def _procesar_total(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calcula el total convertido multiplicando 'Imp. Total' * 'Tipo Cambio'.
        Si 'Tipo Cambio' está vacío o no existe, asume 1.
        """
        if "Imp. Total" not in df.columns:
            print(Fore.RED + "No existe la columna 'Imp. Total' en el DataFrame AFIP." + Fore.RESET)
            return df
        #*** Asegurar que las columnas sean numéricas
        df["Imp. Total"] = pd.to_numeric(df["Imp. Total"], errors="coerce").fillna(0)
        if "Tipo Cambio" in df.columns:
            df["Tipo Cambio"] = pd.to_numeric(df["Tipo Cambio"], errors="coerce").fillna(1)
        else:
            df["Tipo Cambio"] = 1
        #*** Crear columna Total
        df["Total"] = df["Imp. Total"] * df["Tipo Cambio"]
        #*** Devolver DataFrame Procesado:
        return df
    
    #** Metodo para procesar tipo de factura:
    def _procesar_tipo_factura(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clasifica la factura según su tipo (A, B, C, etc.).
        Aplica un mapeo de valores del campo 'Tipo' a códigos internos.
        Para tipos "Operación Sujeta a Retención", además agrega una observación.
        """
        if "Tipo" not in df.columns:
            print(Fore.RED + "No existe la columna 'Tipo' en el DataFrame AFIP." + Fore.RESET)
            return df
        #*** Asegurar que exista Observaciones (por si el orden del pipeline cambia)
        if "Observaciones" not in df.columns:
            df["Observaciones"] = ""
        #*** Tipos especiales que requieren observación
        tipos_retencion = {
            "51 - Factura A con leyenda Operación Sujeta a Retención",
            "53 - Nota de Crédito A con leyenda Operación Sujeta a Retención",
        }
        #*** Marcar filas con retención
        mask_ret = df["Tipo"].isin(tipos_retencion)
        #**** Diccionario de transformación
        mapa_tipos = {
            "1 - Factura A": "FA",
            "2 - Nota de Débito A": "NDA",
            "3 - Nota de Crédito A": "NCA",
            "6 - Factura B": "FB",
            "8 - Nota de Crédito B": "NCB",
            "11 - Factura C": "FC",
            "13 - Nota de Crédito C": "NCC",
            "15 - Recibo C": "RC",
            # Nuevos tipos:
            "51 - Factura A con leyenda Operación Sujeta a Retención": "FAL",
            "53 - Nota de Crédito A con leyenda Operación Sujeta a Retención": "NCAL",
        }
        #**** Aplicar mapeo (conserva original si no está mapeado)
        df["Tipo"] = df["Tipo"].apply(lambda x: mapa_tipos.get(x, x))
        #**** Agregar observación en las filas con retención (sin pisar texto existente)
        if mask_ret.any():
            suf = " Operación Sujeta a Retención"
            obs = df.loc[mask_ret, "Observaciones"].fillna("").astype(str)
            df.loc[mask_ret, "Observaciones"] = obs.apply(
                lambda s: (s + suf) if (s.strip() and suf.strip() not in s) else (s + suf if suf.strip() not in s else s)
            )
        return df

    #** Metodo para eliminar columnas:
    def _eliminar_columnas(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Elimina las columnas que ya no son necesarias después del procesamiento.
        Columnas eliminadas: 'Tipo Cambio', 'Moneda', 'Imp. Total'.
        Si alguna no existe, se ignora sin error.
        """
        columnas_a_eliminar = ["Tipo Cambio", "Moneda", "Imp. Total", "Tipo Doc. Emisor", "Número Hasta", "Punto de Venta", "Neto Gravado Total"]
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
        Actualmente:
            - 'Número Hasta' -> 'Numero'
            - 'Nro. Doc. Emisor' -> 'CUIT'
        """
        #*** Diccionario de renombrado
        columnas_renombrar = {
            "Numero_Factura": "Numero",
            "Nro. Doc. Emisor": "CUIT",
        }
        #*** Filtrar solo las que realmente existen
        existentes = {k: v for k, v in columnas_renombrar.items() if k in df.columns}
        faltantes = [k for k in columnas_renombrar.keys() if k not in df.columns]
        #*** Renombrar columnas
        df = df.rename(columns=existentes)
        #*** Devolver DataFrame Procesado:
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
    #** Metodo auxiliar: ordenar registros
    def __ordenar_registros(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Ordena las filas del DataFrame según las siguientes condiciones:
        1- Proveedor (A → Z)
        2- Numero (menor → mayor)
        3- Total (mayor → menor)
        Si alguna columna no existe, se ignora en el ordenamiento.
        """
        #*** Validar columnas disponibles
        columnas_existentes = df.columns.tolist()
        claves_orden = []
        #*** Condicion 1 --> Emisor
        if "Denominación Emisor" in columnas_existentes:
            claves_orden.append("Denominación Emisor")
        #*** Condicion 2 --> Numero de Factura
        if "Numero" in columnas_existentes:
            claves_orden.append("Numero")
        #*** Condicion 3 --> Total
        if "Total" in columnas_existentes:
            claves_orden.append("Total")
        #*** Determinar sentidos de orden (True=ascendente / False=descendente)
        orden_ascendente = []
        for c in claves_orden:
            if c in ["Denominación Emisor", "Numero"]:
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
            "Fecha",
            "Tipo",
            "Numero",
            "Denominación Emisor",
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

