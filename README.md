# 💰 Wellness Hub - Módulo de Finanzas

Este módulo (`finances`) es una parte integral de **Wellness Hub**, diseñado para llevar un control estricto, automatizado y visual de tus finanzas personales. 

## ✨ Características Principales

* **Dashboard Interactivo:** Un panel de control que muestra:
  * El total de gastos e ingresos del mes actual.
  * Una gráfica de dona (Donut Chart) de tus gastos divididos por categoría.
  * Una gráfica de barras con la evolución mensual de tus gastos (últimos 6 meses).
  * Un listado rápido de tus últimas transacciones.
* **Importación Automática de Estado de Cuenta (Banorte):** Puedes subir tu archivo CSV de Banorte y el sistema leerá automáticamente los registros, limpiando la información y preparando cada transacción.
* **Clasificación con Inteligencia Artificial (Gemini):** A través de la integración con la API de Google Gemini, el sistema analiza las descripciones de tus gastos (ej. "UBER EATS", "OXXO", "NETFLIX") y los asigna automáticamente a la categoría correcta, calculando la probabilidad de certeza de dicha categoría.
* **Gestión Manual:** Posibilidad de registrar transacciones de ingresos y gastos de forma manual, así como editar o eliminar registros existentes.

---

## 🛠 Arquitectura de Modelos (Base de Datos)

El módulo se compone de 4 modelos principales:

1. **Category (Categoría):** 
   * Representa los grupos de gastos (ej. *Comida*, *Transporte*, *Entretenimiento*). 
   * Incluye colores (en formato hexadecimal) y emojis como íconos para mejorar la experiencia visual en el Dashboard.
2. **Account (Cuenta):** 
   * Representa las diferentes fuentes de dinero o tarjetas (ej. *Tarjeta Banorte Débito*, *Efectivo*).
3. **Transaction (Transacción):** 
   * El modelo central. Registra el monto, fecha, descripción, cuenta origen y a qué categoría pertenece.
   * Maneja dos tipos: `ingreso` y `gasto`.
   * Incluye campos para auditoría de la IA: `ai_confidence` (Nivel de confianza de la clasificación de Gemini) y `is_ai_categorized` (Booleano).
4. **BankStatement (Estado de Cuenta):** 
   * Sirve para llevar un registro histórico de qué archivos CSV (Estados de cuenta) se han subido, en qué fecha y a qué mes corresponden, previniendo subidas duplicadas.

---

## 🤖 ¿Cómo funciona la categorización con Gemini AI?

El archivo `parsers.py` y `views.py` trabajan en conjunto para procesar tus finanzas sin esfuerzo:

1. **Subida:** El usuario sube el archivo `.csv` exportado de su banco en la vista del Dashboard.
2. **Parseo:** La función `parse_banorte_csv` lee las líneas del archivo. Identifica si es un Abono (ingreso) o un Cargo (gasto) según las columnas específicas del formato Banorte.
3. **IA Batch Processing:** En lugar de hacer una petición a la IA por cada transacción (lo cual sería lento), el sistema envía un bloque (JSON) con todas las transacciones sin categoría a Gemini Flash.
4. **Clasificación:** Gemini devuelve el mismo JSON agregando la llave `category_id` (basado en tus categorías existentes) y el nivel de confianza.
5. **Guardado:** Las transacciones se guardan directamente en tu base de datos ya limpias y categorizadas.

---

## 🚀 Flujo de Uso Diario

1. **Día a Día:** Puedes añadir transacciones en efectivo directamente desde el botón "Nueva Transacción" usando el formulario manual.
2. **Fin de Mes / Quincena:** Descargas tu reporte de Banorte en `.csv` y lo subes en la sección "Importar Estado de Cuenta". En segundos, tendrás todo tu mes clasificado y visualizado en las gráficas de tu *Dashboard*.
3. **Resumen Inteligente:** El estado de tus finanzas (gastos de los últimos 7 días) se envía automáticamente a la vista de análisis de IA en la pantalla principal del Wellness Hub.

---

## ⚙️ Requisitos / Dependencias

Para que el módulo funcione en su totalidad, se requiere lo siguiente configurado en tu entorno:
* `google-genai` (Librería oficial de Gemini API).
* Variable de entorno `GEMINI_API_KEY` correctamente configurada en el sistema.
* Las categorías base ya creadas en la base de datos (puedes crearlas desde el panel de Administrador de Django).



prompt = (
    f"Eres un asesor financiero experto pero muy amigable y relajado de la app Wellness Hub. "
    f"Tu objetivo es dar motivación y consejos accionables al usuario basados en sus finanzas. "
    f"En el mes actual ha gastado en total ${float(total_gasto):,.2f} MXN. "
    f"Sus gastos por categoría son: {gastos_str}. "
    f"Evalúa rápidamente en qué está gastando más y dale 3 consejos breves, prácticos y motivadores para ayudarle a optimizar su bienestar financiero continuo. "
    f"FORMATO: Responde EXCLUSIVAMENTE en formato HTML (puedes usar <strong>, <p>, <ul>, <li>, emojis). No uses Markdown (como ** o #). Mantén la respuesta concisa y directa (máximo 3 párrafos y la lista de 3 consejos)."
)
