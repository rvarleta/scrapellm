import json
from src.scrapers.smart_scraper import run

resultado = run(
    url="https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
    instructions="Extrae el titulo del libro, precio, disponibilidad y descripcion corta",
)

print("Success:", resultado.success)
print("Data:")
print(json.dumps(resultado.data, indent=2, ensure_ascii=False))
print("\nMetadata:")
print(f"  tokens_used: {resultado.metadata.tokens_used}")
print(f"  duration_ms: {resultado.metadata.duration_ms}")
print(f"  scraped_at:  {resultado.metadata.scraped_at}")