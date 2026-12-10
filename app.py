# Importing libraries and packages
import base64
import html
import random
from pathlib import Path

import requests
import streamlit as st
import plotly.graph_objects as pltgo


# - Dossier de l'app et logo (assets/logo.png), encodé pour être intégré au HTML de l'en-tête
APP_DIR = Path(__file__).parent
LOGO_PATH = APP_DIR / "assets" / "logo.png"
LOGO_B64 = base64.b64encode(LOGO_PATH.read_bytes()).decode()

# Page layout
# - page_icon : le logo sert aussi d'icône dans l'onglet du navigateur
st.set_page_config(page_title="Molecular Food Pairing", page_icon=str(LOGO_PATH), layout="wide")

# - Feuille de style centralisée, injectée avec st.html (méthode recommandée par la doc Streamlit)
# - Elle ne cible que nos classes .mfp-* et les classes .st-key-* générées par les clés
st.html(f"<style>{(APP_DIR / 'assets' / 'style.css').read_text(encoding='utf-8')}</style>")

# - En-tête : logo + nom de l'app à gauche, accroche à droite
with st.container(key="header"):
    st.html(
        f"""
        <header class="mfp-head">
        <div class="mfp-brandline">
            <img class="mfp-logo" src="data:image/png;base64,{LOGO_B64}" alt="olecular Food Pairing">
            <p class="mfp-brand"><span>olecular</span> Food Pairing</p>
        </div>
        <p class="mfp-tagline">Les accords d'ingrédients expliqués par leurs notes aromatiques et leurs molécules communes.</p>
        </header>
        """
    )

st.space("small")

# Using API URL
URL = st.secrets["API_URL"]

# - Couleurs fixes des deux ingrédients : identiques à --x et --y dans style.css
X_COLOR = "#E8603A"                      # - corail
Y_COLOR = "#4F6BE8"                      # - indigo
X_FILL = "rgba(232, 96, 58, 0.18)"       # - mêmes couleurs, transparentes, pour les surfaces des radars
Y_FILL = "rgba(79, 107, 232, 0.18)"
GRID = "rgba(128, 128, 128, 0.22)"       # - gris semi-transparent : lisible en clair comme en sombre
CHART_FONT = "Manrope, system-ui, sans-serif"

# - Traductions françaises (à remplir plus tard depuis l'API) : clé = nom anglais, valeur = nom français
# - Tant qu'un nom n'est pas traduit, c'est le nom anglais qui s'affiche
FR_INGREDIENTS = {}
FR_DESCRIPTORS = {}
FR_TIERS = {
    "Strong Molecular Bridge": ("Fort", 4),
    "Complementary": ("Bon", 3),
    "Moderate Overlap": ("Modéré", 2),
    "Contrasting / Low Overlap": ("Faible", 1),
}

def fr(name, table):
    # - Renvoie la traduction si elle existe, sinon le nom d'origine
    return table.get(name, name)


def fr_number(value, decimals=1):
    # - Format français : virgule décimale (90.8 -> "90,8")
    return f"{value:.{decimals}f}".replace(".", ",")

def ordinal(n):
    # - Rang en français avec exposant : 1er, 2e, 3e…
    return "1<sup>er</sup>" if n == 1 else f"{n}<sup>e</sup>"

def esc(text):
    # - Protège les textes insérés dans le HTML (apostrophes, &, <, >)
    return html.escape(str(text))


# - Appel API mis en cache : le même appel avec les mêmes paramètres n'est envoyé qu'une fois par heure
# - Les erreurs lèvent une exception, qui n'est PAS mise en cache
@st.cache_data(ttl=3600, show_spinner=False)
def fetch_api(route, **params):
    response = requests.get(url=URL + route, params=params, timeout=30)
    response.raise_for_status()
    return response.json()


def call_api(route, **params):
    # - Renvoie None si l'API est injoignable, renvoie une erreur ou une réponse illisible
    try:
        return fetch_api(route, **params)
    except (requests.RequestException, ValueError):
        return None

# - Image de l'ingrédient via l'API publique de Wikipédia (gratuite, sans clé), mise en cache 24 h
@st.cache_data(ttl=86400, show_spinner=False)
def ingredient_image(name):
    try:
        r = requests.get(
            f"https://en.wikipedia.org/api/rest_v1/page/summary/{name.replace(' ', '_')}",
            headers={"User-Agent": "MolecularFoodPairing/1.0"},
            timeout=10,
        )
        return r.json().get("thumbnail", {}).get("source") if r.ok else None
    except requests.RequestException:
        return None

