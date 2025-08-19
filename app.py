import os
import shutil
from datetime import datetime

import streamlit as st

APP_TITLE = "CityBuilding AI"

# -------------------------------
# Page configuration
# -------------------------------
st.set_page_config(
    page_title=APP_TITLE,
    page_icon="🏙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -------------------------------
# Session defaults
# -------------------------------
if "menu" not in st.session_state:
    st.session_state.menu = "🏁 Nuova partita"
if "city_name" not in st.session_state:
    st.session_state.city_name = None
if "engine_path" not in st.session_state:
    st.session_state.engine_path = "GameEngine.xlsx"  # path relative to app working dir

# -------------------------------
# Helpers
# -------------------------------
def _exists_engine_template(path: str) -> bool:
    return os.path.exists(path)


def _clone_engine(city_name: str, src: str) -> str:
    """Clone GameEngine.xlsx to GameEngine_<City>.xlsx.
    Returns destination path.
    """
    safe_city = "".join(ch for ch in city_name if ch.isalnum() or ch in ("_", "-"))
    dst = f"GameEngine_{safe_city}.xlsx"
    shutil.copy(src, dst)
    return dst


# -------------------------------
# Sidebar (Main Menu)
# -------------------------------
with st.sidebar:
    st.markdown("### 🏙️ **CityBuilding AI**")
    st.caption("Gestisci partite, mappe e salvataggi")

    menu = st.radio(
        "Menu",
        options=[
            "🏁 Nuova partita",
            "🗂️ Carica partita",
            "⚙️ Impostazioni",
            "❓ Guida / Info",
        ],
        index=[
            "🏁 Nuova partita",
            "🗂️ Carica partita",
            "⚙️ Impostazioni",
            "❓ Guida / Info",
        ].index(st.session_state.menu),
        label_visibility="collapsed",
    )

    st.session_state.menu = menu

# -------------------------------
# Header
# -------------------------------
st.title(APP_TITLE)

st.write(
    "Benvenuto! Questo è il **menu iniziale** dell'app. Scegli una voce nella barra laterale per iniziare."
)

# -------------------------------
# Pages (skeletons)
# -------------------------------
if menu == "🏁 Nuova partita":
    st.subheader("🏁 Nuova partita")
    col1, col2 = st.columns([2, 1])
    with col1:
        st.markdown("#### Parametri iniziali")
        with st.form("new_game_form", clear_on_submit=False):
            city = st.text_input("Nome città", placeholder="Es. Lakeville")
            map_w = st.number_input("Larghezza mappa (celle)", min_value=10, max_value=500, value=100, step=10)
            map_h = st.number_input("Altezza mappa (celle)", min_value=10, max_value=500, value=100, step=10)
            biome = st.selectbox(
                "Bioma",
                [
                    "Colline e boschi",
                    "Costiero con scogliera",
                    "Montagne con valle e fiume",
                    "Mesa desertica",
                    "Fiordo nordico",
                ],
                index=2,
            )
            submitted = st.form_submit_button("Crea partita ▶")

        if submitted:
            if not city:
                st.error("Inserisci il nome della città.")
            elif not _exists_engine_template(st.session_state.engine_path):
                st.error(
                    "File 'GameEngine.xlsx' non trovato nella cartella dell'app. Caricalo o posizionalo accanto ad app.py."
                )
            else:
                dst_path = _clone_engine(city, st.session_state.engine_path)
                st.session_state.city_name = city
                st.success(
                    f"Partenza creata: **{city}** — file clonato in **{dst_path}**. Prosegui con la generazione mappa nel prossimo passo."
                )
                st.info(
                    "Nota: secondo le regole di gioco, la scheda **MAPPA** dovrà essere la prima, quadrata, a colori, senza testo visibile e collegata alle altre schede (Edifici, Economia, Popolazione, Panoramica)."
                )

    with col2:
        st.markdown("#### Stato template")
        if _exists_engine_template(st.session_state.engine_path):
            st.success("✔️ Trovato: GameEngine.xlsx")
        else:
            st.warning("❌ Non trovato: GameEngine.xlsx")
        st.caption("Percorso: " + os.path.abspath(st.session_state.engine_path))

elif menu == "🗂️ Carica partita":
    st.subheader("🗂️ Carica partita")
    st.write("Seleziona un file *GameEngine_<Città>.xlsx* per continuare una partita esistente.")
    uploaded = st.file_uploader("Carica file di salvataggio (.xlsx)", type=["xlsx"])
    if uploaded is not None:
        save_name = uploaded.name
        with open(save_name, "wb") as f:
            f.write(uploaded.getbuffer())
        st.success(f"Caricato: {save_name}")
        st.session_state.city_name = save_name.replace("GameEngine_", "").replace(".xlsx", "")

elif menu == "⚙️ Impostazioni":
    st.subheader("⚙️ Impostazioni")
    st.write("Configura percorsi e preferenze dell'app.")
    st.text_input(
        "Percorso template GameEngine.xlsx",
        key="engine_path",
        help="Percorso al file base da clonare all'avvio di una nuova partita.",
    )
    st.caption("Le modifiche sono salvate in memoria di sessione.")

elif menu == "❓ Guida / Info":
    st.subheader("❓ Guida / Info")
    st.markdown(
        """
        **CityBuilding AI** è un'app Streamlit per gestire partite di un city builder a turni basato su Excel.
        
        **Flusso consigliato**
        1. *Nuova partita*: inserisci **Nome città** e parametri mappa; l'app clona `GameEngine.xlsx` in `GameEngine_<NomeCittà>.xlsx`.
        2. *Generazione mappa*: (in arrivo) creerà la scheda **MAPPA** come prima scheda, quadrata, a colori, senza testo visibile, con collegamenti a Edifici / Economia / Popolazione / Panoramica.
        3. *Turni*: ad ogni turno il file verrà aggiornato con i valori ricalcolati.
        
        **Requisiti**
        - `GameEngine.xlsx` deve essere presente nella stessa cartella dell'app o indicarne il percorso in *Impostazioni*.
        - Esegui con: `streamlit run app.py`
        """
    )

# Footer
st.markdown("---")
st.caption(f"© {datetime.now().year} CityBuilding AI · Build {datetime.now().strftime('%Y.%m.%d')} ")

# ===============================
# STREAMLIT GAMEPLAY (in-app)
# ===============================
import numpy as np
from io import BytesIO
from PIL import Image

# --- Session structures ---
if "map_data" not in st.session_state:
    st.session_state.map_data = None  # np.ndarray (H, W, 3) uint8
if "map_w" not in st.session_state:
    st.session_state.map_w = 100
if "map_h" not in st.session_state:
    st.session_state.map_h = 100
if "biome" not in st.session_state:
    st.session_state.biome = "Montagne con valle e fiume"
if "turn" not in st.session_state:
    st.session_state.turn = 1
if "population" not in st.session_state:
    st.session_state.population = 10
if "money" not in st.session_state:
    st.session_state.money = 1000


# --- Biome color palettes (R,G,B) ---
BIOME_COLORS = {
    "Colline e boschi": {
        "land": (120, 170, 90),
        "forest": (30, 120, 60),
        "water": (70, 130, 180),
        "rock": (140, 130, 120),
    },
    "Costiero con scogliera": {
        "land": (190, 190, 120),
        "forest": (80, 140, 80),
        "water": (60, 120, 200),
        "rock": (170, 160, 150),
    },
    "Montagne con valle e fiume": {
        "land": (150, 180, 120),
        "forest": (50, 100, 50),
        "water": (50, 120, 200),
        "rock": (160, 160, 170),
    },
    "Mesa desertica": {
        "land": (210, 160, 110),
        "forest": (170, 120, 90),
        "water": (30, 110, 180),
        "rock": (180, 120, 90),
    },
    "Fiordo nordico": {
        "land": (140, 170, 140),
        "forest": (30, 90, 60),
        "water": (40, 100, 170),
        "rock": (180, 180, 190),
    },
}

def generate_heightmap(h, w, seed=0):
    rng = np.random.default_rng(seed)
    # Simple fractal-ish noise: average of a few random layers
    layers = [rng.random((h, w)) for _ in range(4)]
    hm = sum(layers[i] / (i + 1) for i in range(4))
    hm = (hm - hm.min()) / (hm.max() - hm.min())
    return hm

def biome_map_from_heightmap(hm, biome_key):
    colors = BIOME_COLORS[biome_key]
    h, w = hm.shape
    img = np.zeros((h, w, 3), dtype=np.uint8)
    water_mask = hm < 0.28
    rock_mask = hm > 0.78
    forest_mask = (hm >= 0.28) & (hm < 0.55)
    land_mask = ~(water_mask | rock_mask | forest_mask)
    img[water_mask] = colors["water"]
    img[forest_mask] = colors["forest"]
    img[land_mask] = colors["land"]
    img[rock_mask] = colors["rock"]
    return img

def draw_grid_image(img_arr, cell_px=6):
    # Return a square PNG image with no text, scaled so cells are square.
    h, w, _ = img_arr.shape
    scale = cell_px
    out = Image.fromarray(img_arr, mode="RGB").resize((w * scale, h * scale), Image.NEAREST)
    return out

# --- Gameplay top controls ---
st.markdown("## 🎮 Gioco in Streamlit")
with st.expander("Generazione mappa (senza testo, quadrata, a colori)", expanded=True):
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.session_state.map_w = st.number_input("Larghezza", 10, 300, st.session_state.map_w, 10)
    with c2:
        st.session_state.map_h = st.number_input("Altezza", 10, 300, st.session_state.map_h, 10)
    with c3:
        st.session_state.biome = st.selectbox("Bioma", list(BIOME_COLORS.keys()), index=list(BIOME_COLORS.keys()).index(st.session_state.biome) if st.session_state.biome in BIOME_COLORS else 2)
    with c4:
        seed = st.number_input("Seed", 0, 999999, 0)

    if st.button("🔁 Genera/rigenera mappa"):
        hm = generate_heightmap(st.session_state.map_h, st.session_state.map_w, seed)
        st.session_state.map_data = biome_map_from_heightmap(hm, st.session_state.biome)

# Show map
if st.session_state.map_data is not None:
    img = draw_grid_image(st.session_state.map_data, cell_px=6)
    st.image(img, use_column_width=True)
else:
    st.info("Genera una mappa per iniziare a giocare in Streamlit.")

# --- Simple build actions (coordinate input to avoid canvas deps) ---
st.markdown("### 🏗️ Costruisci")
colb = st.columns([2,2,2,2,2])
with colb[0]:
    build_type = st.selectbox("Tipo", ["Strada", "Casa", "Fattoria", "Segheria"], index=0)
with colb[1]:
    x = st.number_input("X", 0, max(0, st.session_state.map_w-1), 0)
with colb[2]:
    y = st.number_input("Y", 0, max(0, st.session_state.map_h-1), 0)
with colb[3]:
    size = st.number_input("Dimensione", 1, 10, 1)
with colb[4]:
    place = st.button("Piazza ➕")

# Colors for builds (simple overlays)
BUILD_COLORS = {
    "Strada": (100, 100, 100),
    "Casa": (220, 70, 70),
    "Fattoria": (220, 200, 80),
    "Segheria": (160, 110, 70),
}

if place and st.session_state.map_data is not None:
    xi, yi = int(x), int(y)
    color = np.array(BUILD_COLORS[build_type], dtype=np.uint8)
    mh, mw, _ = st.session_state.map_data.shape
    xs = slice(max(0, xi), min(mw, xi + size))
    ys = slice(max(0, yi), min(mh, yi + size))
    st.session_state.map_data[ys, xs] = color
    st.success(f"Piazzato {build_type} a ({xi},{yi})")
    st.experimental_rerun()

# --- Turn system ---
st.markdown("### ⏱️ Turno")
colt = st.columns([1,1,1,2])
with colt[0]:
    st.metric("Turno", st.session_state.turn)
with colt[1]:
    st.metric("Popolazione", st.session_state.population)
with colt[2]:
    st.metric("Denaro", st.session_state.money)
with colt[3]:
    if st.button("Prossimo turno ▶"):
        # Very simple economy/pop mechanics
        st.session_state.turn += 1
        st.session_state.population = max(0, int(st.session_state.population * 1.02))
        st.session_state.money += 25
        st.experimental_rerun()

# --- Export to Excel with MAPPA first, square & colored, no text ---
from openpyxl import load_workbook
from openpyxl.styles import PatternFill
from openpyxl.utils import get_column_letter

def export_to_excel():
    city = st.session_state.city_name or "NuovaCitta"
    src = st.session_state.engine_path
    if not os.path.exists(src):
        st.error("Template GameEngine.xlsx non trovato.")
        return None
    dst = _clone_engine(city, src)
    wb = load_workbook(dst)

    # Ensure required sheets exist
    for name in ["MAPPA", "Edifici", "Economia", "Popolazione", "Panoramica"]:
        if name not in wb.sheetnames:
            wb.create_sheet(title=name)

    ws_map = wb["MAPPA"]

    # Clear existing cells
    ws_map.delete_rows(1, ws_map.max_row)
    ws_map.delete_cols(1, ws_map.max_column)

    # Write colored cells
    if st.session_state.map_data is not None:
        h, w, _ = st.session_state.map_data.shape
        # Make cells roughly square by setting column widths
        for j in range(1, w + 1):
            ws_map.column_dimensions[get_column_letter(j)].width = 2.5
        for i in range(1, h + 1):
            ws_map.row_dimensions[i].height = 15
        for i in range(h):
            for j in range(w):
                r, g, b = st.session_state.map_data[i, j]
                cell = ws_map.cell(row=i + 1, column=j + 1, value=None)
                fill = PatternFill("solid", fgColor=f"{r:02X}{g:02X}{b:02X}")
                cell.fill = fill

    # Panoramica title
    ws_over = wb["Panoramica"]
    ws_over["A1"] = f"{city} – {st.session_state.population}"
    # Hyperlinks (simple navigation)
    ws_over["A3"] = "Vai a MAPPA"; ws_over["A3"].hyperlink = "#MAPPA!A1"
    ws_over["A4"] = "Vai a Edifici"; ws_over["A4"].hyperlink = "#Edifici!A1"
    ws_over["A5"] = "Vai a Economia"; ws_over["A5"].hyperlink = "#Economia!A1"
    ws_over["A6"] = "Vai a Popolazione"; ws_over["A6"].hyperlink = "#Popolazione!A1"

    # Put MAPPA first
    wb._sheets = [wb["MAPPA"]] + [s for s in wb.worksheets if s.title != "MAPPA"]

    wb.save(dst)
    return dst

st.markdown("### 💾 Esporta su Excel")
if st.button("Scrivi mappa e stato nel file Excel"):
    out = export_to_excel()
    if out:
        st.success(f"Aggiornato: {out}")
