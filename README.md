# 📘 DocBot · Assistent de documentació tècnica

Xatbot per a administradors de sistemes que **genera, revisa i millora documentació tècnica**
(README, manuals, guies d'instal·lació, runbooks, procediments) en format Markdown compatible amb MkDocs.

## Funcionalitats
- Generació de documentació a partir d'una descripció.
- Plantilles: runbooks, SOP, informes d'incidència, changelog.
- Revisió de documents pujats (.md, .txt, .conf, .sh, .yml...).
- Explicació i documentació de comandes i fitxers de configuració.
- Multilingüe: respon en l'idioma de l'usuari.

## Tecnologia (100% gratuïta)
| Peça | Eina |
|---|---|
| Interfície | Streamlit |
| Allotjament | Streamlit Community Cloud (gratuït) |
| Model | Gemini Flash via API gratuïta de Google AI Studio |
| Codi | GitHub |

## Configuració
Cal afegir el secret a *Settings → Secrets* de l'app de Streamlit:
```toml
GEMINI_API_KEY = "la_teva_clau"
```
Opcional: variable `MODEL` per canviar de model (per defecte `gemini-flash-latest`).

## Execució local
```bash
pip install -r requirements.txt
export GEMINI_API_KEY="la_teva_clau"
streamlit run streamlit_app.py
```