# - Réglages des graphiques Plotly : pas de barre d'outils, pas de zoom (indispensable sur mobile pour scroller)
PLOTLY_CONFIG = {"displayModeBar": False, "scrollZoom": False}


def make_radar(dimensions, profile_x, profile_y, name_x, name_y):
    # - Une seule fonction pour les deux radars ; sans données, elle dessine un radar vide
    radar = pltgo.Figure()
    if dimensions:
        # - Raccourcit les noms trop longs (molécules) pour qu'ils ne soient pas coupés
        dimensions = [d if len(d) <= 18 else d[:17] + "…" for d in dimensions]
        for profile, name, color, fill in [
            (profile_x, name_x, X_COLOR, X_FILL),
            (profile_y, name_y, Y_COLOR, Y_FILL),
        ]:
            radar.add_trace(pltgo.Scatterpolar(
                r=profile + [profile[0]],
                theta=dimensions + [dimensions[0]],
                fill="toself",
                name=name,
                line=dict(color=color, width=2.5, shape="spline", smoothing=0.6),   # - contours adoucis
                fillcolor=fill,
                marker=dict(size=6, color=color),
                hovertemplate="%{theta} · %{r:.3f}<extra>" + name + "</extra>",
            ))
        radial_range = None
    else:
        # - État vide : 6 axes sans nom, une grille fine et un message au centre
        blank = [" " * i for i in range(1, 7)]
        radar.add_trace(pltgo.Scatterpolar(
            r=[0] * 7, theta=blank + blank[:1], mode="lines", line_color=GRID, hoverinfo="skip",
        ))
        radar.add_annotation(
            text="Choisis un accord",
            xref="paper", yref="paper", x=0.5, y=0.5, showarrow=False,
            font=dict(family=CHART_FONT, size=14, color="rgba(128, 128, 128, 0.9)"),
        )
        radial_range = [0, 1]

    radar.update_layout(
        height=360,
        showlegend=False,                       # - légende intégrée à l'en-tête de la carte
        dragmode=False,
        font=dict(family=CHART_FONT, size=12),
        paper_bgcolor="rgba(0, 0, 0, 0)",       # - fond transparent : s'adapte au mode clair ou sombre
        plot_bgcolor="rgba(0, 0, 0, 0)",
        hoverlabel=dict(font=dict(family=CHART_FONT, size=12)),
        polar=dict(
            bgcolor="rgba(0, 0, 0, 0)",
            radialaxis=dict(visible=True, showticklabels=False, showline=False, range=radial_range, gridcolor=GRID),
            angularaxis=dict(tickfont=dict(family=CHART_FONT, size=12), gridcolor=GRID, linecolor=GRID),
        ),
        margin=dict(l=70, r=70, t=20, b=20),
    )
    return radar


# - Deux listes de partenaires :
# - "Proches" : ingrédients les plus proches chimiquement (/top_pairing, le modèle de similarité)
# - "Exotiques" : chimiquement compatibles mais rarement cuisinés ensemble (/exotic_pairings)
MODES = ["Proches", "Exotiques"]


def get_partners(ingredient, mode):
    # - Renvoie la liste des 5 partenaires suggérés (noms) pour un ingrédient et un mode
    if mode == "Exotiques":
        data = call_api("/exotic_pairings", ingredient=ingredient, k=5)
        return [p["ingredient"] for p in data["exotic_pairings"]][:5] if data else []
    data = call_api("/top_pairing", ingredient=ingredient)
    return data["top5"][:5] if data else []


def surprise_me():
    # - Bouton "Surprends-moi" : tire au hasard un ingrédient et un partenaire,
    # - puis pré-remplit les widgets via st.session_state (exécuté AVANT le rerun)
    # - En mode Exotiques, beaucoup d'ingrédients n'ont aucun accord exotique : on réessaie
    ingr_data = call_api("/ingredients")
    if not ingr_data or not ingr_data["ingredients"]:
        return
    mode = st.session_state.get("mode", MODES[0])
    for _ in range(15):
        random_x = random.choice(ingr_data["ingredients"])
        partners = get_partners(random_x, mode)
        if partners:
            st.session_state["ingredient"] = random_x
            st.session_state[f"partner_{random_x}_{mode}"] = random.choice(partners)
            return

# Generating two columns that take 1/4 and 3/4 of the page's width
left_col, right_col = st.columns([1, 3], gap="large", vertical_alignment="top")

