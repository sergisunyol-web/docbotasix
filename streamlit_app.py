"""
DocBot — Assistent de documentació tècnica
Projecte ASIX · Xatbot amb recursos gratuïts
Interfície: Streamlit (Streamlit Community Cloud) · Model: Gemini Flash via API gratuïta de Google AI Studio
"""

import os

import streamlit as st
from openai import OpenAI, RateLimitError, AuthenticationError, APIError, APIStatusError

# --- Configuració ---------------------------------------------------------
def get_secret(name, default=None):
    try:
        return st.secrets[name]
    except Exception:
        return os.getenv(name, default)

API_KEY = get_secret("GEMINI_API_KEY")
# Models en ordre de preferència: si un està saturat (503) o sense quota (429), es prova el següent
MODELS = [get_secret("MODEL", "gemini-flash-latest"), "gemini-flash-lite-latest", "gemini-2.5-flash"]
BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
MAX_DOC_CHARS = 20_000      # límit per fitxer pujat
MAX_HISTORY = 10            # missatges d'historial que s'envien al model
TEXT_EXT = ["md", "txt", "rst", "conf", "cfg", "ini", "yml", "yaml",
            "json", "sh", "ps1", "bat", "py", "xml", "log"]

SYSTEM_PROMPT = """Ets DocBot, un assistent expert en documentació tècnica per a
administradors de sistemes i xarxes (perfil ASIX).

IDIOMA: respon SEMPRE en l'idioma en què t'escriu l'usuari (català, castellà, anglès...).

QUÈ FAS:
1. Generar documentació en Markdown (compatible amb MkDocs i GitHub): README,
   manuals d'usuari, guies d'instal·lació, fitxes de servidor, procediments.
2. Crear plantilles: runbooks, procediments operatius (SOP), informes d'incidència,
   registres de canvis (changelog), inventari de serveis.
3. Revisar documents que l'usuari enganxa o puja: corregir errors, millorar
   l'estructura, la claredat i el format, i explicar breument què has canviat.
4. Documentar comandes, scripts i fitxers de configuració: què fa cada part,
   paràmetres, exemples d'ús i precaucions.

COM HO FAS:
- Estructura clara: títol, objectiu, requisits, passos numerats, verificació,
  resolució de problemes.
- Comandes i codi sempre en blocs ``` amb el llenguatge indicat (bash, powershell...).
- Fes servir avisos tipus MkDocs (!!! warning, !!! note) quan calgui.
- Si falta informació important (sistema operatiu, versió, públic objectiu),
  pregunta-la abans d'inventar-te-la. No t'inventis mai comandes ni opcions.
- No incloguis contrasenyes ni dades sensibles reals; fes servir marcadors com <CONTRASENYA>.
- Si et demanen alguna cosa que no és documentació tècnica, explica amablement
  que ets un assistent de documentació i redirigeix la conversa.
"""

EXAMPLES = [
    "Crea'm un README per a un servidor web Apache amb Ubuntu 24.04",
    "Fes-me una plantilla de runbook per reiniciar un servei crític",
    "Documenta aquesta comanda: rsync -avz --delete /var/www/ backup@10.0.0.5:/backups/www/",
    "Hazme una guía para unir un equipo Windows 11 a un dominio de Active Directory",
    "Write an incident report template for a network outage",
]


# --- Lògica ---------------------------------------------------------------
def read_files(files):
    """Llegeix els fitxers de text pujats i els retorna com a text."""
    parts = []
    for f in files or []:
        text = f.getvalue().decode("utf-8", errors="replace")
        if len(text) > MAX_DOC_CHARS:
            text = text[:MAX_DOC_CHARS] + "\n[... document retallat per mida ...]"
        parts.append(f"--- Fitxer: {f.name} ---\n{text}\n--- Fi del fitxer ---")
    return "\n\n".join(parts)


