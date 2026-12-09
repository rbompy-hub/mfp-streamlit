# Importing libraries and packages
import html
import random
from pathlib import Path

import requests
import streamlit as st
import plotly.graph_objects as pltgo


# Page layout
# - page_icon : icône de l'onglet du navigateur
st.set_page_config(page_title="Molecular Food Pairing", page_icon="🧪", layout="wide")

# - Feuille de style centralisée, injectée avec st.html (méthode recommandée par la doc Streamlit)
# - Elle ne cible que nos classes .mfp-* et les classes .st-key-* générées par les clés
APP_DIR = Path(__file__).parent
st.html(f"<style>{(APP_DIR / 'assets' / 'style.css').read_text(encoding='utf-8')}</style>")

# - En-tête : logo (deux cercles qui se chevauchent = les molécules communes), nom, accroche
st.html(
    """
    <header class="mfp-head">
      <div class="mfp-logo" aria-hidden="true"><i class="c1"></i><i class="c2"></i></div>
        <svg viewBox="0 0 52 34"><circle class="c1" cx="17" cy="17" r="15"/><circle class="c2" cx="35" cy="17" r="15"/></svg>
      </div>
      <div>
        <p class="mfp-brand">Molecular Food Pairing</p>
        <p class="mfp-tagline">Trouver des accords d'ingrédients à partir de leurs notes aromatiques et molécules communes.</p>
      </div>
    </header>
    """
)

st.space("medium")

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
FR_CATEGORIES = {}
FR_INGREDIENTS = {}
FR_DESCRIPTORS = {}


def fr(name, table):
    # - Renvoie la traduction si elle existe, sinon le nom d'origine
    return table.get(name, name)


def fr_number(value, decimals=1):
    # - Format français : virgule décimale (90.8 -> "90,8")
    return f"{value:.{decimals}f}".replace(".", ",")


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
    # - Renvoie la liste des partenaires suggérés (noms) pour un ingrédient et un mode
    if mode == "Exotiques":
        data = call_api("/exotic_pairings", ingredient=ingredient, k=10)
        return [p["ingredient"] for p in data["exotic_pairings"]] if data else []
    data = call_api("/top_pairing", ingredient=ingredient)
    return data["top5"] if data else []


def surprise_me():
    # - Bouton "Surprends-moi" : tire au hasard une catégorie, un ingrédient et un partenaire,
    # - puis pré-remplit les widgets via st.session_state (exécuté AVANT le rerun)
    # - En mode Exotiques, beaucoup d'ingrédients n'ont aucun accord exotique : on réessaie
    cat_data = call_api("/categories")
    if not cat_data:
        return
    mode = st.session_state.get("mode", MODES[0])
    for _ in range(15):
        random_category = random.choice(cat_data["categories"])
        ingr_data = call_api("/pick_category", category=random_category)
        if not ingr_data or not ingr_data["ingredients"]:
            continue
        random_x = random.choice(ingr_data["ingredients"])
        partners = get_partners(random_x, mode)
        if partners:
            st.session_state["category"] = random_category
            st.session_state[f"ingredient_{random_category}"] = random_x
            st.session_state[f"partner_{random_x}_{mode}"] = random.choice(partners)
            return


# Generating two columns that take 1/4 and 3/4 of the page's width
left_col, right_col = st.columns([1, 3], gap="large", vertical_alignment="top")

with left_col:
    # - Panneau de réglages : conteneur à clé, stylé par .st-key-panel (fond légèrement teinté, coins arrondis)
    with st.container(key="panel", gap="medium"):

        st.html('<p class="mfp-panel-title">Trouver un accord</p>'
                '<p class="mfp-panel-sub">Choisis un ingrédient, on te propose ses meilleurs partenaires.</p>')

        # Plug 1: categories of ingredients (no params needed)
        # - Plus de st.stop() : chaque widget s'affiche toujours, vide tant que l'étape précédente manque
        cat_data = call_api("/categories")
        categories = cat_data["categories"] if cat_data else []
        category = st.selectbox(
            "Catégorie",
            categories,
            index=None,
            key="category",
            format_func=lambda c: fr(c, FR_CATEGORIES),
            placeholder="Choisir une catégorie",
        )

        # Plug 2: list of ingredients
        if category:
            ingr_data = call_api("/pick_category", category=category)
            ingredients = ingr_data["ingredients"] if ingr_data else []
        else:
            ingredients = []
        # - La clé dépend de la catégorie : changer de catégorie remet l'ingrédient à zéro
        x = st.selectbox(
            "Ingrédient",
            ingredients,
            index=None,
            key=f"ingredient_{category}",
            format_func=lambda i: fr(i, FR_INGREDIENTS),
            placeholder="Choisir un ingrédient" if category else "D'abord une catégorie",
            disabled=category is None,
        )

        # Plug 3: top 10 paired ingredients (voir MODES)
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
                    "Partenaires suggérés",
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
                    hint = "Les 10 meilleurs partenaires de ton ingrédient apparaîtront ici."
                st.html(f'<p class="mfp-hint">{hint}</p>')

        # - Bouton secondaire, à clé pour l'effet de survol
        st.button("🎲  Surprends-moi", on_click=surprise_me, key="surprise", width="stretch")