with left_col:
    # - Panneau de réglages : conteneur à clé, stylé par .st-key-panel (fond légèrement teinté, coins arrondis)
    with st.container(key="panel", gap="medium"):

        st.html('<p class="mfp-panel-title">Trouver un accord</p>'
                '<p class="mfp-panel-sub">Choisis un ingrédient, on te propose ses meilleures associations.</p>')

        # - Bouton secondaire, à clé pour l'effet de survol
        st.button("🎲  Surprends-moi", on_click=surprise_me, key="surprise", width="stretch")

        # Plug 1: search bar on all ingredients (no params needed)
        # - On tape quelques lettres : la liste se filtre et propose les ingrédients correspondants
        ingr_data = call_api("/ingredients")
        ingredients = ingr_data["ingredients"] if ingr_data else []
        x = st.selectbox(
            "Ingrédient",
            ingredients,
            index=None,
            key="ingredient",
            format_func=lambda i: fr(i, FR_INGREDIENTS),
            placeholder="🔍 Tape un ingrédient… (ex. tomate)",
        )

        # Plug 2: top 5 paired ingredients (voir MODES)
        mode = st.radio(
            "Type d'accord",
            MODES,
            index=0,
            key="mode",
            horizontal=True,
            captions=["Le plus de molécules communes", "Compatibles mais rares en cuisine"],
        )

        # Displaying buttons with suggested partners
        top_associations = get_partners(x, mode) if x else []

        # - Conteneur à clé autour des pills : style.css le cible avec .st-key-partners
        with st.container(key="partners"):
            if top_associations:
                # - La clé dépend de x et du mode : une nouvelle liste repart sans sélection
                y = st.pills(
                    "Associations suggérées",
                    options=top_associations,
                    selection_mode="single",
                    key=f"partner_{x}_{mode}",
                    format_func=lambda i: fr(i, FR_INGREDIENTS),
                )
            else:
                # - État vide des pills : un encart en pointillés à la place des boutons
                y = None
                if x and mode == "Exotiques":
                    hint = ("Aucun accord exotique pour cet ingrédient : il est trop rare dans "
                            "nos recettes pour savoir ce qui est inhabituel.")
                elif x:
                    hint = "Aucun partenaire trouvé pour cet ingrédient."
                else:
                    hint = "Les 5 meilleures associations de ton ingrédient apparaîtront ici."
                st.html(f'<p class="mfp-hint">{hint}</p>')

# - ready = True seulement quand les deux ingrédients sont choisis : tout le reste en dépend
ready = x is not None and y is not None
# - Noms affichés (en français quand la traduction existe)
fx = fr(x, FR_INGREDIENTS) if x else ""
fy = fr(y, FR_INGREDIENTS) if y else ""