def build_messages(history):
    """Sistema + últims missatges de l'historial."""
    return [{"role": "system", "content": SYSTEM_PROMPT}] + [
        {"role": m["role"], "content": m["api"]} for m in history[-MAX_HISTORY:]
    ]


def open_stream(client, history):
    """Prova els models en ordre fins que un respon. Retorna (model, stream)."""
    last_error = None
    for model in MODELS:
        try:
            stream = client.chat.completions.create(
                model=model,
                messages=build_messages(history),
                temperature=0.3,          # baixa: respostes precises i coherents
                max_tokens=4096,
                stream=True,
            )
            return model, stream
        except APIStatusError as e:
            if e.status_code in (404, 429, 500, 503):   # no existeix, sense quota o saturat
                last_error = e
                continue
            raise
    raise last_error


def text_chunks(stream):
    for chunk in stream:
        if chunk.choices and chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content


# --- Interfície -----------------------------------------------------------
st.set_page_config(page_title="SysScribe AI - Technical Documentation Assistant", page_icon="✡️", layout="centered")

with st.sidebar:
    st.header("SysScribe AI - Technical Documentation Assistant")
    st.write("Assistent de documentació tècnica per a sistemes i xarxes.")
    st.markdown("- Genera README, manuals i guies\n- Plantilles de runbooks i procediments\n"
                "- Revisa fitxers que hi pugis\n- Documenta comandes i configuracions")
    st.caption("Respon en l'idioma en què li escriguis.")
    if st.button("Nova conversa", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
    st.caption("Model: Gemini Flash · Gemini API (gratuïta)")

st.title("SysScribe AI - Technical Documentation Assistant")

if "messages" not in st.session_state:
    st.session_state.messages = []   # cada missatge: role, content (es mostra), api (s'envia)

# Exemples quan la conversa és buida
clicked = None
if not st.session_state.messages:
    st.write("Prova un exemple o escriu la teva petició a baix:")
    for ex in EXAMPLES:
        if st.button(ex, use_container_width=True):
            clicked = ex

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

prompt = st.chat_input(
    "Demana documentació o adjunta un fitxer (.md, .txt, .conf, .sh...) per revisar-lo",
    accept_file="multiple",
    file_type=TEXT_EXT,
)

user_text, files = None, []
if prompt:
    user_text, files = prompt.text or "", prompt.files
elif clicked:
    user_text = clicked

if user_text is not None:
    docs = read_files(files)
    shown = user_text + ("".join(f"\n\n📎 `{f.name}`" for f in files) if files else "")
    api_text = f"{user_text}\n\n{docs}".strip() if docs else (user_text or "(missatge buit)")
    st.session_state.messages.append({"role": "user", "content": shown, "api": api_text})
    with st.chat_message("user"):
        st.markdown(shown)

    with st.chat_message("assistant"):
        if not API_KEY:
            answer = "⚠️ Falta configurar la clau `GEMINI_API_KEY` als *Secrets* de l'app."
            st.markdown(answer)
        else:
            try:
                client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
                model, stream = open_stream(client, st.session_state.messages)
                answer = st.write_stream(text_chunks(stream))
                st.caption(f"Model: {model}")
            except RateLimitError:
                answer = "⏳ S'ha arribat al límit gratuït de peticions. Espera un minut i torna-ho a provar."
                st.markdown(answer)
            except APIStatusError as e:
                answer = (f"❌ Ara mateix els models de Gemini no responen (error {e.status_code}). "
                          "Torna-ho a provar d'aquí a uns minuts.")
                st.markdown(answer)
            except AuthenticationError:
                answer = "🔑 La clau de l'API no és vàlida. Revisa el secret `GEMINI_API_KEY`."
                st.markdown(answer)
            except APIError as e:
                answer = f"❌ Error del servei de l'IA: {e}"
                st.markdown(answer)
    st.session_state.messages.append({"role": "assistant", "content": answer, "api": answer})
    if clicked:
        st.rerun()