# - ready = True seulement quand les deux ingrédients sont choisis : tout le reste en dépend
ready = x is not None and y is not None
# - Noms affichés (en français quand la traduction existe)
fx = fr(x, FR_INGREDIENTS) if x else ""
fy = fr(y, FR_INGREDIENTS) if y else ""

with right_col:

    # - Indicateur de chargement pendant les appels API du couple
    with st.spinner("Analyse des molécules…"):
        # Plug 4: chemical compatibility score of the ingredients pair
        # - Sans alpha : l'API utilise les meilleurs paramètres trouvés à l'entraînement
        compat = call_api("/chem_compatibility_score", ingredient_1=x, ingredient_2=y) if ready else None

        # Plug 5: classic or exotic pair
        # - /exotic renvoie : compatibility, familiarity, exotic_score, quadrant, description,
        # - recipes_together, expected_together
        exotic = call_api("/exotic", ingredient_1=x, ingredient_2=y) if ready else None
        quadrant = exotic["quadrant"] if exotic else None

        # Plug 6: graphs for both selected ingredients (x and y)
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
        "À servir avec un plan B",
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

    # - Résultat principal : le couple en grand à gauche, la jauge de compatibilité à droite
    percentile = compat["percentile"] if compat else None
    gauge_num = f"{fr_number(percentile)}<small>%</small>" if percentile is not None else "—"
    gauge_help = (f"Plus compatible chimiquement que {fr_number(percentile)} % des associations possibles."
                  if percentile is not None else "Disponible une fois l'accord choisi.")

    if ready:
        icon = "🔥" if is_bold else "🎻"
        pair_html = (f'<p class="mfp-eyebrow">Ton accord</p>'
                     f'<h2 class="mfp-pair"><span class="x">{esc(fx)}</span><span class="and">&amp;</span>'
                     f'<span class="y">{esc(fy)}</span></h2>'
                     f'<p class="mfp-reaction">{icon} {esc(reaction)}</p>')
    else:
        pair_html = ('<p class="mfp-eyebrow">Aucun accord sélectionné</p>'
                     '<h2 class="mfp-pair is-empty">Quel ingrédient veux-tu sublimer ?</h2>')

    st.html(
        f"""
        <section class="mfp-hero">
          <div>{pair_html}</div>
          <div class="mfp-gauge" style="--p: {percentile or 0}">
            <div class="mfp-ring"></div>
            <div class="mfp-gauge-center">
              <span class="mfp-gauge-num">{gauge_num}</span>
              <span class="mfp-gauge-label" title="{esc(gauge_help)}">compatibilité chimique ⓘ</span>
            </div>
          </div>
        </section>
        """
    )

    # Defining metrics to display
    # - Trois indicateurs en cartes : rang, style, pont moléculaire
    rank = f"{top_associations.index(y) + 1}e<small>parmi les partenaires suggérés</small>" if ready else "—"
    if exotic is None:
        style_html = "—"
    else:
        together = exotic["recipes_together"]
        detail = f'{together} recette{"s" if together > 1 else ""} ensemble'
        if exotic["exotic_score"] is not None:
            # - score exotique = compatibilité chimique - familiarité dans les recettes (-100 à +100)
            detail += f' · score exotique {exotic["exotic_score"]:+.0f}'
        style_html = (f'<span class="mfp-badge {badge_class}" title="{esc(exotic["description"])}">'
                      f'{esc(pairing_style)}</span><small>{esc(detail)}</small>')
    tier = (f"{esc(compat['tier'])}<small>score {fr_number(compat['raw_score'], 2)}</small>"
            if compat else "—")
    st.html(
        f"""
        <dl class="mfp-kpis">
          <div class="mfp-kpi"><dt>Rang</dt><dd>{rank}</dd></div>
          <div class="mfp-kpi"><dt>Style</dt><dd>{style_html}</dd></div>
          <div class="mfp-kpi"><dt>Pont moléculaire</dt><dd>{tier}</dd></div>
        </dl>
        """
    )

    # - Notes aromatiques communes, en étiquettes
    if ready and shared_desc:
        chips = "".join(f"<span>{esc(d)}</span>" for d in shared_desc[:6])
        st.html(f'<div class="mfp-notes"><b>Notes communes</b>{chips}</div>')

    # - Toast et ballons uniquement quand le couple change (pas à chaque rerun)
    if ready and st.session_state.get("last_pair") != (x, y):
        st.session_state["last_pair"] = (x, y)
        st.toast(reaction, icon="🔥" if is_bold else "🎻")
        if percentile is not None and percentile >= 95:
            st.balloons()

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

    # - Explication en langage simple, à partir des éléments communs
    if ready and len(shared_desc) >= 3:
        st.space("small")
        with st.expander("Pourquoi ça marche ?"):
            st.markdown(f"**{fx}** et **{fy}** partagent des notes *{', '.join(shared_desc[:3])}*.")
            if shared_mol:
                st.markdown(f"Leurs molécules communes : *{', '.join(shared_mol[:3])}*.")


