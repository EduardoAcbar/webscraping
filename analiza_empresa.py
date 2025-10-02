import requests
from bs4 import BeautifulSoup
from openai import OpenAI
from urllib.parse import urljoin, urlparse
# ==============================
# CONFIGURACIÓN
# ==============================
OPENAI_API_KEY = ""   # <<--- coloca tu API key
BASE_URL = ""          # <<--- coloca la URL de la empresa

# ==============================
# 1. Scraping básico
# ==============================
MAX_PAGES = 100                      # límite de páginas a visitar

# ==============================
# 1. Extraer texto de una página
# ==============================
def scrape_page(url):
    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
    except Exception as e:
        print(f"⚠️ Error accediendo {url}: {e}")
        return ""

    soup = BeautifulSoup(resp.text, "html.parser")
    textos = []

    # título y descripción
    if soup.title:
        textos.append(f"Título: {soup.title.string.strip()}")
    meta_desc = soup.find("meta", attrs={"name": "description"})
    if meta_desc and meta_desc.get("content"):
        textos.append(f"Descripción: {meta_desc['content'].strip()}")

    # encabezados y párrafos
    textos.extend([h.get_text(" ", strip=True) for h in soup.find_all(["h1","h2","h3"])])
    textos.extend([p.get_text(" ", strip=True) for p in soup.find_all("p")])

    return "\n".join(textos)


# ==============================
# 2. Detectar links internos relevantes
# ==============================
def get_internal_links(base_url, html):
    soup = BeautifulSoup(html, "html.parser")
    base_domain = urlparse(base_url).netloc
    links = set()

    for a in soup.find_all("a", href=True):
        href = urljoin(base_url, a["href"])
        if base_domain in urlparse(href).netloc:  # mismo dominio
            # filtrar por secciones típicas
            if any(word in href.lower() for word in ["productos", "servicios", "nosotros", "quienes-somos", "catalogo"]):
                links.add(href)
    return list(links)


# ==============================
# 3. Scraping multipágina
# ==============================
def crawl_website(base_url, max_pages=5):
    print(f"🔎 Visitando {base_url} ...")
    contenido = scrape_page(base_url)
    try:
        html = requests.get(base_url, timeout=10).text
        enlaces = get_internal_links(base_url, html)
    except:
        enlaces = []

    extraidos = [contenido]
    for link in enlaces[:max_pages-1]:
        print(f"➡️ Visitando {link}")
        extraidos.append(scrape_page(link))

    return "\n\n".join(extraidos)


# ==============================
# 4. Procesar con OpenAI
# ==============================
def analizar_con_openai(texto):
    client = OpenAI(api_key=OPENAI_API_KEY)

    prompt = f"""
    Resume la información de la empresa en formato JSON con esta estructura:
    {{
      "nombre_empresa": "...",
      "giro_empresarial": "...",
      "productos": ["...", "..."]
    }}
    Información obtenida:
    {texto}
    """

    resp = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {"role": "system", "content": "Eres un analista empresarial."},
            {"role": "user", "content": prompt}
        ],
        temperature=0
    )
    return resp.choices[0].message.content


# ==============================
# MAIN
# ==============================
if __name__ == "__main__":
    data = crawl_website(BASE_URL, MAX_PAGES)
    resultado = analizar_con_openai(data)
    print("\n✅ Resumen final:\n")
    print(resultado)