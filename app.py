# Importing libraries and packages
import streamlit as st
import random
import requests
import plotly.graph_objects as pltgo

# Page layout
st.set_page_config("Molecular Food Pairing", layout="wide")

st.title("Molecular Food pairing")
st.markdown("Be bold! 🌶️")

# Using API URL
URL = st.secrets["API_URL"]

# # Defining a cache to avoid calling the API at each rerun
# # @st.cache_data

# Generating two columns that take 2/5 and 3/5 of the page's width
left_col, right_col = st.columns([2, 3], gap="large")

with left_col:
    # Plug 1 : categories of ingredients (no params needed)
    cat_response = requests.get(url=URL + "/categories")
    categories = cat_response.json()["categories"]
    category = st.selectbox("Category", categories, index=None)
    if category is None:
        st.stop()

    # Plug 2 : list of ingredients
    ingr_api_params = dict(category=category)
    ingr_response = requests.get(url=URL + "/pick_category", params=ingr_api_params)
    ingredients = ingr_response.json()["ingredients"]
    x = st.selectbox("Ingredient", ingredients, index=None)
    if x is None:
        st.stop()

    # Adding a slider for user's boldness
    creativity_labels = {1: "Classic 🎻", 0: "Exotic 🔥"}
    creativity_values = [1, 0.75, 0.5, 0.25, 0]

    def creativity_format(val):
        return creativity_labels.get(val, "")

    creativity = st.select_slider(
        label="Boldness",
        options=creativity_values,
        format_func=creativity_format,
        value=0.5,
    )

    # Plug 3 : top 10 paired ingredients
    pairing_api_params = dict(ingredient=x)
    pairing_response = requests.get(url=URL + "/top_pairing", params=pairing_api_params)
    top_associations = pairing_response.json()["top5"]
    y = st.radio("Top associations", options=top_associations, index=None)
    if y is None:
        st.stop()

with right_col:

    pairing_reactions_eng = [
        "Yum yum!",
        "Enjoy responsibly",
        "Funny choice...",
        "A perfect match?",
        "Grandma approves",
        "Safe bet... or is it?",
        "We'll have seconds",
        "You like living dangerously",
        "Bold... but why not?",
        "Have you lost your mind?",
        "Love at first bite?",
        "Daring",
        "Has the chef been drinking?",
        "No judgment...",
        "Weird, but intriguing",
        "Your guests will talk about this for years",
        "For flavour adventurers",
        "Seen it all before",
        "Experimental cuisine",
        "We all have different tastes"
        ]

    pairing_reactions_fr = [
        "Miam miam !",
        "A consommer avec modération",
        "Drôle de choix...",
        "Un couple idéal ?",
        "Mamie approuve",
        "Valeur sûre, quoique...",
        "On en reprendrait bien",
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
        "Vu et revu",
        "Les experts sont mitigés",
        "À servir avec un plan B",
        "Cuisine expérimentale..."
        ]
    reaction = random.choice(pairing_reactions_eng)


    st.subheader(f"You want to combine {x} x {y}.\n {reaction}")
    n1, n2 = st.columns(2)
    n1.metric("Chemical compatibility", "NBED%") # It must match the molecular identity in %
    n2.metric("Pairing rank", (top_associations.index(y)+1), "/10")


# Plug 4 : graphs for both selected ingredients (x and y)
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
    ))
    radar_desc.add_trace(pltgo.Scatterpolar(
        r=profile_desc_y + [profile_desc_y[0]],
        theta=desc_rad_dimensions + [desc_rad_dimensions[0]],
        fill="toself",
        name=y,
    ))
    radar_desc.update_layout(
        polar=dict(radialaxis=dict(visible=True)),
        showlegend=True,
        margin=dict(l=40, r=40, t=40, b=40),
    )

    st.plotly_chart(radar_desc, width="stretch")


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
    ))
    radar_mol.add_trace(pltgo.Scatterpolar(
        r=profile_mol_y + [profile_mol_y[0]],
        theta=mol_rad_dimensions + [mol_rad_dimensions[0]],
        fill="toself",
        name=y,
    ))
    radar_mol.update_layout(
        polar=dict(radialaxis=dict(visible=True)),
        showlegend=True,
        margin=dict(l=40, r=40, t=40, b=40),
    )

    st.plotly_chart(radar_mol, width="stretch")
