from src.extractors.html_cleaner import clean_html
from src.extractors.llm_extractor import extract_data

html = """
<html>
<head><script>analytics.track()</script></head>
<body>
    <nav><a href="/">Inicio</a></nav>
    <main>
        <h1>Laptop Pro X1</h1>
        <span class="price-current">$749.99</span>
        <span class="price-original">$899.99</span>
        <div class="rating">4.3 estrellas</div>
        <p class="reviews">1,847 opiniones</p>
    </main>
    <footer>Copyright 2024</footer>
</body>
</html>
"""

texto_limpio = clean_html(html)
print("Texto limpio:")
print(texto_limpio)
print()

resultado = extract_data(
    clean_text=texto_limpio,
    instructions="Extrae el titulo, precio actual, precio original, rating y numero de reviews"
)

print("Resultado de Claude:")
print(resultado)