with right_col:

    # - Indicateur de chargement pendant les appels API du couple
    with st.spinner("Analyse des molécules…"):
        # Plug 3: chemical compatibility score of the ingredients pair
        # - Sans alpha : l'API utilise les meilleurs paramètres trouvés à l'entraînement
        compat = call_api("/chem_compatibility_score", ingredient_1=x, ingredient_2=y) if ready else None

        # Plug 4: classic or exotic pair
        # - /exotic renvoie : compatibility, familiarity, exotic_score, quadrant, description,
        # - recipes_together, expected_together
        exotic = call_api("/exotic", ingredient_1=x, ingredient_2=y) if ready else None
        quadrant = exotic["quadrant"] if exotic else None

        # Plug 5: graphs for both selected ingredients (x and y)
        radars = call_api("/radars", ingredient_1=x, ingredient_2=y) if ready else None

    # - Quadrant de l'API -> libellé affiché et classe CSS du badge (.classique / .audacieuse)
    QUADRANT_STYLE = {
        "classic": ("Classique", "classique"),
        "cultural": ("Habitude culturelle", "classique"),
        "exotic": ("Exotique", "audacieuse"),
        "unlikely": ("Improbable", "audacieuse"),
        "neutral": ("Neutre", ""),
        "untested": ("Non testé", ""),
    }
    pairing_style, badge_class = QUADRANT_STYLE.get(quadrant, ("—", ""))

    pairing_reactions_classic = [
        "Miam miam !",
        "Un couple idéal",
        "Mamie approuve",
        "Valeur sûre, quoique...",
        "On en reprendrait bien",
        "Vu et revu",
        "Un duo intemporel",
        "On ne change pas une équipe qui gagne",
        "Tout droit sorti d'un livre de recettes",
        "Les classiques ne meurent jamais",
        "Tes invités se sentiront comme à la maison",
        "Validé par le chef",
        "Testé, approuvé, délicieux",
        "Pas de surprise, que du plaisir",
        "Ça plaira à tout le monde",
        "Difficile de se tromper",
        "Ils étaient faits l'un pour l'autre",
        "Un mariage de raison... et de saveurs",
        "Comme au bon vieux temps",
        "La tradition a du bon",
    ]

    pairing_reactions_exotic = [
        "À consommer avec modération",
        "Drôle de choix...",
        "Tu aimes prendre des risques",
        "Osé… mais pourquoi pas ?",
        "Ça va pas la tête ?",
        "Le coup de foudre inattendu",
        "Audacieux",
        "Le chef a bu ?",
        "On ne juge pas...",
        "Bizarre, mais intéressant",
        "Tes invités vont en parler longtemps",
        "Pour les aventuriers du goût",
        "Les experts sont mitigés",
        "Cuisine expérimentale...",
        "Mamie s'étouffe",
        "On a frôlé la catastrophe",
        "Tes papilles ne l'ont pas vu venir",
        "Hors des sentiers battus",
    ]

    # Defining descriptors radar's parameters
    # - Listes vides tant que le couple n'est pas choisi : make_radar dessine alors un radar vide
    desc_radar = radars["desc_radar"] if radars else []
    desc_rad_dimensions = [fr(i["descriptor"], FR_DESCRIPTORS) for i in desc_radar]
    profile_desc_x = [i[x] for i in desc_radar]
    profile_desc_y = [i[y] for i in desc_radar]

    # Defining molecules radar's parameters
    mol_radar = radars["mol_radar"] if radars else []
    mol_rad_dimensions = [i["pub_chem_id"] for i in mol_radar]
    profile_mol_x = [i[x] for i in mol_radar]
    profile_mol_y = [i[y] for i in mol_radar]

    # Counting only descriptors / molecules shared by both ingredients (value > 0 for x AND y)
    shared_desc = [fr(i["descriptor"], FR_DESCRIPTORS) for i in desc_radar if i[x] > 0 and i[y] > 0]
    shared_mol = [i["pub_chem_id"] for i in mol_radar if i[x] > 0 and i[y] > 0]

    # - Réaction : tirage "fixe" pour un même couple, elle ne change plus à chaque clic
    # - Réactions "audacieuses" pour les paires exotiques ou improbables
    is_bold = quadrant in ("exotic", "unlikely")
    if ready:
        reactions = pairing_reactions_exotic if is_bold else pairing_reactions_classic
        reaction = random.Random(f"{x}-{y}").choice(reactions)

    # - Résultat principal : le couple en grand à gauche, le rang du partenaire à droite
    rank_n = top_associations.index(y) + 1 if ready else None
    percentile = compat["percentile"] if compat else None

    if ready:
        icon = "🔥" if is_bold else "🎻"
        pair_html = (f'<p class="mfp-eyebrow">Ton accord</p>'
                     f'<h2 class="mfp-pair"><span class="x">{esc(fx)}</span><span class="and">&amp;</span>'
                     f'<span class="y">{esc(fy)}</span></h2>')
