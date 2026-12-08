# Importing libraries and packages
import streamlit as st
import random
import requests
import plotly.graph_objects as pltgo


# Page layout
st.set_page_config(page_title="Molecular Food Pairing", layout="wide")
# Diminishing the space at the top of the landing page (HTML format)
st.markdown(
    """
    <style>
    .block-container {padding-top: 2.5rem;}
    [data-testid="stButtonGroup"] > div {flex-wrap: wrap; overflow-x: visible;}
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Molecular Food pairing", text_alignment="center")
st.markdown("Find food associations based on their shared flavor notes and molecules",
            text_alignment="center")

# Using API URL
URL = st.secrets["API_URL"]

# Generating two columns that take 1/4 and 3/4 of the page's width
left_col, right_col = st.columns([1, 3], gap="large", vertical_alignment="center")

with left_col:
    # Plug 1: categories of ingredients (no params needed)
    cat_response = requests.get(url=URL + "/categories")
    categories = cat_response.json()["categories"]
    category = st.selectbox("Category", categories, index=None)
    if category is None:
        st.stop()

    # Plug 2: list of ingredients
    ingr_api_params = dict(category=category)
    ingr_response = requests.get(url=URL + "/pick_category", params=ingr_api_params)
    ingredients = ingr_response.json()["ingredients"]
    x = st.selectbox("Ingredient", ingredients, index=None)
    if x is None:
        st.stop()

    # # Plug 1: search bar for ingredients
    # ingr_response = requests.get(url=URL + "/ingredients")
    # ingredients = ingr_response.json()["ingredients"]
    # x = st.selectbox(
    #     "Ingredient",
    #     ingredients,
    #     index=None,
    #     placeholder="Type an ingredient...",
    # )
    # if x is None:
    #     st.stop()

    # Plug 3: top 10 paired ingredients
    alpha_labels = {1: "Classic 🎻", 0: "Exotic 🔥"}
    alpha_values = [1, 0.75, 0.5, 0.25, 0]

    def creativity_format(val):
        return alpha_labels.get(val, "")

    # Defining alpha slider that will compute weights of mols against weights of desc
    alpha = st.select_slider(
        label="Boldness",
        options=alpha_values,
        format_func=creativity_format,
        value=0.5,
    )

    # Displaying buttons with top associated ingredients
    pairing_api_params = dict(ingredient=x, alpha=alpha)
    pairing_response = requests.get(url=URL + "/top_pairing", params=pairing_api_params)
    top_associations = pairing_response.json()["top5"]
    y = st.pills("Top associations", options=top_associations, selection_mode="single")
    if y is None:
        st.stop()

    # Plug 4: chemical compatibility score of the ingredients pair
    compat_api_params = dict(ingredient_1=x, ingredient_2=y, alpha=alpha)
    compat_response = requests.get(url=URL + "/chem_compatibility_score", params=compat_api_params)
    compat = compat_response.json()

    # Plug 5: classic or exotic pair (NPMI > 0 : classic, < 0 : exotic)
    exotic_api_params = dict(ingredient_1=x, ingredient_2=y)
    exotic_response = requests.get(url=URL + "/exotic", params=exotic_api_params)
    npmi_score = exotic_response.json()["npmi_score"]
    pairing_style = "Classic 🎻" if npmi_score > 0 else "Exotic 🔥"

with right_col:

    # Defining metrics to display
    col1, col2, col3 = st.columns([2, 2, 2], gap="small", vertical_alignment="center")

    # Metric 1 : chemical compatibility (percentile, raw score and tier)
    with col1:
        if compat_response.status_code == 200:
            st.metric(
                "Chemical compatibility",
                f"{compat["percentile"]}%",
                help=f"This pair is more chemically compatible than {compat['percentile']}% of all ingredient pairs."
                )
            st.caption(f"{compat['tier']} ({compat['raw_score']:.2f})")
        else:
            st.metric("Chemical compatibility", "N/A")

    # Metric 2 : rank of the chosen ingredient amongst top pairings
    with col2:
        st.metric("Pairing rank", f"{top_associations.index(y) + 1}/10")

    # Metric 3 : classic or exotic pair
    with col3:
        st.metric("Pairing style", pairing_style)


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

    pairing_reactions_classic = [
        "Yum yum!",
        "A perfect match",
        "Grandma approves",
        "A safe bet... or is it?",
        "We'll have seconds",
        "Seen it all before",
        "A timeless duo",
        "Never change a winning team",
        "Straight out of a cookbook",
        "Classics never die",
        "Your guests will feel right at home",
        "Chef's seal of approval",
        "Tried, tested, delicious",
        "No surprises, just pleasure",
        "A crowd-pleaser",
        "Hard to go wrong",
        "Made for each other",
        "A marriage of convenience... and flavours",
        "Just like the good old days",
        "Tradition has its perks",
    ]

    pairing_reactions_exotic = [
        "Enjoy responsibly",
        "Funny choice...",
        "You like living dangerously",
        "Bold... but why not?",
        "Have you lost your mind?",
        "Unexpected love at first bite",
        "Daring",
        "Has the chef been drinking?",
        "No judgment...",
        "Weird, but intriguing",
        "Your guests will talk about this for years",
        "For flavour adventurers",
        "The experts are divided",
        "Serve with a plan B",
        "Experimental cooking...",
        "Grandma is choking",
        "That was a close call",
        "Your taste buds never saw it coming",
        "Off the beaten track",
    ]

    reaction_classic = random.choice(pairing_reactions_classic)
    reaction_exotic = random.choice(pairing_reactions_exotic)
    reaction = reaction_classic if npmi_score > 0 else reaction_exotic

    st.subheader(f"You want to combine {x} x {y}.\n {reaction}", text_alignment="center")

    # Plug 5: graphs for both selected ingredients (x and y)
    radars_params = {"ingredient_1": x, "ingredient_2": y}
    radar_response = requests.get(url=URL + "/radars", params=radars_params)
    radars = radar_response.json()

    # Defining descriptors radar's parameters
    desc_radar = radars["desc_radar"]
    desc_rad_dimensions = [i["descriptor"] for i in desc_radar]
    profile_desc_x = [i[x] for i in desc_radar]
    profile_desc_y = [i[y] for i in desc_radar]

    # Defining molecules radar's parameters
    mol_radar = radars["mol_radar"]
    mol_rad_dimensions = [i["pub_chem_id"] for i in mol_radar]
    profile_mol_x = [i[x] for i in mol_radar]
    profile_mol_y = [i[y] for i in mol_radar]

    x_color = "#1F77B4"
    y_color = "#C44536"

    left_col2, right_col2 = st.columns([2, 2], gap="large")

    with left_col2:
        # Avoiding lack of data error message by programming a message
        if len(desc_radar) < 3:
            st.info("Not enough chemical data to compare these two ingredients.")
        # Displaying the descriptors radar
        else:
            radar_desc = pltgo.Figure()
            radar_desc.add_trace(pltgo.Scatterpolar(
                r=profile_desc_x + [profile_desc_x[0]],
                theta=desc_rad_dimensions + [desc_rad_dimensions[0]],
                fill="toself",
                name=x,
                line_color=x_color
            ))
            radar_desc.add_trace(pltgo.Scatterpolar(
                r=profile_desc_y + [profile_desc_y[0]],
                theta=desc_rad_dimensions + [desc_rad_dimensions[0]],
                fill="toself",
                name=y,
                line_color=y_color
            ))
            radar_desc.update_layout(
                height=500,
                font=dict(size=14),
                legend=dict(font=dict(size=16)),
                polar=dict(
                    radialaxis=dict(visible=True, tickfont=dict(size=12)),
                    angularaxis=dict(tickfont=dict(size=16)),             ),
                showlegend=True,
                margin=dict(l=80, r=80, t=80, b=80),
            )

            st.plotly_chart(radar_desc, width="stretch")

    with right_col2:

        # Avoiding lack of data error message by programming a message
        if len(mol_radar) < 3:
            st.info("Not enough chemical data to compare these two ingredients.")
        # Displaying the molecules radar
        else:
            radar_mol = pltgo.Figure()
            radar_mol.add_trace(pltgo.Scatterpolar(
                r=profile_mol_x + [profile_mol_x[0]],
                theta=mol_rad_dimensions + [mol_rad_dimensions[0]],
                fill="toself",
                name=x,
                line_color=x_color
            ))
            radar_mol.add_trace(pltgo.Scatterpolar(
                r=profile_mol_y + [profile_mol_y[0]],
                theta=mol_rad_dimensions + [mol_rad_dimensions[0]],
                fill="toself",
                name=y,
                line_color=y_color
            ))
            radar_mol.update_layout(
                height=500,
                font=dict(size=14),
                legend=dict(font=dict(size=16)),
                polar=dict(
                    radialaxis=dict(visible=True, tickfont=dict(size=12)),
                    angularaxis=dict(tickfont=dict(size=16)),
                ),
                showlegend=True,
                margin=dict(l=80, r=80, t=80, b=80),
            )

            st.plotly_chart(radar_mol, width="stretch")