# # Importing libraries and packages
# import streamlit as st
# import random
# import requests
# import plotly.graph_objects as pltgo


# # Page layout
# st.set_page_config(page_title="Molecular Food Pairing", layout="wide")
# # Diminishing the space at the top of the landing page (HTML format)
# st.markdown(
#     """
#     <style>
#     .block-container {padding-top: 2.5rem;}
#     [data-testid="stButtonGroup"] > div {flex-wrap: wrap; overflow-x: visible;}
#     </style>
#     """,
#     unsafe_allow_html=True,
# )

# st.title("Molecular Food pairing", text_alignment="center")
# st.markdown("Find food associations based on their shared flavor notes and molecules",
#             text_alignment="center")

# # Using API URL
# URL = st.secrets["API_URL"]

# # Generating two columns that take 1/4 and 3/4 of the page's width
# left_col, right_col = st.columns([1, 3], gap="large", vertical_alignment="center")

# with left_col:
#     # Plug 1: categories of ingredients (no params needed)
#     cat_response = requests.get(url=URL + "/categories")
#     categories = cat_response.json()["categories"]
#     category = st.selectbox("Category", categories, index=None)
#     if category is None:
#         st.stop()

#     # Plug 2: list of ingredients
#     ingr_api_params = dict(category=category)
#     ingr_response = requests.get(url=URL + "/pick_category", params=ingr_api_params)
#     ingredients = ingr_response.json()["ingredients"]
#     x = st.selectbox("Ingredient", ingredients, index=None)
#     if x is None:
#         st.stop()

#     # Plug 3: top 10 paired ingredients
#     alpha_labels = {0.2: "Shy", 0.8: "Very"}
#     alpha_values = [0.2, 0.5, 0.8]

#     def creativity_format(val):
#         return alpha_labels.get(val, "")

#     # Defining alpha slider that will compute weights of mols against weights of desc
#     alpha = st.select_slider(
#         label="How adventurous do you feel?",
#         options=alpha_values,
#         format_func=creativity_format,
#         value=0.5,
#     )

#     # Displaying buttons with top associated ingredients
#     pairing_api_params = dict(ingredient=x, alpha=alpha)
#     pairing_response = requests.get(url=URL + "/top_pairing", params=pairing_api_params)
#     top_associations = pairing_response.json()["top5"]
#     y = st.pills("Top associations", options=top_associations, selection_mode="single")
#     if y is None:
#         st.stop()

#     # Plug 4: chemical compatibility score of the ingredients pair
#     compat_api_params = dict(ingredient_1=x, ingredient_2=y, alpha=alpha)
#     compat_response = requests.get(url=URL + "/chem_compatibility_score", params=compat_api_params)
#     compat = compat_response.json()

