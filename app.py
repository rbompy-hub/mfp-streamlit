# Imports
import streamlit as st
import plotly.graph_objects as pltgo
import pandas as pd
import numpy as np

###############
# MFP project #
###############

# Page layout
st.set_page_config("Molecular Food pairing", layout="wide")

st.title("Molecular Food pairing")
st.markdown("Be bold and taste it! 🌶️")

# Creating a dummy dict of food options to select from
# This will correspond to our category and ingredient name data
food_options = {"meat": ["pork", "chicken", "beef"],
               "fish": ["salmon", "tuna"],
               "bakery": ["bread", "croissant", "brioche"],
               "vegetables": ["tomato", "carrot", "broccoli", "potato", "aubergine", "pepper"],
               "fruits": ["pear", "apple", "litchi", "strawberry"]}

left_col, right_col = st.columns([2, 3], gap="large")

###############
# LEFT COLUMN #
###############

with left_col:

    st.subheader("Parameters")

    # First two options are the food category and ingredient that the user should choose
    category = st.selectbox("Category", list(food_options), key="cat_select")
    ingredient = st.selectbox("Ingredient", food_options[category], key="ingr_select")
    creativity = st.pills("Creativity level", ["Classic", "Exotic"], default="Classic")

    # Displaying the top pairing results
    st.subheader(f"Top pairings for {ingredient}")
    st.markdown("Our results will appear here")
    results = {"pairing": ["garlic", "oil", "butter"]}

    # Select one of the top pairings to explore in detail
    selected = st.radio("Pairing to explore", results["pairing"])

################
# RIGHT COLUMN #
################

with right_col:

    st.subheader(f"{ingredient} x {selected}")
    n1, n2 = st.columns(2)
    n1.metric("Chemical compatibility", "83%")
    n2.metric("Compatibility rank", "4/30")

    st.subheader("Profile comparison")

    # Dummy flavour profiles (to be replaced by real data)
    dimensions = ["Sweet", "Salty", "Sour", "Bitter", "Umami", "Aromatic"]
    profile_ingredient = [2, 3, 1, 4, 3, 2]
    profile_pairing = [1, 2, 3, 2, 4, 5]

    radar = pltgo.Figure()
    radar.add_trace(pltgo.Scatterpolar(
        r=profile_ingredient + [profile_ingredient[0]],
        theta=dimensions + [dimensions[0]],
        fill="toself",
        name=ingredient,
    ))
    radar.add_trace(pltgo.Scatterpolar(
        r=profile_pairing + [profile_pairing[0]],
        theta=dimensions + [dimensions[0]],
        fill="toself",
        name=selected,
    ))
    radar.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 5])),
        showlegend=True,
        margin=dict(l=40, r=40, t=40, b=40),
    )

    st.plotly_chart(radar, use_container_width=True)


URL = st.secrets["API_URL"]

api_params = {
    "island": island,
    "bill_length_mm": bill_length,
    "bill_depth_mm": bill_depth,
    "flipper_length_mm": flipper_length,
    "body_mass_g": body_mass,
    "sex": sex
}

import requests

if st.button("Predict"):
    response = requests.get(url=URL, params=api_params)
    st.write(response.json()["prediction"])
