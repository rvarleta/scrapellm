import json
from src.router.handler import handler

# Simulamos exactamente lo que API Gateway le mandaria a Lambda.
# En produccion este dict lo construye AWS automaticamente.
event = {
    "body": json.dumps({
        "url": "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
        "instructions": "Extrae el titulo, precio y disponibilidad",
        "mode": "smart",
    })
}

respuesta = handler(event, context=None)

print("Status code:", respuesta["statusCode"])
print("Body:")
print(json.dumps(json.loads(respuesta["body"]), indent=2, ensure_ascii=False))