"""
smart_scraper.py — Orquesta el flujo completo del modo SmartScraper.

Este modulo une los tres modulos anteriores en un pipeline:
    URL + instrucciones
        -> playwright_manager  (carga la pagina)
        -> html_cleaner        (limpia el HTML)
        -> llm_extractor       (extrae los datos con Claude)
        -> ScrapeResult        (respuesta estructurada)
"""

import time
from src.browser.playwright_manager import scrape_url
from src.extractors.html_cleaner import clean_html
from src.extractors.llm_extractor import extract_data
from src.shared.models import ScrapeResult, ScrapeMetadata, ScrapeOptions


def run(
    url: str,
    instructions: str,
    options: ScrapeOptions = None,
) -> ScrapeResult:
    """
    Ejecuta el pipeline completo del SmartScraper.

    Args:
        url: La URL a scrapear
        instructions: Que datos extraer, en lenguaje natural
        options: Opciones opcionales (timeout, screenshot, etc.)

    Returns:
        ScrapeResult con los datos extraidos o el error si fallo
    """
    if options is None:
        options = ScrapeOptions()

    start_time = time.time()

    # Paso 1: Cargar la pagina con Playwright
    try:
        page_result = scrape_url(
            url=url,
            wait_for=options.wait_for,
            timeout_ms=options.timeout_ms,
            take_screenshot=options.take_screenshot,
        )
    except Exception as e:
        return ScrapeResult(
            success=False,
            data=None,
            metadata=ScrapeMetadata(url=url),
            error=f"Error cargando la pagina: {str(e)}",
        )

    # Paso 2: Limpiar el HTML
    try:
        clean_text = clean_html(page_result["html"])

        if not clean_text:
            return ScrapeResult(
                success=False,
                data=None,
                metadata=ScrapeMetadata(url=url),
                error="La pagina no tenia contenido de texto extraible",
            )
    except Exception as e:
        return ScrapeResult(
            success=False,
            data=None,
            metadata=ScrapeMetadata(url=url),
            error=f"Error limpiando el HTML: {str(e)}",
        )

    # Paso 3: Extraer datos con Claude
    try:
        extraction = extract_data(
            clean_text=clean_text,
            instructions=instructions,
        )
    except Exception as e:
        return ScrapeResult(
            success=False,
            data=None,
            metadata=ScrapeMetadata(url=url),
            error=f"Error en la extraccion con LLM: {str(e)}",
        )

    # Paso 4: Construir la respuesta final
    total_duration_ms = int((time.time() - start_time) * 1000)

    if extraction.get("error"):
        return ScrapeResult(
            success=False,
            data=None,
            metadata=ScrapeMetadata(
                url=url,
                tokens_used=extraction.get("tokens_used", 0),
                duration_ms=total_duration_ms,
            ),
            error=extraction["error"],
        )

    return ScrapeResult(
        success=True,
        data=extraction["data"],
        metadata=ScrapeMetadata(
            url=url,
            tokens_used=extraction.get("tokens_used", 0),
            duration_ms=total_duration_ms,
        ),
    )