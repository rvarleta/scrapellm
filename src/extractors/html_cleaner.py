"""
html_cleaner.py — Limpia HTML crudo antes de enviarlo al LLM.

El objetivo es reducir drasticamente el numero de tokens sin perder
informacion relevante para la extraccion de datos.

Flujo:
    HTML crudo (500KB) -> BeautifulSoup -> texto limpio (10-20KB)
"""

from bs4 import BeautifulSoup
import re
import os


# Etiquetas HTML que nunca contienen informacion util para scraping.
# Todo lo que este dentro de estas etiquetas sera eliminado.
TAGS_TO_REMOVE = [
    "script",       # JavaScript
    "style",        # CSS
    "noscript",     # Contenido alternativo para navegadores sin JS
    "header",       # Cabecera de navegacion
    "footer",       # Pie de pagina
    "nav",          # Menus de navegacion
    "aside",        # Sidebars y widgets laterales
    "iframe",       # Contenido embebido externo
    "svg",          # Graficos vectoriales
    "img",          # Imagenes (solo el tag, no el texto alt)
    "video",        # Videos
    "audio",        # Audio
    "form",         # Formularios
    "button",       # Botones de UI
    "input",        # Campos de formulario
    "select",       # Dropdowns
    "textarea",     # Areas de texto
    "meta",         # Metadata del documento
    "link",         # Referencias a CSS externo
    "head",         # Todo el head del documento
]

# Atributos HTML que no aportan informacion de contenido.
# Los eliminamos para reducir ruido pero mantenemos el texto de los tags.
ATTRIBUTES_TO_REMOVE = [
    "class", "id", "style", "onclick", "onload",
    "data-*", "aria-*", "tabindex", "role",
]

# Limite de caracteres antes de truncar.
# Leemos desde variable de entorno con fallback a 80000.
MAX_HTML_CHARS = int(os.getenv("MAX_HTML_TOKENS", "80000")) * 4


def clean_html(raw_html: str) -> str:
    """
    Funcion principal. Toma HTML crudo y devuelve texto limpio.

    Args:
        raw_html: El HTML completo de la pagina

    Returns:
        Texto limpio, sin tags HTML, listo para enviar al LLM
    """
    if not raw_html or not raw_html.strip():
        return ""

    # BeautifulSoup parsea el HTML en un arbol de objetos navegables.
    # "lxml" es el parser mas rapido y robusto disponible.
    soup = BeautifulSoup(raw_html, "lxml")

    # Paso 1: Eliminar todos los tags de ruido y su contenido completo.
    for tag_name in TAGS_TO_REMOVE:
        for tag in soup.find_all(tag_name):
            tag.decompose()  # decompose() elimina el tag Y su contenido

    # Paso 2: Eliminar comentarios HTML <!-- como este -->
    for comment in soup.find_all(string=lambda text: isinstance(text, str) and text.startswith("<!--")):
        comment.extract()

    # Paso 3: Extraer solo el texto visible, separando bloques con saltos de linea.
    # separator="\n" pone un salto de linea entre cada elemento de bloque.
    # strip=True elimina espacios en blanco al inicio y final de cada fragmento.
    text = soup.get_text(separator="\n", strip=True)

    # Paso 4: Limpiar lineas vacias multiples.
    # El regex \n{3,} significa "tres o mas saltos de linea seguidos"
    # y los reemplaza por exactamente dos (un parrafo).
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Paso 5: Eliminar lineas que son solo espacios o caracteres de puntuacion.
    lines = text.split("\n")
    meaningful_lines = [
        line for line in lines
        if len(line.strip()) > 2  # Descartar lineas de 1-2 caracteres
    ]
    text = "\n".join(meaningful_lines)

    # Paso 6: Truncar si excede el limite de tokens.
    # Hacemos esto DESPUES de limpiar para maximizar el contenido util.
    if len(text) > MAX_HTML_CHARS:
        text = text[:MAX_HTML_CHARS]
        text += "\n\n[CONTENIDO TRUNCADO POR LIMITE DE TOKENS]"

    return text.strip()


def get_cleaning_stats(raw_html: str, clean_text: str) -> dict:
    """
    Utilidad para debugging: muestra cuanto se redujo el contenido.
    Util para verificar que el cleaner esta funcionando bien.

    Args:
        raw_html: HTML original
        clean_text: Texto limpio resultante

    Returns:
        Dict con estadisticas de reduccion
    """
    original_chars = len(raw_html)
    clean_chars = len(clean_text)
    reduction_pct = round((1 - clean_chars / original_chars) * 100, 1) if original_chars > 0 else 0

    return {
        "original_chars": original_chars,
        "clean_chars": clean_chars,
        "reduction_percent": reduction_pct,
        "estimated_tokens_saved": round((original_chars - clean_chars) / 4),
    }