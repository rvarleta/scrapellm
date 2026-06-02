# Playwright en AWS Lambda — Guía técnica

## El problema

AWS Lambda corre en Amazon Linux 2, un entorno muy restringido:
- Sin pantalla (headless obligatorio)
- Sin Chrome instalado
- Memoria limitada (configuramos 2048MB)
- Disco temporal limitado (/tmp, 512MB)
- Sin privilegios root

Playwright necesita Chrome para funcionar. Ese Chrome debe estar
compilado específicamente para Amazon Linux 2.

## La solución: Lambda Layer

Un Lambda Layer es un ZIP con dependencias que se monta en /opt
antes de que tu función corra. Tu código lo usa como si estuviera
instalado normalmente.

## Configuración crítica de Chrome

```python
browser = await playwright.chromium.launch(
    headless=True,
    args=[
        "--no-sandbox",           # Lambda no tiene sandbox de OS
        "--disable-setuid-sandbox",
        "--disable-dev-shm-usage", # /dev/shm es pequeño en Lambda
        "--disable-gpu",           # No hay GPU
        "--single-process",        # Reduce uso de memoria
    ]
)
```

## Memoria recomendada

| Uso | Memoria mínima |
|-----|---------------|
| Scraping simple | 1024 MB |
| Scraping con JS pesado | 2048 MB |
| Crawling paralelo | 3008 MB |

## Timeouts recomendados

| Operación | Timeout |
|-----------|---------|
| SmartScraper | 30s |
| SmartCrawler | 900s (15 min) |
| AgenticScraper | 900s (15 min) |

## Por qué bloqueamos recursos

Bloqueamos imágenes, fuentes, CSS y videos porque:
1. No los necesitamos para extraer texto
2. Reducen el tiempo de carga 40-60%
3. Reducen el uso de memoria del browser

## Costo estimado

Con 2048MB y 15s promedio por scrape:
- 1000 scrapes/mes ≈ $0.50 USD en Lambda
- El costo real viene de la API de Claude