from src.authorizer.handler import handler

# Caso 1: key valida
event_valido = {
    "headers": {"x-api-key": "dev-key-12345"},
    "methodArn": "arn:aws:execute-api:us-east-1:123:abc/prod/POST/scrape"
}

respuesta = handler(event_valido, None)
efecto = respuesta["policyDocument"]["Statement"][0]["Effect"]
print(f"Key valida    → {efecto}")

# Caso 2: key invalida
event_invalido = {
    "headers": {"x-api-key": "key-incorrecta"},
    "methodArn": "arn:aws:execute-api:us-east-1:123:abc/prod/POST/scrape"
}

respuesta = handler(event_invalido, None)
efecto = respuesta["policyDocument"]["Statement"][0]["Effect"]
print(f"Key invalida  → {efecto}")

# Caso 3: sin key
event_sin_key = {
    "headers": {},
    "methodArn": "arn:aws:execute-api:us-east-1:123:abc/prod/POST/scrape"
}

respuesta = handler(event_sin_key, None)
efecto = respuesta["policyDocument"]["Statement"][0]["Effect"]
print(f"Sin key       → {efecto}")