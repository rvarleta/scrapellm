from src.browser.playwright_manager import scrape_url
from src.extractors.html_cleaner import clean_html, get_cleaning_stats

url = "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"

print(f"Cargando: {url}")
resultado = scrape_url(url)

html_crudo = resultado["html"]
texto_limpio = clean_html(html_crudo)
stats = get_cleaning_stats(html_crudo, texto_limpio)

print("\n=== ESTADISTICAS ===")
for key, value in stats.items():
    print(f"  {key}: {value}")

print("\n=== PRIMERAS 500 LETRAS DEL TEXTO LIMPIO ===")
print(texto_limpio[:500])