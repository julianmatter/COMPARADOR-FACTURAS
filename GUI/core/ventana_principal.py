# Modulo:Ventana Principal Design, creado para Crear clase Ventana Principal y su diseño de interfaz

#* IMPORTACIONES DE BIBLIOTACAS
#** Bicliotecas de Python:
import customtkinter as ctk
import tkinter.messagebox as mbox
#** Modulos Propios:
#**** Controladores:
from GUI.controllers.ctrl_ventana_principal import ControladorVentanaPrincipal
#**** Utilidades:
from GUI.utils.util_ventana import centrar_ventana
from BACKEND.utils.util_exceptions import safe_call


#* Clase "Ventana Principal":
class VentanaPrincipal(ctk.CTk):
    #* Metodo Constructor de la clase:
    def __init__(self, version):
        super().__init__()
        #*** Inicializacion del Sistema:
        #**** Variables de la Ventana Principal:
        self._inicializar_variables()                   # Inicializa variables de control principales
        #**** Componentes Principales de la Interfaz:
        self._inicializar_interfaz(version)             # Configura toda la UI
        #**** Vincular Controladores:
        self._vincular_controladores()                  # Vincular Controladores
        #**** Configurar Modo de la Interfaz:
        self.actualizar()
    
    
    #* METODOS PÚBLICOS GENERALES:
    #** Metodo para actualizar la Ventana Principal:
    def actualizar(self):
        """
        Actualiza la Ventana Principal
        """
        pass
    
    #** Metodo para mostrar footer en interfaz
    @safe_call()
    def mostrar_footer(self, texto: str, color_texto: str = "#888888", color_fondo: str = "transparent"):
        """
        Muestra el footer con el texto especificado en la ventana.
        Args:
            texto (str): Texto a mostrar en el footer.
            color_texto (str, opcional): Color del texto en formato hex. 
                                        Por defecto "#888888" (gris).
        """
        texto = "  " + texto + "  "
        self.footer.configure(text=texto, text_color=color_texto, fg_color =color_fondo)
        self.footer.place(x=0, rely=1.0, anchor="sw")
    
    #** Metodo para ocultar footer en interfaz:
    @safe_call()
    def ocultar_footer(self):
        """
        Oculta el footer de la ventana.
        """
        self.footer.place_forget()
    
    #** Estado procesamiento (UI)
    #*** Iniciar Procesamiento:
    @safe_call()
    def iniciar_procesamiento(self, texto_footer: str = "Procesando..."):
        """
        ---
        """
        self.boton_procesar.configure(state="disabled")
        self.boton_manual.configure(state="disabled")
        #**** Mostrar Progress Bar:
        self.progress.pack(pady=(6, 0))
        self.progress.start()
        #**** Footer
        self.mostrar_footer(texto_footer, color_texto="#6b7280")
    
    #*** Finalizar Procesamiento:
    @safe_call()
    def finalizar_procesamiento(self, texto_footer: str = "Proceso finalizado ✅"):
        """
        ---
        """
        #**** Detener Progress Bar
        self.progress.stop()
        self.progress.pack_forget()
        #**** Activar Boton de Procesamiento:
        self.boton_procesar.configure(state="normal")
        self.boton_manual.configure(state="normal")
        #**** Mostrar Footer:
        self.mostrar_footer(texto_footer, color_texto="#10b981")

    #** Estado: actualizar texto del footer durante el proceso
    @safe_call()
    def actualizar_estado(self, texto: str, color_texto: str = "#6b7280"):
        """
        ---
        """
        self.mostrar_footer(texto, color_texto=color_texto)
    
    #** Metodo para mostrar mensaje:
    @safe_call()
    def mostrar_mensaje(self, texto: str, tipo: str = "info", titulo: str = None):
        """
        Muestra un mensaje emergente según el tipo indicado.
        Args:
            texto (str): Mensaje a mostrar.
            tipo (str): 'info', 'error', 'advertencia'
            titulo (str): Título del mensaje. Si no se especifica, se asigna por defecto según el tipo.
        """
        if tipo == "error":
            titulo = titulo or "Error"
            mbox.showerror(titulo, texto)
        elif tipo in ("advertencia", "warning"):
            titulo = titulo or "Advertencia"
            mbox.showwarning(titulo, texto)
        else:
            titulo = titulo or "Información"
            mbox.showinfo(titulo, texto)
    
    
    #* METODOS PRIVADOS:
    #** Metodo para iniciar variables de control principales:
    def _inicializar_variables(self):
        """
        Inicializa variables de la ventana principal.
        """
        pass
    
    #** Metodo para iniciar componentes de la interfaz grafica:
    def _inicializar_interfaz(self, version):
        """
        Agrupa todos los pasos necesarios para armar la interfaz inicial:
        - Configuración de ventana
        - Creación de botón principal.
        """
        #*** Configuración General de la Ventana:
        self.__config_window(version)
        #*** Configuración del Cuerpo Principal:
        self.__config_cuerpo_principal()
    
    #** Metodo para vincular controladores:
    def _vincular_controladores(self):
        """
        Vincular controladores de la ventna principal.
        """
        #*** Ventana Principal:
        self.__vincular_ctrl_ventana_ppal()
    
    
    #* METODOS AUXILIARES:
    #** Metodo de Configuracion de la Ventana Principal:
    def __config_window(self, version):
        """
        Configura las propiedades iniciales de la ventana principal del programa.
        """
        #*** Titulo de la Ventana Grafica:
        ctk.set_appearance_mode("light")
        self.title(f"Facturas ARCA/AQUA {version}")
        #*** Icono de la Ventana Grafica:
        # self.iconbitmap(r"resources\images\flexio.ico")
        #*** Dimensiones de la Ventana:
        ancho, alto = 450, 220
        centrar_ventana(self, ancho, alto)
        #*** Bloquear redimensionameinto:
        self.resizable(False, False)
        
    #** Metodo de Configuracion del Cuerpo Principal:
    def __config_cuerpo_principal(self):
        """
        Crea el cuerpo principal con título, botones y feedback de estado.
        """
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.pack(expand=True, fill="both", padx=18, pady=14)
        #**** Header
        self.lbl_titulo = ctk.CTkLabel(
            frame,
            text="Comparador de Facturas ARCA / AQUA",
            font=("Arial", 18, "bold"),
            text_color="#1f2937",
        )
        self.lbl_titulo.pack(pady=(0, 2))
        self.lbl_subtitulo = ctk.CTkLabel(
            frame,
            text="Genera un Excel con comparación de facturas entre sistemas.",
            font=("Arial", 12),
            text_color="#6b7280",
        )
        self.lbl_subtitulo.pack(pady=(0, 12))
        #**** Botón principal
        self.boton_procesar = ctk.CTkButton(
            master=frame,
            text="Procesar",
            width=220,
            height=46,
            font=("Arial", 16, "bold"),
            corner_radius=12,
            fg_color="#2E86DE",
            hover_color="#1B4F72",
        )
        self.boton_procesar.pack(pady=(0, 10))
        # Acciones secundarias
        acciones = ctk.CTkFrame(frame, fg_color="transparent")
        acciones.pack(pady=(0, 10))
        self.boton_manual = ctk.CTkButton(
            master=acciones,
            text="Manual",
            width=110,
            height=34,
            corner_radius=10,
            fg_color="#10b981",
            hover_color="#059669",
        )
        self.boton_manual.grid(row=0, column=0, padx=6)
        #**** Progreso (indeterminado)
        self.progress = ctk.CTkProgressBar(frame, width=320)
        self.progress.set(0)
        self.progress.pack(pady=(6, 0))
        self.progress.pack_forget()  # oculto por defecto
        #**** Footer
        self.footer = ctk.CTkLabel(
            self,
            text="",
            font=("Arial", 11),
            text_color="#888888",
            fg_color="transparent",
        )

    #** Vincular Controladores Cuerpo Principal:
    def __vincular_ctrl_ventana_ppal(self):
        """
        Crea la instancia del controlador principal y vincula sus métodos con los widgets.
        """
        #*** Crear instancia del controlador
        self.ctrl_ventana_ppal = ControladorVentanaPrincipal(self)
        #*** Vincular botón principal al método del controlador
        self.boton_procesar.configure(
            command=self.ctrl_ventana_ppal.procesar
        )
        #*** Vincular botón Manual
        self.boton_manual.configure(command=self.ctrl_ventana_ppal.abrir_manual)
