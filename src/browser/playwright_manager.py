"""
playwright_manager.py — Maneja el browser headless para cargar paginas web.

Por que Playwright y no requests.get():
- Muchos sitios cargan contenido con JavaScript despues del HTML inicial
- requests.get() solo obtiene el HTML estatico, sin ejecutar JS
- Playwright abre un browser real que ejecuta todo el JavaScript
- Esto nos da el HTML final que ve el usuario, no el esqueleto vacio

Flujo:
    URL -> abrir browser -> navegar -> esperar carga -> retornar HTML
"""

import asyncio
from playwright.async_api import async_playwright, Browser, Page
from typing import Optional


# Argumentos necesarios para correr Chrome en entornos restringidos.
# En desarrollo local no todos son necesarios, pero los incluimos
# para que el codigo funcione igual en AWS Lambda sin cambios.
CHROMIUM_ARGS = [
    "--no-sandbox",                  # Desactiva el sandbox de seguridad de Chrome
    "--disable-setuid-sandbox",      # Necesario en Linux sin privilegios root
    "--disable-dev-shm-usage",       # Evita problemas de memoria compartida en Docker/Lambda
    "--disable-gpu",                 # No hay GPU en servidores, evita errores
    "--single-process",              # Un solo proceso, mas liviano para Lambda
    "--disable-extensions",          # Sin extensiones, mas rapido
    "--disable-background-networking",  # Sin requests en background
]


async def get_page_html(
    url: str,
    wait_for: str = "networkidle",
    timeout_ms: int = 10000,
    take_screenshot: bool = False,
) -> dict:
    """
    Abre el browser, navega a la URL, y retorna el HTML de la pagina.

    Args:
        url: La URL a scrapear
        wait_for: Cuando considerar la pagina como "cargada".
                  "networkidle" = cuando no hay requests de red por 500ms
                  "domcontentloaded" = cuando el HTML basico esta listo (mas rapido)
                  "load" = cuando todos los recursos cargaron
        timeout_ms: Tiempo maximo de espera en milisegundos
        take_screenshot: Si capturar screenshot (util para debugging)

    Returns:
        Dict con el HTML, y opcionalmente el screenshot en base64
    """
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(
            headless=True,
            args=CHROMIUM_ARGS,
        )

        try:
            # Creamos un contexto de browser. Piensalo como una ventana
            # del navegador aislada, con sus propias cookies y cache.
            context = await browser.new_context(
                # Nos identificamos como un browser real para evitar bloqueos
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
                # Viewport de desktop estandar
                viewport={"width": 1280, "height": 800},
            )

            page = await context.new_page()

            # Bloqueamos recursos innecesarios para cargar mas rapido.
            # Las imagenes, fuentes y videos no aportan al HTML de texto.
            await page.route(
                "**/*",
                _block_unnecessary_resources
            )

            # Navegamos a la URL y esperamos a que cargue.
            # wait_until define cuando Playwright considera la pagina lista.
            await page.goto(url, wait_until=wait_for, timeout=timeout_ms)

            # Obtenemos el HTML completo de la pagina ya renderizada.
            html = await page.content()

            result = {"html": html, "url": page.url, "screenshot": None}

            # Si se pidio screenshot, lo capturamos en base64.
            # full_page=True captura toda la pagina, no solo la parte visible.
            if take_screenshot:
                screenshot_bytes = await page.screenshot(full_page=True)
                import base64
                result["screenshot"] = base64.b64encode(screenshot_bytes).decode()

            return result

        finally:
            # El bloque finally se ejecuta SIEMPRE, incluso si hay error.
            # Es critico cerrar el browser para liberar memoria.
            await browser.close()


async def _block_unnecessary_resources(route, request):
    """
    Intercepta cada request del browser y bloquea los que no necesitamos.
    Esto reduce el tiempo de carga significativamente.
    """
    blocked_types = ["image", "media", "font", "stylesheet"]

    if request.resource_type in blocked_types:
        await route.abort()
    else:
        await route.continue_()


def scrape_url(
    url: str,
    wait_for: str = "networkidle",
    timeout_ms: int = 10000,
    take_screenshot: bool = False,
) -> dict:
    """
    Wrapper sincrono de get_page_html.

    Por que existe esto:
    Playwright es async (asincrono), lo que significa que sus funciones
    usan 'await' y deben correr dentro de un 'async def'.
    Pero el resto de nuestro sistema es sincrono.

    asyncio.run() crea un "event loop" temporal, corre la funcion async
    hasta que termina, y devuelve el resultado al mundo sincrono.
    Es el puente entre los dos mundos.

    Args:
        url: La URL a scrapear
        wait_for: Estrategia de espera
        timeout_ms: Timeout en milisegundos
        take_screenshot: Si capturar screenshot

    Returns:
        Dict con html y url final (puede cambiar por redirects)
    """
    return asyncio.run(
        get_page_html(
            url=url,
            wait_for=wait_for,
            timeout_ms=timeout_ms,
            take_screenshot=take_screenshot,
        )
    )