#     # Plug 5: classic or exotic pair (NPMI > 0 : classic, < 0 : exotic)
#     exotic_api_params = dict(ingredient_1=x, ingredient_2=y)
#     exotic_response = requests.get(url=URL + "/exotic", params=exotic_api_params)
#     npmi_score = exotic_response.json()["npmi_score"]
#     pairing_style = "Classic pairing 🎻" if npmi_score > 0 else "Exotic pairing 🔥"

# with right_col:

#     # Defining metrics to display
#     col1, col2, col3 = st.columns([2, 2, 2], gap="small", vertical_alignment="center")

#     # Metric 1 : chemical compatibility (percentile, raw score and tier)
#     with col1:
#         if compat_response.status_code == 200:
#             st.metric(
#                 "Chemical compatibility",
#                 f"{compat["percentile"]}%",
#                 help=f"This pair is more chemically compatible than {compat['percentile']}% of all ingredient pairs."
#                 )
#             st.caption(f"{compat['tier']} ({compat['raw_score']:.2f})")
#         else:
#             st.metric("Chemical compatibility", "N/A")

#     # Metric 2 : rank of the chosen ingredient amongst top pairings
#     with col2:
#         st.metric("Pairing rank", f"{top_associations.index(y) + 1}/10")

#     # Metric 3 : classic or exotic pair
#     with col3:
#         st.metric(
#             "Pairing style",
#             pairing_style,
#             help=f"An exotic pairing does not appear often in our recipes database."
#             )

#     pairing_reactions_classic = [
#         "Miam miam !",
#         "Un couple idéal",
#         "Mamie approuve",
#         "Valeur sûre, quoique...",
#         "On en reprendrait bien",
#         "Vu et revu",
#         "Un duo intemporel",
#         "On ne change pas une équipe qui gagne",
#         "Tout droit sorti d'un livre de recettes",
#         "Les classiques ne meurent jamais",
#         "Tes invités se sentiront comme à la maison",
#         "Validé par le chef",
#         "Testé, approuvé, délicieux",
#         "Pas de surprise, que du plaisir",
#         "Ça plaira à tout le monde",
#         "Difficile de se tromper",
#         "Ils étaient faits l'un pour l'autre",
#         "Un mariage de raison... et de saveurs",
#         "Comme au bon vieux temps",
#         "La tradition a du bon",
#     ]

#     pairing_reactions_exotic = [
#         "À consommer avec modération",
#         "Drôle de choix...",
#         "Tu aimes prendre des risques",
#         "Osé… mais pourquoi pas ?",
#         "Ça va pas la tête ?",
#         "Le coup de foudre inattendu",
#         "Audacieux",
#         "Le chef a bu ?",
#         "On ne juge pas...",
#         "Bizarre, mais intéressant",
#         "Tes invités vont en parler longtemps",
#         "Pour les aventuriers du goût",
#         "Les experts sont mitigés",
#         "À servir avec un plan B",
#         "Cuisine expérimentale...",
#         "Mamie s'étouffe",
#         "On a frôlé la catastrophe",
#         "Tes papilles ne l'ont pas vu venir",
#         "Hors des sentiers battus",
#     ]

#     pairing_reactions_classic = [
#         "Yum yum!",
#         "A perfect match",
#         "Grandma approves",
#         "A safe bet... or is it?",
#         "We'll have seconds",
#         "Seen it all before",
#         "A timeless duo",
#         "Never change a winning team",
#         "Straight out of a cookbook",
#         "Classics never die",
#         "Your guests will feel right at home",
#         "Chef's seal of approval",
#         "Tried, tested, delicious",
#         "No surprises, just pleasure",
#         "A crowd-pleaser",
#         "Hard to go wrong",
#         "Made for each other",
#         "A marriage of convenience... and flavours",
#         "Just like the good old days",
#         "Tradition has its perks",
#     ]

#     pairing_reactions_exotic = [
#         "Enjoy responsibly",
#         "Funny choice...",
#         "You like living dangerously",
#         "Bold... but why not?",
#         "Have you lost your mind?",
#         "Unexpected love at first bite",
#         "Daring",
#         "Has the chef been drinking?",
#         "No judgment...",
#         "Weird, but intriguing",
#         "Your guests will talk about this for years",
#         "For flavour adventurers",
#         "The experts are divided",
#         "Serve with a plan B",
#         "Experimental cooking...",
#         "Grandma is choking",
#         "That was a close call",
#         "Your taste buds never saw it coming",
#         "Off the beaten track",
#     ]

