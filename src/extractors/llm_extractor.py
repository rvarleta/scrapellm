"""
llm_extractor.py — Extrae datos estructurados de HTML limpio usando Claude.

Flujo:
    texto limpio + instrucciones -> prompt -> Claude API -> JSON
"""

import json
import os
import time
from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

# Cliente de Anthropic. Lo inicializamos una vez al cargar el modulo.
# Esto es mas eficiente que crear un cliente nuevo en cada llamada.
# Lee ANTHROPIC_API_KEY automaticamente desde las variables de entorno.
client = Anthropic()

MODEL = os.getenv("BEDROCK_MODEL_ID", "claude-sonnet-4-20250514")

# Prompt base del sistema. Define el rol y comportamiento de Claude.
# Separamos el system prompt del user prompt porque Claude los procesa
# de forma diferente: el system establece el contexto permanente,
# el user contiene la tarea especifica de cada request.
SYSTEM_PROMPT = """Eres un extractor de datos estructurado y preciso.
Se te entrega texto limpio extraido de una pagina web y una instruccion
de que datos extraer.

Reglas que debes seguir siempre:
- Retorna SOLO un JSON valido, sin texto adicional antes ni despues
- No incluyas bloques de codigo como ```json ... ```
- Si un campo no se encuentra en el texto, usa null
- Los numeros deben ser numericos (749.99), no strings ("749.99")
- Las listas deben ser arrays JSON reales, no strings separados por comas
"""


def extract_data(clean_text: str, instructions: str) -> dict:
    """
    Funcion principal. Llama a Claude con el texto y las instrucciones.

    Args:
        clean_text: Texto limpio producido por html_cleaner
        instructions: Instruccion en lenguaje natural del usuario

    Returns:
        Dict con los datos extraidos. Si falla, retorna {"error": "..."}
    """
    start_time = time.time()

    # Construimos el prompt del usuario combinando instrucciones y contenido.
    # Separamos claramente las instrucciones del contenido para que Claude
    # no confunda una cosa con la otra.
    user_prompt = f"""Instruccion: {instructions}

Texto de la pagina:
{clean_text}

Extrae los datos solicitados y retorna SOLO el JSON."""

    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=1000,
            system=SYSTEM_PROMPT,
            messages=[
                {"role": "user", "content": user_prompt}
            ]
        )

        # response.content es una lista de bloques. El primero es el texto.
        raw_text = response.content[0].text.strip()

        # Intentamos parsear el JSON que devolvio Claude.
        # Si Claude no siguio las instrucciones y agrego texto extra,
        # intentamos extraer el JSON de todas formas.
        extracted_data = _parse_json_response(raw_text)

        duration_ms = int((time.time() - start_time) * 1000)

        return {
            "data": extracted_data,
            "tokens_used": response.usage.input_tokens + response.usage.output_tokens,
            "duration_ms": duration_ms,
        }

    except Exception as e:
        return {
            "data": None,
            "tokens_used": 0,
            "duration_ms": int((time.time() - start_time) * 1000),
            "error": str(e),
        }


def _parse_json_response(raw_text: str) -> dict:
    """
    Intenta parsear el JSON de la respuesta de Claude.
    Maneja casos donde Claude agrega texto antes o despues del JSON.

    Args:
        raw_text: Texto crudo de la respuesta de Claude

    Returns:
        Dict parseado
    """
    # Intento 1: el texto completo es JSON valido (caso ideal)
    try:
        return json.loads(raw_text)
    except json.JSONDecodeError:
        pass

    # Intento 2: buscar el primer { y el ultimo } para extraer el JSON
    # Esto maneja casos como: "Aqui esta el JSON: {...} Espero que ayude"
    start = raw_text.find("{")
    end = raw_text.rfind("}") + 1

    if start != -1 and end > start:
        try:
            return json.loads(raw_text[start:end])
        except json.JSONDecodeError:
            pass

    # Si todo falla, devolvemos el texto crudo bajo una clave especial
    return {"raw_response": raw_text}