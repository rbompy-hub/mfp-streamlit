# Importing libraries and packages
import streamlit as st
import random
import requests
import plotly.graph_objects as pltgo
# from bokeh.charts import output_file, Chord
# from bokeh.io import show
# from bokeh.sampledata.les_mis import data
# import networkx as nx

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
    top_names = list(top_associations.values())
    y = st.radio("Top associations", options=top_names, index=None)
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
    n2.metric("Pairing rank", (top_names.index(y)+1), "/10")

    # Plug 4 : graphs for both selected ingredients (x and y)
    radars = ("/radars", x=x, y=y)

    pair_response = requests.get(url=URL + "/categories")
    categories = cat_response.json()["categories"]
    category = st.selectbox("Category", categories, index=None)
    if category is None:
        st.stop()

    # 👉 radar 1 : radars["descriptors"]
    # 👉 radar 2 : radars["molecules"]

#     # Dummy flavour profiles (to be replaced by real data)
#     dimensions = ["Sweet", "Salty", "Bitter", "Sour", "Umami", "Aromatic"]
#     profile_ingredient = [2, 3, 1, 4, 3, 2]
#     profile_pairing = [1, 2, 3, 2, 4, 5]

#     # Displaying the radar
#     radar = pltgo.Figure()
#     radar.add_trace(pltgo.Scatterpolar(
#         r=profile_ingredient + [profile_ingredient[0]],
#         theta=dimensions + [dimensions[0]],
#         fill="toself",
#         name=ingredient,
#     ))
#     radar.add_trace(pltgo.Scatterpolar(
#         r=profile_pairing + [profile_pairing[0]],
#         theta=dimensions + [dimensions[0]],
#         fill="toself",
#         name=selected,
#     ))
#     radar.update_layout(
#         polar=dict(radialaxis=dict(visible=True, range=[0, 5])),
#         showlegend=True,
#         margin=dict(l=40, r=40, t=40, b=40),
#     )

#     st.plotly_chart(radar, use_container_width=True)


#################
# CHORD DIAGRAM #
#################

# nodes_df = pd.DataFrame(data['nodes'])
# links_df = pd.DataFrame(data['links'])

# source_data = links_df.merge(nodes_df, how='left', left_on='source', right_index=True)
# source_data = source_data.merge(nodes_df, how='left', left_on='target', right_index=True)
# source_data = source_data[source_data["value"] > 5]

# chord_from_df = Chord(source_data, source="name_x", target="name_y", value="value")
# output_file('chord_from_df.html', mode="inline")
# show(chord_from_df)

#################
# BELOW SECTION #
#################

    # st.markdown("**Shared molecules**")

    # # Dummy molecules (to be replaced by real data)
    # molecules_ingredient = {"linalool", "hexanal", "limonene", "eugenol", "furaneol"}
    # molecules_pairing = {"linalool", "limonene", "vanillin", "eugenol", "geraniol"}
    # shared = molecules_ingredient & molecules_pairing

    # # Building the graph: ingredients and molecules are nodes, links connect them
    # G = nx.Graph()
    # for m in molecules_ingredient:
    #     G.add_edge(ingredient, m)
    # for m in molecules_pairing:
    #     G.add_edge(selected, m)

    # # Computing node positions
    # pos = nx.spring_layout(G, seed=42)

    # # Edges as lines
    # edge_x, edge_y = [], []
    # for a, b in G.edges():
    #     edge_x += [pos[a][0], pos[b][0], None]
    #     edge_y += [pos[a][1], pos[b][1], None]

    # edges = pltgo.Scatter(x=edge_x, y=edge_y, mode="lines",
    #                    line=dict(width=1, color="#8A90A8"), hoverinfo="none")

    # # Nodes: colour and size depend on their type
    # node_x, node_y, node_color, node_size, node_text = [], [], [], [], []
    # for node in G.nodes():
    #     node_x.append(pos[node][0])
    #     node_y.append(pos[node][1])
    #     node_text.append(node)
    #     if node in (ingredient, selected):
    #         node_color.append("#1F2342")
    #         node_size.append(40)
    #     elif node in shared:
    #         node_color.append("#FF6B5B")
    #         node_size.append(22)
    #     else:
    #         node_color.append("#4CC9F0")
    #         node_size.append(16)

    # nodes = pltgo.Scatter(x=node_x, y=node_y, mode="markers+text",
    #                    text=node_text, textposition="top center",
    #                    marker=dict(color=node_color, size=node_size),
    #                    hoverinfo="text")

    # network = pltgo.Figure(data=[edges, nodes])
    # network.update_layout(showlegend=False, height=450,
    #                       xaxis=dict(visible=False), yaxis=dict(visible=False),
    #                       margin=dict(l=20, r=20, t=20, b=20))

    # st.plotly_chart(network, use_container_width=True)
    # st.caption(f"{len(shared)} shared molecules (in red) between {ingredient} and {selected}")
