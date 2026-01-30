# Archivo: BACKEND\exports\excel_exporter.py

#* IMPORTACIONES DE BIBLIOTECAS
#** Bibliotecas de Python:
import os
import shutil
from colorama import Fore
from typing import Tuple
import pandas as pd
from openpyxl import load_workbook
from openpyxl.utils import column_index_from_string, get_column_letter
from openpyxl.utils.cell import range_boundaries
from copy import copy
from openpyxl.worksheet.worksheet import Worksheet
from openpyxl.formula.translate import Translator
from openpyxl.worksheet.cell_range import CellRange
#** Bibliotecas Propias:
#**** Utilidades:
from BACKEND.utils.util_exceptions import safe_call


#* Clase "ExcelExporter"
class ExcelExporter:
    """
    Exportador de Excel basado en template.
    """
    #** Metodo Constructor de la Clase:
    def __init__(self, template_path: str):
        """
        Inicializa el exportador con la ruta del template.
        """
        #*** Paths:
        #**** Path del Template:
        self.template_path = template_path

    
    #* METODOS PUBLICOS GENERALES:
    #** Metodo para exportar resultados a exel:
    def exportar(
        self,
        output_path: str,
        df_afip: pd.DataFrame,
        df_aqua: pd.DataFrame,
        df_comparacion: pd.DataFrame,
        df_sobrantes: pd.DataFrame = None,
        df_resumen_general: pd.DataFrame = None,
        df_resumen_errores: pd.DataFrame = None,
        ) -> str:
        """
        Pipeline de exportación (por etapas):
        1) Copiar template a output_path
        2) Abrir workbook
        3) Pegar DF AFIP / AQUA / COMPARACION / SOBRANTES
        4) Pegar Resúmenes (Generales + Errores)
        5) Guardar
        """
        #*** 1) Copiar template
        self._copiar_template(output_path)
        #*** 2) Abrir workbook
        wb = self._abrir_workbook(output_path)
        #*** 3) Completar Excel:
        #**** 3.1 Pegar AFIP
        self._pegar_df_en_sheet(
            wb=wb,
            df=df_afip,
            sheet_name="AFIP",
            start_cell="A2",
            incluir_headers=False,
        )
        #**** 3.2 Pegar AQUA:
        self._pegar_df_en_sheet(
            wb=wb,
            df=df_aqua,
            sheet_name="AQUA",
            start_cell="A2",
            incluir_headers=False,
        )
        #**** 3.3 Pegar Comparación:
        # 3.3.1 Parte de AFIP
        df_comp_afip = df_comparacion[[c for c in df_comparacion.columns if c.endswith("_AFIP")]].copy()
        self._pegar_df_en_sheet(
            wb=wb,
            df=df_comp_afip,
            sheet_name="comparacion_facturas",
            start_cell="A3",
            incluir_headers=False,
        )
        # 3.3.2 Parte de AQUA
        df_comp_aqua = df_comparacion[[c for c in df_comparacion.columns if c.endswith("_AQUA")]].copy()
        self._pegar_df_en_sheet(
            wb=wb,
            df=df_comp_aqua,
            sheet_name="comparacion_facturas",
            start_cell="J3",
            incluir_headers=False,
        )
        # 3.3.3 Actualizar tablas (expandir rangos)
        self._actualizar_tablas(wb=wb)
        #**** 3.4 Pegar Sobrantes:
        if df_sobrantes is not None:
            self._pegar_df_en_sheet(
                wb=wb,
                df=df_sobrantes,
                sheet_name="sobrantes",
                start_cell="A2",
                incluir_headers=False,
            )
        #**** 3.5 Pegar Resumen:
        # 3.5.1 Resumen General:
        if df_resumen_general is not None:
            self._pegar_df_en_sheet(
                wb=wb,
                df=df_resumen_general,
                sheet_name="RESUMEN",
                start_cell="B3",
                incluir_headers=False,
            )
        # 3.5.2 Resumen de Errores:
        if df_resumen_errores is not None:
            self._pegar_df_en_sheet(
                wb=wb,
                df=df_resumen_errores,
                sheet_name="RESUMEN",
                start_cell="E3",
                incluir_headers=False,
            )
        
        #*** 4) Guardar Excel:
        wb.save(output_path)
        print(Fore.GREEN + f"Archivo exportado: {output_path}" + Fore.RESET)
        return output_path
    
    #* METODOS PRIVADOS:
    #** Copiar template a la carpeta de exportación
    @safe_call()
    def _copiar_template(self, output_path: str):
        """
        Copia el template a la ruta de salida.
        """
        #*** Crear carpeta destino
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        #*** Copiar archivo
        shutil.copyfile(self.template_path, output_path)
        print(Fore.GREEN + f"Template copiado a: {output_path}" + Fore.RESET)
    
    #** Abrir el workbook de salida
    @safe_call()
    def _abrir_workbook(self, output_path: str):
        """
        Abre el workbook (mantiene fórmulas).
        """
        return load_workbook(output_path, data_only=False)

    #** Pegar DataFrame en una hoja
    @safe_call()
    def _pegar_df_en_sheet(
        self,
        wb,
        df: pd.DataFrame,
        sheet_name: str,
        start_cell: str = "A1",
        incluir_headers: bool = True,
        ):
        """
        Pega un DataFrame en la hoja indicada.
        """
        #*** Validar hoja
        if sheet_name not in wb.sheetnames:
            raise ValueError(f"No existe la hoja '{sheet_name}' en el template.")
        ws = wb[sheet_name]
        #*** Coordenadas de inicio
        start_row, start_col = self.__cell_to_rc(start_cell)
        r = start_row
        c0 = start_col
        #*** Encabezados
        if incluir_headers:
            for j, col_name in enumerate(df.columns):
                ws.cell(row=r, column=c0 + j, value=str(col_name))
            r += 1
        #*** Datos
        for i in range(len(df)):
            fila = df.iloc[i]
            for j, col_name in enumerate(df.columns):
                val = fila[col_name]
                if pd.isna(val):
                    val = None
                ws.cell(row=r + i, column=c0 + j, value=val)
    
    #** Actualizar Tablas de Comparacion:
    @safe_call()
    def _actualizar_tablas(self, wb):
        """
        Expande el rango (ref) de las tablas del template hasta la última fila con datos.
        """
        ws = wb["comparacion_facturas"]
        #**** AFIP
        self._update_table_after_append(
            ws=ws,
            table_name="tbl_AFIP",
            anchor_col_letter="A",
        )
        #**** AQUA
        self._update_table_after_append(
            ws=ws,
            table_name="tbl_AQUA",
            anchor_col_letter="J",
        )
        #**** COMPARACIONES
        self._update_table_after_append(
            ws=ws,
            table_name="tbl_comparaciones",
            anchor_col_letter="A",
        )
    
    #** Actualizar Tablas de Excel:
    def _update_table_after_append(self, ws: Worksheet, table_name: str, anchor_col_letter: str) -> bool:
        """
        - Extiende ref de la tabla hasta última fila real por columna ancla
        - Extiende fórmulas + estilos hacia abajo
        - Extiende formato condicional hacia abajo
        Retorna True si actualizó algo.
        """
        if not getattr(ws, "tables", None) or len(ws.tables) == 0:
            return False
        tbl = ws.tables.get(table_name)
        if tbl is None:
            # fallback por si cambia el dict
            for t in ws.tables.values():
                if getattr(t, "name", None) == table_name:
                    tbl = t
                    break
        if tbl is None:
            raise ValueError(f"No se encontró la tabla '{table_name}' en la hoja '{ws.title}'.")
        min_col, min_row, max_col, old_last_row = range_boundaries(tbl.ref)
        new_last_row = self.__last_row_by_anchor_col(ws, anchor_col_letter=anchor_col_letter, min_row=min_row)
        # Si no creció, no hacemos nada
        if new_last_row <= old_last_row:
            return False
        #**** 1) Extender ref
        new_ref = f"{get_column_letter(min_col)}{min_row}:{get_column_letter(max_col)}{new_last_row}"
        tbl.ref = new_ref
        #**** 2) Extender fórmulas/estilos desde la última fila vieja
        self.__fill_formulas_and_styles_down(
            ws=ws,
            min_col=min_col,
            max_col=max_col,
            template_row=old_last_row,
            start_row=old_last_row + 1,
            end_row=new_last_row,
        )
        #**** 3) Extender formato condicional
        self.__extend_conditional_formatting_down(
            ws=ws,
            min_col=min_col,
            max_col=max_col,
            table_min_row=min_row + 1,   # zona datos (sin header)
            old_last_row=old_last_row,
            new_last_row=new_last_row,
        )
        return True
    
    #* METODOS AUXILAIRES:
    def __fill_formulas_and_styles_down(
        self,
        ws: Worksheet,
        min_col: int,
        max_col: int,
        template_row: int,
        start_row: int,
        end_row: int,
        ):
        """
        Copia estilos y fórmulas desde template_row a filas [start_row..end_row]
        dentro de columnas [min_col..max_col].
        """
        if start_row > end_row:
            return
        for col in range(min_col, max_col + 1):
            src = ws.cell(row=template_row, column=col)
            src_value = src.value
            # Copiar estilo completo
            src_font = copy(src.font)
            src_fill = copy(src.fill)
            src_border = copy(src.border)
            src_alignment = copy(src.alignment)
            src_number_format = src.number_format
            src_protection = copy(src.protection)
            for r in range(start_row, end_row + 1):
                dst = ws.cell(row=r, column=col)
                # estilos
                dst.font = src_font
                dst.fill = src_fill
                dst.border = src_border
                dst.alignment = src_alignment
                dst.number_format = src_number_format
                dst.protection = src_protection
                # fórmulas (traducidas)
                if isinstance(src_value, str) and src_value.startswith("="):
                    dst.value = Translator(src_value, origin=src.coordinate).translate_formula(dst.coordinate)
    
    def __extend_conditional_formatting_down(
        self,
        ws: Worksheet,
        min_col: int,
        max_col: int,
        table_min_row: int,
        old_last_row: int,
        new_last_row: int,
        ):
        """
        Extiende rangos de formato condicional hacia abajo hasta new_last_row
        para reglas que aplican a columnas de la tabla y arrancan en zona datos.
        """
        cf = ws.conditional_formatting
        if not getattr(cf, "_cf_rules", None) or len(cf._cf_rules) == 0:
            return False
        changed_any = False
        items = list(cf._cf_rules.items())
        for key_obj, rules in items:
            old_sqref_str = str(key_obj.sqref) if hasattr(key_obj, "sqref") else str(key_obj)
            parts = old_sqref_str.replace(",", " ").split()
            new_parts = []
            touched = False
            for part in parts:
                try:
                    cr = CellRange(part)
                except Exception:
                    new_parts.append(part)
                    continue
                overlaps_cols = not (cr.max_col < min_col or cr.min_col > max_col)
                within_data_zone = cr.min_row >= table_min_row
                if overlaps_cols and within_data_zone and cr.max_row < new_last_row:
                    cr.max_row = new_last_row
                    new_parts.append(str(cr))
                    touched = True
                else:
                    new_parts.append(part)
            if not touched:
                continue
            new_sqref_str = " ".join(new_parts).strip()
            if not new_sqref_str or new_sqref_str == old_sqref_str:
                continue
            # Reemplazar rule set
            try:
                cf._cf_rules.pop(key_obj, None)
            except Exception:
                continue
            for r in rules:
                cf.add(new_sqref_str, r)
            changed_any = True
        return changed_any
    
    
    #* METODOS AUXILAIRES DE APOYO (HELPERS)
    def __cell_to_rc(self, cell: str) -> Tuple[int, int]:
        """
        Convierte "B3" -> (3,2)
        """
        col = ""
        row = ""
        for ch in cell:
            if ch.isalpha():
                col += ch
            else:
                row += ch
        return int(row), column_index_from_string(col.upper())
    
    def __last_row_by_anchor_col(self, ws: Worksheet, anchor_col_letter: str, min_row: int) -> int:
        """
        Última fila con datos mirando SOLO la columna ancla.
        """
        anchor_col = column_index_from_string(anchor_col_letter.upper())
        for r in range(ws.max_row, min_row - 1, -1):
            v = ws.cell(row=r, column=anchor_col).value
            if v is not None and str(v).strip() != "":
                return r
        return min_row  # mínimo: header