#                     f'<p class="mfp-reaction">{icon} {esc(reaction)}</p>')
    else:
        pair_html = ('<p class="mfp-eyebrow">Aucun accord sélectionné</p>'
                     '<h2 class="mfp-pair is-empty">Quel ingrédient veux-tu sublimer ?</h2>')

    # - À droite du titre : le rang en grand + une rangée de 5 points, celui du partenaire mis en avant
    rank_num = ordinal(rank_n) if rank_n else "—"
    st.html(
        f"""
        <section class="mfp-hero">
          <div>{pair_html}</div>
          <div class="mfp-rank">
            <span class="mfp-rank-num">{rank_num}</span>
            <span class="mfp-rank-label">sur 5 associations suggérées</span>
          </div>
        </section>
        """
    )

     # Defining metrics to display
    # - Carte Association : anneau avec le pourcentage au centre + « Top X % » à côté
    if percentile is not None:
        compat_html = (f'<span class="mfp-compat"><span class="mfp-ring-wrap">'
                       f'<span class="mfp-mini-ring" style="--p: {percentile}"></span>'
                       f'<span class="mfp-ring-num">{fr_number(percentile)} %</span></span>'
                       f'<span>Top {max(1, 100 - percentile):.0f} %</span></span>')
    else:
        compat_html = "—"

    if exotic is None:
        style_html = "—"
    else:
        together = exotic["recipes_together"]
        # - Pastille : nombre de recettes où les deux ingrédients apparaissent ensemble
        recipes = f'{together} recette{"s" if together > 1 else ""} en commun'
        # - En dessous, en petit : score exotique = compatibilité chimique - familiarité dans les recettes (-100 à +100)
        detail = (f'<small>Score exotique {exotic["exotic_score"]:+.0f}</small>'
                  if exotic["exotic_score"] is not None else "")
        # - Icône 🍽️ dans un rond (même taille que l'anneau de compatibilité) + pastille et score à droite
        style_html = (f'<span class="mfp-style"><span class="mfp-style-icon">🍽️</span>'
                      f'<span><span class="mfp-badge {badge_class}" title="{esc(exotic["description"])}">'
                      f'{esc(recipes)}</span>{detail}</span></span>')

    # - Pont moléculaire : 4 puces (remplies selon le niveau) + le mot en français
    if compat and compat["tier"] in FR_TIERS:
        tier_label, tier_level = FR_TIERS[compat["tier"]]
        dots = "".join(f'<i class="{"on" if k < tier_level else ""}"></i>' for k in range(4))
        tier = f'{tier_label}<span class="mfp-dots">{dots}</span>'
    elif compat:
        tier = esc(compat["tier"])   # - palier inconnu : affiché tel quel, sans puces
    else:
        tier = "—"

    st.html(
        f"""
        <div class="mfp-kpis">
          <div class="mfp-kpi"><div class="mfp-kpi-label">Association</div><div class="mfp-kpi-value">{compat_html}</div></div>
          <div class="mfp-kpi"><div class="mfp-kpi-label">Style</div><div class="mfp-kpi-value">{style_html}</div></div>
          <div class="mfp-kpi"><div class="mfp-kpi-label">Pont moléculaire</div><div class="mfp-kpi-value">{tier}</div></div>
        </div>
        """
    )

    # - « Pourquoi ça marche ? » : toujours déployé, avant les radars
    # - Deux lignes d'étiquettes : notes aromatiques communes, puis molécules communes
    if ready and (shared_desc or shared_mol):
        rows = ""
        if shared_desc:
            chips = "".join(f"<span>{esc(d)}</span>" for d in shared_desc[:6])
            rows += f'<div class="mfp-notes"><b>Notes communes</b>{chips}</div>'
        if shared_mol:
            chips = "".join(f"<span>{esc(m)}</span>" for m in shared_mol[:6])
            rows += f'<div class="mfp-notes"><b>Molécules communes</b>{chips}</div>'
        st.html(f'<section class="mfp-why"><p class="mfp-why-title">Pourquoi ça marche ?</p>{rows}</section>')

    # - Toast et ballons uniquement quand le couple change (pas à chaque rerun)
    if ready and st.session_state.get("last_pair") != (x, y):
        st.session_state["last_pair"] = (x, y)
        #st.toast(reaction, icon="🔥" if is_bold else "🎻")
        #if percentile is not None and percentile >= 95:
            #st.balloons()

    # - Légende commune, intégrée à l'en-tête de chaque carte
    legend = (f'<span class="mfp-legend"><span><i class="dx"></i>{esc(fx)}</span>'
              f'<span><i class="dy"></i>{esc(fy)}</span></span>' if ready else "")

    # - Les deux radars dans deux cartes côte à côte (empilées automatiquement sur mobile)
    left_col2, right_col2 = st.columns([2, 2], gap="medium")

    with left_col2:
        with st.container(key="card_desc"):
            st.html(f'<div class="mfp-card-head"><strong>Profil aromatique</strong>{legend}</div>')
            # Avoiding lack of data error message by programming a message
            if ready and len(shared_desc) < 3:
                st.info("Pas assez de notes aromatiques communes pour comparer ces deux ingrédients.")
            # Displaying the descriptors radar
            else:
                st.plotly_chart(
                    make_radar(desc_rad_dimensions, profile_desc_x, profile_desc_y, fx, fy),
                    width="stretch",
                    config=PLOTLY_CONFIG,
                    key="radar_desc",   # - clé unique : évite une erreur quand les deux radars vides sont identiques
                )

    with right_col2:
        with st.container(key="card_mol"):
            st.html(f'<div class="mfp-card-head"><strong>Molécules partagées</strong>{legend}</div>')
            # Avoiding lack of data error message by programming a message
            if ready and len(shared_mol) < 3:
                st.info("Pas assez de molécules communes pour comparer ces deux ingrédients.")
            # Displaying the molecules radar
            else:
                st.plotly_chart(
                    make_radar(mol_rad_dimensions, profile_mol_x, profile_mol_y, fx, fy),
                    width="stretch",
                    config=PLOTLY_CONFIG,
                    key="radar_mol",
                )
