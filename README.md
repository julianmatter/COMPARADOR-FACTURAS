# 🧾 Comparador de Facturas AFIP ↔ AQUA

**Software de control, conciliación y análisis de facturación.**  

Este sistema permite comparar automáticamente los registros de facturación del sistema **AQUA** con los comprobantes emitidos en **AFIP**, detectando diferencias, errores y facturas faltantes.  
Incluye herramientas de análisis inteligente que sugieren posibles correcciones basadas en similitud de datos (número, fecha y CUIT), optimizando los procesos de control contable y administrativo.

---

## 📌 Características Principales  

✅ **Comparación automática entre AFIP y AQUA**  
Cruza las bases de datos de ambos sistemas y detecta coincidencias, diferencias y faltantes de manera inmediata.  

✅ **Análisis inteligente de similitudes**  
Usa algoritmos de coincidencia difusa (*fuzzy matching*) para detectar posibles errores en número o fecha, incluso cuando hay variaciones menores.  

✅ **Recomendaciones automáticas**  
Sugiere acciones correctivas como “Corregir número”, “Corregir fecha” o “Cargar factura nueva”, basadas en un análisis ponderado de similitud.  

✅ **Exportación de resultados a Excel**  
Genera automáticamente un informe completo con todas las facturas comparadas, faltantes y recomendaciones.  

✅ **Diseño modular y escalable**  
Cada parte del sistema (procesadores, comparador y analizador) funciona de forma independiente y puede evolucionar sin afectar al resto del proyecto.  

✅ **Colores de estado y trazabilidad clara**  
Todos los mensajes en consola utilizan colores diferenciados para facilitar el seguimiento de procesos y depuración.

---

## ⚙️ Requisitos del Sistema  

- **Lenguaje:** Python `3.10+`  
- **Entorno recomendado:** [Anaconda](https://www.anaconda.com/) o [Miniconda](https://docs.conda.io/en/latest/miniconda.html)  
  (también puede ejecutarse en un entorno virtual `venv`, pero se recomienda Conda por su facilidad de manejo).  

- **Sistema Operativo:** Windows 10/11  
  *(Compatibilidad con Linux/Mac en desarrollo)*  

- **Dependencias:** Listadas en `requirements.txt`.  