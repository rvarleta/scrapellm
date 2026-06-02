"""
handler.py — Lambda handler principal. Es el punto de entrada de la API.

Cuando API Gateway recibe un POST /scrape, activa esta funcion.
El handler valida el input, llama al scraper correcto, y devuelve
la respuesta en el formato que API Gateway espera.
"""

import json
from src.scrapers import smart_scraper
from src.shared.models import ScrapeMode, ScrapeOptions


def handler(event, context):
    """
    Punto de entrada de Lambda.

    Args:
        event: Dict con toda la info de la request HTTP.
               API Gateway convierte el HTTP a este diccionario.
        context: Info de Lambda (tiempo restante, etc.). No lo usamos aun.

    Returns:
        Dict con statusCode, headers y body. API Gateway lo convierte
        de vuelta a una respuesta HTTP real.
    """

    # Paso 1: Extraer el body de la request.
    # API Gateway nos manda el body como string JSON, hay que parsearlo.
    try:
        body = json.loads(event.get("body", "{}"))
    except json.JSONDecodeError:
        return _error_response(400, "El body no es un JSON valido")

    # Paso 2: Validar los campos obligatorios.
    url = body.get("url")
    instructions = body.get("instructions")

    if not url:
        return _error_response(400, "El campo 'url' es obligatorio")

    if not instructions:
        return _error_response(400, "El campo 'instructions' es obligatorio")

    if not url.startswith(("http://", "https://")):
        return _error_response(400, "La URL debe comenzar con http:// o https://")

    # Paso 3: Leer las opciones opcionales con valores por defecto.
    options_data = body.get("options", {})
    options = ScrapeOptions(
        wait_for=options_data.get("wait_for", "domcontentloaded"),
        timeout_ms=options_data.get("timeout_ms", 15000),
        take_screenshot=options_data.get("take_screenshot", False),
    )

    # Paso 4: Determinar el modo de operacion.
    mode_str = body.get("mode", "smart")
    try:
        mode = ScrapeMode(mode_str)
    except ValueError:
        return _error_response(
            400,
            f"Modo invalido: '{mode_str}'. Opciones: smart, crawl, agentic"
        )

    # Paso 5: Ejecutar el scraper segun el modo.
    # Por ahora solo implementamos SmartScraper.
    # Los otros modos los agregaremos cuando implementemos async.
    if mode == ScrapeMode.SMART:
        result = smart_scraper.run(
            url=url,
            instructions=instructions,
            options=options,
        )
    else:
        return _error_response(
            501,
            f"El modo '{mode_str}' aun no esta implementado"
        )

    # Paso 6: Convertir el ScrapeResult a un dict para poder serializarlo a JSON.
    # Los dataclasses no se pueden convertir a JSON directamente,
    # hay que convertirlos a diccionarios primero.
    response_body = {
        "success": result.success,
        "data": result.data,
        "metadata": {
            "url": result.metadata.url,
            "scraped_at": result.metadata.scraped_at,
            "tokens_used": result.metadata.tokens_used,
            "duration_ms": result.metadata.duration_ms,
        }
    }

    if result.error:
        response_body["error"] = result.error

    status_code = 200 if result.success else 500

    return _success_response(status_code, response_body)


def _success_response(status_code: int, body: dict) -> dict:
    """
    Construye una respuesta exitosa en el formato que API Gateway espera.
    Separamos esto en una funcion para no repetir el codigo de headers.
    """
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",  # Permite llamadas desde browsers
        },
        "body": json.dumps(body, ensure_ascii=False),
    }


def _error_response(status_code: int, message: str) -> dict:
    """
    Construye una respuesta de error estandarizada.
    Todos los errores tienen el mismo formato para que el cliente
    pueda manejarlos de forma consistente.
    """
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps({
            "success": False,
            "error": message,
        }, ensure_ascii=False),
    }