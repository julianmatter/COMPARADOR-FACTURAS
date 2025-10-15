# Archivo: GUI/controllers/ctrl_ventana_principal.py

#* IMPORTACIONES DE BIBLIOTECAS
#** Bibliotecas de Python:
from colorama import Fore
import os
import pandas as pd
#** Bibliotecas Propias:
#**** Processors:
from BACKEND.processors.processor_afip import ProcessorAFIP
from BACKEND.processors.processor_aqua import ProcessorAQUA
#**** Comparador:
from BACKEND.comparador.comparador_facturas import  ComparadorDataFramesFacturas
#**** Analizador:
from BACKEND.analisis.analizador_recomendaciones_facturas import AnalizadorRecomendacionesFacturas
#**** Utilidades:
from BACKEND.utils.util_exceptions import safe_call

#* Clase "ControladorVentanaPrincipal":
class ControladorVentanaPrincipal:
    """
    Controlador principal del Comparador de Facturas.
    Gestiona las acciones de la ventana principal.
    """
    #* Método Constructor:
    def __init__(self, ventana_principal):
        #*** Ventana Principal:
        self.ventana_principal = ventana_principal
        #*** Ruta Actual:
        self.ruta_actual = os.getcwd()


    #* MÉTODOS PÚBLICOS GENERALES:
    #** Método para ejecutar el procesamiento:
    @safe_call()
    def procesar(self):
        """
        Lógica principal del botón 'Procesar'.
        Por ahora solo imprime un mensaje de confirmación.
        """
        print(Fore.CYAN + ">>> Iniciando procesamiento general..." + Fore.RESET)
        try:
            #*** 1. Obtener rutas de archivos
            rutas = self._obtener_rutas_archivos()
            #*** 2. Procesar ambos archivos
            #**** Procesar Facturas de AFIP:
            proc_afip = ProcessorAFIP(rutas["afip"])
            df_afip = proc_afip.procesar()
            #**** Procesar Facturas de AQUA:
            proc_aqua = ProcessorAQUA(rutas["aqua"])
            df_aqua = proc_aqua.procesar()
            #*** 3. Comparar DataFrames
            comparador = ComparadorDataFramesFacturas(df_afip, df_aqua)
            resultados = comparador.comparar()
            #*** 4 Analizar Recomendaciones
            analizador = AnalizadorRecomendacionesFacturas()
            df_comparacion_corr = analizador.analizar_diferencias_montos(
                df_comparacion=resultados["comparacion"],
                )
            df_faltantes_aqua_corr = analizador.analizar_faltantes_aqua(
                df_faltantes_aqua=resultados["faltantes_aqua"],
                df_faltantes_afip=resultados["faltantes_afip"]
                )
            #*** 5. Exportar resultados
            self._exportar_excel_completo(
                df_afip,
                df_aqua,
                df_comparacion_corr,
                df_faltantes_aqua_corr,
                resultados["faltantes_afip"],
                resultados["resumen"]
            )
            #*** Notificar Exito:
            self.ventana_principal.mostrar_mensaje(
                texto="Exportación completada correctamente.",
                titulo="Proceso finalizado.",
            )
        except Exception as e:
            #*** Mostrar mensaje de error visual en la interfaz
            self.ventana_principal.mostrar_mensaje(
                texto=str(e),
                tipo="error",
                titulo="Error en el procesamiento"
            )
            #*** También mostrar en consola
            print(Fore.RED + f"Error en el procesamiento: {e}" + Fore.RESET)
    
    
    #* MÉTODOS PRIVADOS:
    #** Metodo para obtener rutas relativas de los archivos Excel:
    def _obtener_rutas_archivos(self) -> dict:
        """
        Busca los archivos 'facturas_afip.xlsx' y 'facturas_aqua.xlsx' en el directorio actual.
        Lanza error si alguno no existe.
        """
        ruta_afip = os.path.join(self.ruta_actual, "facturas_afip.xlsx")
        ruta_aqua = os.path.join(self.ruta_actual, "facturas_aqua.xlsx")
        if not os.path.exists(ruta_afip):
            raise FileNotFoundError("No se encontró el archivo 'facturas_afip.xlsx' en el directorio actual.")
        if not os.path.exists(ruta_aqua):
            raise FileNotFoundError("No se encontró el archivo 'facturas_aqua.xlsx' en el directorio actual.")
        return {"afip": ruta_afip, "aqua": ruta_aqua}
    
    #** Metodo privado para exportar resultados a Excel:
    def _exportar_excel_completo(self, df_afip, df_aqua, df_comparacion, df_faltantes_aqua, df_faltantes_afip, df_resumen):
        """
        Exporta los resultados a un único archivo Excel con las siguientes hojas:
        - AFIP
        - AQUA
        - COMPARACION
        - FALTANTES AQUA
        - FALTANTES AFIP
        """
        #*** Obtener ruta de salida:
        carpeta_export = os.path.join(self.ruta_actual, "exportaciones")
        os.makedirs(carpeta_export, exist_ok=True)
        ruta_salida = os.path.join(carpeta_export, "comparacion_facturas.xlsx")
        #*** Exportar a Excel:
        with pd.ExcelWriter(ruta_salida, engine="openpyxl") as writer:
            #**** Resumen de Comparaciones:
            df_resumen.to_excel(writer, sheet_name="RESUMEN", index=False)
            #**** Facturas de AFIP
            df_afip.to_excel(writer, sheet_name="AFIP", index=False)
            #**** Facturas de AQUA:
            df_aqua.to_excel(writer, sheet_name="AQUA", index=False)
            #**** Comparacion de Facturas:
            df_comparacion.to_excel(writer, sheet_name="COMPARACION", index=False)
            #**** Facturas Faltantes en AQUA:
            df_faltantes_aqua.to_excel(writer, sheet_name="FALTANTES AQUA", index=False)
            #**** Facturas Faltantes en AFIP:
            df_faltantes_afip.to_excel(writer, sheet_name="FALTANTES AFIP", index=False)
        print(Fore.GREEN + f"Archivo exportado exitosamente en: {ruta_salida}" + Fore.RESET)
    
    
    #* METODOS AUXILIARES: