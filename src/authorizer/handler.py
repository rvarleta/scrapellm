"""
authorizer/handler.py — Lambda authorizer para validar API keys.

AWS ejecuta esta funcion ANTES del handler principal.
Si retorna "Allow", la request continua al handler.
Si retorna "Deny", API Gateway rechaza con 403 automaticamente.

Por ahora validamos contra una API key fija en variables de entorno.
Cuando implementemos DynamoDB, consultaremos la base de datos.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# La API key valida. En produccion habra muchas (una por usuario),
# guardadas en DynamoDB. Por ahora usamos una sola para desarrollo.
VALID_API_KEY = os.getenv("SCRAPER_API_KEY", "dev-key-12345")


def handler(event, context):
    """
    AWS llama a esta funcion con informacion sobre la request entrante.
    Debe retornar una "policy" que diga Allow o Deny.

    Args:
        event: Contiene los headers de la request, entre otras cosas.
        context: Info de Lambda. No lo usamos aqui.

    Returns:
        IAM policy dict que AWS interpreta para permitir o denegar.
    """
    # Extraemos la API key del header "x-api-key".
    # Es convencion usar este header para API keys.
    api_key = _get_api_key(event)

    if api_key and api_key == VALID_API_KEY:
        return _build_policy("Allow", event)
    else:
        return _build_policy("Deny", event)


def _get_api_key(event: dict) -> str:
    """
    Extrae la API key del evento. Puede venir en distintos lugares
    dependiendo de como este configurado API Gateway.
    Buscamos en el lugar mas comun: los headers.
    """
    # API Gateway v2 pone los headers en minusculas
    headers = event.get("headers", {})

    return (
        headers.get("x-api-key") or
        headers.get("X-Api-Key") or
        headers.get("authorization") or
        event.get("authorizationToken", "")
    )


def _build_policy(effect: str, event: dict) -> dict:
    """
    Construye la respuesta que AWS espera del authorizer.
    Es un formato especifico de AWS llamado IAM Policy.

    effect: "Allow" para dejar pasar, "Deny" para rechazar.
    """
    # AWS necesita un "principalId" — un identificador del usuario.
    # Por ahora usamos "user", luego sera el ID real del usuario.
    return {
        "principalId": "user",
        "policyDocument": {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Action": "execute-api:Invoke",
                    "Effect": effect,
                    "Resource": event.get("methodArn", "*"),
                }
            ],
        },
    }