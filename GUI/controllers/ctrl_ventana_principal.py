# Archivo: GUI/controllers/ctrl_ventana_principal.py

#* IMPORTACIONES DE BIBLIOTECAS
#** Bibliotecas de Python:
import os
import threading
from colorama import Fore
import sys
import subprocess
#** Módulos Propios:
#**** Processors:
from BACKEND.processors.processor_afip import ProcessorAFIP
from BACKEND.processors.processor_aqua import ProcessorAQUA
#**** Comparador:
from BACKEND.comparador.comparador_facturas import ComparadorDataFramesFacturas
#**** Analizador:
from BACKEND.analisis.analizador_resumen_facturas import AnalizadorResumenFacturas
#**** Exportador:
from BACKEND.exports.excel_exporter import ExcelExporter
#**** Utilidades:
from BACKEND.utils.util_exceptions import safe_call


#* Clase "ControladorVentanaPrincipal":
class ControladorVentanaPrincipal:
    """
    Controlador principal del Comparador de Facturas.
    Responsabilidades:
    - Orquestar el pipeline de procesamiento (AFIP -> AQUA -> comparación -> resumen -> exportación)
    - Actualizar el estado de la UI (footer + progress bar) sin congelar la ventana (threading)
    """
    #* Método Constructor:
    def __init__(self, ventana_principal):
        #*** Dependencias:
        self.ventana_principal = ventana_principal
        #*** Configuración:
        self.base_dir = os.getcwd()

    
    #* MÉTODOS PÚBLICOS GENERALES:
    #** Ejecutar procesamiento completo (desde botón "Procesar"):
    @safe_call()
    def procesar(self):
        """
        Dispara el procesamiento en un hilo en segundo plano para no congelar la UI.
        """
        print(Fore.CYAN + ">>> Iniciando procesamiento general..." + Fore.RESET)
        #*** 1) UI: iniciar (hilo principal)
        self.ventana_principal.iniciar_procesamiento("Iniciando procesamiento...")
        #*** 2) Ejecutar pipeline en thread
        hilo = threading.Thread(target=self._run_procesamiento, daemon=True)
        hilo.start()

    #** Método placeholder para abrir manual:
    @safe_call()
    def abrir_manual(self):
        """
        Abre el manual de usuario ubicado en 'resources/manual.pdf' usando el visor
        de PDF predeterminado del sistema operativo.
        """
        ruta_manual = os.path.join(self.base_dir, "resources", "manual.pdf")
        if not os.path.exists(ruta_manual):
            raise FileNotFoundError(
                "No se encontró el manual en 'resources/manual.pdf'. "
                "Verificá que el archivo exista en la carpeta resources."
            )
        try:
            if os.name == "nt":
                os.startfile(ruta_manual)  # Windows
            elif sys.platform == "darwin":
                subprocess.run(["open", ruta_manual], check=False)  # macOS
            else:
                subprocess.run(["xdg-open", ruta_manual], check=False)  # Linux
            print(Fore.GREEN + f">>> [MANUAL] Abriendo manual: {ruta_manual}" + Fore.RESET)
        except Exception as e:
            print(Fore.RED + f">>> [MANUAL] No se pudo abrir el manual: {e}" + Fore.RESET)
            raise
    
    
    #* MÉTODOS PRIVADOS:
    #** Ejecutar pipeline (thread de fondo):
    def _run_procesamiento(self):
        """
        Ejecuta el pipeline completo de procesamiento.
        IMPORTANTE: Este método corre en un hilo de fondo.
        Cualquier actualización de UI debe hacerse vía self._ui(...)
        """
        vp = self.ventana_principal
        try:
            #*** 1) Rutas / inputs
            self.__ui("Buscando archivos...")
            rutas = self._obtener_rutas_archivos()
            #*** 2) Procesamiento de archivos
            #**** 2.1 AFIP
            self.__ui("Procesando AFIP...")
            df_afip = ProcessorAFIP(rutas["afip"]).procesar()
            #**** 2.2 AQUA
            self.__ui("Procesando AQUA...")
            df_aqua = ProcessorAQUA(rutas["aqua"]).procesar()
            #*** 3) Comparación
            self.__ui("Comparando facturas...")
            comparador = ComparadorDataFramesFacturas(df_afip, df_aqua)
            resultados = comparador.comparar()
            #*** 4) Resumen (métricas)
            self.__ui("Generando resumen...")
            resumen = AnalizadorResumenFacturas().generar_resumen(
                df_afip=df_afip,
                df_aqua=df_aqua,
                df_join=resultados["join"],
                df_sobrantes=resultados["sobrantes_aqua"],
            )
            #*** 5) Exportación
            self.__ui("Exportando Excel...")
            ruta_salida = self._exportar_resultados(
                rutas=rutas,
                df_afip=df_afip,
                df_aqua=df_aqua,
                resultados=resultados,
                resumen=resumen,
            )
            #*** 6) UI: finalizar OK
            vp.after(0, lambda: vp.finalizar_procesamiento("Proceso finalizado ✅"))
            vp.after(
                0,
                lambda: vp.mostrar_mensaje(
                    texto=f"Exportación completada correctamente.\n\nArchivo:\n{ruta_salida}",
                    titulo="Proceso finalizado.",
                ),
            )
        except Exception as e:
            #*** UI: finalizar error
            vp.after(0, lambda: vp.finalizar_procesamiento("Error en el procesamiento ❌"))
            vp.after(
                0,
                lambda: vp.mostrar_mensaje(
                    texto=str(e),
                    tipo="error",
                    titulo="Error en el procesamiento",
                ),
            )
            print(Fore.RED + f"Error en el procesamiento: {e}" + Fore.RESET)

    #** Exportación (encapsulada):
    def _exportar_resultados(self, rutas: dict, df_afip, df_aqua, resultados: dict, resumen: dict) -> str:
        """
        Exporta el Excel final y devuelve la ruta de salida generada.
        """
        #*** 1) Carpeta exportaciones
        carpeta_export = os.path.join(self.base_dir, "exportaciones")
        os.makedirs(carpeta_export, exist_ok=True)
        #*** 2) Ruta salida
        ruta_salida = os.path.join(carpeta_export, "comparacion_facturas.xlsx")
        #*** 3) Exportar
        exporter = ExcelExporter(template_path=rutas["template"])
        exporter.exportar(
            output_path=ruta_salida,
            df_afip=df_afip,
            df_aqua=df_aqua,
            df_comparacion=resultados["join"],
            df_sobrantes=resultados["sobrantes_aqua"],
            df_resumen_general=resumen["generales"],
            df_resumen_errores=resumen["errores"],
        )
        return ruta_salida

    #** Obtener rutas de archivos necesarios:
    def _obtener_rutas_archivos(self) -> dict:
        """
        Busca los archivos necesarios para el procesamiento:
        - inbox/facturas_afip.xlsx
        - inbox/facturas_aqua.xlsx
        - resources/template_comparador.xlsx
        Lanza FileNotFoundError si alguno no existe.
        """
        ruta_afip = os.path.join(self.base_dir, "inbox", "facturas_afip.xlsx")
        ruta_aqua = os.path.join(self.base_dir, "inbox", "facturas_aqua.xlsx")
        ruta_template = os.path.join(self.base_dir, "resources", "template_comparador.xlsx")
        if not os.path.exists(ruta_afip):
            raise FileNotFoundError("No se encontró el archivo 'inbox/facturas_afip.xlsx'.")
        if not os.path.exists(ruta_aqua):
            raise FileNotFoundError("No se encontró el archivo 'inbox/facturas_aqua.xlsx'.")
        if not os.path.exists(ruta_template):
            raise FileNotFoundError("No se encontró el archivo 'resources/template_comparador.xlsx'.")
        return {"afip": ruta_afip, "aqua": ruta_aqua, "template": ruta_template}

    
    #* METODOS AUXILAIRES:
    
    
    #* METODOS AUXILIARES DE APOYO (HELPERS):
    #** Helper: update UI state (footer) desde el thread:
    def __ui(self, texto: str):
        """
        Actualiza el texto del footer de forma thread-safe.
        """
        vp = self.ventana_principal
        vp.after(0, lambda: vp.actualizar_estado(texto))
    