#     reaction_classic = random.choice(pairing_reactions_classic)
#     reaction_exotic = random.choice(pairing_reactions_exotic)
#     reaction = reaction_classic if npmi_score > 0 else reaction_exotic

#     st.subheader(f"{x} & {y}\n {reaction}", text_alignment="center")

#     # Plug 5: graphs for both selected ingredients (x and y)
#     radars_params = {"ingredient_1": x, "ingredient_2": y}
#     radar_response = requests.get(url=URL + "/radars", params=radars_params)
#     radars = radar_response.json()

#     # Defining descriptors radar's parameters
#     desc_radar = radars["desc_radar"]
#     desc_rad_dimensions = [i["descriptor"] for i in desc_radar]
#     profile_desc_x = [i[x] for i in desc_radar]
#     profile_desc_y = [i[y] for i in desc_radar]

#     # Defining molecules radar's parameters
#     mol_radar = radars["mol_radar"]
#     mol_rad_dimensions = [i["pub_chem_id"] for i in mol_radar]
#     profile_mol_x = [i[x] for i in mol_radar]
#     profile_mol_y = [i[y] for i in mol_radar]

#     y_color = "#1F77B4"
#     x_color = "#C44536"


# left_col2, right_col2 = st.columns([2, 2], gap="large")

# with left_col2:
#     # Counting only descriptors shared by both ingredients (value > 0 for x AND y)
#     if sum(1 for i in desc_radar if i[x] > 0 and i[y] > 0) < 3:
#         # Avoiding lack of data error message by programming a message
#         st.info("Not enough shared descriptors to compare these two ingredients.")
#     # Displaying the descriptors radar
#     else:
#         radar_desc = pltgo.Figure()
#         radar_desc.add_trace(pltgo.Scatterpolar(
#             r=profile_desc_x + [profile_desc_x[0]],
#             theta=desc_rad_dimensions + [desc_rad_dimensions[0]],
#             fill="toself",
#             name=x,
#             line_color=x_color
#         ))
#         radar_desc.add_trace(pltgo.Scatterpolar(
#             r=profile_desc_y + [profile_desc_y[0]],
#             theta=desc_rad_dimensions + [desc_rad_dimensions[0]],
#             fill="toself",
#             name=y,
#             line_color=y_color
#         ))
#         radar_desc.update_layout(
#             height=500,
#             font=dict(size=14),
#             legend=dict(font=dict(size=16)),
#             polar=dict(
#                 radialaxis=dict(visible=True, tickfont=dict(size=12)),
#                 angularaxis=dict(tickfont=dict(size=16)),             ),
#             showlegend=True,
#             margin=dict(l=80, r=80, t=80, b=80),
#         )

#         st.plotly_chart(radar_desc, width="stretch")

# with right_col2:
#     # Counting only molecules shared by both ingredients (value > 0 for x AND y)
#     if sum(1 for i in mol_radar if i[x] > 0 and i[y] > 0) < 3:
#         # Avoiding lack of data error message by programming a message
#         st.info("Not enough shared molecules to compare these two ingredients.")
#     # Displaying the molecules radar
#     else:
#         radar_mol = pltgo.Figure()
#         radar_mol.add_trace(pltgo.Scatterpolar(
#             r=profile_mol_x + [profile_mol_x[0]],
#             theta=mol_rad_dimensions + [mol_rad_dimensions[0]],
#             fill="toself",
#             name=x,
#             line_color=x_color
#         ))
#         radar_mol.add_trace(pltgo.Scatterpolar(
#             r=profile_mol_y + [profile_mol_y[0]],
#             theta=mol_rad_dimensions + [mol_rad_dimensions[0]],
#             fill="toself",
#             name=y,
#             line_color=y_color
#         ))
#         radar_mol.update_layout(
#             height=500,
#             font=dict(size=14),
#             legend=dict(font=dict(size=16)),
#             polar=dict(
#                 radialaxis=dict(visible=True, tickfont=dict(size=12)),
#                 angularaxis=dict(tickfont=dict(size=16)),
#             ),
#             showlegend=True,
#             margin=dict(l=80, r=80, t=80, b=80),
#         )

#         st.plotly_chart(radar_mol, width="stretch")
