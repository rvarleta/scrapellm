# scrapeLLM

**API serverless de web scraping potenciada por LLMs.**  
Le das una URL y una instrucción en lenguaje natural. Te devuelve JSON estructurado.

```bash
curl -X POST https://<api-id>.execute-api.us-east-1.amazonaws.com/prod/scrape \
  -H "x-api-key: tu-api-key" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://news.ycombinator.com",
    "instructions": "Extrae los 5 primeros títulos con su puntaje y autor"
  }'
```

```json
{
  "success": true,
  "data": [
    { "titulo": "Show HN: I built...", "puntaje": 312, "autor": "thrw4y" },
    ...
  ],
  "metadata": {
    "url": "https://news.ycombinator.com",
    "tokens_used": 1840,
    "duration_ms": 3210
  }
}
```

---

## Cómo funciona

```
POST /scrape
    │
    ▼
API Gateway  ──── x-api-key nativa ────▶  401 si no es válida
    │
    ▼
Lambda Router
    │
    ├─▶ Playwright (Chromium headless)
    │       └─ Carga la página con JS ejecutado
    │
    ├─▶ HTML Cleaner
    │       └─ Elimina scripts, estilos, atributos irrelevantes
    │
    └─▶ Claude API  (claude-sonnet-4-5)
            └─ Extrae el JSON que pediste
```

El HTML se limpia antes de enviarlo a Claude para reducir tokens y mejorar precisión.  
Playwright corre en Lambda con Chromium compilado para Amazon Linux via Layer.

---

## Stack

| Capa | Tecnología |
|---|---|
| Runtime | Python 3.12 |
| Infraestructura | AWS Lambda + API Gateway (REST) + SAM |
| Browser | Playwright + Chromium (Lambda Layer) |
| LLM | Claude API — `claude-sonnet-4-5` |
| Auth | API Gateway native API Keys + Usage Plan |
| Base de datos | DynamoDB (jobs asincrónicos) |
| Storage | S3 (resultados grandes) |
| IaC | AWS SAM (`template.yaml`) |

---

## Estructura del proyecto

```
scrapellm/
├── src/
│   ├── router/
│   │   └── handler.py          — Punto de entrada Lambda, valida input
│   ├── browser/
│   │   ├── playwright_manager.py  — Carga páginas con Chromium headless
│   │   └── page_loader.py
│   ├── extractors/
│   │   ├── html_cleaner.py     — Limpia el HTML antes de mandarlo al LLM
│   │   └── llm_extractor.py    — Llama a Claude y parsea el JSON
│   ├── scrapers/
│   │   └── smart_scraper.py    — Orquesta el pipeline completo
│   ├── async_worker/
│   │   └── handler.py          — Worker para jobs asincrónicos (WIP)
│   └── shared/
│       ├── models.py           — Dataclasses: ScrapeRequest, ScrapeResult, etc.
│       └── bedrock_client.py
├── layers/
│   └── playwright/             — Chromium compilado para Amazon Linux
├── template.yaml               — Infraestructura completa en SAM
├── requirements.txt
└── .env.example
```

---

## Modos de operación

| Modo | Descripción | Estado |
|---|---|---|
| `smart` | Scrape de una URL con extracción LLM | Implementado |
| `crawl` | Crawl multi-página siguiendo patrones | En desarrollo |
| `agentic` | Navegación autónoma guiada por el LLM | En desarrollo |

---

## Deploy

### Requisitos

- AWS CLI configurado (`aws configure`)
- AWS SAM CLI instalado
- Python 3.12
- Anthropic API Key

### Pasos

```bash
# 1. Clonar el repo
git clone https://github.com/rvarletabio/scrapellm.git
cd scrapellm

# 2. Crear entorno virtual e instalar dependencias
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt

# 3. Build
sam build

# 4. Deploy
sam deploy --parameter-overrides \
  "AnthropicApiKey=sk-ant-... ScraperApiKey=tu-key-secreta"
```

SAM imprimirá la URL de la API al terminar:

```
Outputs:
  ApiUrl = https://xxxxxxx.execute-api.us-east-1.amazonaws.com/prod
```

---

## Uso de la API

### `POST /scrape`

**Headers**

| Header | Valor |
|---|---|
| `x-api-key` | Tu API key |
| `Content-Type` | `application/json` |

**Body**

```json
{
  "url": "https://ejemplo.com",
  "instructions": "Extrae el precio, nombre y disponibilidad del producto",
  "mode": "smart",
  "options": {
    "wait_for": "networkidle",
    "timeout_ms": 15000,
    "take_screenshot": false
  }
}
```

| Campo | Tipo | Requerido | Default |
|---|---|---|---|
| `url` | string | Si | — |
| `instructions` | string | Si | — |
| `mode` | `smart` / `crawl` / `agentic` | No | `smart` |
| `options.wait_for` | `networkidle` / `domcontentloaded` / `load` | No | `networkidle` |
| `options.timeout_ms` | number | No | `15000` |
| `options.take_screenshot` | boolean | No | `false` |

**Respuesta exitosa**

```json
{
  "success": true,
  "data": { },
  "metadata": {
    "url": "https://ejemplo.com",
    "scraped_at": "2026-05-29T14:00:00Z",
    "tokens_used": 2100,
    "duration_ms": 4320
  }
}
```

**Respuesta de error**

```json
{
  "success": false,
  "error": "La URL debe comenzar con http:// o https://"
}
```

---

## Variables de entorno

Crea un `.env` local basado en `.env.example`:

```
ANTHROPIC_API_KEY=sk-ant-...
SCRAPER_API_KEY=dev-key-12345
AWS_REGION=us-east-1
BEDROCK_MODEL_ID=claude-sonnet-4-5
```

En producción estas variables se pasan como `--parameter-overrides` en `sam deploy` y AWS las inyecta en las Lambdas. **Nunca subas `.env` al repo** — ya está en `.gitignore`.

---

## Desarrollo local

```bash
# Activar entorno virtual
.venv\Scripts\activate

# Correr tests
python -m pytest test/

# Probar el authorizer localmente
python authorizer_test.py
```

---

## Autor

Javier · [@rvarletabio](https://github.com/rvarletabio)
